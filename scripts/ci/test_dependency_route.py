"""Offline tests of the whole way: switch, official sources, judgement, one draft pull request, and its real CI result.

GitHub, the publishers and the checkout live in memory. Every read and every write is counted. A test can lose an answer
before or after the write was carried out, or let somebody else change something in between. Three things stay apart in
every test: a prepared set, a write whose answer came back, and a pull request that was read from GitHub.
"""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qsl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dependency_route as route
import dependency_updates as updates
from test_dependency_proposal import SECURITY, Ports
from test_dependency_updates import BASE, CONTENTS, NOW, OFFICIAL, release

EXECUTOR, OTHER = "test-executor", "2" * 40
ADVISORY, MINOR = "GHSA-aaaa-aaaa-aaaa", "GHSA-bbbb-bbbb-bbbb"
SAFETY, CONTRACTS = sorted(route.REQUIRED, reverse=True)


def published(tag, days=30):
    return {"tag_name": tag, "published_at": updates.stamp(NOW - timedelta(days=days)), "prerelease": False, "draft": False}


def judgement(version="v1.3.0", **changes):
    good = release(version)
    return {"schema": "dependency-assessment-v1", "dependency": "tool", "version": version, "assessor": EXECUTOR,
            "facts": {name: {"answer": True, "reason": "Read on the release page.", "evidence": [OFFICIAL + version]} for name in updates.FACTS},
            "advisories": {ADVISORY: {"affects": False, "reason": "Fixed in v1.0.0."}}, "values": good["values"], "digests": good["digests"],
            "generated": good["generated"], **changes}


class World:
    def clock(self):
        return self.time

    def __init__(self, state="proposals", **switch):
        self.time = NOW
        start = Ports(state=state)
        self.tree, self.core = start.tree, start.core
        table = json.loads(self.tree[updates.TABLE])
        table["activation"].update(switch)
        self.tree[updates.TABLE] = updates.render(table)
        self.head, self.main, self.branches, self.pulls, self.commits, self.runs, self.logs = BASE, BASE, {}, [], {}, {}, {}
        self.releases, self.errors = [published("v1.3.0"), published("v1.2.3", 90)], {}
        self.advisories = [{"ghsa_id": ADVISORY, "cve_id": "CVE-2029-0001", "severity": "medium", "withdrawn_at": None, "vulnerabilities": [{"vulnerable_version_range": "< 1.0.0"}]},
                           {"ghsa_id": MINOR, "cve_id": None, "severity": "low", "withdrawn_at": None, "vulnerabilities": []},
                           {"ghsa_id": "GHSA-cccc-cccc-cccc", "cve_id": None, "severity": "critical", "withdrawn_at": "2029-01-01T00:00:00Z", "vulnerabilities": []}]
        self.pages = {route.EXPLOITED: (json.dumps({"vulnerabilities": [{"cveID": "CVE-2029-0001"}]}).encode(), None)}
        self.answers, self.decided, self.back = [judgement()], SECURITY, {}
        self.work, self.calls, self.writes, self.lost, self.after = {}, [], [], {}, {}

    # --- the checkout and the work folder ------------------------------------------------------------------------------
    def base(self):
        return self.head

    def files(self, base):
        return dict(self.tree)

    def rows(self, commit):
        return dict(self.core) if commit == "0" * 40 else {name: ("100644", "blob", updates.marks(text)[1]) for name, text in self.tree.items()}

    def save(self, name, value):
        self.work[name] = json.loads(json.dumps(value))

    def saved(self, name):
        return copy.deepcopy(self.work.get(name))

    def assessments(self):
        return self.answers

    def recovery(self, name):
        return self.back.get(name)

    def security(self, name, scope):
        return self.decided and {"scope_sha256": scope, **self.decided}

    def read_sentences(self, name):
        return []

    def generated(self, path):
        return CONTENTS[path]

    def commit(self, proposal, changed, permitted):
        updates.require(permitted(), "authority_changed_before_local_commit")
        files = {path: updates.marks(text)[1] for path, text in sorted(changed.items())}
        head, made = updates.seal([proposal["body"], files])[:40], updates.seal(files)[:40]
        self.commits[head] = {"sha": head, "message": proposal["title"] + "\n\n" + proposal["body"], "parents": [{"sha": proposal["base"]}], "tree": {"sha": made}, "files": files}
        self.happens("commit")
        return head, made

    # --- requests ------------------------------------------------------------------------------------------------------
    def happens(self, moment):
        change = self.after.pop(moment, None)
        if change:
            change()

    def request(self, address):
        self.calls.append(address)
        for part, error in self.errors.items():
            if part in address:
                raise error

    def web(self, address):
        self.request(address)
        return route.Answer(*self.pages[address])

    def github(self, path):
        self.request(path)
        place, words = path.partition("?")[0], dict(parse_qsl(path.partition("?")[2]))
        own = place.removeprefix(route.API)

        def page(rows):
            first = (int(words.get("page", 1)) - 1) * 100
            return copy.deepcopy(rows[first:first + 100])
        if place == "repos/example/tool/releases":
            return page(self.releases)
        if place == "repos/example/tool/security-advisories":
            return page(self.advisories)
        if own == "pulls":
            return page([pull for pull in self.pulls if words.get("head", route.OWNER + ":" + pull["head"]["ref"]) == route.OWNER + ":" + pull["head"]["ref"]])
        if own.startswith("pulls/"):
            pull = next(pull for pull in self.pulls if str(pull["number"]) == own.split("/")[1])
            if own.endswith("/commits"):
                return page([{"sha": sha} for sha in pull["commit_list"]])
            return page([{"filename": name, "sha": value} for name, value in pull["files"].items()]) if own.endswith("/files") else copy.deepcopy(pull)
        if own.startswith("git/matching-refs/heads/"):
            start = own.removeprefix("git/matching-refs/")
            return [{"ref": "refs/heads/" + name, "object": {"sha": head}} for name, head in self.branches.items() if ("heads/" + name).startswith(start)]
        if own == "git/ref/heads/main":
            return {"object": {"sha": self.main}}
        if own.startswith("git/commits/"):
            return self.commits[own.rsplit("/", 1)[1]]
        if own == "actions/runs":
            rows = self.runs.get(words["head_sha"], [])
            return {"total_count": len(rows), "workflow_runs": rows}
        if own.endswith("/attempts/1/jobs"):
            return {"jobs": [{"id": 9, "name": "PR Safety CI"}, {"id": 8, "name": "PR Safety plan"}]}
        raise AssertionError(path)

    def log(self, job):
        self.request(f"job {job}")
        return self.logs[job]

    def write(self, kind, act):
        """One write. It can be lost before GitHub carries it out, or afterwards, when only the answer is missing."""
        self.writes.append(kind)
        if self.lost.get(kind) == "before":
            raise TimeoutError
        act()
        self.happens(kind)
        if self.lost.get(kind) == "after":
            raise TimeoutError

    def push(self, branch, head):
        self.write("push", lambda: self.branches.update({branch: head}))

    def create(self, body):
        head = self.branches[body["head"]]
        self.write("create", lambda: self.pulls.append(self.pull(len(self.pulls) + 1, body["head"], head, body["body"], self.commits[head]["files"], body["draft"])))

    # --- what a test prepares ------------------------------------------------------------------------------------------
    def pull(self, number, branch, head, body, files, draft=True, state="open", repository=route.REPOSITORY):
        return {"number": number, "commits": 1, "commit_list": [head], "state": state,
                "draft": draft, "merged": False, "merged_at": None, "body": body, "files": files,
                "head": {"ref": branch, "sha": head, "repo": {"full_name": repository}}, "base": {"ref": "main", "sha": self.main}}

    def ci(self, head, branch, *changes):
        """The two required runs of a commit. Every change belongs to one of them; further ones are additional runs."""
        good = [{"id": number, "path": path, "event": "pull_request", "head_sha": head, "head_branch": branch, "run_attempt": 1, "status": "completed", "conclusion": "success"}
                for number, path in enumerate((SAFETY, CONTRACTS), 1)]
        self.runs[head] = [{**(good[index] if index < 2 else {**good[0], "id": index + 1, "path": ".github/workflows/other.yml"}), **change}
                           for index, change in enumerate([*changes, *[{}] * (2 - len(changes))])]

    def earlier(self, version="v1.3.0", state="closed", body=None, repository=route.REPOSITORY, runs=()):
        head = "7" * 40
        branch = route.PREFIX + "tool-" + version + "-00000000-at-" + head
        mark = route.dependency_proposal.MARK + json.dumps({"dependency": "tool", "version": version, "decision": "0" * 64}, sort_keys=True)
        self.commits[head] = {"sha": head, "parents": [{"sha": BASE}], "message": "Original update\n\n" + mark, "tree": {"sha": "8" * 40}}
        self.logs[9] = "CI_SHARD_AGGREGATE=" + json.dumps({"status": "passed", "base": BASE, "tested_tree": "8" * 40})
        self.pulls.append(self.pull(1, branch, head, "Text.\n\n" + mark + "\n" if body is None else body, {}, state=state, repository=repository))
        self.branches[branch] = head
        if runs is not None:
            self.ci(head, branch, *runs)


def wrong_body(body, change):
    line, = route.markers(body)
    if change == "missing":
        return body.replace(line, "")
    if change == "duplicate":
        return body + line + "\n"
    if change == "unreadable":
        return None
    value = json.loads(line.removeprefix(route.dependency_proposal.MARK))
    if change == "decision":
        before = value[change]
        value[change] = ("1" if before[0] != "1" else "2") + before[1:]
    else:
        value[change] = "another"
    return body.replace(line, route.dependency_proposal.MARK + json.dumps(value, sort_keys=True))


MARK_ERRORS = ("missing", "duplicate", "dependency", "version", "decision", "unreadable")


class Way(unittest.TestCase):
    def watched(self, world):
        self.assertEqual(route.watch(world, EXECUTOR, NOW)["result"], "WATCHED")
        self.assertEqual(world.writes, [])
        return world

    def proposed(self, world, result, writes):
        report = route.propose(self.watched(world), EXECUTOR, NOW)
        self.assertEqual((report["result"], world.writes), (result, writes))
        return report

    def held(self, world, reason):
        report = self.proposed(world, "NOTHING_TO_PROPOSE", [])
        self.assertIn(reason, json.dumps(report["decisions"]["tool"]["reasons"]))

    def refused(self, reason, command, world):
        with self.assertRaisesRegex(updates.UpdateError, reason):
            command(world, EXECUTOR, NOW)


class SwitchTest(Way):
    def test_a_stopped_table_asks_nobody(self):
        """By hand and by a schedule: the committed state ends every command before the first request."""
        for command in (route.watch, route.propose, route.follow):
            world = World(state="stopped")
            self.refused("stopped_by_the_table", command, world)
            self.assertEqual((world.calls, world.writes, world.work), ([], [], {}))

    def test_every_limit_of_the_decision_comes_first(self):
        for command in (route.propose, route.follow):
            world = World(state="monitor")
            self.refused("only_monitoring_is_permitted", command, world)
            self.assertEqual(world.calls, [])
        for command in (route.watch, route.propose, route.follow):
            for reason, switch in (("another_executor", {"executor": "somebody-else"}), ("the_permission_has_ended", {"until": updates.stamp(NOW)})):
                world = World(**switch)
                self.refused(reason, command, world)
                self.assertEqual((world.calls, world.work), ([], {}))


class WatchTest(Way):
    def test_the_monitor_reads_the_sources_and_asks_what_is_open(self):
        world = World(state="monitor")
        report = route.watch(world, EXECUTOR, NOW)
        self.assertEqual((report["result"], world.writes, report["next_run"]), ("WATCHED", [], updates.stamp(NOW + timedelta(hours=24))))
        self.assertEqual(list(report["decisions"]), ["tool"])  # terraform is not in the decision of the Owner
        question = report["questions"]["tool"]
        self.assertEqual((question["used"], question["version"], question["values"]), ("v1.2.3", "v1.3.0", ["app", "version"]))
        self.assertEqual(question["advisories"], {ADVISORY: {"cve": "CVE-2029-0001", "severity": "medium", "exploited": True, "ranges": ["< 1.0.0"]},
                                                  MINOR: {"cve": None, "severity": "low", "exploited": False, "ranges": []}})
        self.assertEqual(report["history"]["proposals"], [])
        for part in ("example/tool/releases", "example/tool/security-advisories", "known_exploited", "pulls?state=all", "matching-refs"):
            self.assertTrue(any(part in address for address in world.calls), part)

    def test_a_young_or_missing_release_asks_nothing(self):
        for releases, reason in (([published("v1.3.0", 13), published("v1.2.3", 90)], "SKIP_TOO_YOUNG"), ([published("v1.2.3", 90)], "REVIEW_USED_VERSION"),
                                 ([published("v1.3.0")], "HOLD_INCOMPLETE_LIST")):
            with self.subTest(reason):
                world = World()
                world.releases = releases
                report = route.watch(world, EXECUTOR, NOW)
                self.assertEqual(report["questions"], {})
                self.assertIn(reason, json.dumps(report["decisions"]["tool"]["reasons"]))

    def test_a_source_that_was_not_read_completely_holds(self):
        def table(**row):
            world = World()
            document = json.loads(world.tree[updates.TABLE])
            document["dependencies"]["tool"].update(row)
            world.tree[updates.TABLE] = updates.render(document)
            return world
        cases = {"source_not_read:TimeoutError": World(), "source_not_read:PermissionError": World(), "list_too_long:repos/example/tool/security-advisories": World(),
                 "no_release_time_at_the_source:docker": table(datasource="docker"), "no_release_time_at_the_source:manual": table(datasource="manual")}
        cases["source_not_read:TimeoutError"].errors = {"tool/releases": TimeoutError()}
        cases["source_not_read:PermissionError"].errors = {"security-advisories": PermissionError()}
        cases["list_too_long:repos/example/tool/security-advisories"].advisories *= 200
        for reason, world in cases.items():
            with self.subTest(reason):
                report = route.watch(world, EXECUTOR, NOW)
                self.assertEqual(report["decisions"]["tool"], {"result": "HOLD", "reasons": {"record": reason}})
                self.assertEqual(route.propose(world, EXECUTOR, NOW)["result"], "NOTHING_TO_PROPOSE")
                self.assertEqual(world.writes, [])
        for part in ("known_exploited", "pulls?state=all", "matching-refs"):  # without these nobody can judge anything
            world = World()
            world.errors = {part: TimeoutError()}
            with self.assertRaises(TimeoutError):
                route.watch(world, EXECUTOR, NOW)
            self.assertEqual(world.work, {})

    def test_every_publisher_gives_versions_times_and_its_repository(self):
        row = updates.load(World().tree[updates.TABLE])["dependencies"]["tool"]
        time, place = "2029-12-01T00:00:00Z", "https://repo.maven.apache.org/maven2/org/example/tool/"
        world = World()
        world.pages = {
            "https://registry.terraform.io/v2/providers/example/tool?include=provider-versions": (json.dumps({
                "data": {"attributes": {"source": "https://github.com/example/terraform-provider-tool"}},
                "included": [{"type": "provider-versions", "attributes": {"version": "1.3.0", "published-at": time}}]}).encode(), None),
            "https://pypi.org/pypi/tool/json": (json.dumps({"releases": {"1.3.0": [{"upload_time_iso_8601": time, "yanked": True}]}}).encode(), None),
            place + "maven-metadata.xml": (b"<versions><version>1.0.0</version><version>1.3.0</version></versions>", None), place + "1.3.0/tool-1.3.0.pom": (b"<project/>", time)}
        for source, package, repository, sound in (("terraform-provider", "example/tool", "example/terraform-provider-tool", None), ("pypi", "tool", None, False),
                                                   ("maven", "org.example:tool", None, None)):
            with self.subTest(source):
                found, where = route.releases_of(world, {**row, "datasource": source, "package": package, "version": "1.2.3"})
                self.assertEqual([(item["version"], item["published_at"], item["sound"], item["ci_failed"]) for item in found], [("1.3.0", time, sound, None)])
                self.assertEqual(where, repository)
        maven = {**row, "datasource": "maven", "package": "org.example:tool", "version": "1.2.3"}
        world.pages[place + "1.3.0/tool-1.3.0.pom"] = (b"<project/>", None)
        with self.assertRaisesRegex(updates.UpdateError, "release_without_a_time"):
            route.releases_of(world, maven)
        world.pages[place + "maven-metadata.xml"] = (b"".join(b"<version>1.3.%d</version>" % number for number in range(route.NEWER + 1)), None)
        with self.assertRaisesRegex(updates.UpdateError, "release_list_too_long"):
            route.releases_of(world, maven)


class JudgementTest(Way):
    def test_a_judgement_answers_everything_with_reason_and_link(self):
        good = judgement()
        fact = good["facts"]["sound"]

        def facts(**change):
            return {"facts": {**good["facts"], "sound": {**fact, **change}}}
        cases = [
            ("assessment_facts", facts(reason=" ")), ("assessment_facts", facts(evidence=[])), ("assessment_facts", facts(answer=None)), ("assessment_facts", facts(answer="true")),
            ("assessment_facts", {"facts": {}}), ("assessment_fields", {"assessor": "somebody-else"}), ("assessment_fields", {"schema": "other"}),
            ("advisories_not_answered:" + ADVISORY, {"advisories": {}}), ("advisories_not_answered:", {"advisories": {ADVISORY: {"affects": False, "reason": "x"}, "GHSA-new": {}}}),
            ("advisory_answers", {"advisories": {ADVISORY: {"affects": False, "reason": ""}}}), ("advisory_answers", {"advisories": {ADVISORY: {"affects": "no", "reason": "x"}}}),
            ("HOLD_CONTRADICTION", {"advisories": {ADVISORY: {"affects": True, "reason": "In range."}}}), ("HOLD_MISSING_EVIDENCE", facts(evidence=["http://example.invalid/x"])),
            ("HOLD_NOT_AUTHENTIC", {"facts": {**good["facts"], "authentic": {**fact, "answer": False}}}), ("SKIP_KNOWN_AFFECTED", facts(answer=False)),
            ("HOLD_INCOMPLETE_VALUES", {"digests": {}}), ("assessment_facts", {"facts": None}), ("advisory_answers", {"advisories": {ADVISORY: None}}),
            ("advisories_not_answered:" + ADVISORY, {"advisories": None}),
        ]
        for reason, change in cases:
            with self.subTest(reason, change=str(change)[:60]):
                world = World()
                world.answers = [judgement(**change)]
                self.held(world, reason)
        world = World()
        world.answers = []
        self.held(world, "HOLD_MISSING_EVIDENCE")  # nobody has judged: null never passes
        world = World()
        world.answers = [judgement(), judgement()]
        self.watched(world)
        self.refused("two_assessments_of_one_version", route.propose, world)

    def test_a_withdrawn_release_cannot_be_judged_as_sound(self):
        item = {**release("v1.3.0", ci_failed=None), "sound": False}
        with self.assertRaisesRegex(updates.UpdateError, "the_publisher_has_withdrawn_it"):
            route.completed(item, judgement(), {ADVISORY: {"severity": "medium", "exploited": True}}, EXECUTOR)

    def test_an_approved_way_back_uses_the_same_route(self):
        world = World()
        world.decided = {**SECURITY, "checked_at": updates.stamp(NOW - timedelta(seconds=1))}
        after = {**world.tree, **Prepared.changed(world)}
        world = World()
        world.tree, world.releases = after, [published("v1.3.0"), published("v1.2.3", 90)]
        world.decided = {**SECURITY, "decision": "OD-SEC-NEW-2", "checked_at": updates.stamp(NOW)}
        bad = judgement()
        bad["facts"]["sound"] = {**bad["facts"]["sound"], "answer": False}
        world.answers = [bad, judgement("v1.2.3")]
        self.held(world, "REVIEW_USED_VERSION")  # without an approval nothing goes back
        world.work, world.back = {}, {"tool": {"decision": "OD-BACK-1", "reason": "The new release loses connections."}}
        changed = copy.deepcopy(world)
        changed.earlier(version="v1.2.3")
        old = changed.pulls[0]
        branch, original = old["head"]["ref"], old["head"]["sha"]
        changed.commits[OTHER] = {**changed.commits[original], "sha": OTHER}
        old["head"]["sha"] = changed.branches[branch] = OTHER
        old.update(commits=1, commit_list=[OTHER], merged_at=updates.stamp(NOW), merged=True)
        changed.ci(OTHER, branch)
        self.held(changed, "HOLD_MISSING_RELEASE_FACT")
        report = self.proposed(world, "FILED", ["push", "create"])
        self.assertEqual(report["filed"]["version"], "v1.2.3")


class Prepared:
    """The files of the regular update, for tests that start after it."""

    @staticmethod
    def changed(world):
        route.watch(world, EXECUTOR, NOW)
        ready = route.Round(world, EXECUTOR, NOW)
        assert route.dependency_proposal.run(ready, NOW)["result"] == "PREPARED"
        return ready.changed


class FileTest(Way):
    def test_one_real_draft_pull_request(self):
        for change, reason in (("executor", "watch_authority_changed"), ("authority", "watch_authority_changed"),
                               ("outside", "watch_outside_authority"), ("unselected", "watch_outside_authority"),
                               ("dependency", "watch_record_mismatch"), ("base", "watch_record_mismatch")):
            with self.subTest(change):
                world = self.watched(World())
                saved = world.work["round.json"]
                if change == "outside":
                    saved["records"]["other"] = {**saved["records"]["tool"], "dependency": "other"}
                elif change == "unselected":
                    saved["records"]["terraform"] = {**saved["records"]["tool"], "dependency": "terraform"}
                elif change in ("dependency", "base"):
                    saved["records"]["tool"][change] = "other"
                else:
                    saved[change] = "other"
                self.refused(reason, route.propose, world)
                self.assertEqual((world.commits, world.writes), ({}, []))
        for change in ({"checked_at": updates.stamp(NOW + timedelta(seconds=1))},
                       {"checked_at": updates.stamp(NOW - timedelta(seconds=1)), "valid_until": updates.stamp(NOW)}):
            world = World()
            world.decided = {**SECURITY, **change}
            stopped = self.proposed(world, "NOTHING_TO_PROPOSE", [])
            self.assertIn("security_decision_time", json.dumps(stopped["decisions"]))
        for when, expected, writes in (("commit", "STOPPED_AUTHORITY_BEFORE_PUSH", []), ("push", "STOPPED_AUTHORITY_AFTER_PUSH", ["push"])):
            for reason in ("expiry", "authority", "read_error", "security_change", "security_removed", "security_end"):
                with self.subTest(when=when, change=reason):
                    world = World()

                    if reason == "security_end":
                        world.decided = {**SECURITY, "valid_until": updates.stamp(NOW + timedelta(seconds=3))}

                    def change_authority(world=world, reason=reason):
                        if reason == "expiry":
                            world.time = updates.instant(json.loads(world.tree[updates.TABLE])["activation"]["until"])
                        elif reason == "security_change":
                            world.decided = {**SECURITY, "decision": "OD-SEC-OTHER"}
                        elif reason == "security_removed":
                            world.decided = None
                        elif reason == "security_end":
                            world.time = NOW + timedelta(seconds=3)
                        elif reason == "authority":
                            world.work["round.json"]["authority"] = "changed"
                        else:
                            world.work.pop("round.json")
                    world.after[when] = change_authority
                    self.proposed(world, expected, writes)
                    self.assertEqual((len(world.branches), world.pulls), (len(writes), []))
                    self.refused("this_round_has_already_begun_to_file", route.propose, world)
                    self.assertEqual(world.writes, writes)
        world = World()
        report = self.proposed(world, "FILED", ["push", "create"])
        filed, (pull,) = report["filed"], world.pulls
        remote = world.work["proposal.json"]["branch"] + "-at-" + filed["head"]
        self.assertEqual((filed["branch"], pull["head"]["ref"], world.branches), (remote, remote, {remote: filed["head"]}))
        self.assertEqual((filed["number"], filed["head"], filed["differences"]), (pull["number"], pull["head"]["sha"], []))
        self.assertEqual((filed["real"]["base"], filed["real"]["parents"], filed["real"]["draft"], filed["real"]["files"]), (BASE, [BASE], True, filed["files"]))
        self.assertEqual((world.work["filed.json"], sorted(world.work)), (filed, ["filed.json", "filing.json", "proposal.json", "propose.json", "round.json", "watch.json"]))
        self.assertNotIn("result", world.work["filing.json"])  # written before the first write: it claims nothing
        self.refused("this_round_has_already_begun_to_file", route.propose, world)
        self.assertEqual(world.writes, ["push", "create"])

    def test_a_lost_answer_is_looked_up_and_nothing_is_sent_again(self):
        for lost, result, writes in (({"push": "after"}, "FILED", ["push", "create"]), ({"create": "after"}, "FILED", ["push", "create"]),
                                     ({"push": "before"}, "STOPPED_NOT_PUSHED", ["push"]), ({"create": "before"}, "STOPPED_BRANCH_WITHOUT_PULL_REQUEST", ["push", "create"])):
            with self.subTest(str(lost)):
                world = World()
                world.lost = lost
                report = self.proposed(world, result, writes)
                self.assertEqual(len(world.pulls), int(result == "FILED"))
                self.assertIn("TimeoutError", report["filed"]["errors"])
        # The branch that is left stops every later round until a person has decided about it.
        world.work, world.writes, world.lost = {}, [], {}
        self.proposed(world, "STOPPED_BRANCH_WITHOUT_PULL_REQUEST", [])

    def test_a_moved_main_stops(self):
        for moment, result, writes in (("commit", "STOPPED_BASE_CHANGED", []), ("push", "STOPPED_BASE_CHANGED_AFTER_THE_PUSH", ["push"])):
            with self.subTest(moment):
                world = World()
                world.after[moment] = lambda world=world: setattr(world, "main", OTHER)
                self.proposed(world, result, writes)
                self.assertEqual(world.pulls, [])
        world = self.watched(World())
        world.head = world.main = OTHER  # the answers were read for another main
        self.assertIn("HOLD_BASE_CHANGED", json.dumps(route.propose(world, EXECUTOR, NOW)["decisions"]))

    def test_a_branch_of_somebody_else_is_never_moved(self):
        for moment, result, writes in (("commit", "STOPPED_BRANCH_EXISTS", []), ("push", "STOPPED_BRANCH_WITH_ANOTHER_COMMIT", ["push"])):
            with self.subTest(moment):
                world = World()

                def other(world=world):
                    remote = world.work["proposal.json"]["branch"] + "-at-" + next(iter(world.commits))
                    world.branches[remote] = OTHER
                world.after[moment] = other
                self.proposed(world, result, writes)
                self.assertEqual(world.pulls, [])

    def test_a_pull_request_that_differs_is_not_filed(self):
        for change in MARK_ERRORS:
            with self.subTest(change):
                world = World()
                world.after["create"] = lambda world=world, change=change: world.pulls[0].update(body=wrong_body(world.pulls[0]["body"], change))
                report = self.proposed(world, "STOPPED_PULL_REQUEST_DIFFERS", ["push", "create"])
                self.assertIn("identity", report["filed"]["differences"])
        changes = {"draft": {"draft": False}, "base": {"base": {"ref": "main", "sha": OTHER}}, "main": {"base": {"ref": "other", "sha": BASE}}, "files": {"files": {"x": OTHER}},
                   "state": {"state": "closed"}, "merged": {"merged": True}}
        for name, change in changes.items():
            with self.subTest(name):
                world = World()
                world.after["create"] = lambda world=world, change=change: world.pulls[0].update(copy.deepcopy(change))
                self.assertEqual(self.proposed(world, "STOPPED_PULL_REQUEST_DIFFERS", ["push", "create"])["filed"]["differences"], [name])
                self.refused("no_filed_pull_request_in_this_round", route.follow, world)

    def test_the_history_is_read_from_github(self):
        cases = (("WAIT_FOR_THE_OPEN_PROPOSAL", None, {"state": "open"}), ("NOTHING_TO_PROPOSE", "HOLD_CI_FAILED", {"runs": [{"conclusion": "failure"}]}),
                 ("NOTHING_TO_PROPOSE", "HOLD_MISSING_RELEASE_FACT", {"runs": [{"conclusion": "cancelled"}]}), ("NOTHING_TO_PROPOSE", "HOLD_MISSING_RELEASE_FACT", {"runs": None}),
                 ("NOTHING_TO_PROPOSE", "HOLD_MISSING_RELEASE_FACT", {"runs": [{"run_attempt": 2}]}), ("FILED", None, {"version": "v1.2.9", "runs": [{"conclusion": "failure"}]}),
                 ("FILED", None, {"body": "A text without the line.", "repository": "somebody/fork"}))
        for result, reason, change in cases:
            with self.subTest(result, change=str(change)):
                world = World()
                world.earlier(**change)
                if "fork" in str(change):
                    world.branches.clear()
                report = self.proposed(world, result, ["push", "create"] if result == "FILED" else [])
                if reason:
                    self.assertIn(reason, json.dumps(report["decisions"]["tool"]["reasons"]))
        world = World()
        world.earlier(body="external", repository="somebody/fork")
        world.branches.clear()
        foreign = world.pulls[0]["head"]
        foreign.update(repo=None, label="somebody:" + foreign["ref"], user=None)
        self.proposed(world, "FILED", ["push", "create"])
        world = World()
        world.earlier(runs=[{"head_branch": "other"}])
        self.held(world, "HOLD_MISSING_RELEASE_FACT")
        for owner in (None, route.OWNER):
            world = World()
            world.earlier()
            unknown = world.pulls[0]["head"]
            unknown.update(repo=None, label=owner + ":" + unknown["ref"] if owner else None)
            self.refused("unknown_update_repository", route.watch, world)
        for conflict in ("owners", "ref"):
            with self.subTest(conflict):
                world = World()
                world.earlier()
                source = world.pulls[0]["head"]
                source.update(repo=None, label="somebody:" + (source["ref"] if conflict == "owners" else "different"),
                              user={"login": "elsewhere" if conflict == "owners" else "somebody"})
                self.refused("unknown_update_repository", route.watch, world)
                self.assertEqual(world.writes, [])
        world = World()
        world.earlier(repository="somebody/fork")
        self.proposed(world, "STOPPED_BRANCH_WITHOUT_PULL_REQUEST", [])

        # Control: a closed, successful, unchanged filing need not block a fresh decision.
        world = World()
        world.earlier()
        self.proposed(world, "FILED", ["push", "create"])
        for problem in ("different_tree", "different_base", "missing", "extra_run"):
            with self.subTest(problem):
                world = World()
                world.earlier()
                if problem == "missing":
                    world.logs.clear()
                elif problem == "extra_run":
                    world.ci("7" * 40, world.pulls[0]["head"]["ref"], {}, {}, {})
                else:
                    key = "tested_tree" if problem == "different_tree" else "base"
                    total = {"status": "passed", "base": BASE, "tested_tree": "8" * 40}
                    total[key] = OTHER
                    world.logs[9] = "CI_SHARD_AGGREGATE=" + json.dumps(total)
                self.held(world, "HOLD_MISSING_RELEASE_FACT")
        for kind in ("rebase", "replacement", "legacy"):
            with self.subTest(kind):
                world = World()
                world.earlier(runs=[{"conclusion": "failure"}])
                old = world.pulls[0]
                branch, original = old["head"]["ref"], old["head"]["sha"]
                if kind == "legacy":
                    del world.branches[branch]
                    branch = old["head"]["ref"] = route.PREFIX + "old"
                # A single surviving commit with the same marker and green checks on the right ref.
                parent = "3" * 40 if kind == "rebase" else BASE
                world.commits[OTHER] = {**world.commits[original], "sha": OTHER, "parents": [{"sha": parent}]}
                old["head"]["sha"] = world.branches[branch] = OTHER
                old.update(commits=1, commit_list=[OTHER])
                world.ci(OTHER, branch)
                total = {"status": "passed", "base": parent, "tested_tree": "8" * 40}
                world.logs[9] = "CI_SHARD_AGGREGATE=" + json.dumps(total)
                green = {"head": OTHER, "branch": branch, "base": parent, "tree": "8" * 40}
                self.assertEqual(route.judge_ci(green, world.runs[OTHER], route.read_total(world, world.runs[OTHER])), "READY_FOR_REVIEW")
                self.assertIsNone(route.history(world, NOW)["proposals"][0]["ci"])
                self.held(world, "HOLD_MISSING_RELEASE_FACT")
        for merge, failed in ((False, True), (True, True), (True, False)):
            world = World()
            world.earlier(runs=[{"conclusion": "failure" if failed else "success"}])
            old = world.pulls[0]
            branch, original = old["head"]["ref"], old["head"]["sha"]
            parents = [{"sha": original}] + ([{"sha": BASE}] if merge else [])
            world.commits[OTHER] = {"sha": OTHER, "message": "Refresh work", "parents": parents}
            old["head"]["sha"] = world.branches[branch] = OTHER
            old.update(commits=2, commit_list=[original, OTHER])
            world.ci(OTHER, branch)
            old["state"] = "open"
            self.proposed(world, "WAIT_FOR_THE_OPEN_PROPOSAL", [])
            old["state"], world.work = "closed", {}
            self.held(world, "HOLD_CI_FAILED" if failed else "HOLD_MISSING_RELEASE_FACT")
            old["commits"] = 3
            self.refused("update_history_changed", route.watch, world)
            old["commits"] = 2
            world.commits[OTHER]["message"] = world.commits[original]["message"]
            self.refused("update_commit_mark_mismatch", route.watch, world)
        world = World()
        world.earlier(body="A text without the line.")
        self.refused("update_pull_request_without_its_mark:1", route.watch, world)
        for change in ("version", "dependency", "decision", "no_commit_message"):
            world = World()
            world.earlier(runs=[{"conclusion": "failure"}])
            pull = world.pulls[0]
            if change == "no_commit_message":
                world.commits[pull["head"]["sha"]].pop("message")
            else:
                pull["body"] = wrong_body(pull["body"], change)
            self.refused("update_commit_mark_mismatch", route.watch, world)
            self.assertEqual(world.writes, [])
        world = self.watched(World())
        world.earlier(runs=[{"conclusion": "failure"}])
        world.pulls[0]["body"] = wrong_body(world.pulls[0]["body"], "version")
        self.assertEqual(route.propose(world, EXECUTOR, NOW)["result"], "STOPPED_EARLIER_PROPOSALS_UNKNOWN")
        self.assertEqual(world.writes, [])

    def test_an_answer_that_is_missing_right_before_the_decision_stops(self):
        for part in ("pulls?state=all", "matching-refs"):
            world = self.watched(World())
            world.errors = {part: TimeoutError()}
            self.assertEqual(route.propose(world, EXECUTOR, NOW)["result"], "STOPPED_EARLIER_PROPOSALS_UNKNOWN")
            self.assertEqual(world.writes, [])


class FollowTest(Way):
    def filed(self):
        world = World()
        filed = self.proposed(world, "FILED", ["push", "create"])["filed"]
        world.ci(filed["head"], filed["branch"])
        self.line(world, filed)
        return world, filed

    def line(self, world, filed, **changes):
        total = {"status": "passed", "base": filed["base"], "tested_tree": filed["tree"], "mode": "IMPACT", **changes}
        world.logs = {9: "2030-01-31T12:00:00.0000000Z CI_SHARD_AGGREGATE=" + json.dumps(total) + "\n", 8: "nothing\n"}

    def test_only_the_real_first_attempts_with_the_real_tree_are_ready(self):
        world, filed = self.filed()
        report = route.follow(world, EXECUTOR, NOW)
        self.assertEqual((report["result"], report["number"], report["tested"]["tested_tree"]), ("READY_FOR_REVIEW", filed["number"], filed["tree"]))
        self.assertEqual(route.history(world, NOW)["proposals"][0]["ci"], "passed")
        for changes in (({"status": "in_progress", "conclusion": None},), ({}, {"status": "queued", "conclusion": None})):
            world.ci(filed["head"], filed["branch"], *changes)
            self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "WAIT")
        world.runs.clear()
        self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "WAIT")
        for changes in (({"conclusion": "failure"},), ({"conclusion": "cancelled"},), ({}, {"conclusion": "skipped"}), ({"run_attempt": 2},), ({}, {}, {}),
                        ({"head_branch": "other"},), ({}, {}, {"path": SAFETY})):
            with self.subTest(str(changes)):
                world.ci(filed["head"], filed["branch"], *changes)
                self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "STOPPED_CI_NOT_PASSED")
        world.ci(filed["head"], filed["branch"])
        for changes in ({"tested_tree": OTHER}, {"base": OTHER}, {"status": "failed"}):
            self.line(world, filed, **changes)
            self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "STOPPED_ANOTHER_TREE_WAS_TESTED")
        world.logs[9] = "no result line\n"
        self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "STOPPED_ANOTHER_TREE_WAS_TESTED")
        self.assertEqual(world.writes, ["push", "create"])  # looking changes nothing

    def test_a_changed_pull_request_ends_the_round(self):
        for change in MARK_ERRORS:
            with self.subTest(change):
                world, _ = self.filed()
                world.pulls[0]["body"] = wrong_body(world.pulls[0]["body"], change)
                report = route.follow(world, EXECUTOR, NOW)
                self.assertEqual(report["result"], "STOPPED_PULL_REQUEST_CHANGED")
                self.assertIn("identity", report["differences"])
                self.assertEqual(world.writes, ["push", "create"])
        world, _ = self.filed()
        world.work["filed.json"]["identity"] = "other"
        self.refused("filing_record_changed", route.follow, world)
        for name, change in {"head": {"head": {"ref": "x", "sha": OTHER, "repo": None}}, "state": {"state": "closed"}, "draft": {"draft": False}}.items():
            with self.subTest(name):
                world, _ = self.filed()
                world.pulls[0].update(change)
                report = route.follow(world, EXECUTOR, NOW)
                self.assertEqual(report["result"], "STOPPED_PULL_REQUEST_CHANGED")
                self.assertIn(name, report["differences"])
        self.refused("no_filed_pull_request_in_this_round", route.follow, World())

    def test_a_failed_update_stays_as_evidence_and_is_not_repeated(self):
        world, filed = self.filed()
        world.ci(filed["head"], filed["branch"], {"conclusion": "failure"})
        self.assertEqual(route.follow(world, EXECUTOR, NOW)["result"], "STOPPED_CI_NOT_PASSED")
        self.assertEqual(world.pulls[0]["state"], "open")
        world.work, world.writes = {}, []
        self.proposed(world, "WAIT_FOR_THE_OPEN_PROPOSAL", [])
        world.pulls[0]["state"], world.work = "closed", {}  # a person has looked and closed it
        self.held(world, "HOLD_CI_FAILED")


class ExecutorTest(unittest.TestCase):
    def test_the_tool_has_two_writes_and_no_way_to_merge_or_to_start_a_run(self):
        text = Path(route.__file__).read_text(encoding="utf-8")
        self.assertEqual((text.count('self.git("push"'), text.count('"POST"')), (1, 1))
        for word in ('"merge"', "/merge", "--auto", "--admin", "--force", '"-f"', "/dispatches", "/rerun", "/reviews", '"PUT"', '"PATCH"', '"DELETE"', "import requests", "import http"):
            self.assertNotIn(word, text)

    def test_only_named_hosts_and_no_redirect(self):
        with tempfile.TemporaryDirectory() as folder:
            ports = route.Executor(Path(folder), Path(folder))
            ports.opener = None  # a request would fail in another way
            for address in ("http://pypi.org/x", "https://example.invalid/x", "https://pypi.org.example.invalid/x", "https://user@pypi.org/x", "https://pypi.org:444/x", "file:///etc/hostname"):
                with self.subTest(address), self.assertRaisesRegex(updates.UpdateError, "host_not_permitted"):
                    ports.web(address)
        self.assertIsNone(route.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.invalid/"))

    def test_raw_answers_stay_below_their_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            ports = route.Executor(Path(folder), Path(folder) / "work")
            self.assertEqual(ports.keep("https://pypi.org/x", b"answer"), b"answer")
            digest = hashlib.sha256(b"answer").hexdigest()
            self.assertEqual((Path(folder) / "work/answers" / digest).read_bytes(), b"answer")
            line = json.loads((Path(folder) / "work/answers.jsonl").read_text(encoding="utf-8"))
            self.assertEqual((line["address"], line["sha256"], line["bytes"]), ("https://pypi.org/x", digest, 6))
            ports.save("round.json", {"a": 1})
            self.assertEqual((ports.saved("round.json"), ports.saved("filed.json"), ports.recovery("tool")), ({"a": 1}, None, None))


if __name__ == "__main__":
    unittest.main()
