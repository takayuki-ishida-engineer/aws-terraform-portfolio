"""Offline tests of the encryption table: the committed Source agrees, and a weaker or destructive change is refused."""
import copy
from pathlib import Path
import unittest

import encryption as subject

ROOT = Path(__file__).resolve().parents[2]
KEY = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
QUEUE = 'resource "aws_sqs_queue" "this" {\n  name              = "x"\n  kms_master_key_id = var.key\n}\n'
PATH = "infra/modules/sample/main.tf"


def table(**changes):
    rows = {"aws_sqs_queue": {"settings": ["kms_master_key_id"], "domain": "ops", "without": "SSE-SQS", "change": "in_place"}}
    return {"schema": "encryption-matrix-v1", "status": "x", "about": "x", "domains": dict.fromkeys(subject.DOMAINS, "x"),
            "types": rows, "without_key": {}, "kept": {}} | changes


def plan(kind, before, after, actions=("update",), unknown=None):
    return {"resource_changes": [{"address": kind + ".x", "mode": "managed", "type": kind, "change": {
        "actions": list(actions), "before": before, "after": after, "after_unknown": unknown or {}}}]}


class EncryptionTests(unittest.TestCase):
    def reasons(self, document):
        return [reason for _, reason in subject.plan_problems(document, subject.load(ROOT))]

    def test_committed_source_agrees_with_the_table(self):
        self.assertEqual(subject.check(ROOT), [])

    def test_every_storage_resource_names_its_key(self):
        self.assertEqual(subject.source_problems({PATH: QUEUE}, table()), [])
        place = PATH + "#aws_sqs_queue.this"
        plain = QUEUE.replace("  kms_master_key_id = var.key\n", "")
        self.assertEqual(subject.source_problems({PATH: plain}, table()), [(place, "no key setting: kms_master_key_id")])
        self.assertEqual(subject.source_problems({PATH: plain}, table(without_key={place: "reviewed"})), [])
        self.assertEqual(subject.source_problems({PATH: QUEUE}, table(without_key={place: "stale"})), [(place, "exception without a use")])
        other = QUEUE + 'resource "aws_new_store" "this" {\n  kms_key_arn = var.key\n}\n'
        self.assertEqual(subject.source_problems({PATH: other}, table()),
                         [(PATH + "#aws_new_store.this", "type is missing in the encryption table")])

    def test_table_is_typed(self):
        self.assertEqual(subject.table_problems(table()), [])
        for name, change in {"change": "sometimes", "domain": "other", "settings": [], "without": " "}.items():
            broken = copy.deepcopy(table())
            broken["types"]["aws_sqs_queue"][name] = change
            with self.subTest(name):
                self.assertEqual(len(subject.table_problems(broken)), 1)

    def test_plan_keeps_keys_and_stored_data(self):
        database = {"storage_encrypted": True, "kms_key_id": KEY}
        self.assertEqual(self.reasons(plan("aws_rds_cluster", None, database, ("create",))), [])
        self.assertEqual(self.reasons(plan("aws_rds_cluster", database, database)), [])
        self.assertEqual(self.reasons(plan("aws_sqs_queue", {"kms_master_key_id": None}, {"kms_master_key_id": KEY})), [])
        cases = {
            "replaced": (plan("aws_rds_cluster", database, database, ("delete", "create")), "stored data would be replaced or deleted"),
            "key removed": (plan("aws_sqs_queue", {"kms_master_key_id": KEY}, {"kms_master_key_id": None}), "the encryption setting becomes weaker"),
            "log group": (plan("aws_cloudwatch_log_group", {"kms_key_id": KEY}, {"kms_key_id": ""}), "the encryption setting becomes weaker"),
            "bucket": (plan("aws_s3_bucket_server_side_encryption_configuration",
                            {"rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms", "kms_master_key_id": KEY}]}]},
                            {"rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "AES256", "kms_master_key_id": None}]}]}),
                       "the encryption setting becomes weaker"),
            "bucket without its key": (plan("aws_s3_bucket_server_side_encryption_configuration",
                                            {"rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms", "kms_master_key_id": KEY}]}]},
                                            {"rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms", "kms_master_key_id": ""}]}]}),
                                       "the encryption setting becomes weaker"),
            "cluster": (plan("aws_eks_cluster", {"encryption_config": [{"provider": [{"key_arn": KEY}]}]}, {"encryption_config": []}),
                        "the encryption setting becomes weaker"),
            "second key": (plan("aws_eks_cluster", {"encryption_config": [{"provider": [{"key_arn": KEY}]}]},
                                {"encryption_config": [{"provider": [{"key_arn": KEY[:-1] + "2"}]}]}), "a key change needs a migration"),
            "repository": (plan("aws_ecr_repository", {"encryption_configuration": [{"encryption_type": "AES256", "kms_key": None}]},
                                {"encryption_configuration": [{"encryption_type": "KMS", "kms_key": KEY}]}, ("delete", "create")),
                           "stored data would be replaced or deleted"),
        }
        for name, (document, reason) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.reasons(document), [reason])

    def test_legacy_repositories_never_get_a_key(self):
        text = (ROOT / "infra/services/prod/ca-central-1/registry/main.tf").read_text(encoding="utf-8")
        legacy = text.split('module "repositories" {', 1)[1].split("\n}\n", 1)[0]
        self.assertNotIn("kms_key_arn", legacy)
        self.assertIn('kms_key_arn    = var.registry_key_ref.keys["data"].key_arn', text)


if __name__ == "__main__":
    unittest.main()
