"""Positive and negative examples per rule, and the Source of this repository against the catalog."""
import copy
import json
from pathlib import Path
import re
import unittest

import data_contracts as contracts

ROOT = Path(__file__).resolve().parents[2]
RULES = contracts.catalog()
KEY, SECRET = ("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-00000000000%d" % n for n in (2, 4))
EVENT = {"type": "record", "name": "event", "fields": [{"name": "event_id", "type": "string"}, {"name": "amount", "type": "int"}]}


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


def confirmed(**parts):
    rules = copy.deepcopy(RULES)
    for path, value in parts.items():
        section, name = path.split("__")
        rules[section][name] = value
    return rules


class Refusals(unittest.TestCase):
    def refused(self, reason, function, *arguments):
        with self.subTest(reason=reason), self.assertRaisesRegex(contracts.Refused, reason):
            function(*arguments)

    def test_zones(self):
        self.refused("NOT_CONFIRMED", contracts.zones, RULES, "emr", ["cac1-az1", "cac1-az2"])
        rules = confirmed(zones__confirmed={"emr": ["cac1-az1", "cac1-az2"]})
        self.assertEqual(contracts.zones(rules, "emr", ["cac1-az2", "cac1-az1"]), ["cac1-az2", "cac1-az1"])
        self.refused("NOT_SUPPORTED:cac1-az4", contracts.zones, rules, "emr", ["cac1-az1", "cac1-az4"])
        self.refused("TOO_FEW", contracts.zones, rules, "emr", ["cac1-az1"])

    def test_firehose_route(self):
        good = {"kafka_version": "3.9.x.kraft", "instance_type": "kafka.m7g.large", "state": "ACTIVE", "authentication": ["IAM"], "private_connectivity": True}
        contracts.firehose_source(RULES, good)
        for change, reason in (({"kafka_version": "2.6.2"}, "BROKER_VERSION"), ({"instance_type": "kafka.t3.small"}, "BROKER_INSTANCE"), ({"private_connectivity": False}, "NOT_READY"), ({"authentication": ["IAM", "SCRAM"]}, "NOT_READY")):
            self.refused(reason, contracts.firehose_source, RULES, {**good, **change})
        stream = {"topic": "orders", "cluster_arn": "c", "prefix": "a/"}
        self.assertEqual([contracts.stream_change(RULES, stream, {**stream, **change}) for change in ({}, {"prefix": "b/"}, {"topic": "other"})], ["NO_OP", "UPDATE", "REPLACE"])

    def test_cluster_policy_of_the_source(self):
        policy = json.loads(text("infra/modules/msk_cluster/main.tf.json"))["resource"]["aws_msk_cluster_policy"]["firehose_private"]["policy"]
        for part in ('Service = "firehose.amazonaws.com"', 'Action = "kafka:CreateVpcConnection"', '"aws:SourceAccount" = var.scope.account_id'):
            self.assertIn(part, policy)
        good = {"Statement": [{"Effect": "Allow", "Principal": {"Service": "firehose.amazonaws.com"}, "Action": "kafka:CreateVpcConnection", "Resource": "c", "Condition": {"StringEquals": {"aws:SourceAccount": "000000000000"}}}]}
        contracts.cluster_policy(RULES, good, "000000000000", "c")
        for change in ({"Principal": "*"}, {"Action": "kafka:*"}, {"Condition": {}}, {"Resource": "*"}):
            self.refused("CLUSTER_POLICY", contracts.cluster_policy, RULES, {"Statement": [{**good["Statement"][0], **change}]}, "000000000000", "c")

    def test_flink_keeps_its_state(self):
        later = {"kind": "later_start", "restore_type": "RESTORE_FROM_LATEST_SNAPSHOT", "snapshots": 3, "allow_non_restored_state": False}
        self.assertFalse(contracts.flink_start(RULES, later)["FlinkRunConfiguration"]["AllowNonRestoredState"])
        for change, reason in (({"restore_type": "SKIP_RESTORE_FROM_SNAPSHOT"}, "RESTORE_TYPE"), ({"kind": "first_start", "restore_type": "SKIP_RESTORE_FROM_SNAPSHOT"}, "SNAPSHOT_HISTORY"),
                               ({"allow_non_restored_state": True}, "WITHOUT_DECISION"), ({"kind": "roll_back", "restore_type": "RESTORE_FROM_CUSTOM_SNAPSHOT"}, "SNAPSHOT_NAME")):
            self.refused(reason, contracts.flink_start, RULES, {**later, **change})
        self.assertEqual(RULES["flink"]["delivery"], "AT_LEAST_ONCE")

    def test_rows_after_a_restart(self):
        row = {"event_id": "1", "amount": 5}
        self.assertEqual(contracts.without_duplicates(RULES, [row, {"event_id": "2"}, dict(row)]), [row, {"event_id": "2"}])
        self.refused("OTHER_CONTENT", contracts.without_duplicates, RULES, [row, {**row, "amount": 6}])
        self.refused("MISSING", contracts.without_duplicates, RULES, [{"amount": 5}])

    def test_schema_changes(self):
        def changed(*rows):
            return {**EVENT, "fields": list(rows)}
        first, second = EVENT["fields"]
        optional = {"name": "note", "type": ["null", "string"], "default": None}
        for mode in ("BACKWARD", "FORWARD", "FULL", "FULL_ALL"):
            contracts.schema_change(mode, EVENT, changed(first, second, optional))
        contracts.schema_change("BACKWARD", EVENT, changed(first, {"name": "amount", "type": "long"}))
        self.refused("TYPE_CHANGED:amount", contracts.schema_change, "FULL", EVENT, changed(first, {"name": "amount", "type": "long"}))
        self.refused("WITHOUT_DEFAULT:note", contracts.schema_change, "BACKWARD", EVENT, changed(first, second, {"name": "note", "type": "string"}))
        self.refused("WITHOUT_DEFAULT:amount", contracts.schema_change, "FORWARD", EVENT, changed(first))
        self.refused("MALFORMED", contracts.schema_change, "BACKWARD", EVENT, {"type": "record"})
        self.refused("COMPATIBILITY_MODE", contracts.schema_change, "NONE", EVENT, EVENT)

    def test_records_fit_their_topic(self):
        header = bytes([3, 0]) + bytes(range(16))
        self.assertEqual(contracts.record(RULES, "registry", "flink", header + b"x"), bytes(range(16)).hex())
        self.assertEqual(contracts.record(RULES, "plain_json", "firehose", b'{"event_id": "1"}'), {"event_id": "1"})
        self.refused("CANNOT_DECODE:firehose", contracts.record, RULES, "registry", "firehose", header + b"x")
        self.refused("REGISTRY_HEADER", contracts.record, RULES, "registry", "flink", b'{"event_id": "1"}' * 2)
        for payload in (b"{", b"[1]", b"\xff"):
            self.refused("NOT_JSON", contracts.record, RULES, "plain_json", "firehose", payload)

    def test_stream_roles(self):
        contracts.stream_role([{"Action": ["kafka-cluster:ReadData", "glue:GetSchemaVersion"]}, {"Action": "kafka-cluster:Connect"}])
        for action, reason in (("kafka-cluster:WriteDataIdempotently*", "WILDCARD"), ("kafka-cluster:AlterTransactionalId", "TRANSACTION"), ("glue:RegisterSchemaVersion", "REGISTRY_WRITE"),
                               ("GLUE:registerschemaversion", "REGISTRY_WRITE"), ("*", "WILDCARD"), ("glue:?egisterSchemaVersion", "WILDCARD")):
            for form in ([action], action):
                self.refused(reason, contracts.stream_role, [{"Action": form}])
        self.refused("STATEMENT_FORM", contracts.stream_role, [{"NotAction": ["glue:GetSchemaVersion"]}])

    def test_spark_application(self):
        good = {"releaseLabel": "emr-spark-8.2.0", "autoStartConfiguration": {"enabled": False}, "autoStopConfiguration": {"enabled": True}, "maximumCapacity": {"cpu": "4 vCPU"}, "networkConfiguration": {"subnetIds": ["s"]}}
        contracts.spark_application(RULES, good)
        for change, reason in (({"releaseLabel": "emr-7.14.0"}, "RELEASE"), ({"imageConfiguration": {"imageUri": "x"}}, "CUSTOM_IMAGE"), ({"maximumCapacity": None}, "CAPACITY"), ({"networkConfiguration": {}}, "PRIVATE")):
            self.refused(reason, contracts.spark_application, RULES, {**good, **change})
        self.assertIn('regex("^emr-(spark-)?[0-9]', text("infra/services/prod/ca-central-1/data-warehouse/warehouse-processing-boundary.tf"))

    def test_warehouse_caller(self):
        def rights(key, service):
            via = {"StringEquals": {"kms:ViaService": f"{service}.ca-central-1.amazonaws.com"}}
            return [{"Effect": "Allow", "Action": ["kms:DescribeKey"], "Resource": [key]},
                    {"Effect": "Allow", "Action": ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"], "Resource": [key], "Condition": via},
                    {"Effect": "Allow", "Action": ["kms:CreateGrant"], "Resource": [key], "Condition": {**via, "Bool": {"kms:GrantIsForAWSResource": "true"}}}]
        keys, good = {"data": KEY, "security": SECRET}, rights(KEY, "redshift-serverless") + rights(SECRET, "secretsmanager")
        contracts.warehouse_caller(RULES, good, "ca-central-1", keys)
        self.refused("ACTIONS:admin_secret_key", contracts.warehouse_caller, RULES, good[:3], "ca-central-1", keys)
        self.refused("SERVICE:namespace_key", contracts.warehouse_caller, RULES, rights(KEY, "s3") + good[3:], "ca-central-1", keys)
        self.refused("GRANT:namespace_key", contracts.warehouse_caller, RULES, [*good[:2], {**good[1], "Action": ["kms:CreateGrant"]}, *good[3:]], "ca-central-1", keys)
        # One value or a list, any letter case, one statement for both keys, and rights that do not touch the keys.
        for extra in ([], [{"Effect": "Allow", "Action": "redshift-serverless:CreateNamespace", "Resource": "*"}],
                      [{"Effect": "Deny", "Action": "kms:ScheduleKeyDeletion", "Resource": "*"}]):
            contracts.warehouse_caller(RULES, [{"Effect": "Allow", "Action": "KMS:DescribeKey", "Resource": [KEY, SECRET]}, *good[1:3], *good[4:], *extra], "ca-central-1", keys)
        for row, reason in (({"Effect": "Allow", "Action": "kms:*", "Resource": "*"}, "ACTIONS"), ({"Effect": "Allow", "Action": "*", "Resource": [KEY]}, "ACTIONS"),
                            ({"Effect": "Allow", "Action": ["kms:ScheduleKeyDeletion"], "Resource": [KEY, SECRET]}, "ACTIONS"),
                            ({"Effect": "Allow", "Action": ["kms:DescribeKey"], "Resource": "arn:aws:kms:*:000000000000:key/*"}, "RESOURCE"),
                            ({**good[1], "Resource": [KEY, SECRET], "Condition": {}}, "SERVICE"), ({"Effect": "Deny", "Action": "kms:Decrypt", "Resource": "*"}, "ACTIONS"),
                            ({"Action": ["kms:DescribeKey"], "Resource": [KEY]}, "ACTIONS"), ({"Effect": "Allow", "NotAction": ["s3:*"], "Resource": "*"}, "STATEMENT_FORM")):
            self.refused(reason, contracts.warehouse_caller, RULES, [*good, row], "ca-central-1", keys)
        self.refused("ACTIONS:namespace_key", contracts.warehouse_caller, RULES, [{**row, "Effect": "Deny"} for row in good], "ca-central-1", keys)

    def test_search_restore(self):
        good = {"indexes": ["orders"], "rename_pattern": "(.+)", "rename_replacement": r"restored-\1", "include_global_state": False, "include_aliases": False}
        self.assertEqual(contracts.search_restore(good, ["orders"]), ["restored-orders"])
        for change, reason in (({"rename_replacement": r"\1"}, "OVER_EXISTING"), ({"indexes": ["*"]}, "SELECTION"), ({"indexes": [".opendistro_security"]}, "SELECTION"), ({"include_global_state": True}, "GLOBAL_STATE")):
            self.refused(reason, contracts.search_restore, {**good, **change}, ["orders"])

    def test_workflow_network(self):
        self.refused("ENDPOINT_MISSING:glue", contracts.workflow_network, RULES, ["kms", "logs", "monitoring", "sqs"], ["quality"])
        self.refused("CONSTRAINTS_NOT_CONFIRMED", contracts.workflow_network, RULES, ["kms", "logs", "monitoring", "sqs", "glue"], ["quality"])
        contracts.workflow_network(confirmed(mwaa__constraints="reviewed"), ["kms", "logs", "monitoring", "sqs"], [])


class SourceTests(unittest.TestCase):
    def test_same_endpoints_in_terraform(self):
        found = re.search(r'mwaa = \[([^\]]*)\]', text("infra/services/prod/ca-central-1/data-warehouse/workflow-access.tf"))
        self.assertEqual(re.findall(r'"([a-z-]+)"', found[1]), RULES["mwaa"]["required_endpoints"])

    def test_workflow_role_uses_the_key_of_its_environment(self):
        source = text("infra/services/prod/ca-central-1/access/service-permissions.tf")
        block = source[source.index('Sid       = "CeleryKey"'):][:500]
        self.assertIn("Resource  = [local.service_data_key]", block)
        self.assertEqual(re.findall(r'"([a-z0-9]+)\.\$\{var\.scope\.region\}', block), sorted(RULES["mwaa"]["key_services"]))

    def test_no_terraform_notification_on_the_bucket_of_the_integration(self):
        """Redshift is the only writer of the notification of data-raw."""
        writers = []
        for path in sorted((ROOT / "infra/services/prod").rglob("*.tf")) + sorted((ROOT / "infra/modules").rglob("*.tf")):
            for block in re.findall(r'resource "aws_s3_bucket_notification" "[^"]+" \{(.*?)\n\}', path.read_text(encoding="utf-8"), re.S):
                if RULES["s3_event_integration"]["bucket"] in block:
                    writers.append(str(path))
        self.assertEqual(writers, [])
        storage = (ROOT / "infra/services/prod/ca-central-1/storage/main.tf").read_text(encoding="utf-8")
        (bucket,) = re.findall(r"\n    data-raw = \{(.*?)\n    \}", storage, re.S)
        self.assertNotRegex(bucket, r"eventbridge +=")

    def test_open_facts_stay_open_here(self):
        """A confirmation is an own reviewed change with its evidence, so this list must change with it."""
        self.assertTrue(all(value is None for value in RULES["zones"]["confirmed"].values()))
        self.assertIsNone(RULES["schemas"]["serializer"]["version"])
        self.assertIsNone(RULES["mwaa"]["constraints"])


if __name__ == "__main__":
    unittest.main()
