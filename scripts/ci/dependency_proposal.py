"""From judged facts to one complete set of files for a pull request, or to the reason why there is none.

run() reads the base, judges the records, synchronizes everything that names the version and checks the result. It prepares
at most one set and nothing for a partial one. A prepared set is no pull request. This file has no command, no network and
no Git write: scripts/ci/dependency_route.py is its only caller and passes the ports. The table says whether proposals are
switched on (`activation`); the committed state is "stopped", and then nothing is read. Procedure: scripts/ci/README.md.

Ports: base(), files(base), rows(commit)   the checked out main and its Git tree
       records()                           one record per dependency (dependency_updates.py), or the error that replaced it
       history()                           every earlier and open update pull request, or an error
       generated(path)                     generated files that a record names by SHA-256
       security(name, scope)               decision, checked_at, valid_until and scope_sha256 for the Security record, when a reviewed file changes
       read_sentences(name)                Markdown files that name the old version on purpose, read by a person
       prepare(proposal, changed)          receives the complete set
"""
from datetime import datetime, timedelta
import json
import re

from dependency_updates import (KEEP, TABLE, UpdateError, apply, check, current, decide, load, marks, moment_of, renew, require, seal, stamp, strict,
                                wording)

CONTRACT, PROVENANCE = "scripts/ci/integration_contract.json", "scripts/ci/integration_provenance.py"
WORKFLOWS = (".github/workflows/terraform-offline-ci.yml", ".github/workflows/pr-safety-ci.yml", ".github/workflows/aws-emulator-contracts.yml",
             ".github/workflows/integration-premerge.yml", ".github/workflows/integration-full-ci.yml")
LOCK = (".lock", ".lock.json", "-lock.json", ".lock.hcl", ".lock.yaml", "-lock.yaml", ".lock.yml", "-lock.yml", ".lock.toml", ".lock.txt")
REVIEWED = (".github/", "scripts/ci/", "scripts/repository-hygiene/")
PREFIX = "dependency-update/"
MARK = "Dependency-Update: "  # one line of every update pull request; the history is read from it
HISTORY = {"schema", "read_at", "complete", "branches_without_pull_request", "proposals"}
PROPOSAL = {"number", "branch", "dependency", "version", "state", "ci"}
LIMIT = (" | Dependency update {name}. Only the synchronized files of this proposal on the named protected base. Static delta review of "
         "changed sources, imports, processes, downloads, Actions and locks. Earlier limits are unchanged. Stop on drift, a new finding or expiry.")


# --- the reviewed CI set (scripts/ci/integration_evidence.py recomputes all of this in the required check) ------------

def closure(contract, core, rows, read):
    """The finite source closure for a tree, without the decision and the Security record. Refuses what needs its own review."""
    old = contract["core"]["closure"]

    def inside(path):
        return path in old["baseline_paths"] or path in old["delta_blobs"] or path.startswith(REVIEWED) or path.endswith(LOCK)
    delta = {}
    for path in sorted({*core, *rows}):
        if core.get(path) != rows.get(path) and inside(path) and path != CONTRACT:
            require(path in rows and rows[path][:2] == ("100644", "blob"), "reviewed_file_removed:" + path)
            delta[path] = rows[path][2]
    pins = {path: core[path][2] for path in old["baseline_paths"]} | delta
    require(all(path in delta or rows.get(path) == core[path] for path in old["baseline_paths"]), "baseline_path_changed")
    imports, processes = [], []
    for path in sorted(delta):
        if path.endswith(".py"):
            for number, line in enumerate(read(path).splitlines(), 1):
                line = line.strip()
                if re.match(r"^(?:import |from [A-Za-z_.]+ import )", line):
                    imports.append(f"{path}:{number}:{line}")
                if "subprocess." in line:
                    processes.append(f"{path}:{number}:{line}")
    text = "\n".join(read(path) for path in WORKFLOWS)
    inventory = {"executables": sorted(processes + [row for row in old["inventory"]["executables"] if row.startswith("/")]),
                 "actions": sorted(set(re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)", text))),
                 "downloads": sorted(set(re.findall(r"https://[A-Za-z0-9._/~%+?=&-]+", text))), "imports": sorted(imports),
                 "locks": sorted(path + "=" + rows[path][2] for path in rows if path.endswith(LOCK)),
                 "repository_paths": sorted(path + "=" + value for path, value in pins.items()), "unknown": []}
    return {key: {"delta_blobs": delta, "inventory": inventory}.get(key, value) for key, value in old.items() if key not in ("decision", "security_record")}


def renewed(contract, scope, base, security, name, now):
    """The committed contract with its closure and Security record renewed for one decided update.

    The decision names the digest of exactly this set. The reason of the first run gives that digest to the evaluation.
    """
    require(isinstance(security, dict) and set(security) == {"decision", "checked_at", "valid_until", "scope_sha256"}, "security_decision_missing:" + seal(scope))
    require(security["scope_sha256"] == seal(scope), "security_decision_for_another_set:" + seal(scope))
    result, old = json.loads(json.dumps(contract)), contract["core"]["closure"]
    before, checked, until = old["security_record"], moment_of(security["checked_at"]), moment_of(security["valid_until"])
    require(re.fullmatch(r"OD-[A-Z0-9]+(?:-[A-Z0-9]+)*", str(security["decision"])) and security["decision"] != old["decision"], "security_decision_name")
    require(checked and until and datetime.fromisoformat(before["checked_at"]) < checked <= now < until, "security_decision_time")
    inner = {key: security["decision"] if key == "decision" else scope[key] for key in old if key != "security_record"}
    bound = seal({"protected_base": base, "closure": inner, "checked_at": security["checked_at"], "valid_until": security["valid_until"]})
    record = dict(before, checked_at=security["checked_at"], valid_until=security["valid_until"], limits=before["limits"] + [security["decision"] + LIMIT.format(name=name)],
                  requalification={"protected_base": base, "decision": security["decision"], "scope_sha256": bound})
    result["core"]["closure"] = {key: record if key == "security_record" else inner[key] for key in old}
    return json.dumps(result, indent=2, ensure_ascii=False) + "\n"


def with_contract(ports, base, files, changed, name, now):
    """Adds the renewed contract when a reviewed file changes. Without the decision of the Owner nothing is proposed."""
    contract = json.loads(files[CONTRACT], object_pairs_hook=strict)
    rows, core = ports.rows(base), ports.rows(contract["core"]["closure"]["base"])
    require({key: value for key, value in contract["core"]["closure"].items() if key not in ("decision", "security_record")}
            == closure(contract, core, rows, files.__getitem__), "contract_differs_from_the_base")
    after = {**files, **changed}
    following = {**rows, **{path: ("100644", "blob", marks(text)[1]) for path, text in changed.items()}}
    scope = closure(contract, core, following, after.__getitem__)
    if scope == closure(contract, core, rows, files.__getitem__):
        return changed
    require(following[PROVENANCE] == rows[PROVENANCE], "verifier_pins_need_an_individual_review")
    return {**changed, CONTRACT: renewed(contract, scope, base, ports.security(name, seal(scope)), name, now)}


# --- one run ----------------------------------------------------------------------------------------------------------

def known(history, now):
    """The earlier proposals, only when all of them were read just now. An empty list is an answer, a missing one is not."""
    require(isinstance(history, dict) and set(history) == HISTORY and history["schema"] == "dependency-history-v1" and history["complete"] is True, "history_incomplete")
    read, rows = moment_of(history["read_at"]), history["proposals"]
    require(read is not None and read <= now <= read + timedelta(hours=1), "history_not_fresh")
    require(type(rows) is list and all(isinstance(row, dict) and set(row) == PROPOSAL and row["state"] in ("open", "closed", "merged")
                                       and row["ci"] in ("passed", "failed", None) for row in rows), "history_fields")
    return history


def with_ci(item, history, dependency):
    """The release with the result of its earlier proposals here.

    "No failure" needs the complete history, with no attempt or with successful ones only. An attempt whose result is not
    known gives null, and null never passes. A record that brings its own answer is refused, because nobody can check it.
    """
    require(item["ci_failed"] is None, "ci_result_comes_from_the_history")
    results = {row["ci"] for row in history["proposals"] if (row["dependency"], row["version"]) == (dependency, item["version"])}
    return {**item, "ci_failed": True if "failed" in results else None if None in results else False}


def complete_set(ports, base, files, table, record, decision, now):
    """All changed files, or UpdateError with the reason why the set would not be complete."""
    contents = {path: ports.generated(path) for path, value in decision["generated"].items() if value != KEEP}
    changed, own = renew(files, table, apply(files, table, record, decision, base, now, contents))
    changed = with_contract(ports, base, files, changed, decision["dependency"], now)
    own = [path for path in own if path != CONTRACT]
    require(not own, "identifier_with_a_rule_of_its_own:" + ",".join(own))
    after = {**files, **changed}
    require(not check(after, load(after[TABLE])), "synchronisation_incomplete")
    # A sentence that still names the old version is no version place. A person decides whether it is history.
    unread = sorted(set(wording(current(after, table), decision)) - set(ports.read_sentences(decision["dependency"])))
    require(not unread, "sentences_not_read:" + ",".join(unread))
    return changed


def branch_stem(name, version, digest):
    slug = re.sub(r"[^a-z0-9.]+", "-", f"{name}-{version}".lower()).strip("-.")
    return f"{PREFIX}{slug}-{digest[:8]}"


def text_of(base, record, decision, changed):
    """Local branch stem, title and body of the pull request. English, facts only."""
    name, old, new = decision["dependency"], decision["from"]["version"], decision["version"]
    release = next(item for item in record["releases"] if item["version"] == new)
    verb = "restore" if decision["kind"] == "recovery" else "update"
    lines = [f"Changes `{name}` from `{old}` to `{new}` in every place of `{TABLE}`.", "", f"- Base: `{base}`", f"- Decision record: `{seal(decision)}` ({decision['decided_at']})",
             f"- Published: {release['published_at']}", *(f"- Evidence: {link}" for link in release["evidence"]),
             *([f"- Recovery approved by `{record['approval']['decision']}`: {record['approval']['reason']}"] if verb == "restore" else []),
             f"- Files: {len(changed)}. `scripts/ci/dependency_updates.py check` finds no difference between the table and the tree.", "",
             "Required CI, independent review and the Owner's squash merge stay unchanged. Nothing merges by itself.", "",
             MARK + json.dumps({"dependency": name, "version": new, "decision": seal(decision)}, sort_keys=True)]
    stem = branch_stem(name, new, seal(decision))
    return {"branch": stem, "title": f"chore(deps): {verb} {name} from {old} to {new}"[:72], "body": "\n".join(lines) + "\n"}


def judged(records, base, files, table, history, now):
    """The decision about every record, and the candidates with a recovery first. A missing answer holds its dependency only."""
    decisions, ready = {}, []
    for name, record in sorted(records.items()):
        try:
            if isinstance(record, Exception):
                raise record
            require(record["dependency"] == name, "record_of_another_dependency")
            if name not in table["excluded"]:
                only = table["activation"]["only"]
                require(name in table["dependencies"] and (only == "all" or (isinstance(only, list) and name in only)), "dependency_outside_authority")
            record = {**record, "releases": [with_ci(item, history, name) for item in record["releases"]]}
            decision = decide(files, table, record, base, now)
        except Exception as error:  # noqa: BLE001 - an answer that is missing or wrong is a reason, never a default
            decisions[name] = {"result": "HOLD", "reasons": {"record": str(error) if isinstance(error, UpdateError) else "HOLD_NOT_READ_" + type(error).__name__}}
            continue
        decisions[name] = {"result": decision["result"], "version": decision["version"], "reasons": decision["reasons"], "decision_sha256": seal(decision)}
        if decision["result"] == "CANDIDATE":
            ready.append((decision["kind"] != "recovery", name, record, decision))
    return decisions, sorted(ready, key=lambda item: item[:2])


def run(ports, now):
    """Report of one run: the reason per dependency and, at most once, the prepared set."""
    base = ports.base()
    files = ports.files(base)
    table = load(files[TABLE])
    report = {"schema": "dependency-run-v2", "base": base, "at": stamp(now), "result": "NOTHING_TO_PROPOSE", "decisions": {}, "proposal": None}
    if table["activation"]["state"] != "proposals":
        return {**report, "result": "STOPPED_BY_THE_TABLE"}
    if check(files, table):
        return {**report, "result": "STOPPED_BASE_OUT_OF_STEP"}
    try:
        history = known(ports.history(), now)
    except Exception as error:  # noqa: BLE001 - without this answer a second pull request or a failed version could be proposed
        return {**report, "result": "STOPPED_EARLIER_PROPOSALS_UNKNOWN", "detail": str(error) if isinstance(error, UpdateError) else type(error).__name__}
    if history["branches_without_pull_request"]:
        return {**report, "result": "STOPPED_BRANCH_WITHOUT_PULL_REQUEST"}
    if any(row["state"] == "open" for row in history["proposals"]):
        return {**report, "result": "WAIT_FOR_THE_OPEN_PROPOSAL"}
    report["decisions"], ready = judged(ports.records(), base, files, table, history, now)
    for _, name, record, decision in ready:
        try:
            changed = complete_set(ports, base, files, table, record, decision, now)
        except (UpdateError, OSError, KeyError, ValueError) as error:
            report["decisions"][name].update(result="HOLD", reasons={"synchronisation": str(error) if isinstance(error, UpdateError) else type(error).__name__})
            continue
        if ports.base() != base:
            return {**report, "result": "STOPPED_BASE_CHANGED"}
        proposal = {**text_of(base, record, decision, changed), "base": base, "dependency": name, "version": decision["version"], "decision": decision,
                    "files": {path: marks(text)[0] for path, text in sorted(changed.items())}}
        ports.prepare(proposal, changed)
        return {**report, "result": "PREPARED", "proposal": proposal}
    return report
