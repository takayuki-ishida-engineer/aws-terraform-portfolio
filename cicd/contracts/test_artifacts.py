"""Offline tests of the artifact list, the reproducible ZIP and the release provenance."""
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
import zipfile

import artifacts as subject
import provenance

ROOT = Path(__file__).resolve().parents[2]
COMMIT, TREE = "a" * 40, "b" * 40


class ArtifactTests(unittest.TestCase):
    def test_committed_list_is_complete(self):
        self.assertEqual(subject.problems(ROOT), [])

    def test_a_gap_in_the_list_is_named(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("ops/lambdas", "ops/canaries", "infra/catalog"):
                shutil.copytree(ROOT / path, root / path)
            self.assertEqual(subject.problems(root), [])
            table = subject.load(root)
            del table["zip"]["threat-response"]["files"]["store.py"]
            table["zip"]["event-forwarder"]["handlers"] = ["forwarder.main"]
            table["zip"]["instance-schedule"]["files"]["schedule.py"] = "ops/lambdas/instance_schedule/none.py"
            table["other"]["stream-job"]["waits_for"] = ""
            (root / subject.TABLE).write_text(json.dumps(table), encoding="utf-8")
            self.assertEqual(sorted(subject.problems(root)), [
                "event-forwarder:handler:forwarder.main",
                "instance-schedule:missing file:ops/lambdas/instance_schedule/none.py",
                "stream-job:neither fixed nor waiting",
                "threat-response:import:store",
                "unlisted source:ops/lambdas/instance_schedule/schedule.py",
                "unlisted source:ops/lambdas/threat_response/store.py",
            ])

    def test_the_same_source_gives_the_same_bytes(self):
        first, materials = subject.build(ROOT, "threat-response")
        second, _ = subject.build(ROOT, "threat-response")
        self.assertEqual(first, second)
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            rows = archive.infolist()
            self.assertEqual([row.filename for row in rows], sorted(materials))
            self.assertEqual({(row.date_time, row.compress_type, row.external_attr >> 16) for row in rows},
                             {((1980, 1, 1, 0, 0, 0), zipfile.ZIP_STORED, 0o100644)})
            self.assertEqual({row.filename: provenance.sha256(archive.read(row)) for row in rows}, materials)

    def test_an_open_dependency_or_a_missing_index_stops_the_build(self):
        with self.assertRaisesRegex(subject.ArtifactError, "dependency_not_pinned"):
            subject.build(ROOT, "certificate-rotation")
        with self.assertRaisesRegex(subject.ArtifactError, "generated_files"):
            subject.build(ROOT, "operations-reports")
        data, materials = subject.build(ROOT, "operations-reports", {"release-index.json": subject.release_index(ROOT)})
        self.assertIn("release-index.json", materials)
        self.assertTrue(data)

    def test_no_unpinned_origin_build(self):
        with self.assertRaisesRegex(subject.ArtifactError, "dependency_not_pinned"):
            subject.build(ROOT, "origin-admission", {"auth-config.json": b"{}"})
        with self.assertRaisesRegex(subject.ArtifactError, "origin_image"):
            subject.reviewed_origin_zip(ROOT, b"{}", {}, b"", lambda _: {"target": "other"})

    def test_control_reproduces_without_a_signing_key(self):
        first = subject.build(ROOT, "origin-control")
        self.assertEqual(subject.build(ROOT, "origin-control"), first)
        self.assertEqual(set(first[1]), {"intake.py", "lease.py", "issuer.py", "revoke.py", "stop.py"})

    def test_release_index_lists_only_approved_images(self):
        document = json.loads(subject.release_index(ROOT))
        images = json.loads((ROOT / subject.GENERATIONS).read_text(encoding="utf-8"))["images"]
        self.assertEqual(set(document["images"]), {row["active"] for row in images.values() if row["approved"]})

    def test_provenance_binds_artifact_inputs_and_source(self):
        data, record = subject.release(ROOT, "event-forwarder", COMMIT, TREE)
        facts = {"artifact_sha256": provenance.sha256(data), "materials": record["materials"], "source_commit": COMMIT, "source_tree": TREE}
        seal = provenance.verify(record, **facts)
        self.assertEqual(provenance.verify(record, **facts, expected_digest=seal), seal)
        for name, value, reason in (("artifact_sha256", "0" * 64, "other_artifact"), ("materials", {"forwarder.py": "0" * 64}, "other_materials"),
                                    ("source_commit", "c" * 40, "other_source"), ("expected_digest", "0" * 64, "record_changed")):
            with self.subTest(name), self.assertRaisesRegex(provenance.ProvenanceError, reason):
                provenance.verify(record, **(facts | {name: value}))
        with self.assertRaisesRegex(provenance.ProvenanceError, "fields"):
            provenance.verify(record | {"approved": True}, **facts)

    def test_a_synthetic_record_never_supports_a_release(self):
        data, record = subject.release(ROOT, "event-forwarder", COMMIT, TREE, synthetic=True)
        facts = {"artifact_sha256": provenance.sha256(data), "materials": record["materials"], "source_commit": COMMIT, "source_tree": TREE}
        with self.assertRaisesRegex(provenance.ProvenanceError, "synthetic_record"):
            provenance.verify(record, **facts)
        self.assertTrue(provenance.verify(record, **facts, release=False))


if __name__ == "__main__":
    unittest.main()
