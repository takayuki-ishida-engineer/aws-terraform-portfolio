"""Offline tests of the dependency version table and its tool. No network, no Git write, no change of a tracked file."""
import contextlib
import copy
import hashlib
import io
import json
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dependency_updates as updates

ROOT = Path(__file__).resolve().parents[2]
LOCK, FOLLOWER, HISTORY = "kubernetes/images.lock.json", "cicd/build.yml", "docs/record.md"
CHART, REGISTER, OFFICIAL = "kubernetes/vendor/tool-1.2.3.txt", "tests/register.json", "https://example.invalid/tool/"
OLD, OTHER, NEW = "a" * 64, "c" * 64, "b" * 64
BASE = "1" * 40
NOW = datetime(2030, 1, 31, 12, 0, 0, tzinfo=timezone.utc)


def stamp_after(days):
    return updates.stamp(NOW + timedelta(days=days))


def small_tree(state="stopped"):
    """One dependency with a lock record, a follower, a vendored file and a register of file hashes, and one constraint."""
    common = {"extract": "^(?<version>.+)$", "official": OFFICIAL, "procedure": "every update", "digests": [], "generated": [],
              "previous": None, "refused": {}}
    table = {
        "schema": "dependency-versions-v2", "purpose": "test",
        "activation": {"state": state, **(dict.fromkeys(("decision", "executor", "interval_hours", "until", "only")) if state == "stopped" else {
            "decision": "OD-TEST-1", "executor": "test-executor", "interval_hours": 24, "until": stamp_after(30), "only": ["tool"]})},
        "minimum_age_days": 14, "history": ["docs/*"], "locks": [LOCK], "renewed": [REGISTER],
        "procedures": {"every update": ["Read the official release page."]},
        "dependencies": {
            "tool": {"datasource": "github-releases", "package": "example/tool", **common, "version": "v1.2.3",
                     "allowed": "1", "follow": {"app": "4.5.6"}, "generated": ["kubernetes/vendor/tool-*.txt"],
                     "places": [LOCK + ' :: "name": "tool", "version": "{version}", "app_version": "{app}"',
                                FOLLOWER + ' :: TOOL_VERSION: "{version}"']},
            "terraform": {"datasource": "github-releases", "package": "example/terraform", **common,
                          "version": "1.17.0", "allowed": "1.17", "follow": {},
                          "places": ['infra/*.tf :: required_version = "~> {version}"']}},
        "excluded": {"runner tools": "They come with the runner image."}}
    order = ("datasource", "package", "extract", "version", "allowed", "official", "procedure", "follow", "digests",
             "generated", "previous", "refused", "places")
    table["dependencies"] = {name: {key: row[key] for key in order} for name, row in table["dependencies"].items()}
    lock = [{"name": "tool", "version": "v1.2.3", "app_version": "4.5.6", "sha256": OLD},
            {"name": "other", "sha256": OTHER}]
    files = {
        updates.TABLE: updates.render(table), LOCK: json.dumps({"images": lock}, indent=2) + "\n", CHART: "chart 1.2.3\n",
        FOLLOWER: f'env:\n  TOOL_VERSION: "v1.2.3"\n  TOOL_SHA256: "{OLD}"\n',
        HISTORY: f"Used v1.2.3 with {OLD}.\n", "infra/root/versions.tf": 'required_version = "~> 1.17.0"\n'}
    files[REGISTER] = json.dumps({"file": updates.marks(files[FOLLOWER])[0]}) + "\n"
    return files


def release(version, **changes):
    """Facts of one release, complete and good unless a test changes them."""
    row = {"version": version, "published_at": updates.stamp(NOW - timedelta(days=30)), "prerelease": False, "ci_failed": False,
           "evidence": [OFFICIAL + version], "affected_by": [], "authentic": True, "secure": True, "sound": True, "compatible": True,
           "values": {"version": version, "app": "4.6.0"}, "digests": {OLD: NEW},
           "generated": {CHART: updates.KEEP, "kubernetes/vendor/tool-1.3.0.txt": updates.seal("chart 1.3.0\n")}}
    return {**row, **changes}


CONTENTS = {"kubernetes/vendor/tool-1.3.0.txt": "chart 1.3.0\n"}


def facts(*releases, **changes):
    return {"schema": "dependency-record-v1", "kind": "update", "dependency": "tool", "base": BASE, "collected_at": updates.stamp(NOW),
            "approval": None, "releases": list(releases), **changes}


class TableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = updates.tree(ROOT)
        cls.table = updates.load(cls.files[updates.TABLE])

    def test_every_place_agrees_with_the_table(self):
        self.assertEqual(updates.check(self.files, self.table), [])

    def test_the_monitor_reads_every_dependency_once_and_changes_nothing(self):
        config = json.loads(self.files["renovate.json"])
        self.assertEqual(
            (config["enabled"], config["automerge"], config["dependencyDashboardApproval"], config["enabledManagers"], config["minimumReleaseAge"],
             config["minimumReleaseAgeBehaviour"], config["internalChecksFilter"]),
            (False, False, True, ["custom.regex"], "14 days", "timestamp-required", "strict"))
        (manager,), rows = config["customManagers"], self.table["dependencies"]
        (path,), (pattern,) = manager["managerFilePatterns"], manager["matchStrings"]
        self.assertEqual([file for file in self.files if re.search(path.strip("/"), file)], [updates.TABLE])
        found = [match.groupdict() for match in re.finditer(pattern.replace("(?<", "(?P<"), self.files[updates.TABLE])]
        expected = [{"datasource": row["datasource"], "depName": row["package"], "extractVersion": row["extract"],
                     "currentValue": row["version"]} for row in rows.values() if row["datasource"] != "manual"]
        self.assertEqual(found, expected)
        for row in rows.values():
            self.assertIn("version", re.compile(row["extract"].replace("(?<", "(?P<")).groupindex)

    def test_a_real_dependency_goes_forward_and_back(self):
        """Every place of the GitHub action and of kubectl changes together. The approved way back restores the bytes."""
        for name in ("action actions/checkout", "kubectl"):
            row = self.table["dependencies"][name]
            old = updates.values(row)
            version, synthetic = "1.35.13", "e" * 40
            if name == "action actions/checkout":
                prefix, patch = row["version"].rsplit(".", 1)
                version = prefix + "." + str(int(patch) + 1)
                while version in row["refused"]:
                    version = prefix + "." + str(int(version.rsplit(".", 1)[1]) + 1)
                if old["commit"] == synthetic:
                    synthetic = "f" * 40
            new = {slot: synthetic if re.fullmatch("[0-9a-f]{40}", value) else version for slot, value in old.items()}
            digests, generated = updates.needs(self.files, self.table, name)
            self.assertEqual(generated, set())
            named = {digest: f"{index:064x}" for index, digest in enumerate(sorted(digests), 1)}
            good = {"evidence": [row["official"]], "generated": {}}
            after = release(version, values=new, digests=named, **good)
            used = release(row["version"], values=old, digests={}, **good)
            record = facts(used, after, dependency=name)
            decision = updates.decide(self.files, self.table, record, BASE, NOW)
            self.assertEqual((decision["result"], decision["reasons"]), ("CANDIDATE", {}))
            files = {**self.files, **updates.apply(self.files, self.table, record, decision, BASE, NOW, {})}
            consumer = "cicd/promotion/approved_delivery.py"
            if name == "action actions/checkout":
                promote = "cicd/github-actions/image-supply-chain.workflow-candidate.yml"
                writer = "cicd/github-actions/release-lock.workflow-candidate.yml"
                changed = {path: files[path] for path in decision["paths"]}
                expected = self.files[consumer]
                self.assertIn(consumer, changed)
                for workflow in (promote, writer):
                    self.assertIn(workflow, changed)
                    prior = updates.seal(self.files[workflow])
                    self.assertEqual(expected.count(prior), 1)
                    expected = expected.replace(prior, updates.seal(files[workflow]))
                self.assertEqual(changed[consumer], expected)
                _, own = updates.renew(self.files, self.table, changed)
                self.assertNotIn(consumer, own)
                # The narrow binding must never put unrelated consumers on the renew list.
                more = {**self.files, "unrelated.py": updates.seal(self.files[promote])}
                self.assertIn("unrelated.py", updates.renew(more, self.table, changed)[1])
                text = self.files[consumer]
                first, second = (updates.seal(self.files[p]) for p in (promote, writer))
                for invalid in (text.replace(first, "0" * 64), text + first, text.replace(second, first),
                                text.replace("PROMOTE: (", "OTHER: (")):
                    bad = {**self.files, consumer: invalid}
                    self.assertEqual(updates.decide(bad, self.table, record, BASE, NOW)["result"], "HOLD")
                for missing in (consumer, promote, writer):
                    bad = {p: data for p, data in self.files.items() if p != missing}
                    self.assertEqual(updates.decide(bad, self.table, record, BASE, NOW)["result"], "HOLD")
                pair = {p: files[p] for p in (promote, writer)}
                for bad in ({promote: files[promote]}, {**pair, writer: files[writer] + " "},
                            {**pair, consumer: expected}, {**pair, promote: self.files[promote]}):
                    with self.assertRaises(updates.UpdateError):
                        updates._bind_delivery_checkout(self.files, bad, old, new)
            else:
                self.assertNotIn(consumer, decision["paths"])
            table = updates.load(files[updates.TABLE])
            back = facts(used, {**after, "sound": False}, dependency=name, kind="recovery", approval={"decision": "OD-BACK-1", "reason": "Defect."})
            decision = updates.decide(files, table, back, BASE, NOW)
            self.assertEqual((decision["result"], decision["to"]), ("CANDIDATE", old))
            restored = {**files, **updates.apply(files, table, back, decision, BASE, NOW, {})}
            self.assertEqual([file for file, text in restored.items() if text != self.files[file]], [updates.TABLE])
            expected_row = {**row, "previous": None, "refused": {**row["refused"], version: "OD-BACK-1"}}
            self.assertEqual(updates.load(restored[updates.TABLE])["dependencies"][name], expected_row)

    def test_a_digest_inside_a_place_moves_forward_and_back(self):
        """Some charts pin an image by version and digest in one place. That place follows the new digest as well."""
        pinned = {name: row for name, row in self.table["dependencies"].items()
                  if any(updates.HEX.search(place) for place in row["places"])}
        self.assertIn("chart nri-bundle", pinned)
        for name, row in pinned.items():
            with self.subTest(name):
                old, (digests, _) = updates.values(row), updates.needs(self.files, self.table, name)
                self.assertLessEqual({digest for place in row["places"] for digest in updates.HEX.findall(place)}, digests)
                named = {digest: f"{index:064x}" for index, digest in enumerate(sorted(digests), 1)}
                new = {**old, "version": old["version"].rsplit(".", 1)[0] + ".9999"}
                files = {**self.files, **updates.synchronize(self.files, self.table, name, new, named, {})}
                table = updates.load(files[updates.TABLE])
                moved = table["dependencies"][name]
                self.assertEqual(updates.check_places(updates.current(files, table), {"dependencies": {name: moved}}, {}), [])
                files.update(updates.synchronize(files, table, name, old, moved["previous"]["digests"], {}, "OD-BACK-1"))
                self.assertEqual([file for file, text in files.items() if text != self.files[file]], [updates.TABLE])
                self.assertEqual(updates.load(files[updates.TABLE])["dependencies"][name]["places"], row["places"])


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.files = small_tree()
        self.table = updates.load(self.files[updates.TABLE])

    def test_complete_and_history_unread(self):
        self.assertEqual(updates.check(self.files, self.table), [])
        self.files[HISTORY] = "Used v0.0.1.\n"
        self.assertEqual(updates.check(self.files, self.table), [])

    def test_incomplete_synchronisation_is_reported(self):
        cases = (
            (FOLLOWER, "v1.2.3", "v1.3.0", "table says v1.2.3"),
            (FOLLOWER, "TOOL_VERSION", "RENAMED", "nothing found for"),
            (FOLLOWER, OLD, NEW, "stands in no lock file"),
            (LOCK, '"name": "other"', '"name": "other", "version": "2.0.0"', "belongs to no dependency"),
            ("infra/root/versions.tf", "~> 1.17.0\"", '~> 1.17.0"\nrequired_version = ">= 1.18.0"', "does not admit 1.17.0"),
            ("infra/root/versions.tf", "\n", '\nsource = "example/new"\nversion = "= 1.0.0"\n', "example/new = 1.0.0"),
            (updates.TABLE, '"digests": []', '"digests": [\n        "' + NEW + '"\n      ]', "unused digest"),
        )
        for file, old, new, expected in cases:
            with self.subTest(expected):
                files = {**self.files, file: self.files[file].replace(old, new, 1)}
                self.assertNotEqual(files[file], self.files[file])
                try:
                    problems = updates.check(files, updates.load(files[updates.TABLE]))
                except updates.UpdateError as error:
                    problems = [str(error)]
                self.assertTrue(any(expected in problem for problem in problems), problems)

    def test_table_rules(self):
        cases = (
            ('"minimum_age_days": 14', '"minimum_age_days": 13', "table_minimum_age"),
            ('"allowed": "1"', '"allowed": "2"', "row_version_outside_line:tool"),
            ('"datasource": "github-releases"', '"datasource": "unknown"', "row_fields:tool"),
            ('"purpose": "test",', '"purpose": "test", "purpose": "test",', "duplicate_key"),
            ('"purpose": "test",', '"purpose":  "test",', "table_format"),
            ('"state": "stopped"', '"state": "proposals"', "table_activation"),
            ('"executor": null', '"executor": "test-executor"', "table_activation"),
            ('"refused": {}', '"refused": {\n        "v1.2.3": "OD-X-1"\n      }', "row_refused:tool"),
            ('"refused": {}', '"refused": {\n        "v1.2.4": "somebody"\n      }', "row_refused:tool"),
        )
        for old, new, expected in cases:
            with self.subTest(expected), self.assertRaisesRegex(updates.UpdateError, expected):
                updates.load(self.files[updates.TABLE].replace(old, new, 1))


    def test_the_switch_needs_every_limit_of_the_decision(self):
        """What the Owner has not decided is not permitted: executor, interval, end and dependencies."""
        for state in ("monitor", "proposals"):
            text = small_tree(state)[updates.TABLE]
            self.assertEqual(updates.load(text)["activation"]["executor"], "test-executor")
            table = json.loads(text)
            for name, wrong in (("decision", None), ("decision", "yes"), ("executor", None), ("executor", "Somebody Else"), ("interval_hours", 1), ("interval_hours", "24"),
                                ("until", None), ("until", "2030-02-01"), ("only", None), ("only", []), ("only", ["unknown"]), ("only", "tool"), ("state", "on")):
                with self.subTest(state, field=name, value=wrong), self.assertRaisesRegex(updates.UpdateError, "table_activation"):
                    updates.load(updates.render({**table, "activation": {**table["activation"], name: wrong}}))
            updates.load(updates.render({**table, "activation": {**table["activation"], "only": "all"}}))

    def test_the_tool_only_compares(self):
        """The only way to a changed file is dependency_route.py, with its checks. A second one here would pass them by."""
        text = Path(updates.__file__).read_text(encoding="utf-8")
        for word in ("write_text", "write_bytes", "open(", "--write", "import urllib", "import http", "import socket"):
            self.assertNotIn(word, text)
        for command in ("apply", "decide", "collect"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                updates.main([command])


class DecideTest(unittest.TestCase):
    def setUp(self):
        self.files = small_tree()
        self.table = updates.load(self.files[updates.TABLE])

    def decide(self, *releases, **changes):
        record = facts(*releases, **changes)
        answer = updates.decide(self.files, self.table, record, BASE, NOW)
        self.assertEqual(answer, updates.decide(self.files, self.table, copy.deepcopy(record), BASE, NOW))
        self.assertEqual(bool(answer["paths"]), answer["result"] == "CANDIDATE")
        return answer["result"], answer["version"], sorted(answer["reasons"].values())

    def held(self, reason, *releases, **changes):
        self.assertEqual(self.decide(*releases, **changes), ("HOLD", None, [reason]))

    def test_newest_eligible_release_is_the_candidate(self):
        self.assertEqual(self.decide(release("v1.2.3"), release("v1.2.4"), release("v1.3.0")), ("CANDIDATE", "v1.3.0", []))
        self.assertEqual(self.decide(release("v1.2.3"), release("v1.2.2")), ("NO_CHANGE", None, []))

    def test_excluded_dependency_is_not_judged(self):
        self.assertEqual(self.decide(dependency="runner tools"), ("EXCLUDED", None, ["They come with the runner image."]))

    def test_known_affected_release_is_passed_over(self):
        used, middle = release("v1.2.3"), release("v1.2.4")
        for fact in ("secure", "sound"):
            self.assertEqual(self.decide(used, middle, release("v1.3.0", **{fact: False})),
                             ("CANDIDATE", "v1.2.4", ["SKIP_KNOWN_AFFECTED"]))
            for value in (False, None, "true", 1):
                self.assertEqual(self.decide(release("v1.2.3", **{fact: value})),
                                 ("REVIEW", None, ["REVIEW_USED_VERSION_AFFECTED_OR_UNKNOWN"]))

    def test_only_true_and_false_are_answers(self):
        used = release("v1.2.3")
        for wrong in (None, 0, 1, "", "true", "false", []):
            for fact in ("prerelease", "ci_failed"):
                self.held("HOLD_MISSING_RELEASE_FACT", used, release("v1.3.0", **{fact: wrong}))
            for fact in updates.FACTS:
                self.held("HOLD_MISSING_EVIDENCE", used, release("v1.3.0", **{fact: wrong}))
        for wrong in (None, "", "yesterday", "2029-12-01", 1):
            self.held("HOLD_MISSING_RELEASE_FACT", used, release("v1.3.0", published_at=wrong))
        for wrong in ([], None, "text", ["http://example.invalid/tool/v1.3.0"], ["https://other.invalid/v1.3.0"], [None]):
            self.held("HOLD_MISSING_EVIDENCE", used, release("v1.3.0", evidence=wrong))
        self.held("HOLD_MISSING_EVIDENCE", used, release("v1.3.0", affected_by=None))
        self.held("HOLD_NOT_AUTHENTIC", used, release("v1.3.0", authentic=False))

    def test_answers_that_exclude_each_other_hold(self):
        used = release("v1.2.3")
        self.held("HOLD_CONTRADICTION", used, release("v1.3.0", affected_by=["GHSA-0000-0000-0000"]))
        self.held("HOLD_CONTRADICTION", used, release("v1.3.0", published_at=updates.stamp(NOW + timedelta(days=1))))
        for version in ("v1.3.0-rc.1", "v1.3.0-beta1", "v1.3.0b1", "v1.3.0-M2"):
            self.held("HOLD_CONTRADICTION", used, release(version))
            self.assertEqual(self.decide(used, release(version, prerelease=True)), ("NO_CHANGE", None, ["SKIP_PRERELEASE"]))

    def test_incomplete_values_hold(self):
        used, good = release("v1.2.3"), release("v1.3.0")
        chart = {path: value for path, value in good["generated"].items() if value != updates.KEEP}
        for change in ({"values": {}}, {"values": {"version": "v1.3.1", "app": "4.6.0"}}, {"values": {"version": "v1.3.0", "app": ""}},
                       {"values": {**good["values"], "more": "1"}}, {"digests": {}}, {"digests": {OLD: NEW, OTHER: "d" * 64}}, {"digests": {OLD: "latest"}},
                       {"generated": {}}, {"generated": chart}, {"generated": {**good["generated"], "cicd/build.yml": NEW}},
                       {"generated": {**good["generated"], "kubernetes/vendor/tool-1.3.0.txt": updates.KEEP}}):
            self.held("HOLD_INCOMPLETE_VALUES", used, {**good, **change})

    def test_failed_ci_changed_base_and_old_record_hold(self):
        used, new = release("v1.2.3"), release("v1.3.0")
        self.held("HOLD_CI_FAILED", used, {**new, "ci_failed": True})
        self.held("HOLD_BASE_CHANGED", used, new, base="2" * 40)
        self.held("HOLD_INCOMPLETE_LIST", new)
        for collected in (NOW - timedelta(hours=24, seconds=1), NOW + timedelta(seconds=1)):
            self.held("HOLD_OLD_RECORD", used, new, collected_at=updates.stamp(collected))

    def test_age_and_release_boundaries(self):
        used, limit = release("v1.2.3"), NOW - timedelta(days=14)
        young = release("v1.3.0", published_at=updates.stamp(limit + timedelta(seconds=1)))
        self.assertEqual(self.decide(used, young), ("NO_CHANGE", None, ["SKIP_TOO_YOUNG"]))
        self.assertEqual(self.decide(used, release("v1.3.0", published_at=updates.stamp(limit))), ("CANDIDATE", "v1.3.0", []))
        self.assertEqual(self.decide(used, release("v2.0.0")), ("REVIEW", None, ["REVIEW_OUTSIDE_LINE"]))
        self.assertEqual(self.decide(used, release("v1.3.0", compatible=False)), ("REVIEW", None, ["REVIEW_INCOMPATIBLE"]))
        with self.assertRaisesRegex(updates.UpdateError, "duplicate_release"):
            self.decide(used, release("v1.3.0"), release("v1.3.0", secure=False))
        with self.assertRaisesRegex(updates.UpdateError, "release_fields"):
            self.decide(used, {"version": "v1.3.0"})


class ApplyTest(unittest.TestCase):
    def setUp(self):
        self.files = small_tree()
        self.table = updates.load(self.files[updates.TABLE])
        self.record = facts(release("v1.2.3"), release("v1.3.0"))
        self.decision = updates.decide(self.files, self.table, self.record, BASE, NOW)

    def apply(self, files=None, record=None, decision=None, base=BASE, now=NOW, contents=CONTENTS):
        files = files or self.files
        return updates.apply(files, updates.load(files[updates.TABLE]), record or self.record, decision or self.decision, base, now, contents)

    def refused(self, reason, **changes):
        with self.assertRaisesRegex(updates.UpdateError, reason):
            self.apply(**changes)

    def test_all_places_change_together_and_history_stays(self):
        changed = self.apply()
        self.assertEqual(sorted(changed), sorted([updates.TABLE, LOCK, FOLLOWER, *CONTENTS]))
        files = {**self.files, **changed}
        self.assertEqual(updates.check(files, updates.load(files[updates.TABLE])), [])
        self.assertIn(OTHER, files[LOCK])
        self.assertNotIn(OLD, files[LOCK] + files[FOLLOWER])
        self.assertEqual(files[HISTORY], self.files[HISTORY])
        row = updates.load(files[updates.TABLE])["dependencies"]["tool"]
        self.assertEqual(row["previous"], {"version": "v1.2.3", "follow": {"app": "4.5.6"}, "digests": {NEW: OLD}, "generated": {}})
        notes = {"cicd/a.md": "Uses tool 1.2.3.\n", "cicd/b.md": f"Digest {OLD[:12]}.\n", "cicd/c.md": "11.2.3, 1.2.30\n"}
        self.assertEqual(updates.wording(updates.current({**files, **notes}, self.table), self.decision), ["cicd/a.md", "cicd/b.md"])

    def test_identifiers_follow_until_nothing_moves(self):
        chain = "tests/chain.json"
        files = {**self.files, chain: json.dumps(updates.marks(self.files[REGISTER])) + "\n", "scripts/pin.py": updates.marks(self.files[LOCK])[1] + "\n"}
        table = {**self.table, "renewed": [REGISTER, chain]}
        changed, own = updates.renew(files, table, self.apply())
        after = {**files, **changed}
        self.assertEqual(json.loads(after[REGISTER]), {"file": hashlib.sha256(after[FOLLOWER].encode()).hexdigest()})
        self.assertEqual(json.loads(after[chain]), list(updates.marks(after[REGISTER])))
        self.assertEqual((own, after["scripts/pin.py"]), (["scripts/pin.py"], files["scripts/pin.py"]))

    def test_only_the_same_decision_on_the_same_base_is_applied(self):
        other = facts(release("v1.2.3"), release("v1.3.1"))
        self.refused("decision_not_reproduced", base="2" * 40)
        self.refused("decision_not_reproduced", record=other)
        self.refused("decision_not_reproduced", record={**self.record, "dependency": "terraform"})
        self.refused("decision_not_reproduced", files={**self.files, FOLLOWER: self.files[FOLLOWER].replace("v1.2.3", "v1.2.4")})
        for change in ({"to": {"version": "v1.3.1", "app": "4.6.0"}}, {"digests": {OLD: "d" * 64}}, {"paths": [updates.TABLE]}, {"dependency": "terraform"},
                       {"valid_until": updates.stamp(NOW + timedelta(days=9))}, {"result": "HOLD"}, {"kind": "recovery"}):
            self.refused("decision_not_reproduced", decision={**self.decision, **change})
        self.refused("decision_fields", decision={"to": {"version": "v1.3.0"}})
        self.refused("decision_expired", now=NOW + timedelta(hours=24, seconds=1))
        self.refused("decision_expired", now=NOW - timedelta(seconds=1))
        held = facts(release("v1.2.3"), release("v1.3.0", secure=None))
        self.refused("decision_is_no_candidate", record=held, decision=updates.decide(self.files, self.table, held, BASE, NOW))
        # After the change the table is another one, so the same decision never works a second time.
        self.refused("decision_not_reproduced", files={**self.files, **self.apply()})

    def test_generated_files_need_exactly_the_named_bytes(self):
        self.refused("generated_content:", contents={})
        self.refused("generated_content:", contents={path: text + " " for path, text in CONTENTS.items()})

    def test_a_place_that_is_out_of_step_stops(self):
        files = {**self.files, FOLLOWER: self.files[FOLLOWER].replace("v1.2.3", "v1.2.4")}
        decision = updates.decide(files, self.table, self.record, BASE, NOW)
        self.assertEqual((decision["result"], decision["reasons"]), ("HOLD", {"v1.3.0": "HOLD_PLACE_OUT_OF_STEP"}))


class RecoveryTest(unittest.TestCase):
    """The way back exists only for the recorded former version, with a reason, evidence and an approval."""

    def setUp(self):
        start = small_tree()
        record = facts(release("v1.2.3"), release("v1.3.0"))
        table = updates.load(start[updates.TABLE])
        self.start = start
        self.files = {**start, **updates.apply(start, table, record, updates.decide(start, table, record, BASE, NOW), BASE, NOW, CONTENTS)}
        self.table = updates.load(self.files[updates.TABLE])
        self.approval = {"decision": "OD-BACK-1", "reason": "The new release loses connections."}

    def decide(self, *releases, approval="given", kind="recovery"):
        record = facts(*releases, kind=kind, approval=self.approval if approval == "given" else approval)
        return record, updates.decide(self.files, self.table, record, BASE, NOW)

    def test_the_approved_way_back_restores_every_byte(self):
        record, decision = self.decide(release("v1.2.3"), release("v1.3.0", sound=False))
        self.assertEqual((decision["result"], decision["kind"], decision["version"]), ("CANDIDATE", "recovery", "v1.2.3"))
        files = {**self.files, **updates.apply(self.files, self.table, record, decision, BASE, NOW, {})}
        self.assertEqual([name for name, text in self.start.items() if files[name] != text], [updates.TABLE])
        table = updates.load(files[updates.TABLE])
        self.assertEqual((table["dependencies"]["tool"]["previous"], table["dependencies"]["tool"]["refused"]), (None, {"v1.3.0": "OD-BACK-1"}))
        # The left version is not proposed again.
        again = updates.decide(files, table, facts(release("v1.2.3"), release("v1.3.0")), BASE, NOW)
        self.assertEqual((again["result"], again["reasons"]), ("NO_CHANGE", {"v1.3.0": "SKIP_REFUSED_BY_OD-BACK-1"}))

    def test_an_update_never_goes_backwards(self):
        _, decision = self.decide(release("v1.2.3"), release("v1.3.0"), kind="update", approval=None)
        self.assertEqual(decision["result"], "NO_CHANGE")
        with self.assertRaisesRegex(updates.UpdateError, "approval_belongs_to_a_recovery"):
            self.decide(release("v1.3.0"), kind="update")

    def test_everything_else_is_no_recovery(self):
        former, bad = release("v1.2.3"), release("v1.3.0", sound=False)
        cases = {
            "HOLD_NO_RECORDED_FORMER_VERSION": [((release("v1.2.2"), bad), "given")],
            "HOLD_NOT_APPROVED": [((former, bad), wrong) for wrong in (None, {}, {"decision": "yes", "reason": "x"}, {"decision": "OD-BACK-1", "reason": " "}, "OD-BACK-1")],
            "HOLD_MISSING_EVIDENCE": [((release("v1.2.3", evidence=[]), bad), "given"), ((release("v1.2.3", secure=None), bad), "given")],
            "HOLD_CI_FAILED": [((release("v1.2.3", ci_failed=True), bad), "given")],
        }
        for reason, rows in cases.items():
            for releases, approval in rows:
                with self.subTest(reason, approval=str(approval)):
                    _, decision = self.decide(*releases, approval=approval)
                    self.assertEqual((decision["result"], sorted(decision["reasons"].values())), ("HOLD", [reason]))
        _, decision = self.decide(former, release("v1.3.0"))
        self.assertEqual((decision["result"], decision["reasons"]), ("REVIEW", {"v1.3.0": "REVIEW_NO_PROBLEM_OF_THE_USED_VERSION"}))
        _, decision = self.decide(release("v1.2.3", secure=False), bad)
        self.assertEqual((decision["result"], decision["reasons"]), ("HOLD", {"v1.2.3": "SKIP_KNOWN_AFFECTED"}))
        self.files, self.table = self.start, updates.load(self.start[updates.TABLE])
        self.assertEqual(self.decide(former, bad)[1]["result"], "HOLD")


class CollectTest(unittest.TestCase):
    def test_saved_answers_give_times_and_no_judgement(self):
        row = updates.load(small_tree()[updates.TABLE])["dependencies"]["tool"]
        times = {"v1.3.0": "2029-12-01T00:00:00Z", "v1.4.0-rc1": "2030-01-01T00:00:00Z", "v1.2.0": "2028-01-01T00:00:00Z"}
        github = [{"tag_name": tag, "published_at": time, "prerelease": "rc" in tag, "draft": False} for tag, time in times.items()]
        github.append({"tag_name": "v9.0.0", "published_at": None, "prerelease": False, "draft": True})
        registry = {"data": {}, "included": [{"type": "provider-versions", "attributes": {"version": tag, "published-at": time}} for tag, time in times.items()]}
        python = {"releases": {tag: [{"upload_time_iso_8601": time.replace("Z", ".123456Z"), "yanked": tag == "v1.3.0"}] for tag, time in times.items()} | {"v1.5.0": []}}
        for source, answer in (("github-releases", github), ("terraform-provider", registry), ("pypi", python)):
            with self.subTest(source):
                found = updates.collect({**row, "datasource": source}, answer)
                self.assertEqual([(item["version"], item["published_at"], item["prerelease"]) for item in found],
                                 [("v1.4.0-rc1", times["v1.4.0-rc1"], True), ("v1.3.0", times["v1.3.0"], False)])
                self.assertTrue(all(set(item) == updates.RELEASE and item["authentic"] is None and item["ci_failed"] is None for item in found))
                self.assertEqual(found[1]["sound"], False if source == "pypi" else None)
                # The recorded former version belongs to the list, because an approved way back needs its facts.
                former = {**row, "datasource": source, "previous": {"version": "v1.2.0"}}
                self.assertEqual([item["version"] for item in updates.collect(former, answer)], ["v1.4.0-rc1", "v1.3.0", "v1.2.0"])
        with self.assertRaisesRegex(updates.UpdateError, "no_release_list_for:manual"):
            updates.collect({**row, "datasource": "manual"}, [])


if __name__ == "__main__":
    unittest.main()
