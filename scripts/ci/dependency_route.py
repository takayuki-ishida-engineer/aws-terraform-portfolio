#!/usr/bin/env python3
"""The whole way from the official sources to one draft pull request, and back to its real state.

    dependency_route.py watch   --work NEW_DIR --executor NAME
    dependency_route.py propose --work DIR --executor NAME
    dependency_route.py follow  --work DIR --executor NAME

watch    reads the release lists and advisories of the publishers, the KEV catalog and the earlier update pull requests. It
         keeps every raw answer with address, time and SHA-256, and writes the questions that only a judgement can answer.
         It changes nothing outside DIR.
propose  takes the answers of the executor (DIR/assessments/*.json), decides, synchronizes and sends one branch and one
         draft pull request. Then it reads the real pull request back. Only an equal pull request gives FILED.
follow   reads that pull request, its runs and the tested tree. Only they give READY_FOR_REVIEW.

`activation` in cicd/dependency-versions.json is the switch for all of it. With "stopped", the committed state, every
command ends before the first request, no matter whether a person or a schedule starts it. "monitor" permits watch, and
"proposals" permits all three. The decision of the Owner in the table names the executor, the interval, the end and the
dependencies. The interval belongs to the scheduler of the executor. A second run in between proposes nothing twice.

Two writes exist: a push of one new branch and one draft pull request. Each is sent once. When an answer is lost, the tool
looks up what exists and stops if that is not exactly the prepared set. Nothing here can merge, approve, start or repeat a run,
delete or force anything.
"""
import argparse
from collections import namedtuple
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import dependency_proposal
from dependency_updates import FACTS, TABLE, UpdateError, collect, instant, listed, load, marks, needs, number, require, seal, stamp, strict, tree, values

REPOSITORY = "takayuki-ishida-engineer/aws-terraform-portfolio"
OWNER, API, PREFIX = REPOSITORY.partition("/")[0], "repos/" + REPOSITORY + "/", dependency_proposal.PREFIX
REQUIRED = {".github/workflows/pr-safety-ci.yml": "PR Safety CI", ".github/workflows/aws-emulator-contracts.yml": "AWS Emulator offline contracts"}
HOSTS = {"registry.terraform.io", "pypi.org", "repo.maven.apache.org", "www.cisa.gov"}  # GitHub is read through its own client
EXPLOITED = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
WITHOUT_TIMES = {"docker", "github-tags", "manual"}  # tags are rebuilt or carry no time, so nobody can prove the age: a person updates them
PAGES, NEWER, LARGEST = 5, 60, 64 * 1024 * 1024
SERIOUS = {"high", "critical", "unknown"}
ASSESSMENT = {"schema", "dependency", "version", "assessor", "facts", "advisories", "values", "digests", "generated"}
Answer = namedtuple("Answer", "data changed")


# --- the switch -------------------------------------------------------------------------------------------------------

def begin(ports, executor, now, *states):
    """Base, files and table, when the decision in the table permits this executor to do this now. Called before any request."""
    base = ports.base()
    files = ports.files(base)
    table = load(files[TABLE])
    switch = table["activation"]
    require(switch["state"] != "stopped", "stopped_by_the_table")
    require(switch["state"] in states, "only_monitoring_is_permitted")
    require(executor == switch["executor"], "another_executor")
    require(now < instant(switch["until"]), "the_permission_has_ended")
    return base, files, table


# --- official sources -------------------------------------------------------------------------------------------------

def paged(ports, address, pages=PAGES):
    """Every row of a list of GitHub. A list that does not end within the limit is no answer."""
    rows = []
    for page in range(1, pages + 1):
        part = ports.github(f"{address}{'&' if '?' in address else '?'}per_page=100&page={page}")
        require(type(part) is list, "list_form")
        rows += part
        if len(part) < 100:
            return rows
    raise UpdateError("list_too_long:" + address.partition("?")[0])


def releases_of(ports, row):
    """The publisher's own list from the used version on, and the address of the Source repository when it is on GitHub."""
    source, package = row["datasource"], row["package"]
    require(source not in WITHOUT_TIMES, "no_release_time_at_the_source:" + source)
    if source == "github-releases":
        found = []
        for page in range(1, PAGES + 1):  # the newest 500; decide() stops when the used version is not among them
            part = ports.github(f"repos/{package}/releases?per_page=100&page={page}")
            found += part
            if len(part) < 100:
                break
        return collect(row, found), package
    if source == "terraform-provider":
        answer = json.loads(ports.web(f"https://registry.terraform.io/v2/providers/{package}?include=provider-versions").data, object_pairs_hook=strict)
        place = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+?)/?", str(answer["data"]["attributes"]["source"]))
        require(place, "provider_without_a_source")
        return collect(row, answer), place[1]
    if source == "pypi":
        return collect(row, json.loads(ports.web(f"https://pypi.org/pypi/{package}/json").data, object_pairs_hook=strict)), None
    group, artifact = package.split(":")
    place = f"https://repo.maven.apache.org/maven2/{group.replace('.', '/')}/{artifact}/"
    every = re.findall(r"<version>([^<\s]+)</version>", ports.web(place + "maven-metadata.xml").data.decode())
    former = (row["previous"] or {}).get("version")
    wanted = [version for version in every if re.match(r"[0-9]", version) and (number(version) >= number(row["version"]) or version == former)]
    require(len(wanted) <= NEWER, "release_list_too_long")
    times = [(version, ports.web(f"{place}{version}/{artifact}-{version}.pom").changed) for version in wanted]
    require(all(time for _, time in times), "release_without_a_time")
    return listed(row, [(version, time, None, None) for version, time in times]), None


def advisories_of(ports, row, repository, exploited):
    """Published advisories of the publisher for this package, reduced to what a judgement needs. Every page is read."""
    if repository:
        rows = paged(ports, f"repos/{repository}/security-advisories?state=published")
    else:
        ecosystem = {"pypi": "pip", "maven": "maven"}[row["datasource"]]
        rows = paged(ports, f"advisories?ecosystem={ecosystem}&affects={quote(row['package'], safe='')}")
    return {item["ghsa_id"]: {"cve": item["cve_id"], "severity": item["severity"] or "unknown", "exploited": item["cve_id"] in exploited,
                              "ranges": sorted({str(part["vulnerable_version_range"]) for part in item["vulnerabilities"] or []})}
            for item in rows if not item["withdrawn_at"]}


# --- earlier pull requests and their CI -------------------------------------------------------------------------------

def attempts(runs):
    """The runs of the two required Workflows for a pull request, by path."""
    return [run for run in runs if run["path"].partition("@")[0] in REQUIRED and run["event"] == "pull_request"]


def ci_of(runs):
    """passed, failed, or None for everything that is no clear answer: no run, not ended, cancelled, or a second attempt."""
    mine = attempts(runs)
    if any(run["conclusion"] in ("failure", "timed_out", "startup_failure") for run in mine):
        return "failed"
    good = sorted(run["path"].partition("@")[0] for run in mine if (run["status"], run["conclusion"], run["run_attempt"]) == ("completed", "success", 1))
    return "passed" if len(mine) == len(good) and good == sorted(REQUIRED) else None


def runs_of(ports, head):
    answer = ports.github(API + f"actions/runs?head_sha={head}&per_page=100")
    require(answer["total_count"] == len(answer["workflow_runs"]), "runs_incomplete")
    return answer["workflow_runs"]


def local_update(head):
    """Use the source repository, never the PR author or the branch prefix alone."""
    repo = head["repo"]
    if repo is not None:
        require(isinstance(repo.get("full_name"), str) and re.fullmatch(r"[^/\s]+/[^/\s]+", repo["full_name"]),
                "unknown_update_repository")
        return repo["full_name"].casefold() == REPOSITORY.casefold()
    # A deleted fork can lose its repo. Only positive, consistent foreign ownership excludes it.
    label, user = head.get("label"), (head.get("user") or {}).get("login")
    owners = set()
    if label is not None:
        name, separator, ref = label.partition(":")
        require(name and separator and ref == head["ref"], "unknown_update_repository")
        owners.add(name.casefold())
    if user is not None:
        owners.add(user.casefold())
    require(len(owners) == 1 and OWNER.casefold() not in owners and re.fullmatch("[a-z0-9-]+", next(iter(owners))),
            "unknown_update_repository")
    return False


def remote_branch(stem, head):
    """Bind the remote ref to the first commit, even if a later rewrite copies its message."""
    require(isinstance(head, str) and re.fullmatch("[0-9a-f]{40}", head), "invalid_filing_head")
    return f"{stem}-at-{head}"


def earlier_ci(ports, pull, named, what):
    """Read the visible first-parent chain. Only the single commit bound at filing can earn a pass."""
    endpoint = API + "pulls/" + str(pull["number"])
    head = pull["head"]["sha"]
    listed = paged(ports, endpoint + "/commits", 3)
    ids = {row["sha"] for row in listed}
    require(0 < len(ids) == len(listed) <= 250 and head in ids
            and all(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value) for value in ids),
            "update_commit_list_incomplete")
    current, seen, outcomes = head, set(), []
    while current in ids:
        require(current not in seen, "update_commit_cycle")
        seen.add(current)
        commit = ports.github(API + "git/commits/" + current)
        require(commit.get("sha") == current and isinstance(commit.get("message"), str), "update_commit_mark_mismatch")
        parents = commit.get("parents")
        require(type(parents) is list and len(parents) in (1, 2)
                and all(re.fullmatch("[0-9a-f]{40}", parent["sha"]) for parent in parents), "update_parent_unknown")
        parent = parents[0]["sha"]
        original = parent not in ids
        require(markers(commit["message"]) == (named if original else []), "update_commit_mark_mismatch")
        runs = runs_of(ports, current)
        require(all(run["head_sha"] == current for run in runs), "update_runs_mismatch")
        outcome = ci_of(runs)
        if outcome == "passed" and any(run.get("head_branch") != pull["head"]["ref"] for run in attempts(runs)):
            outcome = None
        outcomes.append(outcome)
        current = parent
    require(seen == ids, "update_lineage_unknown")
    # Evaluate a single visible commit against the original ref. A copied marker cannot bind a new SHA.
    stem = dependency_proposal.branch_stem(what["dependency"], what["version"], what["decision"])
    branch = pull["head"]["ref"]
    outcome = "failed" if "failed" in outcomes else None
    if len(seen) == 1 and len(parents) == 1 and outcomes == ["passed"] and branch == remote_branch(stem, head):
        try:
            tree_sha = commit["tree"]["sha"]
            require(isinstance(tree_sha, str) and re.fullmatch("[0-9a-f]{40}", tree_sha), "unknown_update_tree")
            original = {"branch": branch, "head": head, "base": parent, "tree": tree_sha}
            if judge_ci(original, runs, read_total(ports, runs)) == "READY_FOR_REVIEW":
                outcome = "passed"
        except Exception:  # noqa: BLE001 - unavailable historical job or log cannot prove success for this version
            outcome = None
    live = ports.github(endpoint)
    require(type(live["commits"]) is int and live["commits"] == len(ids) and live["number"] == pull["number"]
            and live["state"] in ("open", "closed")
            and live["state"] == pull["state"] and live["merged_at"] == pull["merged_at"]
            and local_update(live["head"]) and live["head"]["ref"] == pull["head"]["ref"]
            and live["head"]["sha"] == head and markers(live.get("body")) == named, "update_history_changed")
    return outcome


def history(ports, now):
    """Every update pull request of this repository with the result of its CI, and update branches without one.

    An error is raised for everything that cannot be read, so "no earlier attempt" is always an answer and never a gap.
    """
    rows = []
    for pull in paged(ports, API + "pulls?state=all", 50):
        if pull["head"]["ref"].startswith(PREFIX):
            if not local_update(pull["head"]):
                continue
            named = markers(pull.get("body"))
            require(len(named) == 1 and named[0].startswith(dependency_proposal.MARK), "update_pull_request_without_its_mark:%d" % pull["number"])
            what = json.loads(named[0].removeprefix(dependency_proposal.MARK), object_pairs_hook=strict)
            require(isinstance(what, dict) and set(what) == {"dependency", "version", "decision"}
                    and all(isinstance(value, str) and value for value in what.values()) and re.fullmatch("[0-9a-f]{64}", what["decision"]), "invalid_update_mark")
            head = pull["head"]["sha"]
            require(isinstance(head, str) and re.fullmatch("[0-9a-f]{40}", head), "unknown_update_head")
            outcome = earlier_ci(ports, pull, named, what)
            rows.append({"number": pull["number"], "branch": pull["head"]["ref"], "dependency": what["dependency"], "version": what["version"],
                         "state": "open" if pull["state"] == "open" else "merged" if pull["merged_at"] else "closed", "ci": outcome})
    branches = {row["ref"].removeprefix("refs/heads/") for row in paged(ports, API + "git/matching-refs/heads/" + PREFIX)}
    return {"schema": "dependency-history-v1", "read_at": stamp(now), "complete": True, "proposals": rows,
            "branches_without_pull_request": sorted(branches - {row["branch"] for row in rows})}


# --- the judgement of the executor ------------------------------------------------------------------------------------

def completed(item, answer, known, executor):
    """One release with its judgement. Every fact needs a reason and a link, and every serious advisory an answer of its own."""
    require(isinstance(answer, dict) and set(answer) == ASSESSMENT and answer["schema"] == "dependency-assessment-v1" and answer["assessor"] == executor, "assessment_fields")
    facts, said = answer["facts"], answer["advisories"]
    require(isinstance(facts, dict) and set(facts) == set(FACTS) and all(
        isinstance(fact, dict) and set(fact) == {"answer", "reason", "evidence"} and type(fact["answer"]) is bool and str(fact["reason"]).strip()
        and type(fact["evidence"]) is list and fact["evidence"] for fact in facts.values()), "assessment_facts")
    serious = {name for name, row in known.items() if row["severity"] in SERIOUS or row["exploited"]}
    require(isinstance(said, dict) and serious <= set(said) <= set(known), "advisories_not_answered:" + ",".join(sorted(serious - set(said or ()))))
    require(all(isinstance(text, dict) and set(text) == {"affects", "reason"} and type(text["affects"]) is bool and str(text["reason"]).strip()
                for text in said.values()), "advisory_answers")
    require(item["sound"] is not False or facts["sound"]["answer"] is False, "the_publisher_has_withdrawn_it")
    return {**item, **{name: fact["answer"] for name, fact in facts.items()}, "affected_by": sorted(name for name, text in said.items() if text["affects"]),
            "evidence": sorted({link for fact in facts.values() for link in fact["evidence"]}), **{name: answer[name] for name in ("values", "digests", "generated")}}


def read_round(ports, executor, table, now):
    saved = ports.saved("round.json")
    require(saved is not None, "watch_comes_first")
    switch = table["activation"]
    require(isinstance(saved, dict) and saved.get("schema") == "dependency-round-v2" and saved.get("executor") == executor
            and saved.get("authority") == seal(switch), "watch_authority_changed")
    require(instant(saved["read_at"]) <= now and isinstance(saved["records"], dict), "watch_form")
    for name, row in saved["records"].items():
        require(name in table["dependencies"] and (switch["only"] == "all" or name in switch["only"]), "watch_outside_authority")
        require(isinstance(row, dict) and row.get("dependency") == name and row.get("base") == saved["base"]
                and row.get("collected_at") == saved["read_at"], "watch_record_mismatch")
    return saved


def identity(proposal):
    return dependency_proposal.MARK + json.dumps({"dependency": proposal["dependency"], "version": proposal["version"],
                                                 "decision": seal(proposal["decision"])}, sort_keys=True)


def markers(body):
    if not isinstance(body, str):
        return []
    return [line for line in body.splitlines() if line.strip().casefold().startswith("dependency-update")]


class Round:
    """The ports of dependency_proposal.run: the records of watch with the judgements, and a history that is read again right now."""

    def __init__(self, ports, executor, now):
        self.ports, self.executor, self.now, self.changed = ports, executor, now, None
        for name in ("base", "files", "rows", "generated", "security", "read_sentences"):
            setattr(self, name, getattr(ports, name))

    def history(self):
        return history(self.ports, self.now)

    def records(self):
        base, _, table = begin(self.ports, self.executor, self.now, "proposals")
        saved = read_round(self.ports, self.executor, table, self.now)
        require(base == saved["base"], "HOLD_BASE_CHANGED")
        self.watch_digest = seal(saved)
        answers, found = {}, {}
        for answer in self.ports.assessments():
            require(isinstance(answer, dict) and {"dependency", "version"} <= set(answer), "assessment_fields")
            require(answers.setdefault((answer["dependency"], answer["version"]), answer) is answer, "two_assessments_of_one_version")
        for name, record in saved["records"].items():
            try:
                releases = [completed(item, answers[name, item["version"]], saved["advisories"][name], self.executor) if (name, item["version"]) in answers else item
                            for item in record["releases"]]
                back = self.ports.recovery(name)
                found[name] = {**record, "releases": releases, **({"kind": "recovery", "approval": back} if back else {})}
            except (UpdateError, KeyError, TypeError) as error:
                found[name] = error if isinstance(error, UpdateError) else UpdateError("assessment_form")
        return found

    def prepare(self, proposal, changed):
        self.changed = changed
        self.ports.save("proposal.json", proposal)


# --- the three commands -----------------------------------------------------------------------------------------------

def watch(ports, executor, now):
    """Read everything that a decision needs, and name what only a judgement can answer."""
    base, files, table = begin(ports, executor, now, "monitor", "proposals")
    switch, records, known = table["activation"], {}, {}
    past = history(ports, now)
    exploited = {row["cveID"] for row in json.loads(ports.web(EXPLOITED).data)["vulnerabilities"]}
    for name in sorted(table["dependencies"]) if switch["only"] == "all" else sorted(switch["only"]):
        row = table["dependencies"][name]
        try:
            found, repository = releases_of(ports, row)
            known[name] = advisories_of(ports, row, repository, exploited)
            records[name] = {"schema": "dependency-record-v1", "kind": "update", "dependency": name, "base": base, "collected_at": stamp(now), "approval": None, "releases": found}
        except Exception as error:  # noqa: BLE001 - a source without a complete answer holds its dependency only
            records[name] = error if isinstance(error, UpdateError) else UpdateError("source_not_read:" + type(error).__name__)
    decisions, _ = dependency_proposal.judged(records, base, files, table, dependency_proposal.known(past, now), now)
    questions = {}
    for name, decision in decisions.items():
        row = table["dependencies"][name]
        for version in [version for version, reason in decision["reasons"].items() if reason == "HOLD_MISSING_EVIDENCE"]:
            digests, generated = needs(files, table, name)
            questions[name] = {"version": version, "used": row["version"], "official": row["official"], "procedure": table["procedures"][row["procedure"]],
                               "values": sorted(values(row)), "digests": sorted(digests), "generated": sorted(generated), "advisories": known[name]}
    good = {name: record for name, record in records.items() if not isinstance(record, Exception)}
    ports.save("round.json", {"schema": "dependency-round-v2", "base": base, "read_at": stamp(now), "executor": executor,
                              "authority": seal(switch), "records": good, "advisories": known})
    report = {"schema": "dependency-watch-v1", "result": "WATCHED", "base": base, "at": stamp(now), "next_run": stamp(now + timedelta(hours=switch["interval_hours"])),
              "decisions": decisions, "questions": questions, "history": past}
    ports.save("watch.json", report)
    return report


def head_of(ports, branch):
    """The commit of a branch on GitHub, or None when the branch does not exist."""
    found = [row["object"]["sha"] for row in ports.github(API + "git/matching-refs/heads/" + branch) if row["ref"] == "refs/heads/" + branch]
    return found[0] if found else None


def sent(call, *arguments):
    """One write. Its answer can be lost, so nobody uses it: the caller reads what exists and never sends again."""
    try:
        call(*arguments)
    except Exception as error:  # noqa: BLE001 - the look-up that follows decides
        return type(error).__name__
    return None


def read_back(ports, filing, number):
    """What GitHub holds now, and where that differs from the prepared set."""
    pull, commit = ports.github(API + f"pulls/{number}"), ports.github(API + "git/commits/" + filing["head"])
    files = paged(ports, API + f"pulls/{number}/files")
    real = {"state": pull["state"], "draft": pull["draft"], "merged": pull["merged"], "repository": (pull["head"]["repo"] or {}).get("full_name"),
            "branch": pull["head"]["ref"], "head": pull["head"]["sha"], "main": pull["base"]["ref"], "base": pull["base"]["sha"],
            "parents": [row["sha"] for row in commit["parents"]], "tree": commit["tree"]["sha"], "files": {row["filename"]: row["sha"] for row in files}}
    wanted = {"state": "open", "draft": True, "merged": False, "repository": REPOSITORY, "main": "main", "parents": [filing["base"]],
              **{name: filing[name] for name in ("branch", "head", "base", "tree", "files")}}
    real["identity"] = markers(pull.get("body"))
    real["commit_identity"] = [commit.get("sha"), markers(commit.get("message"))]
    wanted["commit_identity"] = [filing["head"], [filing["identity"]]]
    wanted["identity"] = [filing["identity"]]
    return real, sorted(name for name in wanted if real[name] != wanted[name])


def authorized(ports, executor, proposal, watch_digest, changed):
    """Re-read the checkout, the saved selection and remote main. Check the UTC clock last."""
    try:
        base, files, table = begin(ports, executor, ports.clock(), "proposals")
        saved = read_round(ports, executor, table, ports.clock())
        name, decision = proposal["dependency"], proposal["decision"]
        require(seal(saved) == watch_digest and base == saved["base"] == proposal["base"] == decision["base"], "different_round")
        require(name in saved["records"] and name == decision["dependency"] and proposal["version"] == decision["version"], "different_selection")
        require(markers(proposal["body"]) == [identity(proposal)] and ports.saved("proposal.json") == proposal, "different_proposal")
        require(ports.github(API + "git/ref/heads/main")["object"]["sha"] == base, "different_main")
        require(proposal["files"] == {path: marks(text)[0] for path, text in changed.items()}, "different_files")
        contract = dependency_proposal.CONTRACT
        unsigned = {path: text for path, text in changed.items() if path != contract}
        rebuilt = dependency_proposal.with_contract(ports, base, files, unsigned, name, ports.clock())
        require(rebuilt == changed, "changed_security_record")
        now = ports.clock()
        if contract in rebuilt:
            record = json.loads(rebuilt[contract], object_pairs_hook=strict)["core"]["closure"]["security_record"]
            require(instant(record["checked_at"]) <= now < instant(record["valid_until"]), "expired_security_record")
        require(instant(decision["decided_at"]) <= now <= instant(decision["valid_until"]) and now < instant(table["activation"]["until"]), "expired")
    except Exception:  # noqa: BLE001 - no new write on a failed, changed or unreadable authorization
        return False
    return True


def file_one(ports, proposal, changed, executor, watch_digest):
    """One commit, one push, one draft pull request, and the look at what really exists afterwards."""
    base = proposal["base"]
    if not authorized(ports, executor, proposal, watch_digest, changed):
        return {"result": "STOPPED_AUTHORITY_BEFORE_COMMIT"}
    head, made = ports.commit(proposal, changed, lambda: authorized(ports, executor, proposal, watch_digest, changed))
    branch = remote_branch(proposal["branch"], head)
    filing = {"schema": "dependency-filing-v1", "dependency": proposal["dependency"], "version": proposal["version"], "branch": branch, "base": base, "head": head,
              "identity": identity(proposal), "watch_digest": watch_digest, "proposal_digest": seal(proposal),
              "tree": made, "files": {path: marks(text)[1] for path, text in sorted(changed.items())}}
    ports.save("filing.json", filing)  # before the first write, so that an interruption can be looked up

    def main_now():
        return ports.github(API + "git/ref/heads/main")["object"]["sha"]
    if main_now() != base:
        return {**filing, "result": "STOPPED_BASE_CHANGED"}
    if head_of(ports, branch) is not None:
        return {**filing, "result": "STOPPED_BRANCH_EXISTS"}
    if not authorized(ports, executor, proposal, watch_digest, changed):
        return {**filing, "result": "STOPPED_AUTHORITY_BEFORE_PUSH"}
    lost = [sent(ports.push, branch, head)]
    there = head_of(ports, branch)
    if there != head:
        return {**filing, "result": "STOPPED_NOT_PUSHED" if there is None else "STOPPED_BRANCH_WITH_ANOTHER_COMMIT", "errors": lost}
    if main_now() != base:
        return {**filing, "result": "STOPPED_BASE_CHANGED_AFTER_THE_PUSH", "errors": lost}
    if not authorized(ports, executor, proposal, watch_digest, changed):
        return {**filing, "result": "STOPPED_AUTHORITY_AFTER_PUSH", "errors": lost}
    lost.append(sent(ports.create, {"title": proposal["title"], "body": proposal["body"], "head": branch, "base": "main", "draft": True}))
    found = [pull["number"] for pull in paged(ports, API + f"pulls?state=all&head={OWNER}:{branch}")]
    if len(found) != 1:
        return {**filing, "result": "STOPPED_SEVERAL_PULL_REQUESTS" if found else "STOPPED_BRANCH_WITHOUT_PULL_REQUEST", "errors": lost}
    real, differs = read_back(ports, filing, found[0])
    return {**filing, "number": found[0], "real": real, "differences": differs, "result": "STOPPED_PULL_REQUEST_DIFFERS" if differs else "FILED", "errors": lost}


def propose(ports, executor, now):
    """Decide, prepare and file at most one update. A round files once; after any stop a person looks before a new round begins."""
    base, _, table = begin(ports, executor, now, "proposals")
    require(ports.saved("filing.json") is None, "this_round_has_already_begun_to_file")
    saved = read_round(ports, executor, table, now)
    if saved["base"] != base:
        report = {"schema": "dependency-run-v2", "base": base, "at": stamp(now), "result": "STOPPED_BASE_CHANGED", "proposal": None,
                  "decisions": {name: {"result": "HOLD", "reasons": {"record": "HOLD_BASE_CHANGED"}} for name in saved["records"]}}
        ports.save("propose.json", report)
        return report
    ready = Round(ports, executor, now)
    report = dependency_proposal.run(ready, now)
    if report["result"] == "PREPARED":
        filed = file_one(ports, report["proposal"], ready.changed, executor, ready.watch_digest)
        ports.save("filed.json", filed)
        report = {**report, "result": filed["result"], "filed": filed}
    ports.save("propose.json", report)
    return report


def judge_ci(filed, runs, total):
    """What the CI of the real pull request means. `total` is the result line of the last job, or None."""
    mine = attempts(runs)
    if {run["path"].partition("@")[0] for run in mine} != set(REQUIRED) or any(run["status"] != "completed" for run in mine):
        return "WAIT"
    if ci_of(runs) != "passed" or len(runs) != len(mine) or any((run["head_sha"], run["head_branch"]) != (filed["head"], filed["branch"]) for run in mine):
        # The draft stays as evidence, nothing is started again, and failure or uncertainty holds this version.
        return "STOPPED_CI_NOT_PASSED"
    tested = isinstance(total, dict) and (total.get("status"), total.get("base"), total.get("tested_tree")) == ("passed", filed["base"], filed["tree"])
    return "READY_FOR_REVIEW" if tested else "STOPPED_ANOTHER_TREE_WAS_TESTED"


def read_total(ports, runs):
    """Use the same aggregate for the original filing and an unchanged historical head."""
    total = None
    safety = [run for run in attempts(runs) if run["path"].startswith(".github/workflows/pr-safety-ci.yml") and run["status"] == "completed"]
    if len(safety) == 1:
        jobs = ports.github(API + f"actions/runs/{safety[0]['id']}/attempts/1/jobs?per_page=100")["jobs"]
        last = [job["id"] for job in jobs if job["name"] == REQUIRED[".github/workflows/pr-safety-ci.yml"]]
        lines = re.findall(r"(?m)^(?:\S+Z )?CI_SHARD_AGGREGATE=(\{.*\})\s*$", ports.log(last[0])) if len(last) == 1 else []
        total = json.loads(lines[0], object_pairs_hook=strict) if len(lines) == 1 else None
    return total


def follow(ports, executor, now):
    """The real pull request, then its real runs. A prepared set or a printed answer is never the input."""
    base, _, table = begin(ports, executor, now, "proposals")
    filed = ports.saved("filed.json")
    require(filed is not None and filed["result"] == "FILED", "no_filed_pull_request_in_this_round")
    saved, before, proposal = read_round(ports, executor, table, now), ports.saved("filing.json"), ports.saved("proposal.json")
    require(isinstance(before, dict) and isinstance(proposal, dict) and before["watch_digest"] == seal(saved)
            and before["branch"] == remote_branch(proposal["branch"], before["head"])
            and before["proposal_digest"] == seal(proposal) and before["identity"] == identity(proposal)
            and markers(proposal["body"]) == [before["identity"]] and before["dependency"] == proposal["dependency"] in saved["records"]
            and before["version"] == proposal["version"] and before["base"] == proposal["base"] == saved["base"] == base
            and all(filed.get(key) == value for key, value in before.items()), "filing_record_changed")
    real, differs = read_back(ports, before, filed["number"])
    report = {"schema": "dependency-follow-v1", "at": stamp(now), "number": filed["number"], "head": filed["head"], "real": real, "differences": differs}
    if differs:
        return {**report, "result": "STOPPED_PULL_REQUEST_CHANGED"}
    runs = runs_of(ports, filed["head"])
    total = read_total(ports, runs)
    report = {**report, "result": judge_ci(filed, runs, total), "tested": total, "runs": [[run["id"], run["run_attempt"], run["conclusion"]] for run in runs]}
    ports.save("follow-" + stamp(now).replace(":", "") + ".json", report)
    return report


# --- the real ports of the executor -----------------------------------------------------------------------------------

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, answer, code, message, headers, address):
        return None  # urllib then raises an error for the redirect


class Executor:
    """A clean checkout of main for reading, the GitHub client of the executor, plain GET requests, and one work folder."""

    @staticmethod
    def clock():
        return datetime.now(timezone.utc)

    def __init__(self, root, work):
        self.root, self.work, self.opener = root, work, build_opener(NoRedirect())

    def run(self, *command, data=None, at=None):
        return subprocess.run(command, cwd=at or self.root, input=data, check=True, capture_output=True, timeout=300).stdout

    def git(self, *arguments, at=None):
        return self.run("git", *arguments, at=at).decode()

    def base(self):
        require(not self.git("status", "--porcelain", "--untracked-files=all"), "checkout_has_changes")
        head = self.git("rev-parse", "HEAD").strip()
        require(head == self.git("rev-parse", "refs/remotes/origin/main").strip(), "checkout_is_not_main")
        return head

    def files(self, base):
        return tree(self.root)

    def rows(self, commit):
        rows = (line.split("\t", 1) for line in self.git("ls-tree", "-r", "-z", "--full-tree", commit).split("\0") if line)
        return {path: tuple(fields.split()) for fields, path in rows}

    def keep(self, address, data):
        """The raw answer below its own digest, and one line that says where and when it was read."""
        digest = hashlib.sha256(data).hexdigest()
        (self.work / "answers").mkdir(parents=True, exist_ok=True)
        (self.work / "answers" / digest).write_bytes(data)
        with open(self.work / "answers.jsonl", "a", encoding="utf-8") as lines:
            lines.write(json.dumps({"address": address, "at": stamp(datetime.now(timezone.utc)), "bytes": len(data), "sha256": digest}) + "\n")
        return data

    def web(self, address):
        parts = urlsplit(address)
        require(parts.scheme == "https" and parts.netloc in HOSTS, "host_not_permitted")
        with self.opener.open(Request(address, headers={"User-Agent": "dependency-route"}), timeout=60) as answer:
            data, changed = answer.read(LARGEST + 1), answer.headers.get("Last-Modified")
        require(len(data) <= LARGEST, "answer_too_large")
        return Answer(self.keep(address, data), stamp(parsedate_to_datetime(changed)) if changed else None)

    def github(self, path):
        return json.loads(self.keep(path, self.run("gh", "api", "--method", "GET", path)))

    def log(self, job):
        return self.keep(f"job {job}", self.run("gh", "api", "--method", "GET", API + f"actions/jobs/{job}/logs")).decode("utf-8", "replace")

    def save(self, name, value):
        self.work.mkdir(parents=True, exist_ok=True)
        (self.work / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def saved(self, name):
        path = self.work / name
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict) if path.exists() else None

    def assessments(self):
        return [json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict) for path in sorted((self.work / "assessments").glob("*.json"))]

    def recovery(self, name):
        return (self.saved("recovery.json") or {}).get(name)

    def security(self, name, scope):
        """The decision of the Owner. dependency_proposal compares the set that it names with `scope`."""
        return (self.saved("security.json") or {}).get(name)

    def read_sentences(self, name):
        return (self.saved("sentences.json") or {}).get(name, [])

    def generated(self, path):
        require(not Path(path).is_absolute() and ".." not in Path(path).parts, "generated_path")
        return (self.work / "generated" / path).read_bytes().decode("utf-8", "surrogateescape")

    def commit(self, proposal, changed, permitted):
        """One commit in a new clone. The checkout stays as it is, and only the prepared paths are staged."""
        clone = self.work / "clone"
        self.git("clone", "--quiet", "--no-hardlinks", str(self.root), str(clone))
        self.git("switch", "--quiet", "-c", proposal["branch"], proposal["base"], at=clone)
        name, mail = (self.git("config", "user." + field).strip() for field in ("name", "email"))
        require(mail.endswith("@users.noreply.github.com"), "commit_address_is_no_noreply_address")
        for path, text in changed.items():
            (clone / path).parent.mkdir(parents=True, exist_ok=True)
            (clone / path).write_bytes(text.encode("utf-8", "surrogateescape"))
        self.git("add", "--", *sorted(changed), at=clone)
        require(self.git("diff", "--cached", "--name-only", "-z", at=clone).split("\0")[:-1] == sorted(changed) and not self.git("diff", "--name-only", at=clone), "staged_paths")
        require(permitted(), "authority_changed_before_local_commit")
        self.git("-c", "user.name=" + name, "-c", "user.email=" + mail, "commit", "--quiet", "-m", proposal["title"] + "\n\n" + proposal["body"], at=clone)
        return self.git("rev-parse", "HEAD", at=clone).strip(), self.git("rev-parse", "HEAD^{tree}", at=clone).strip()

    def push(self, branch, head):
        self.git("push", f"https://github.com/{REPOSITORY}.git", f"{head}:refs/heads/{branch}", at=self.work / "clone")

    def create(self, body):
        self.run("gh", "api", "--method", "POST", API + "pulls", "--input", "-", data=json.dumps(body).encode())


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Monitor the official sources and file at most one checked update as a draft pull request")
    parser.add_argument("command", choices=["watch", "propose", "follow"])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--executor", required=True)
    options = parser.parse_args(arguments)
    root, work = Path(__file__).resolve().parents[2], options.work.resolve()
    require(not work.is_relative_to(root), "work_folder_must_be_outside_the_repository")
    require(options.command != "watch" or not work.exists(), "watch_needs_a_new_folder")
    # The clock of the machine, because a typed time could shorten the release age or extend the permission.
    report = {"watch": watch, "propose": propose, "follow": follow}[options.command](Executor(root, work), options.executor, datetime.now(timezone.utc))
    print(json.dumps({name: report[name] for name in ("result", "number", "head", "differences", "next_run", "decisions") if name in report}, indent=2, ensure_ascii=False))
    return 0 if report["result"] in ("WATCHED", "FILED", "READY_FOR_REVIEW") else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001 - every unexpected answer stops the command; nothing continues with a default
        print("dependency_route: stopped: " + (str(error) if isinstance(error, UpdateError) else type(error).__name__), file=sys.stderr)
        sys.exit(2)
