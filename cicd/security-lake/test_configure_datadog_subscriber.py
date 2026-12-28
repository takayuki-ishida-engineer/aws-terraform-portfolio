"""Offline tests for configure_datadog_subscriber.py (Batch 12A SA05 section 6; written, not run).

Run: python3 -I -m unittest discover -s cicd/security-lake -p 'test_*.py'

Only explicit boundaries are fake: recording spies for the host, context and SDK
clients (a closed gate must leave them untouched), the boto3 import boundary (which
must not be used), stdout and stderr. Expected values are independent literals from
the D-fixture. All values are fictional; nothing here claims real IAM, PassRole or S3
read access. Trace IDs (DD-xx) refer to Batch 12A SA05 section 6.

Held, not implemented as a positive case:
- DD-05 (Stage.test_exact_scoped_session_and_paging), DD-06
  (Stage.test_single_subscriber_create) and DD-07
  (Stage.test_notification_not_ingestion_receipt): the success paths are behind the
  closed gate and the trusted host. type(_Stage) and boto3.Session are not forged.
"""
import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import configure_datadog_subscriber as dd  # noqa: E402

UID = "10000000-0000-4000-8000-000000000001"
OTHER_UID = "10000000-0000-4000-8000-000000000002"
SECRET_ARN = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:fixture-Ab1234"
NOTIFY_ROLE = "arn:aws:iam::111111111111:role/notify"
RULE_ARN = "arn:aws:events:ca-central-1:111111111111:rule/test"
DESTINATION_ARN = "arn:aws:events:ca-central-1:111111111111:api-destination/fixture-dd/0001"
CONNECTION_ARN = "arn:aws:events:ca-central-1:111111111111:connection/fixture-dd/0002"
CONNECTION_SECRET = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:events!connection/fixture-dd-Cd5678"
SOURCES = [{"awsLogSource": {"sourceName": "CLOUD_TRAIL_MGMT", "sourceVersion": "2.0"}},
           {"awsLogSource": {"sourceName": "VPC_FLOW", "sourceVersion": "2.0"}}]


def fixture(owned=None):
    return {
        "schema": "security-lake-datadog-subscriber/v1",
        "scope": {"project": "demo", "environment": "dev", "partition": "aws",
                  "account_id": "111111111111", "region": "ca-central-1"},
        "site": "US1",
        "source_names": ["VPC_FLOW", "CLOUD_TRAIL_MGMT"],
        "bucket_arn": "arn:aws:s3:::aws-security-data-lake-fixture",
        "subscriber_principal": "222222222222",
        "external_id": "fixture-binding",
        "notification_role_arn": NOTIFY_ROLE,
        "api_key_secret_arn": SECRET_ARN,
        "owned_subscriber_id": owned,
    }


def subscriber_item():
    return {
        "subscriberId": UID,
        "subscriberArn": "arn:aws:securitylake:ca-central-1:111111111111:subscriber/" + UID,
        "subscriberName": "demo-dev-datadog",
        "subscriberIdentity": {"principal": "222222222222", "externalId": "fixture-binding"},
        "accessTypes": ["S3"],
        "sources": copy.deepcopy(SOURCES),
        "s3BucketArn": "arn:aws:s3:::aws-security-data-lake-fixture",
        "roleArn": "arn:aws:iam::111111111111:role/subscriber",
    }


def route():
    return {
        "rule": {"Arn": RULE_ARN, "State": "ENABLED", "ManagedBy": "fixture",
                 "EventPattern": '{"source": ["aws.securitylake"], "detail-type": ["Object Created"]}'},
        "rule_arn": RULE_ARN,
        "pattern": {"source": ["aws.securitylake"], "detail-type": ["Object Created"]},
        "target_pages": [{"Targets": [{"Arn": DESTINATION_ARN, "RoleArn": NOTIFY_ROLE}]}],
        "destination": {"ApiDestinationArn": DESTINATION_ARN,
                        "InvocationEndpoint": "https://api.datadoghq.com/api/intake/aws/securitylake",
                        "HttpMethod": "POST", "ApiDestinationState": "ACTIVE", "ConnectionArn": CONNECTION_ARN},
        "connection": {"ConnectionArn": CONNECTION_ARN, "ConnectionState": "AUTHORIZED",
                       "AuthorizationType": "API_KEY",
                       "AuthParameters": {"ApiKeyAuthParameters": {"ApiKeyName": "DD-API-KEY"}},
                       "SecretArn": CONNECTION_SECRET},
        "secret_metadata": {"ARN": CONNECTION_SECRET,
                            "VersionIdsToStages": {"v2": ["AWSCURRENT"], "v1": ["AWSPREVIOUS"]}},
    }


class Spy:
    """Records any use; a closed gate must leave it untouched."""

    def __init__(self, log):
        self._log = log

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        self._log.append(name)
        return lambda *a, **k: self._log.append((name, a, k))


class Forbidden:
    def __init__(self, log):
        self._log = log

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        self._log.append("boto3." + name)
        raise AssertionError("boto3 must not be used")


class Isolated(unittest.TestCase):
    def setUp(self):
        self.used = []
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.addCleanup(lambda: self.assertEqual(self.used, []))
        stack.enter_context(mock.patch.dict(sys.modules, {"boto3": Forbidden(self.used),
                                                          "botocore": Forbidden(self.used)}))


class Config(Isolated):
    # DD-01: offline preview, the two separate stages and the subscriber request.
    def test_preview_and_stage_list(self):
        cfg = fixture()
        self.assertEqual(dd.validate(cfg), [])
        self.assertEqual(dd.preview(cfg), {"status": "OFFLINE_PREVIEW", "missing": [],
                                           "stages": ["create-subscriber", "create-notification"],
                                           "site": "US1", "source_names": ["CLOUD_TRAIL_MGMT", "VPC_FLOW"]})
        example = dd.decode(dd.EXAMPLE.read_bytes())
        self.assertEqual(dd.preview(example), {
            "status": "EXTERNAL_INPUT_REQUIRED",
            "missing": ["site", "bucket_arn", "subscriber_principal", "external_id",
                        "notification_role_arn", "api_key_secret_arn"],
            "stages": ["create-subscriber", "create-notification"], "site": None,
            "source_names": ["CLOUD_TRAIL_MGMT"]})
        request = dd.subscriber_request(cfg)
        self.assertEqual(request, {
            "accessTypes": ["S3"],
            "sources": SOURCES,
            "subscriberIdentity": {"principal": "222222222222", "externalId": "fixture-binding"},
            "subscriberName": "demo-dev-datadog",
            "subscriberDescription": "Dedicated Datadog Cloud SIEM subscriber",
            "tags": [{"key": "project", "value": "demo"}, {"key": "env", "value": "dev"},
                     {"key": "managed", "value": "external-security-lake-writer"}],
        })
        self.assertNotIn(SECRET_ARN, json.dumps(request))

        def changed(change):
            value = fixture()
            change(value)
            return value

        mutations = {
            "no_cloudtrail": changed(lambda c: c.update(source_names=["VPC_FLOW"])),
            "duplicate_source": changed(lambda c: c.update(source_names=["CLOUD_TRAIL_MGMT", "CLOUD_TRAIL_MGMT"])),
            "other_region": changed(lambda c: c["scope"].update(region="us-east-1")),
            "zero_principal": changed(lambda c: c.update(subscriber_principal="000000000000")),
            "site": changed(lambda c: c.update(site="US9")),
            "role_other_account": changed(lambda c: c.update(notification_role_arn="arn:aws:iam::333333333333:role/notify")),
            "scheme_in_value": changed(lambda c: c.update(external_id="https://fixture-binding")),
        }
        for name, value in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(dd.Refused):
                dd.validate(value)
        for raw in (b'{"a": 1, "a": 2}', b" " * (64 * 1024 + 1)):
            with self.subTest(raw=raw[:16]), self.assertRaises(dd.Refused):
                dd.decode(raw)


class Inventory(Isolated):
    # DD-02: source pairs, identity and exact subscriber comparison against the owned uid.
    def test_subscriber_and_source_pairs(self):
        cfg = fixture(UID)
        self.assertEqual(dd.source_pairs(copy.deepcopy(SOURCES)),
                         {("CLOUD_TRAIL_MGMT", "2.0"), ("VPC_FLOW", "2.0")})
        self.assertEqual(dd.check_identity(subscriber_item(), cfg["scope"]), UID)
        self.assertEqual(dd.compare_subscriber(subscriber_item(), cfg), UID)
        response = {"ResponseMetadata": {"HTTPStatusCode": 200}}
        self.assertIs(dd.accepted(response), response)

        def changed(change):
            item = subscriber_item()
            change(item)
            return item

        mutations = {
            "source_version": changed(lambda i: i["sources"][1]["awsLogSource"].update(sourceVersion="1.0")),
            "arn_account": changed(lambda i: i.update(
                subscriberArn="arn:aws:securitylake:ca-central-1:999999999999:subscriber/" + UID)),
            "bucket": changed(lambda i: i.update(s3BucketArn="arn:aws:s3:::aws-security-data-lake-other")),
            "role_other_account": changed(lambda i: i.update(roleArn="arn:aws:iam::999999999999:role/subscriber")),
            "duplicate_pair": changed(lambda i: i["sources"].append(copy.deepcopy(SOURCES[0]))),
        }
        for name, item in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(dd.Refused):
                dd.compare_subscriber(item, cfg)
        with self.assertRaises(dd.Refused):
            dd.compare_subscriber(subscriber_item(), fixture(OTHER_UID))
        with self.assertRaises(dd.Refused):
            dd.accepted({"ResponseMetadata": {"HTTPStatusCode": 202}})


class Guard(Isolated):
    # DD-03: every SDK-touching entry stops at its first gate; plan works offline.
    def test_no_sdk_before_authorization(self):
        log = []
        host, context, lake, secrets = Spy(log), Spy(log), Spy(log), Spy(log)
        for stage in dd.STAGES:
            cfg = fixture(UID if stage == "create-notification" else None)
            entries = {
                "trusted_context": lambda: dd.trusted_context(stage, cfg, host=host),
                "clients": lambda: dd.clients(stage, cfg, context=context),
                "inspect_subscribers": lambda: dd.inspect_subscribers(lake, cfg, context=context),
                "create_subscriber": lambda: dd.create_subscriber(lake, cfg, context=context),
                "read_key": lambda: dd.read_key(secrets, cfg, context=context),
                "create_notification": lambda: dd.create_notification(lake, secrets, cfg, context=context),
            }
            for name, call in entries.items():
                with self.subTest(stage=stage, entry=name), self.assertRaises(dd.Refused):
                    call()
        self.assertEqual(log, [])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(dd.main(["plan"]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "EXTERNAL_INPUT_REQUIRED")
        for stage in dd.STAGES:
            err = io.StringIO()
            with self.subTest(stage=stage), contextlib.redirect_stderr(err):
                self.assertEqual(dd.main([stage]), 2)
            self.assertEqual(err.getvalue(), "BLOCKED\n")


class Binding(Isolated):
    # DD-04: pure join of independently read rule, targets, destination, connection and secret metadata.
    def test_independent_target_join(self):
        cfg = fixture(UID)
        self.assertEqual(dd._compare_notification_route(cfg, **route()),
                         {"status": "NOTIFICATION_CREATED_UNVERIFIED"})
        paged = route()
        paged["target_pages"] = [{"Targets": [], "NextToken": "t1"},
                                 {"Targets": [{"Arn": DESTINATION_ARN, "RoleArn": NOTIFY_ROLE}]}]
        self.assertEqual(dd._compare_notification_route(cfg, **paged),
                         {"status": "NOTIFICATION_CREATED_UNVERIFIED"})

        def changed(change):
            value = route()
            change(value)
            return value

        target = {"Arn": DESTINATION_ARN, "RoleArn": NOTIFY_ROLE}
        mutations = {
            "last_token": changed(lambda r: r["target_pages"][-1].update(NextToken="t9")),
            "repeated_token": changed(lambda r: r.update(target_pages=[
                {"Targets": [], "NextToken": "t1"}, {"Targets": [], "NextToken": "t1"}, {"Targets": [target]}])),
            "extra_target": changed(lambda r: r["target_pages"][0]["Targets"].append(
                {"Arn": DESTINATION_ARN.replace("0001", "0003"), "RoleArn": NOTIFY_ROLE})),
            "target_role": changed(lambda r: r["target_pages"][0]["Targets"][0].update(
                RoleArn="arn:aws:iam::111111111111:role/other")),
            "secret_is_api_key_secret": changed(lambda r: (r["connection"].update(SecretArn=SECRET_ARN),
                                                           r["secret_metadata"].update(ARN=SECRET_ARN))),
            "two_current_versions": changed(lambda r: r["secret_metadata"]["VersionIdsToStages"].update(
                v1=["AWSCURRENT"])),
        }
        for name, value in mutations.items():
            with self.subTest(mutation=name), self.assertRaises(dd.Refused):
                dd._compare_notification_route(cfg, **value)
        eu = dict(fixture(UID), site="EU")
        with self.assertRaises(dd.Refused):
            dd._compare_notification_route(eu, **route())


if __name__ == "__main__":
    unittest.main()
