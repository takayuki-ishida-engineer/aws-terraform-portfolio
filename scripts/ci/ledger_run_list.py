#!/usr/bin/env python3
"""The entries and the run list of the Emulator evidence ledger, and the rule that the ledger only grows.

scripts/emulator-evidence/harvest.py builds an entry and the index. It reads two inputs that a person once typed: the
metadata of a run and actions-runs.json. This tool takes both from saved answers of the GitHub API, so that a reviewer
can fetch the answers again and produce the same bytes.

    ledger_run_list.py entry  --run RUN.json --jobs JOBS.json (--log JOB.log | --without-log REASON) --repo .
                              --harvested-at TIME --ledger DIR
    ledger_run_list.py write  --pages PAGES --retrieved-at TIME --ledger DIR
    ledger_run_list.py verify --pages PAGES --earlier FILE --ledger DIR
    ledger_run_list.py expect --base COMMIT --head COMMIT --entries RUN-attempt-N[,RUN-attempt-N]

DIR is docs/evidence/emulator-runs or a copy of it. PAGES holds every page of both run lists as
<workflow file>.<page>.json. FILE is actions-runs.json of the base commit. REASON is no-job, no-step or gone. The answers
hold names and e-mail addresses, so they stay outside the repository and only named fields are copied. The tool makes no
network call. scripts/ci/safety_checks.py calls change() for every pull request; `expect` also compares one registration
with the runs that its decision names.
"""
import hashlib
from importlib import util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
_SPEC = util.spec_from_file_location("emulator_ledger", REPO / "scripts/emulator-evidence/harvest.py")
harvest = util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(harvest)
Invalid, require = harvest.Invalid, harvest.require

LEDGER = "docs/evidence/emulator-runs/"
LIST, INDEX = LEDGER + "actions-runs.json", LEDGER + "index.md"
ENTRY = re.compile(re.escape(LEDGER) + r"[1-9][0-9]*-attempt-[1-9][0-9]*\.json")
ANCHOR = re.compile(r"docs/evidence/REG_[A-Za-z0-9_]{1,80}_Anchor\.json")  # one reviewed record per release route
PAGE = 100  # largest page of the API
COPIED = ("event", "head_branch", "head_sha", "status", "conclusion", "created_at")
IDENTITY = ("id", "number", "event", "head_branch", "head_sha", "created_at")
# Why an entry has no log. harvest.py cannot tell the three cases apart, so the entry says here what is really known.
WITHOUT_LOG = {"no-job": None,  # harvest.py already records that GitHub created no job
               "no-step": "The job ended before its first step, so no step result and no log exist",
               "gone": "GitHub did not return the job log: whether a resource operation ran is not known"}


def serialize(document):
    return (json.dumps(document, indent=2) + "\n").encode()


def parse(data):
    """The committed list. Only the exact text of this tool is accepted, so an edit by hand is visible."""
    try:
        document = json.loads(data)
    except ValueError:
        raise Invalid("list-not-json") from None
    require(isinstance(document, dict) and serialize(document) == data, "list-not-written-by-the-tool")
    harvest.exact_keys(document, ["retrieved_at", "source", "workflows"], label="list")
    require(set(document["workflows"]) == set(harvest.WORKFLOWS), "list-workflows")
    return document


def outside(path):
    """Saved answers hold personal data and never lie in the repository."""
    path = Path(path).resolve()
    require(not path.is_relative_to(REPO), "answers-inside-the-repository")
    return path


def answer(path):
    try:
        return json.loads(outside(path).read_bytes())
    except (OSError, ValueError):
        raise Invalid("answer-missing-or-not-json:" + Path(path).name) from None


def row_of(run, workflow):
    """The nine recorded fields of one run."""
    require(run["repository"]["full_name"] == harvest.REPOSITORY and run["path"].partition("@")[0] == workflow, "run-of-another-source")
    row = {"id": run["id"], "attempt": run["run_attempt"], "number": run["run_number"], **{name: run[name] for name in COPIED}}
    require(all(type(row[name]) is int and row[name] > 0 for name in ("id", "attempt", "number")), "run-numbers")
    return row


def rows_of(pages, workflow):
    """Every run of one workflow. All pages must exist, be full and name the same total."""
    found, total, number = [], None, 0
    while total is None or len(found) < total:
        number += 1
        part = answer(pages / f"{Path(workflow).name}.{number}.json")
        require(type(part["total_count"]) is int and total in (None, part["total_count"]), "total-differs-between-pages")
        total = part["total_count"]
        require(len(part["workflow_runs"]) == min(PAGE, total - len(found)), "page-incomplete")
        found += [row_of(run, workflow) for run in part["workflow_runs"]]
    require(not (pages / f"{Path(workflow).name}.{number + 1}.json").exists(), "page-left-over")
    require(len({row["id"] for row in found}) == len(found), "run-twice")
    require([row["number"] for row in found] == sorted((row["number"] for row in found), reverse=True), "run-order")
    require(all(row["status"] == "completed" for row in found), "run-in-progress")
    return found


def kept(old, new):
    """Every earlier run is still listed and unchanged. Only a later attempt of the same run may bring a new result."""
    require(new["source"] == old["source"] and new["retrieved_at"] > old["retrieved_at"], "retrieval-not-later")
    for workflow, rows in old["workflows"].items():
        current = {row["id"]: row for row in new["workflows"][workflow]}
        for row in rows:
            require(row["id"] in current, "earlier-run-missing")
            now = current[row["id"]]
            require(now == row or (now["attempt"] > row["attempt"] and all(now[name] == row[name] for name in IDENTITY)), "earlier-run-changed")


def build(pages, retrieved_at, old):
    """The new list from saved answers and the earlier list."""
    pages = outside(pages)
    require(harvest.TIME.match(retrieved_at) is not None, "retrieval-time")
    try:
        new = {**old, "workflows": {workflow: rows_of(pages, workflow) for workflow in old["workflows"]}, "retrieved_at": retrieved_at}
    except (KeyError, TypeError, AttributeError):
        raise Invalid("answer-form") from None
    require(all(row["created_at"] <= retrieved_at for rows in new["workflows"].values() for row in rows), "run-after-the-retrieval")
    kept(old, new)
    return new


def matches_entries(document, entries):
    """Entries are built first. A run without an entry, or an entry without a run, stops here."""
    problems = harvest.reconcile(document, entries)
    require(not any(rows for name, rows in problems.items() if name != "log_unavailable"), "list-and-entries-differ")


def meta(run, jobs, log, without_log=None):
    """Input of harvest.py from the answers about one attempt. A missing log needs the reason that the answers show."""
    try:
        workflow = run["path"].partition("@")[0]
        require(workflow in harvest.WORKFLOWS, "run-of-another-source")
        owner = harvest.REPOSITORY.partition("/")[0]
        fields = dict(row_of(run, workflow), updated_at=run["updated_at"], actor_is_repository_owner=run["actor"]["login"] == owner,
                      triggering_actor_is_repository_owner=run["triggering_actor"]["login"] == owner)
        require(jobs["total_count"] == len(jobs["jobs"]) <= 1, "jobs-incomplete")
        job = None
        for item in jobs["jobs"]:
            require((item["run_id"], item["run_attempt"], item["head_sha"]) == (run["id"], run["run_attempt"], run["head_sha"]), "job-of-another-run")
            require(len(item["labels"]) == 1, "job-runner")
            if item["steps"]:  # a run that was cancelled in the queue has a job without a step: nothing executed
                job = {**{name: item[name] for name in ("id", "name", "conclusion", "started_at", "completed_at")}, "runner_label": item["labels"][0],
                       "steps": [{name: step[name] for name in ("number", "name", "conclusion")} for step in item["steps"]]}
    except (KeyError, TypeError, AttributeError):
        raise Invalid("answer-form") from None
    require(job is not None or log is None, "log-without-a-job")
    seen = "no-job" if not jobs["jobs"] else "no-step" if job is None else "gone" if log is None else None
    require(without_log == seen, "log-reason-differs-from-the-answers")
    kind = {"kind": "unavailable", "lines": 0} if log is None else {"kind": "full", "lines": harvest.parse_rows(log)[1]}
    document = {"workflow": workflow, "run": fields, "job": job, "log": kind}
    harvest.check_meta(document)
    return document


def entry(run, jobs, log, without_log, repo, harvested_at):
    """The entry of harvest.py. For a missing log its text claims more than the answers show, so that text is replaced."""
    built = harvest.build(meta(run, jobs, log, without_log), log, repo, harvested_at)
    if WITHOUT_LOG.get(without_log):
        built["evidence_gaps"] = [WITHOUT_LOG[without_log]]
        built["observations"] = [text for text in built["observations"] if not text.startswith("No resource operation ran")]
        if without_log == "no-step":
            built["result"]["failure"].update(diagnostic="NO_STEP_EXECUTED", cause="the job ended before its first step; nothing executed")
    harvest.validate(built)
    return built


# --- the ledger of a pull request -------------------------------------------------------------------------------------

def change(before, after):
    """Problems of one change below docs/evidence. Both arguments map a path to its bytes. An empty list means: it only grew.

    A new entry is added under its exact name. The two generated files are what the tools write from the entries and from
    the earlier list. No other file changes, leaves or appears, also not under the same name in another directory.
    """
    changed = sorted(name for name in {*before, *after} if before.get(name) != after.get(name))
    problems = [name + ":evidence-is-append-only" for name in changed
                if not (name in (LIST, INDEX) and name in before and name in after)
                and not (name not in before and (ENTRY.fullmatch(name) or ANCHOR.fullmatch(name)))]
    if problems or not any(name.startswith(LEDGER) for name in changed):
        return problems
    try:
        if LIST in changed:
            kept(parse(before[LIST]), parse(after[LIST]))
        with tempfile.TemporaryDirectory() as folder:
            for name, data in after.items():
                if name.startswith(LEDGER):
                    (Path(folder) / name.removeprefix(LEDGER)).write_bytes(data)
            harvest.check(folder)
    except (Invalid, KeyError, ValueError) as error:
        problems.append(LEDGER + ":" + (str(error) if isinstance(error, Invalid) else type(error).__name__))
    return problems


def expect(before, after, names):
    """One registration: exactly the named entries, their runs in the list, and the two generated files."""
    wanted = {LEDGER + name + ".json" for name in names}
    require(len(wanted) == len(names) and all(ENTRY.fullmatch(name) for name in wanted), "entry-names")
    changed = {name for name in {*before, *after} if before.get(name) != after.get(name)}
    require(changed == wanted | {LIST, INDEX} and not wanted & set(before), "not-exactly-the-named-registration")
    problems = change(before, after)
    require(not problems, problems[0] if problems else "")
    old, new = ([row for rows in parse(side[LIST])["workflows"].values() for row in rows] for side in (before, after))
    require({str(row["id"]) for row in new if row not in old} == {name.partition("-")[0] for name in names}, "another-run-in-the-list")


def files(revision, root=REPO):
    """Evidence files of one commit."""
    def git(*arguments):
        return subprocess.run(["git", *arguments], cwd=root, capture_output=True, check=True, timeout=60).stdout
    names = git("ls-tree", "-r", "-z", "--name-only", revision, "--", "docs/evidence").decode().split("\0")
    return {name: git("show", revision + ":" + name) for name in names if name}


# --- command line -----------------------------------------------------------------------------------------------------

FORMS = {"entry": ({"--run", "--jobs", "--repo", "--harvested-at", "--ledger"}, {"--log", "--without-log"}),
         "write": ({"--pages", "--retrieved-at", "--ledger"}, set()), "verify": ({"--pages", "--earlier", "--ledger"}, set()),
         "expect": ({"--base", "--head", "--entries"}, set())}


def digests(pages):
    """What a pull request names, so that a reviewer can tell whether they hold the same answers."""
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(outside(pages).glob("*.json"))}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        require(len(argv) % 2 == 1 and argv[0] in FORMS, "usage")
        args = dict(zip(argv[1::2], argv[2::2], strict=True))
        needed, optional = FORMS[argv[0]]
        require(needed <= set(args) <= needed | optional and len(args) == len(argv) // 2, "usage")
        if argv[0] == "entry":
            log = outside(args["--log"]).read_text(encoding="utf-8-sig") if "--log" in args else None
            document = entry(answer(args["--run"]), answer(args["--jobs"]), log, args.get("--without-log"), args["--repo"], args["--harvested-at"])
            target = Path(args["--ledger"]) / "{id}-attempt-{attempt}.json".format(**document["run"])
            require(not target.exists(), "entry-exists")
            data = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode()
            target.write_bytes(data)
            print(json.dumps({"entry": target.name, "sha256": hashlib.sha256(data).hexdigest(), "result": document["result"]["overall"],
                              "log": document["source"]["log"], "without_log": args.get("--without-log")}))
            return 0
        if argv[0] == "expect":
            names = args["--entries"].split(",")
            expect(files(args["--base"]), files(args["--head"]), names)
            print("run list expected: " + ", ".join(name + ".json" for name in names) + " and the two generated files")
            return 0
        target = Path(args["--ledger"]) / "actions-runs.json"
        committed = parse(target.read_bytes())
        old = committed if argv[0] == "write" else parse(Path(args["--earlier"]).read_bytes())
        document = build(args["--pages"], args["--retrieved-at"] if argv[0] == "write" else committed["retrieved_at"], old)
        matches_entries(document, harvest.load_entries(args["--ledger"]))
        if argv[0] == "write":
            target.write_bytes(serialize(document))
        else:
            require(document == committed, "list-differs-from-the-answers")
        earlier = {row["id"] for rows in old["workflows"].values() for row in rows}
        print(json.dumps({"list_sha256": hashlib.sha256(serialize(document)).hexdigest(), "answers_sha256": digests(args["--pages"]),
                          "added": [row["id"] for rows in document["workflows"].values() for row in rows if row["id"] not in earlier]}, indent=1))
    except (Invalid, OSError, subprocess.CalledProcessError) as error:
        print("run list REJECTED: " + (str(error) if isinstance(error, Invalid) else type(error).__name__), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
