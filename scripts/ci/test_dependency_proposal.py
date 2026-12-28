"""Offline tests of the way from judged facts to one complete set of files. The ports are fakes: no network and no Git write.

Every refusal must leave nothing prepared. Whether a pull request really exists is the subject of test_dependency_route.py.
"""
import copy
import json
import sys
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dependency_proposal as proposal
import dependency_route
import dependency_updates as updates
from test_dependency_updates import BASE, CONTENTS, FOLLOWER, LOCK, NOW, OLD, REGISTER, facts, release, small_tree

ROOT = Path(__file__).resolve().parents[2]
SECURITY = {"decision": "OD-SEC-NEW-1", "checked_at": updates.stamp(NOW), "valid_until": updates.stamp(NOW + timedelta(days=3))}


def row(text):
    return ("100644", "blob", updates.marks(text)[1])


def named(version, **changes):
    """A judged release as the route delivers it: the result of an earlier CI run is never part of it."""
    return release(version, **{"ci_failed": None, **changes})


def past(*rows, **changes):
    """The complete history of the update pull requests, read just now."""
    return {"schema": "dependency-history-v1", "read_at": updates.stamp(NOW), "complete": True, "branches_without_pull_request": [],
            "proposals": [{"number": 7, "branch": proposal.PREFIX + "x", "dependency": "tool", "version": "v1.3.0", "state": "closed", "ci": "passed", **item} for item in rows], **changes}


class Ports:
    """A repository and the answers about it in memory. A test can change or remove every answer."""

    def __init__(self, *releases, state="proposals", **changes):
        self.tree = {**small_tree(state), **dict.fromkeys(proposal.WORKFLOWS, "jobs: {}\n"), proposal.PROVENANCE: "PINS = {}\n"}
        contract = {"core": {"closure": {
            "decision": "OD-SEC-OLD-1", "base": "0" * 40, "baseline_paths": [proposal.PROVENANCE], "delta_blobs": {}, "inventory": {"executables": ["/usr/bin/gpg=" + "f" * 64]},
            "security_record": {"checked_at": "2029-01-01T00:00:00Z", "valid_until": "2029-01-04T00:00:00Z", "limits": ["first"], "readback": {}}}}}
        self.core = {name: row(text) for name, text in self.tree.items() if name != LOCK}
        scope = proposal.closure(contract, self.core, {name: row(text) for name, text in self.tree.items()}, self.tree.__getitem__)
        contract["core"]["closure"] = {**contract["core"]["closure"], **scope}
        self.tree[proposal.CONTRACT] = json.dumps(contract, indent=2) + "\n"
        self.facts = {"tool": facts(*(releases or (named("v1.2.3"), named("v1.3.0"))), **changes)}
        self.heads, self.earlier, self.contents, self.sentences, self.decided, self.prepared = [BASE], past(), dict(CONTENTS), [], SECURITY, []

    def base(self):
        return self.heads.pop(0) if len(self.heads) > 1 else self.heads[0]

    def files(self, base):
        return dict(self.tree)

    def rows(self, commit):
        return dict(self.core) if commit == "0" * 40 else {name: row(text) for name, text in self.tree.items()}

    def records(self):
        return copy.deepcopy(self.facts)

    def generated(self, path):
        return self.contents[path]

    def read_sentences(self, name):
        return self.sentences

    def history(self):
        if isinstance(self.earlier, Exception):
            raise self.earlier
        return self.earlier

    def security(self, name, scope):
        """The Owner decided exactly this set, unless a test says otherwise."""
        return self.decided and {"scope_sha256": scope, **self.decided}

    def prepare(self, item, changed):
        self.prepared.append((item, changed))


class RunTest(unittest.TestCase):
    def run_once(self, ports, now=NOW):
        return proposal.run(ports, now)

    def nothing(self, ports, result, reason=None, name="tool"):
        before = dict(ports.tree)
        report = self.run_once(ports)
        self.assertEqual((report["result"], ports.prepared, ports.tree), (result, [], before))
        if reason:
            self.assertIn(reason, json.dumps(report["decisions"][name]["reasons"]))
        return report

    def test_one_complete_set(self):
        ports = Ports()
        report = self.run_once(ports)
        self.assertEqual((report["result"], len(ports.prepared)), ("PREPARED", 1))
        item, changed = ports.prepared[0]
        after = {**ports.tree, **changed}
        self.assertEqual(updates.check(after, updates.load(after[updates.TABLE])), [])
        self.assertEqual(sorted(changed), sorted([updates.TABLE, LOCK, FOLLOWER, REGISTER, proposal.CONTRACT, *CONTENTS]))
        self.assertEqual(json.loads(after[REGISTER])["file"], updates.marks(after[FOLLOWER])[0])
        self.assertEqual(item["files"], {path: updates.marks(text)[0] for path, text in changed.items()})
        self.assertRegex(item["branch"], r"^dependency-update/tool-v1\.3\.0-[0-9a-f]{8}$")
        self.assertIn(BASE, item["body"])
        self.assertIn("https://example.invalid/tool/v1.3.0", item["body"])
        (mark,) = [line for line in item["body"].splitlines() if line.startswith(proposal.MARK)]
        self.assertEqual(json.loads(mark.removeprefix(proposal.MARK)), {"dependency": "tool", "version": "v1.3.0", "decision": updates.seal(item["decision"])})
        closure = json.loads(after[proposal.CONTRACT])["core"]["closure"]
        self.assertEqual((closure["decision"], closure["delta_blobs"]), ("OD-SEC-NEW-1", {LOCK: updates.marks(after[LOCK])[1]}))
        self.assertEqual(closure["security_record"]["requalification"]["protected_base"], BASE)
        self.assertEqual(closure["security_record"]["limits"][0], "first")

    def test_the_same_run_gives_the_same_set(self):
        self.assertEqual(self.run_once(Ports())["proposal"], self.run_once(Ports())["proposal"])

    def test_the_committed_switch_stops_before_anything_is_read(self):
        for state in ("stopped", "monitor"):
            ports = Ports(state=state)
            ports.earlier = ports.facts = AssertionError("nothing may be read")
            self.assertEqual(self.nothing(ports, "STOPPED_BY_THE_TABLE")["decisions"], {})
        table = updates.load(updates.tree(ROOT)[updates.TABLE])
        self.assertEqual(table["activation"], {"state": "stopped", **dict.fromkeys(("decision", "executor", "interval_hours", "until", "only"))})

    def test_what_is_no_candidate_prepares_nothing(self):
        used, day = named("v1.2.3"), timedelta(days=1)
        cases = {
            "SKIP_TOO_YOUNG": {"published_at": updates.stamp(NOW - 14 * day + timedelta(seconds=1))}, "SKIP_KNOWN_AFFECTED": {"secure": False},
            "HOLD_MISSING_EVIDENCE": {"sound": None}, "HOLD_MISSING_RELEASE_FACT": {"published_at": None}, "HOLD_CONTRADICTION": {"affected_by": ["CVE-0000-0000"]},
            "HOLD_NOT_AUTHENTIC": {"authentic": False}, "REVIEW_INCOMPATIBLE": {"compatible": False}, "HOLD_INCOMPLETE_VALUES": {"digests": {}},
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.nothing(Ports(used, named("v1.3.0", **change)), "NOTHING_TO_PROPOSE", reason)

    def test_an_answer_that_was_not_read_holds_only_its_dependency(self):
        ports = Ports()
        ports.facts = {"terraform": OSError("no answer"), "tool": ports.facts["tool"]}
        report = self.run_once(ports)
        self.assertEqual((report["result"], report["decisions"]["terraform"]), ("PREPARED", {"result": "HOLD", "reasons": {"record": "HOLD_NOT_READ_OSError"}}))
        ports = Ports()
        ports.facts = {"tool": updates.UpdateError("source_not_read:TimeoutError")}
        self.nothing(ports, "NOTHING_TO_PROPOSE", "source_not_read:TimeoutError")
        ports = Ports(dependency="terraform")
        self.nothing(ports, "NOTHING_TO_PROPOSE", "record_of_another_dependency")

    def test_an_excluded_dependency_is_not_proposed(self):
        ports = Ports()
        ports.facts = {"runner tools": facts(dependency="runner tools")}
        self.assertEqual(self.nothing(ports, "NOTHING_TO_PROPOSE")["decisions"]["runner tools"]["result"], "EXCLUDED")

        ports = Ports()
        ports.facts = {"unlisted": facts(dependency="unlisted")}
        self.nothing(ports, "NOTHING_TO_PROPOSE", "dependency_outside_authority", name="unlisted")

        ports = Ports()
        ports.facts = {"terraform": facts(dependency="terraform")}
        self.nothing(ports, "NOTHING_TO_PROPOSE", "dependency_outside_authority", name="terraform")

    def test_a_changed_base_stops(self):
        ports = Ports()
        ports.heads = [BASE, "2" * 40]
        self.nothing(ports, "STOPPED_BASE_CHANGED")
        self.nothing(Ports(base="2" * 40), "NOTHING_TO_PROPOSE", "HOLD_BASE_CHANGED")

    def test_an_incomplete_set_is_not_prepared(self):
        def broken(change):
            ports = Ports()
            change(ports)
            return ports
        cases = {
            "generated_content:": lambda ports: ports.contents.update({path: "other\n" for path in CONTENTS}),
            "KeyError": lambda ports: ports.contents.clear(),
            "security_decision_missing:": lambda ports: setattr(ports, "decided", None),
            "security_decision_for_another_set:": lambda ports: setattr(ports, "decided", {**SECURITY, "scope_sha256": "0" * 64}),
            "security_decision_time": lambda ports: setattr(ports, "decided", {**SECURITY, "valid_until": SECURITY["checked_at"]}),
            "sentences_not_read:apps/README.md": lambda ports: ports.tree.update({"apps/README.md": "Uses tool 1.2.3.\n"}),
            "identifier_with_a_rule_of_its_own:scripts/pin.py": lambda ports: ports.tree.update({"scripts/pin.py": updates.marks(ports.tree[FOLLOWER])[0] + "\n"}),
            "contract_differs_from_the_base": lambda ports: ports.tree.update({"scripts/ci/new.py": "import os\n"}),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.nothing(broken(change), "NOTHING_TO_PROPOSE", reason)
        ports = broken(lambda ports: ports.tree.update({FOLLOWER: ports.tree[FOLLOWER].replace("v1.2.3", "v1.2.4")}))
        self.nothing(ports, "STOPPED_BASE_OUT_OF_STEP")

    def test_a_sentence_that_a_person_has_read_does_not_stop(self):
        ports = Ports()
        ports.tree["apps/README.md"] = "Tool 1.2.3 introduced the option.\n"
        ports.sentences = ["apps/README.md"]
        self.assertEqual(self.run_once(ports)["result"], "PREPARED")

    def test_only_a_complete_and_fresh_history_is_an_answer(self):
        """An empty list from a read that failed or ended early must never look like "no earlier attempt"."""
        cases = {
            "OSError": OSError("no answer"), "history_incomplete": [], "history_not_fresh": past(read_at=updates.stamp(NOW - timedelta(hours=1, seconds=1))),
            "history_fields": past({"ci": "cancelled"}),
        }
        for detail, answer in {**cases, "history_incomplete ": past(complete=False), "history_incomplete  ": past(complete=None),
                               "history_not_fresh ": past(read_at=None), "history_fields ": past(proposals=[{"state": "closed"}])}.items():
            with self.subTest(detail):
                ports = Ports()
                ports.earlier = answer
                self.assertEqual(self.nothing(ports, "STOPPED_EARLIER_PROPOSALS_UNKNOWN")["detail"], detail.strip())
        self.assertEqual(self.run_once(Ports())["result"], "PREPARED")  # the complete history has no attempt

    def test_an_open_failed_or_unclear_proposal_stops(self):
        for earlier, result, reason in ((past({"state": "open", "ci": None}), "WAIT_FOR_THE_OPEN_PROPOSAL", None),
                                        (past(branches_without_pull_request=[proposal.PREFIX + "y"]), "STOPPED_BRANCH_WITHOUT_PULL_REQUEST", None),
                                        (past({"ci": "failed"}), "NOTHING_TO_PROPOSE", "HOLD_CI_FAILED"), (past({}, {"ci": "failed"}), "NOTHING_TO_PROPOSE", "HOLD_CI_FAILED"),
                                        (past({"ci": None}), "NOTHING_TO_PROPOSE", "HOLD_MISSING_RELEASE_FACT")):
            with self.subTest(result, reason=reason):
                ports = Ports()
                ports.earlier = earlier
                self.nothing(ports, result, reason)
        for other in (past({"dependency": "terraform", "ci": "failed"}), past({"version": "v1.2.9", "ci": None}), past({"ci": "passed"})):
            ports = Ports()
            ports.earlier = other
            self.assertEqual(self.run_once(ports)["result"], "PREPARED")
        # Nobody can check a record that brings its own answer, so it is refused, also when it says "no failure".
        for claim in (False, True, "no"):
            self.nothing(Ports(named("v1.2.3"), named("v1.3.0", ci_failed=claim)), "NOTHING_TO_PROPOSE", "ci_result_comes_from_the_history")

    def test_an_earlier_decision_is_not_used_again(self):
        ports = Ports()
        self.run_once(ports)
        ports.tree.update(ports.prepared.pop()[1])
        self.nothing(ports, "NOTHING_TO_PROPOSE")

    def test_only_an_approved_recovery_goes_back(self):
        ports = Ports()
        ports.decided = {**SECURITY, "checked_at": updates.stamp(NOW - timedelta(seconds=1))}
        self.run_once(ports)
        ports.tree.update(ports.prepared.pop()[1])
        ports.decided = {**SECURITY, "decision": "OD-SEC-NEW-2", "checked_at": updates.stamp(NOW)}
        former, bad = named("v1.2.3"), named("v1.3.0", secure=False)
        ports.facts = {"tool": facts(former, bad, kind="recovery", approval=None)}
        self.nothing(ports, "NOTHING_TO_PROPOSE", "HOLD_NOT_APPROVED")
        ports.facts = {"tool": facts(former, bad, kind="recovery", approval={"decision": "OD-BACK-1", "reason": "Known defect."})}
        report = self.run_once(ports)
        self.assertEqual((report["result"], report["proposal"]["version"]), ("PREPARED", "v1.2.3"))
        self.assertIn("OD-BACK-1", report["proposal"]["body"])
        self.assertIn(OLD, ports.prepared[0][1][LOCK])

    def test_the_tool_has_no_way_out_of_the_process(self):
        text = Path(proposal.__file__).read_text(encoding="utf-8")
        for word in ("import subprocess", "import urllib", "import http", "import socket", "write_text", "write_bytes", "argparse"):
            self.assertNotIn(word, text)


class RealTreeTest(unittest.TestCase):
    def test_the_closure_rules_reproduce_the_committed_contract(self):
        ports = dependency_route.Executor(ROOT, ROOT)
        files = updates.tree(ROOT)
        contract = json.loads(files[proposal.CONTRACT])
        old = contract["core"]["closure"]
        found = proposal.closure(contract, ports.rows(old["base"]), ports.rows("HEAD"), files.__getitem__)
        self.assertEqual(found, {key: value for key, value in old.items() if key not in ("decision", "security_record")})


if __name__ == "__main__":
    unittest.main()
