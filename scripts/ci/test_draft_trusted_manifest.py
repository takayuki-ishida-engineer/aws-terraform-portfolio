"""Synthetic readback tests for the M2a verifier. No GitHub token or API."""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import unittest

from draft_trusted_manifest import FUS, Rejected, identity, verify_manifest


class DraftManifestTests(unittest.TestCase):
    def setUp(self):
        self.entry = identity(b"synthetic content", "100644")
        self.record = {"base": "a" * 40, "head": "b" * 40, "tree": "c" * 40,
                       "valid_until": "2026-12-03T00:00:00+00:00",
                       "fus": {fu: {f"docs/step3/fixture/{fu}.md": asdict(self.entry)} for fu in sorted(FUS)}}
        self.observed = {path: self.entry for files in self.record["fus"].values() for path in files}

    def verify(self, **overrides):
        raw = json.dumps(self.record).encode("ascii")
        inputs = {"base_ref": "refs/heads/main", "base_sha": "a" * 40, "expected_base": "a" * 40,
                  "protected_record_bytes": raw, "pinned_record_sha256": hashlib.sha256(raw).hexdigest(),
                  "candidate_identities": self.observed, "expected_head_sha": "b" * 40,
                  "candidate_head_sha": "b" * 40, "expected_tree": "c" * 40, "observed_tree": "c" * 40,
                  "now": datetime(2026, 12, 2, tzinfo=timezone.utc)}
        return verify_manifest(**(inputs | overrides))

    def test_accepts_complete_exact_manifest(self):
        self.assertEqual(self.verify()["fu_count"], 27)

    def test_rejects_wrong_base_head_and_tree(self):
        for name in ("base_sha", "candidate_head_sha", "observed_tree"):
            with self.subTest(field=name), self.assertRaises(Rejected):
                self.verify(**{name: "d" * 40})

    def test_rejects_candidate_supplied_record(self):
        with self.assertRaisesRegex(Rejected, "protected-record-digest"):
            self.verify(protected_record_bytes=b'{"fus": {}}')

    def test_rejects_partial_and_extra_files(self):
        missing = dict(list(self.observed.items())[1:])
        for files in (missing, self.observed | {"extra": self.entry}):
            with self.subTest(files=len(files)), self.assertRaisesRegex(Rejected, "inexact-manifest"):
                self.verify(candidate_identities=files)

    def test_rejects_same_count_with_blob_drift(self):
        path = next(iter(self.observed))
        with self.assertRaisesRegex(Rejected, "inexact-manifest"):
            self.verify(candidate_identities=self.observed | {path: identity(b"changed", "100644")})

    def test_rejects_shared_writer_and_protected_path(self):
        baseline = deepcopy(self.record)
        self.record["fus"]["C1"] = self.record["fus"]["S1"]
        with self.assertRaisesRegex(Rejected, "path-or-writer-conflict"):
            self.verify()
        self.record = baseline
        self.record["fus"]["C1"] = {".github/workflows/new.yml": asdict(self.entry)}
        with self.assertRaisesRegex(Rejected, "p2-trust-path"):
            self.verify()

    def test_rejects_expiry_and_missing_unit(self):
        with self.assertRaisesRegex(Rejected, "expired"):
            self.verify(now=datetime(2026, 12, 3, tzinfo=timezone.utc))
        self.record["fus"].pop("A4")
        with self.assertRaisesRegex(Rejected, "incomplete-fu-set"):
            self.verify()
        for level in ("E1", "E2"):
            with self.subTest(level=level):
                self.record["exception"] = {"level": level, "omitted_fu": "A4"}
                with self.assertRaisesRegex(Rejected, "protected-record-shape"):
                    self.verify()


if __name__ == "__main__":
    unittest.main()
