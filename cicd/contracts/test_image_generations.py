"""Offline tests of the image generations: approval, rollback digests, signature objects and group size."""
import copy
from pathlib import Path
import unittest

import image_generations as subject

ROOT = Path(__file__).resolve().parents[2]
TABLE = subject.read(subject.TABLE, ROOT)
IMAGES = subject.recorded(ROOT)
POLICY = subject.read(subject.POLICY, ROOT)["images"]
NAME = "policy-controller"
OLD, CHILD, SIGNATURE = ("sha256:" + letter * 64 for letter in "abc")


class GenerationTests(unittest.TestCase):
    def changed(self, name=NAME, **fields):
        document = copy.deepcopy(TABLE)
        document["images"][name].update(fields)
        return document

    def found(self, document, policy=POLICY):
        return subject.problems(document, IMAGES, policy)

    def signed(self, name=NAME):
        return {TABLE["images"][name]["active"]: {"signature": SIGNATURE, "sbom": None, "provenance": None}}

    def test_committed_table_agrees_with_locks_and_policy(self):
        self.assertEqual(subject.check(ROOT), [])
        self.assertEqual(subject.approved(TABLE), ["istio-pilot", "istio-proxy", "lbc"])

    def test_locks_stay_apart(self):
        core = {row["purpose"] for row in subject.read(subject.CORE, ROOT)["images"]}
        addons = {row["purpose"] for row in subject.read(subject.ADDONS, ROOT)["images"]}
        self.assertEqual(core, {"istio-pilot", "istio-proxy", "lbc"})
        self.assertFalse(core & addons)
        self.assertEqual({name for name, row in TABLE["images"].items() if row["lock"] == subject.ADDONS}, addons)

    def test_approval_needs_index_policy_and_signature(self):
        self.assertEqual(self.found(self.changed(approved=True, referrers=self.signed())), [])
        self.assertEqual(self.found(self.changed(approved=True)), [NAME + ":approved without the signature of the publisher"])
        blocked = "cert-manager-controller"
        self.assertEqual(self.found(self.changed(blocked, approved=True, referrers=self.signed(blocked))), [blocked + ":approved against the mirror policy"])
        unread = "strimzi-operator"
        self.assertEqual(self.found(self.changed(unread, approved=True, referrers=self.signed(unread))), [unread + ":approved without a committed index"])

    def test_a_publisher_key_is_recorded_before_an_approval(self):
        keyed = "install-cni"
        source, ready = TABLE["images"][keyed]["source"], self.changed(keyed, approved=True, referrers=self.signed(keyed))
        self.assertEqual((POLICY[source]["mode"], POLICY[source]["key_sha256"]), ("publisher_key", None))
        self.assertEqual(self.found(ready), [keyed + ":approved without the recorded publisher key"])
        self.assertEqual(self.found(ready, POLICY | {source: POLICY[source] | {"key_sha256": "a" * 64}}), [])

    def test_a_skipped_log_needs_a_decision(self):
        source = TABLE["images"]["cert-manager-controller"]["source"]
        self.assertEqual(subject.weak_keys(POLICY), [])

        def weak(**fields):
            return subject.weak_keys(POLICY | {source: POLICY[source] | fields})
        self.assertEqual(weak(allowed=True), [source + ":transparency log skipped without a decision"])
        self.assertEqual(weak(allowed=True, transparency_log_checked=True), [source + ":transparency log skipped without a decision"])
        self.assertEqual(weak(allowed=True, owner_decision="OD-EXAMPLE", key_sha256="a" * 64), [])
        for text in ("latest", "", "A" * 64, "a" * 63):
            with self.subTest(text):
                self.assertEqual(weak(key_sha256=text), [source + ":publisher key without its SHA-256"])

    def test_the_workflow_candidate_compares_the_key_first(self):
        text = (ROOT / "cicd/github-actions/image-mirror.workflow-candidate.yml").read_text(encoding="utf-8")
        steps = ["the SHA-256 of the publisher key is not recorded", "transparency log not checked, and no Owner decision", '--output "${key_file}" "${key_url}"',
                 "sha256sum --check --status", "the publisher key differs from the recorded one", '--key "${key_file}"']
        places = [text.index(step) for step in steps]
        self.assertEqual(places, sorted(places))
        self.assertNotIn('--key "${key_url}"', text)

    def test_another_digest_or_too_many_images_are_refused(self):
        self.assertEqual(self.found(self.changed(active=OLD)), [NAME + ":the digest or its lock differs from the record"])
        document = copy.deepcopy(TABLE)
        document["rules"]["images_per_group"] = 6
        self.assertEqual(self.found(document), ["secrets:more than 6 images"])

    def test_only_a_reviewed_earlier_generation_stays(self):
        earlier = {"digest": OLD, "tag": "v0.13.0", "children": [CHILD], "until": "2027-03-31"}
        document = self.changed(previous=[earlier], referrers={OLD: {"signature": SIGNATURE, "sbom": None, "provenance": None}})
        self.assertEqual(self.found(document), [])
        self.assertEqual(subject.retained(NAME, document), {OLD: "v0.13.0", CHILD: None, SIGNATURE: None})
        self.assertEqual(subject.retained("unknown", document), {})
        active = TABLE["images"][NAME]["active"]
        for name, change in {"active again": [earlier | {"digest": active}], "twice": [earlier, earlier], "three": [earlier | {"digest": "sha256:" + n * 64} for n in "123"],
                             "no end": [earlier | {"until": "later"}]}.items():
            with self.subTest(name):
                self.assertEqual(self.found(self.changed(previous=change)), [NAME + ":previous generations"])
        stray = self.changed(referrers={CHILD: {"signature": SIGNATURE, "sbom": None, "provenance": None}})
        self.assertEqual(self.found(stray), [NAME + ":referrers"])


if __name__ == "__main__":
    unittest.main()
