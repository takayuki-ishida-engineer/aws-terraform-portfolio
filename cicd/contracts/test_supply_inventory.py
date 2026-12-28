"""Offline tests of the chart lock and of the programs that the workflow candidates use."""
import copy
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
import unittest

import supply_inventory as subject

ROOT = Path(__file__).resolve().parents[2]
CHART = "apiVersion: v2\nname: sample\nversion: 1.2.3\nappVersion: \"4.5.6\"\n"


def archive(files):
    stream = BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as target:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            target.addfile(info, BytesIO(text.encode()))
    return stream.getvalue()


class SupplyInventoryTests(unittest.TestCase):
    def setUp(self):
        self.data = archive({"sample/Chart.yaml": CHART, "sample/crds/item.yaml": "kind: CustomResourceDefinition\n", "sample/templates/x.yaml": "kind: Service\n"})
        self.row = {"version": "1.2.3", "app_version": "4.5.6", "source": "https://charts.example.invalid/sample-1.2.3.tgz", "archive_sha256": hashlib.sha256(self.data).hexdigest(),
                    "values": "README.md", "images": [], "archive": "kubernetes/vendor/sample-1.2.3.tgz", "crds_sha256": subject.contents(self.data)[1]}

    def test_the_repository_is_consistent(self):
        self.assertEqual(subject.check(ROOT), [])

    def test_no_locked_add_on_passes_without_its_archive(self):
        lock = subject.read(subject.CHARTS, ROOT)
        self.assertEqual(lock["status"], "BLOCKED_ARCHIVES_NOT_SUPPLIED")
        for name, row in lock["charts"].items():
            with self.subTest(name), self.assertRaisesRegex(subject.SupplyError, "not_supplied|not_recorded"):
                subject.installable(name, row, None)

    def test_a_complete_archive_is_accepted_and_any_other_refused(self):
        self.assertTrue(subject.installable("sample", self.row, self.data))
        newer = archive({"sample/Chart.yaml": CHART.replace("1.2.3", "1.2.4")})
        cases = {
            "other bytes": (self.row, self.data + b"x", "other_bytes"),
            "other version": (self.row | {"archive_sha256": hashlib.sha256(newer).hexdigest()}, newer, "other_version"),
            "other application": (self.row | {"app_version": "4.5.7"}, self.data, "other_app_version"),
            "other definitions": (self.row | {"crds_sha256": "0" * 64}, self.data, "other_definitions"),
            "no archive": (self.row | {"archive": None}, None, "not_supplied"),
            "no digest": (self.row | {"archive_sha256": None}, self.data, "not_recorded"),
        }
        for name, (row, data, reason) in cases.items():
            with self.subTest(name), self.assertRaisesRegex(subject.SupplyError, reason):
                subject.installable("sample", row, data)
        outside = archive({"../Chart.yaml": CHART})
        with self.assertRaisesRegex(subject.SupplyError, "chart_member"):
            subject.contents(outside)

    def test_a_lock_that_leaves_the_record_is_refused(self):
        lock, pins, images = (subject.read(path, ROOT) for path in (subject.CHARTS, subject.PINS, subject.IMAGES))
        cases = {
            "another version": (lambda d: d["charts"]["karpenter"].update(version="1.15.5"), "karpenter: other than the pin record"),
            "a chart left out": (lambda d: d["charts"].pop("vault"), "vault: recorded chart without a lock row"),
            "an unknown image": (lambda d: d["charts"]["vault"].update(images=["other"]), "vault: unknown image other"),
            "a false status": (lambda d: d.update(status="READY"), "status:"),
            "an archive that is not there": (lambda d: d["charts"]["vault"].update(archive="kubernetes/vendor/vault-0.35.0.tgz"), "vault: "),
        }
        for name, (edit, reason) in cases.items():
            changed = copy.deepcopy(lock)
            edit(changed)
            with self.subTest(name):
                self.assertTrue(any(problem.startswith(reason) for problem in subject.chart_problems(changed, pins, images["images"], ROOT)))

    def test_an_unnamed_program_is_refused(self):
        pinned, runner = subject.read(subject.TOOLS, ROOT), subject.read(subject.RUNNER, ROOT)
        found = subject.commands(ROOT)
        self.assertEqual(subject.tool_problems(found, pinned, runner), [])
        self.assertIn("wget: neither pinned nor named (x.sh)", subject.tool_problems(found | {"wget": {"x.sh"}}, pinned, runner))
        twice = copy.deepcopy(runner)
        twice["tools"]["trivy"] = "x"
        self.assertIn("trivy: pinned and taken from the runner", subject.tool_problems(found, pinned, twice))
        self.assertEqual(subject.COMMAND.findall("  run: helm template x\n  # helm push\n  x=$(curl -s y | jq .z)\n"), ["helm", "curl", "jq"])


if __name__ == "__main__":
    unittest.main()
