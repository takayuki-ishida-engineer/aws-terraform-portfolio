"""Offline tests of the change classes and of the rule that lower evidence never replaces higher evidence."""
from pathlib import Path
import unittest

import change_class as subject

RISKS = subject.risk_patterns(Path(__file__).resolve().parents[2])


class ChangeClassTests(unittest.TestCase):
    def name(self, *changes):
        return subject.classify([change if isinstance(change, tuple) else ("M", change) for change in changes], RISKS)["class"]

    def test_each_level(self):
        for path, expected in (("docs/monitoring.md", "E0"), ("infra/modules/sample/tests/sample_mock.tftest.hcl", "E0"), ("infra/modules/s3_artifact_bucket/main.tf", "E1"),
                               ("infra/catalog/event-routes.json", "E2"), ("infra/services/prod/ca-central-1/kms/main.tf.json", "E3"),
                               ("infra/modules/threat_response/main.tf", "E3"), (".github/workflows/pr-safety-ci.yml", "E3"),
                               ("tests/prod-source-tests.json", "E3"), ("AGENTS.md", "E4"), (".claude/settings.json", "E4"),
                               ("infra/services/dev/ca-central-1/network/.terraform.lock.hcl", "E4")):
            with self.subTest(path):
                self.assertEqual(self.name(path), expected)

    def test_the_highest_path_decides(self):
        result = subject.classify([("M", "docs/a.md"), ("M", "infra/services/prod/ca-central-1/kms/main.tf.json"), ("A", "infra/catalog/x.json")], RISKS)
        self.assertEqual((result["class"], result["decided_by"]), ("E3", ["infra/services/prod/ca-central-1/kms/main.tf.json"]))

    def test_evidence_grows_but_is_never_edited_and_a_removal_is_a_change_of_scope(self):
        entry = "docs/evidence/emulator-runs/1-attempt-1.json"
        self.assertEqual(self.name(("A", entry)), "E0")
        self.assertEqual(self.name(("M", entry)), "E4")
        self.assertEqual(self.name(("D", "infra/modules/s3_artifact_bucket/main.tf")), "E3")

    def test_lower_evidence_never_replaces_what_the_class_needs(self):
        result = subject.classify([("M", "infra/modules/threat_response/main.tf")], RISKS)
        complete = dict.fromkeys(result["needs"], "PASSED")
        self.assertEqual(subject.accept(result, complete), "E3")
        for item in result["needs"]:
            for state in (None, "SKIPPED", "NOT EXECUTED"):
                with self.subTest(item=item, state=state), self.assertRaisesRegex(subject.ClassError, "missing"):
                    subject.accept(result, complete | {item: state} | dict.fromkeys(subject.NEEDS["E2"], "PASSED") | {item: state})
        with self.assertRaises(subject.ClassError):
            subject.accept(result, dict.fromkeys(subject.NEEDS["E1"] + subject.NEEDS["E2"], "PASSED"))

    def test_no_change_has_no_class(self):
        with self.assertRaises(subject.ClassError):
            subject.classify([], RISKS)


if __name__ == "__main__":
    unittest.main()
