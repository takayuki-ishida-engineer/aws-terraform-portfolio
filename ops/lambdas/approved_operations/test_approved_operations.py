"""The committed workflows, functions, documents and role policies together, with an account in memory. No AWS call.

Every fake call is judged by the committed role policy (infra/modules/approved_operations/policies), and the workflow runs
in the offline runner cicd/contracts/asl.py. The result shows how the parts fit. It is no proof of an AWS decision.
"""
import base64
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cicd/contracts"))
import asl  # noqa: E402
import iam_policy  # noqa: E402

import claim  # noqa: E402
import key_retirement  # noqa: E402
import policy  # noqa: E402
import prepare  # noqa: E402
import redrive  # noqa: E402
import verify  # noqa: E402

ACCOUNT, REGION, PREFIX = "000000000000", "ca-central-1", "project-prod"
START = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)
FIRST, SECOND = "AROAEXAMPLERESPONDER:person-1", "AROAEXAMPLERESPONDER:person-2"
MODULE, CATALOG = ROOT / "infra/modules/approved_operations", ROOT / "infra/catalog/runbooks.json"
BOOK, FUNCTION = policy.catalog(CATALOG), PREFIX + "-lambda-api"


def arn(service, name):
    return f"arn:aws:{service}:{REGION}:{ACCOUNT}:{name}"


DEAD, SOURCE = arn("sqs", PREFIX + "-sqs-orders-dlq"), arn("sqs", PREFIX + "-sqs-orders")
VALUES = {
    "origin_target": "origin.invalid",
    "account": ACCOUNT, "region": REGION, "project": "project", "environment": "prod", "prefix": PREFIX, "request_table": arn("dynamodb", f"table/{PREFIX}-ddb-response"),
    "record_table": arn("dynamodb", "table/ops-operations"), "lock_table": arn("dynamodb", "table/ops-idempotency"),
    "findings_table": arn("dynamodb", "table/ops-findings"), "findings_name": "ops-findings", "analysis_table": arn("dynamodb", "table/ops-analysis"),
    "analysis_name": "ops-analysis", "exported_tables": [arn("dynamodb", "table/ops-operations")], "export_arns": [arn("dynamodb", "table/ops-operations/export/*")],
    "topic": arn("sns", PREFIX + "-sns-operations"), "operations_key": arn("kms", "key/ops"), "evidence_key": arn("kms", "key/security"),
    "evidence_bucket": PREFIX + "-s3-evidence", "export_bucket": PREFIX + "-s3-ops-exports", "analyzer": arn("access-analyzer", "analyzer/unused"),
    "bus": arn("events", f"event-bus/{PREFIX}-eventbus-ops"), "archive": arn("events", f"archive/{PREFIX}-eventbus-ops"),
    **{name + "_machine": arn("states", f"stateMachine:{PREFIX}-sfn-{name}") for name in ("operations", "intake", "report", "export")}, "scheduled_machines": [arn("states", f"stateMachine:{PREFIX}-sfn-record-export")],
    "failure_queue": arn("sqs", PREFIX + "-sqs-ops-failed-starts"), "queue_keys": [arn("kms", "key/ops")],
    "workflow_functions": [arn("lambda", f"function:{PREFIX}-lambda-{name}") for name in ("ops-claim", "ops-verify", "ops-redrive")],
    "document_arns": [arn("ssm", f"document/{PREFIX}-ssm-lambda-rollback"), arn("ssm", "automation-execution/*")],
    "document_roles": [f"arn:aws:iam::{ACCOUNT}:role/{PREFIX}-role-sec-run-lambda-rollback"], "dead_letter_queues": [DEAD], "source_queues": [SOURCE],
    "rollback_functions": [arn("lambda", "function:" + FUNCTION), arn("lambda", f"function:{FUNCTION}:*")],
    "database_cluster": arn("rds", "cluster:project-prod-aurora"), "database_subnet_group": "database", "database_key": arn("kms", "key/data"),
    "claim_function": PREFIX + "-lambda-ops-claim", "verify_function": PREFIX + "-lambda-ops-verify", "function_prefix": PREFIX + "-lambda-",
    "table_arn_prefix": arn("dynamodb", "table/"), "export_key": arn("kms", "key/security"),
}
POLICIES = {name: rows for part in ("functions", "services", "documents")
            for name, rows in iam_policy.render((MODULE / f"policies/{part}.json.tftpl").read_text(encoding="utf-8"), VALUES).items()}
MACHINES = {name: asl.render((ROOT / f"ops/state-machines/{name}.asl.json.tftpl").read_text(encoding="utf-8"), VALUES)
            for name in ("approved-operation", "signal-intake", "unused-access-report", "record-export")}
ENVIRONMENT = {
    "SCOPE": f"{ACCOUNT}/{REGION}/project/prod", "REQUEST_TABLE": PREFIX + "-ddb-response", "RECORD_TABLE": "ops-operations", "LOCK_TABLE": "ops-idempotency",
    "APPLICATION": "app", "ENVIRONMENT_NAME": "env", "PROFILE": "profile", "TOPIC": VALUES["topic"], "CATALOG_PATH": str(CATALOG),
    "CATALOG_SHA256": hashlib.sha256(CATALOG.read_bytes()).hexdigest(), "APPROVER_ROLE_IDS": '["AROAEXAMPLERESPONDER"]', "DECISIONS": "{}",
    "TARGETS": json.dumps({"RB-07": ["orders"], "RB-14": [FUNCTION], "EXPOSURE-CLOSURE": ["*"]}),
    "DOCUMENTS": json.dumps({"RB-14": {"name": PREFIX + "-ssm-lambda-rollback", "version": "3", "target_parameter": "FunctionName"}}),
}
BASELINE = {"schema": "operations-policy-v1", "version": "2027-01-01.1", "max_level": 3, "approval_seconds": 300, "circuit": {"failures": 2, "window_seconds": 3600},
            "runbooks": {"RB-07": {"enabled": True, "max_items": 100}, "RB-14": {"enabled": True}}}


class AwsError(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.response = {"Error": {"Code": name}}


class Account:
    """State in memory. `fail` maps an API action to an error code, `before_write` runs once inside the next transaction."""

    def __init__(self):
        self.items, self.objects, self.notes, self.calls, self.fail, self.before_write = {}, {}, [], [], {}, None
        self.policy, self.alias, self.automation = copy.deepcopy(BASELINE), "13", ["InProgress", "Success"]
        self.queues = {"dead": [], "source": []}

    def clients(self, role):
        return {name: Client(self, role, name) for name in ("dynamodb", "appconfigdata", "sns", "s3", "sqs", "lambda", "ec2", "rds", "events", "autoscaling")}


class Client:
    def __init__(self, account, role, service):
        self.a, self.role, self.service = account, role, service

    def ask(self, action, resource="*", **context):
        self.a.calls.append(action)
        if action in self.a.fail:
            raise AwsError(self.a.fail[action])
        if iam_policy.decide(POLICIES[self.role], action, resource, **context) != "allow":
            raise AwsError("AccessDenied")

    # DynamoDB
    def key(self, table, row):
        return table, row["PK"]["S"], row.get("SK", {}).get("S")

    def get_item(self, TableName, Key, ConsistentRead):
        assert ConsistentRead is True
        self.ask("dynamodb:GetItem", arn("dynamodb", "table/" + TableName), dynamodb__LeadingKeys=[Key["PK"]["S"]])
        row = self.a.items.get(self.key(TableName, Key))
        return {"Item": copy.deepcopy(row)} if row else {}

    def transact_write_items(self, TransactItems):
        if self.a.before_write:
            change, self.a.before_write = self.a.before_write, None
            change()
        names = [self.key(row["TableName"], row.get("Item") or row["Key"]) for entry in TransactItems for row in entry.values()]
        assert len(set(names)) == len(names) <= 100, "one item twice in a transaction"
        for (kind, row), in (tuple(entry.items()) for entry in TransactItems):
            place, held = self.key(row["TableName"], row.get("Item") or row["Key"]), None
            self.ask("dynamodb:PutItem" if kind == "Put" else "dynamodb:ConditionCheckItem", arn("dynamodb", "table/" + place[0]), dynamodb__LeadingKeys=[place[1]])
            held = self.a.items.get(place)
            fits = held is None if row["ConditionExpression"] == "attribute_not_exists(PK)" else held is not None and held["version"] == row["ExpressionAttributeValues"][":v"]
            if not fits:
                raise AwsError("TransactionCanceledException")
        for entry in TransactItems:
            if "Put" in entry:
                self.a.items[self.key(entry["Put"]["TableName"], entry["Put"]["Item"])] = copy.deepcopy(entry["Put"]["Item"])

    # AppConfig, SNS, S3
    def start_configuration_session(self, **arguments):
        self.ask("appconfig:StartConfigurationSession", arn("appconfig", "application/app/environment/env/configuration/profile"))
        return {"InitialConfigurationToken": "token"}

    def get_latest_configuration(self, ConfigurationToken):
        self.ask("appconfig:GetLatestConfiguration", arn("appconfig", "application/app/environment/env/configuration/profile"))
        self.ask("kms:Decrypt", VALUES["operations_key"],
                 **{"kms:EncryptionContext:aws:appconfig:deployment:arn": arn("appconfig", "application/app/environment/env/deployment/1")})
        return {"Configuration": io.BytesIO(json.dumps(self.a.policy).encode())}

    def publish(self, TopicArn, Subject, Message):
        self.ask("sns:Publish", TopicArn)
        self.a.notes.append(Message)

    def put_object(self, Bucket, Key, Body, ContentType, IfNoneMatch):
        self.ask("s3:PutObject", f"arn:aws:s3:::{Bucket}/{Key}", **{"s3__if-none-match": IfNoneMatch})
        if Key in self.a.objects:
            raise AwsError("PreconditionFailed")
        self.a.objects[Key] = Body
        return {"VersionId": "v1"}

    # targets
    def get_alias(self, FunctionName, Name):
        self.ask("lambda:GetAlias", arn("lambda", "function:" + FunctionName))
        return {"FunctionVersion": self.a.alias}

    def receive_message(self, QueueUrl, MaxNumberOfMessages, **options):
        self.ask("sqs:ReceiveMessage", DEAD)
        rows = [m for m in self.a.queues["dead"] if not m.get("hidden")][:MaxNumberOfMessages]
        for row in rows:
            row["hidden"] = True
        return {"Messages": [{name: value for name, value in row.items() if name != "hidden"} for row in rows]} if rows else {}

    def send_message(self, QueueUrl, MessageBody, MessageAttributes, **order):
        self.ask("sqs:SendMessage", SOURCE)
        self.a.queues["source"].append((MessageBody, MessageAttributes["redriven-from"]["StringValue"]))

    def delete_message(self, QueueUrl, ReceiptHandle):
        self.ask("sqs:DeleteMessage", DEAD)
        self.a.queues["dead"] = [m for m in self.a.queues["dead"] if m["ReceiptHandle"] != ReceiptHandle]


class Case(unittest.TestCase):
    def setUp(self):
        self.a, self.time = Account(), START
        self.config = claim.load(ENVIRONMENT)
        self.write("CONTROL", "operations", {"mode": "run"})

    # helpers
    def write(self, pk, sk, document, table=PREFIX + "-ddb-response"):
        old = self.a.items.get((table, pk, sk))
        self.a.items[table, pk, sk] = {"PK": {"S": pk}, "SK": {"S": sk}, "version": {"N": str(int(old["version"]["N"]) + 1 if old else 1)}, "doc": {"S": json.dumps(document)}}

    def doc(self, table, pk, sk=None):
        return json.loads(self.a.items[table, pk, sk]["doc"]["S"])

    def ask(self, runbook="RB-14", target=FUNCTION, parameters=None, name="op-00000001", person=FIRST, approver=SECOND, seconds=300, **changes):
        """Both people write their items; returns the input of the workflow."""
        request = {"id": name, "incident": "INC-1", "attempt": 1, "runbook": runbook, "target": target, "parameters": {"Version": "12"} if parameters is None else parameters,
                   "reason": "synthetic", "requested_at": claim.iso(self.time), "scope": ENVIRONMENT["SCOPE"], "policy_sha256": policy.digest(self.a.policy),
                   "catalog_sha256": ENVIRONMENT["CATALOG_SHA256"], **changes}
        self.write("APPROVER#" + person, "REQUEST#" + name, request)
        self.write("APPROVER#" + approver, "OP#" + name, prepare.approval(request, approver, "T-1", seconds, self.time))
        return {"operation": name, "requester": person, "approver": approver}

    def task(self, resource, parameters):
        """The integrations of the operation workflow with their real functions."""
        role = "ops-workflow"
        ask = Client(self.a, role, "states").ask
        try:
            if resource.endswith("lambda:invoke"):
                duty = parameters["FunctionName"].removeprefix(PREFIX + "-lambda-")
                ask("lambda:InvokeFunction", arn("lambda", "function:" + parameters["FunctionName"]))
                payload, clients = json.loads(json.dumps(parameters["Payload"])), self.a.clients(duty)
                if duty == "ops-claim":
                    answer = claim.STEPS[payload["step"]](clients, self.config, payload, self.time)
                elif duty == "ops-verify":
                    answer = verify.verify(clients, {"lock_table": "ops-idempotency", "evidence_bucket": VALUES["evidence_bucket"]}, payload, self.time)
                else:
                    settings = {"lock_table": "ops-idempotency", "record_table": "ops-operations", "queues": {"orders": {"source_url": "source", "dead_letter_url": "dead"}}}
                    answer = redrive.run(clients, settings, payload["operation"], lambda: self.time)
                return {"Payload": json.loads(json.dumps(answer)), "SdkResponseMetadata": {"RequestId": "request-1"}}
            if resource.endswith("startAutomationExecution"):
                ask("ssm:StartAutomationExecution", arn("ssm", "document/" + parameters["DocumentName"]))
                self.started = parameters
                return {"AutomationExecutionId": "auto-1"}
            ask("ssm:GetAutomationExecution", arn("ssm", "automation-execution/auto-1"))
            self.time += timedelta(seconds=30)
            state = self.a.automation.pop(0) if len(self.a.automation) > 1 else self.a.automation[0]
            if state == "Success" and "stuck" not in self.a.fail:
                self.a.alias = self.started["Parameters"]["Version"][0]
            return {"AutomationExecution": {"AutomationExecutionStatus": state, "StepExecutions": [{"Outputs": {"PreviousVersion": ["13"]}}]}}
        except claim.Refused as error:
            raise asl.TaskError("Refused", str(error)) from error
        except (AwsError, redrive.Unclear) as error:
            raise asl.TaskError(type(error).__name__, str(error)) from error

    def go(self, message, name="run-1"):
        self.started = None
        return asl.run(MACHINES["approved-operation"], message, self.task, lambda: claim.iso(self.time), name)

    def state(self, name="op-00000001"):
        return self.doc("ops-operations", "INC#INC-1", f"EXEC#{name}#1")["state"]

    def held(self, lease):
        return self.doc("ops-idempotency", "LEASE#" + lease)["held"]

    def refused(self, message, reason):
        """The workflow ends before any start, and only the people's own items exist."""
        before = copy.deepcopy(self.a.items)
        end, data, _ = self.go(message)
        self.assertEqual((end, data.get("Cause")), ("NothingStarted", reason))
        self.assertIsNone(self.started)
        self.assertEqual(self.a.items, before)


class OperationTests(Case):
    def test_regular_operation_ends_with_an_independent_check(self):
        end, data, visited = self.go(self.ask())
        self.assertEqual((end, self.state(), self.a.alias), ("Verified", "VERIFIED", "12"))
        self.assertEqual((self.started["DocumentName"], self.started["DocumentVersion"]), (PREFIX + "-ssm-lambda-rollback", "3"))
        self.assertRegex(self.started["ClientToken"], r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")
        pointer = data["check"]["evidence"]
        self.assertEqual(pointer["sha256"], hashlib.sha256(self.a.objects[pointer["key"]]).hexdigest())
        self.assertEqual(json.loads(self.a.objects[pointer["key"]])["operation"]["outputs"], [{"PreviousVersion": ["13"]}])
        self.assertFalse(self.held("RB-14/" + FUNCTION))
        events = sorted(sk for table, pk, sk in self.a.items if table == "ops-operations" and sk.startswith("EVENT#2027"))
        self.assertEqual([name.rsplit("#", 1)[1] for name in events], ["CLAIMED", "EXECUTING", "VERIFIED"])
        self.assertLess(visited.index("Claim"), visited.index("StartAutomation"))
        self.assertLess(len(json.dumps(data)), 65536)

    def test_people(self):
        self.refused(self.ask(approver=FIRST.replace("person-1", "PERSON-1")), "same_person")
        self.refused(self.ask(approver="AROAOTHERROLEXXXX:person-2"), "unknown_person")
        message = self.ask()
        del self.a.items[PREFIX + "-ddb-response", "APPROVER#" + SECOND, "OP#op-00000001"]
        self.refused(message, "approval_missing")
        self.refused({**self.ask(), "requester": SECOND, "approver": FIRST}, "request_missing")

    def test_approval_binds_the_exact_request(self):
        message = self.ask()
        request = self.doc(PREFIX + "-ddb-response", "APPROVER#" + FIRST, "REQUEST#op-00000001")
        self.write("APPROVER#" + FIRST, "REQUEST#op-00000001", {**request, "parameters": {"Version": "11"}})
        self.refused(message, "another_request_was_approved")
        self.refused(self.ask(scope="111111111111/ca-central-1/project/prod"), "other_scope_or_catalog")
        self.refused(self.ask(catalog_sha256="0" * 64), "other_scope_or_catalog")
        self.refused(self.ask(policy_sha256="0" * 64), "other_policy")

    def test_approval_is_short_and_used_once(self):
        message = self.ask()
        self.time += timedelta(seconds=300)
        self.refused(message, "approval_expired")
        self.time = START
        message = self.ask()
        self.assertEqual(self.go(message)[0], "Verified")
        self.a.alias = "13"
        self.refused(message, "claimed_used_or_stopped_meanwhile")

    def test_longer_approval_than_the_policy_is_refused(self):
        self.refused(self.ask(seconds=301), "approval_expired")

    def test_emergency_stop(self):
        message = self.ask()
        self.write("CONTROL", "operations", {"mode": "stopped"})
        self.refused(message, "stopped")
        del self.a.items[PREFIX + "-ddb-response", "CONTROL", "operations"]
        self.refused(message, "stopped")
        self.write("CONTROL", "operations", {"mode": "run"})
        self.a.before_write = lambda: self.write("CONTROL", "operations", {"mode": "stopped"})
        end, data, _ = self.go(message)
        self.assertEqual((end, data["Cause"], self.started), ("NothingStarted", "claimed_used_or_stopped_meanwhile", None))
        self.assertNotIn(("ops-operations", "INC#INC-1", "EXEC#op-00000001#1"), self.a.items)

    def test_limits_of_the_catalog_and_of_the_policy(self):
        self.refused(self.ask(target=PREFIX + "-lambda-other"), "target_not_listed")
        self.refused(self.ask(parameters={"Version": "$LATEST"}), "parameters")
        self.refused(self.ask(parameters={}), "parameters")
        self.refused(self.ask(parameters={"Version": "12", "Extra": "1"}), "parameters")
        self.refused(self.ask(runbook="RB-05"), "runbook")
        self.refused(self.ask(runbook="RB-07", target="orders", parameters={"max_items": "101"}), "too_many_items")
        self.a.policy["max_level"] = 1
        self.refused(self.ask(), "runbook_disabled")
        self.a.policy = {**copy.deepcopy(BASELINE), "runbooks": {"RB-14": {"enabled": False}}}
        self.refused(self.ask(), "runbook_disabled")

    def test_late_start_changes_nothing(self):
        message, original = self.ask(), claim.claim

        def slow(*arguments):
            answer = original(*arguments)
            self.time += timedelta(seconds=300)
            return answer
        with mock.patch.dict(claim.STEPS, claim=slow):
            end, _, visited = self.go(message)
        self.assertEqual((end, self.state(), self.started), ("NotVerified", "FAILED", None))
        self.assertIn("TooLate", visited)
        self.assertFalse(self.held("RB-14/" + FUNCTION))

    def test_unclear_result_keeps_the_target_locked_until_people_settle_it(self):
        self.a.fail["ssm:StartAutomationExecution"] = "InternalServerError"
        self.assertEqual((self.go(self.ask())[0], self.state()), ("NotVerified", "RECONCILE"))
        self.assertTrue(self.held("RB-14/" + FUNCTION))
        self.a.fail.clear()
        self.refused(self.ask(name="op-00000002"), "target_locked")
        settle = self.ask("RECONCILE", "op-00000001", {"attempt": "1", "outcome": "NOT_APPLIED", "evidence_sha256": "a" * 64}, name="op-00000003")
        unclear = self.doc("ops-operations", "INC#INC-1", "EXEC#op-00000001#1")
        self.time += timedelta(seconds=60)
        self.assertEqual(self.go(settle, "run-2")[0], "Verified")
        settled = self.doc("ops-operations", "INC#INC-1", "EXEC#op-00000001#1")
        self.assertEqual((settled["state"], settled["finished_at"], settled["settled_at"]), ("FAILED", unclear["finished_at"], claim.iso(self.time)))
        self.assertFalse(self.held("RB-14/" + FUNCTION))
        self.assertEqual(self.go(self.ask(name="op-00000004"), "run-3")[0], "Verified")

    def test_results_of_the_automation(self):
        for number, (states, expected) in enumerate(((["Failed"], "RECONCILE"), (["TimedOut"], "RECONCILE"), (["Rejected"], "FAILED"), (["InProgress"], "RECONCILE"))):
            with self.subTest(states=states):
                self.setUp()
                self.a.automation = list(states)
                end, _, visited = self.go(self.ask())
                self.assertEqual((end, self.state()), ("NotVerified", expected), number)
                self.assertNotIn("Verify", visited)

    def test_success_message_without_the_expected_state_is_not_verified(self):
        self.a.fail["stuck"] = "x"
        self.assertEqual((self.go(self.ask())[0], self.state(), len(self.a.objects)), ("NotVerified", "RECONCILE", 1))

    def test_circuit_breaker(self):
        self.a.automation = ["Rejected"]
        for number in (1, 2):
            self.go(self.ask(name=f"op-0000000{number}"), f"run-{number}")
        self.refused(self.ask(name="op-00000003"), "circuit_open")
        self.time += timedelta(seconds=3700)
        self.a.automation = ["Success"]
        self.assertEqual(self.go(self.ask(name="op-00000004"), "run-4")[0], "Verified")

    def test_lost_answer_of_the_claim(self):
        message, clients = {**self.ask(), "workflow": "arn:execution:run-1"}, self.a.clients("ops-claim")
        first = claim.claim(clients, self.config, message, self.time)
        self.assertEqual(claim.claim(clients, self.config, message, self.time), first)
        with self.assertRaisesRegex(claim.Refused, "claimed_used"):
            self.a.items["ops-idempotency", "LEASE#RB-14/" + FUNCTION, None]["doc"]["S"] = json.dumps({"operation": "x", "fence": 1, "held": False})
            claim.claim(clients, self.config, {**message, "workflow": "arn:execution:other"}, self.time)

    def test_failed_notice_does_not_hide_the_result(self):
        self.a.fail["sns:Publish"] = "Throttled"
        self.assertEqual((self.go(self.ask())[0], self.state()), ("NotVerified", "VERIFIED"))

    def test_records_of_exceptions_and_overrides(self):
        end = claim.iso(self.time + timedelta(hours=2))
        override = {"enabled": "false", "expires_at": end, "base_sha256": policy.digest(self.a.policy)}
        self.assertEqual(self.go(self.ask("POLICY-OVERRIDE", "RB-14", override))[0], "Verified")
        self.refused(self.ask(name="op-00000002"), "runbook_disabled")
        self.time += timedelta(hours=3)
        self.assertEqual(self.go(self.ask(name="op-00000003"), "run-3")[0], "Verified")
        late = claim.iso(self.time + timedelta(days=31))
        self.refused(self.ask("RUNTIME-EXCEPTION", "alarm/x", {"expires_at": late}, name="op-00000004"), "exception_time")
        fine = claim.iso(self.time + timedelta(days=30))
        self.assertEqual(self.go(self.ask("RUNTIME-EXCEPTION", "alarm/x", {"expires_at": fine}, name="op-00000005"), "run-5")[0], "Verified")
        self.assertEqual(self.doc("ops-operations", "INC#INC-1", "EXCEPTION#op-00000005")["scope"], "alarm/x")


class RedriveTests(Case):
    def letters(self, count, **extra):
        self.a.queues["dead"] = [{"MessageId": f"m{n}", "ReceiptHandle": f"r{n}", "Body": f"body {n}", "Attributes": {"SentTimestamp": str(int((START - timedelta(hours=1)).timestamp() * 1000))}, **extra}
                                 for n in range(count)]

    def send(self, limit="100"):
        return self.go(self.ask("RB-07", "orders", {"max_items": limit}))

    def test_every_message_is_acknowledged_before_it_is_deleted(self):
        self.letters(12)
        self.assertEqual((self.send()[0], len(self.a.queues["source"]), self.a.queues["dead"]), ("Verified", 12, []))
        self.assertEqual(self.a.queues["source"][0], ("body 0", "m0"))

    def test_the_cap_holds(self):
        self.letters(12)
        self.assertEqual((self.send("5")[0], len(self.a.queues["source"]), len(self.a.queues["dead"])), ("Verified", 5, 7))

    def test_a_returned_message_stops_the_run(self):
        self.letters(3, MessageAttributes={"redriven-from": {"DataType": "String", "StringValue": "m9"}})
        self.assertEqual((self.send()[0], self.state(), self.a.queues["source"], len(self.a.queues["dead"])), ("NotVerified", "RECONCILE", [], 3))

    def test_a_new_failure_during_the_run_stops_it(self):
        self.letters(1, Attributes={"SentTimestamp": str(int((START + timedelta(seconds=5)).timestamp() * 1000))})
        self.assertEqual((self.send()[0], self.a.queues["source"]), ("NotVerified", []))

    def test_unclear_send_keeps_the_original(self):
        self.letters(2)
        self.a.fail["sqs:SendMessage"] = "RequestTimeout"
        self.assertEqual((self.send()[0], self.state(), len(self.a.queues["dead"])), ("NotVerified", "RECONCILE", 2))
        self.assertEqual(self.doc("ops-idempotency", "REDRIVE#op-00000001#1")["messages"], {"m0": "SENDING"})
        self.assertNotIn("sqs:DeleteMessage", self.a.calls)

    def test_function_without_a_claim_refuses(self):
        self.letters(1)
        operation = {"operation": "op-00000001", "attempt": 1, "incident": "INC-1", "target": "orders", "parameters": {"max_items": "5"}, "fence": 1,
                     "start_before": claim.iso(START + timedelta(seconds=60))}
        with self.assertRaisesRegex(claim.Refused, "stale_fence_or_state"):
            redrive.run(self.a.clients("ops-redrive"), {"lock_table": "ops-idempotency", "record_table": "ops-operations", "queues": {"orders": {"dead_letter_url": "dead"}}}, operation, lambda: START)
        self.assertEqual(len(self.a.queues["dead"]), 1)


class OriginReadbackTests(unittest.TestCase):
    def test_origin_uses_live_der_and_a_fresh_snapshot(self):
        target = VALUES["origin_target"]
        digest = hashlib.sha256(b"abc").hexdigest()
        live = f"arn:aws:acm:us-east-1:{ACCOUNT}:certificate/00000000-0000-0000-0000-000000000001"
        config = {"project": "project", "origin_target": target, "require_origin_admission": True,
                  "certificate_parameters": {"origin-client": "/origin"}, "evidence_bucket": "evidence"}
        message = {"operation": {"runbook": "CERT-SWITCH", "target": "origin-client", "incident": "INC-1",
                                 "operation": "op-1", "attempt": 1},
                   "outputs": {"parameter": {"value": live, "version": 2}, "present": [live], "absent": [],
                               "certificate_sha256": "0" * 64}}
        acm, db, ssm, s3 = mock.Mock(), mock.Mock(), mock.Mock(), mock.Mock()
        clients = {"ssm": ssm, "acm:us-east-1": acm, "dynamodb": db, "s3": s3}
        s3.put_object.return_value = {"VersionId": "v1"}
        ssm.get_parameter.return_value = {"Parameter": {"Value": live, "Version": 2}}
        acm.describe_certificate.return_value = {"Certificate": {"Status": "ISSUED"}}
        acm.get_certificate.return_value = {"Certificate": "-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----"}
        slot = {"ca": {"S": "a" * 64}, "serial": {"S": "1"}, "status": {"S": "approved"},
                "issued_generation": {"N": "1"}, "until": {"N": "2000000000"}}
        state = {"pk": {"S": target}, "stopped": {"BOOL": False}, "pending": {"BOOL": False},
                 "generation": {"N": "1"}, "received": {"N": "0"}, "applied": {"N": "0"},
                 "slots": {"M": {digest: {"M": slot}}}}
        head = {"pk": {"S": "head#" + target}, "generation": {"N": "1"}, "seq": {"N": "0"}, "applied": {"N": "0"}}
        db.transact_get_items.return_value = {"Responses": [{"Item": state}, {"Item": head}, {}]}
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "VERIFIED")
        acm.get_certificate.assert_called_once_with(CertificateArn=live)
        db.transact_get_items.assert_called_once_with(TransactItems=[
            {"Get": {"TableName": "project-prod-ddb-origin-" + table, "Key": {"pk": {"S": key}}}}
            for table, key in [("state", target), ("ledger", "head#" + target), ("ledger", "retired#" + target + "#" + digest)]])
        ssm.get_parameter.return_value["Parameter"]["Version"] = 3
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "RECONCILE")
        ssm.get_parameter.return_value["Parameter"]["Version"] = 2
        acm.describe_certificate.return_value["Certificate"]["Status"] = "REVOKED"
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "RECONCILE")
        acm.describe_certificate.return_value["Certificate"]["Status"] = "ISSUED"
        self.assertEqual(verify.verify(clients, dict(config, origin_target=None), message, START)["result"], "RECONCILE")
        state["pending"] = {"BOOL": True}
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "RECONCILE")
        state["pending"] = {"BOOL": False}
        db.transact_get_items.side_effect = TimeoutError
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "RECONCILE")
        db.transact_get_items.side_effect = None
        acm.get_certificate.side_effect = TimeoutError
        self.assertEqual(verify.verify(clients, config, message, START)["result"], "RECONCILE")

    def test_origin_read_scope(self):
        target = VALUES["origin_target"]
        for role, policy in POLICIES.items():
            expected = "allow" if role == "ops-verify" else "none"
            for table, key in [("state", target), ("ledger", "head#" + target), ("ledger", "retired#" + target + "#" + "a" * 64)]:
                resource = f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/project-prod-ddb-origin-{table}"
                with self.subTest(role=role, key=key):
                    self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource, dynamodb__LeadingKeys=[key]), expected)
                    self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource), "none")
                    for wrong in ["proof#" + target, "head#other.invalid", "retired#" + target + "#short"]:
                        self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource, dynamodb__LeadingKeys=[key, wrong]), "none")
                    for action in ["PutItem", "UpdateItem", "DeleteItem"]:
                        self.assertEqual(iam_policy.decide(policy, "dynamodb:" + action, resource, dynamodb__LeadingKeys=[key]), "none")
            for region in [REGION, "us-east-1"]:
                resource = f"arn:aws:acm:{region}:{ACCOUNT}:certificate/example"
                self.assertEqual(iam_policy.decide(policy, "acm:GetCertificate", resource), expected if region == "us-east-1" else "none")

    def test_switch_is_not_admission(self):
        facts, passed = verify.certificate({}, {"require_origin_admission": True},
                                           {"runbook": "CERT-SWITCH", "target": "origin-client"})
        self.assertFalse(passed)
        self.assertEqual(facts["origin"], "independent_readback_required")


class PolicyTests(unittest.TestCase):
    def errors(self, **changes):
        return policy.baseline_errors({**copy.deepcopy(BASELINE), **changes}, BOOK, {})

    def test_committed_baseline_enables_nothing(self):
        committed = json.loads((ROOT / "infra/catalog/operations-policy.json").read_text(encoding="utf-8"))
        self.assertEqual(policy.baseline_errors(committed, BOOK, {}), [])
        self.assertEqual({row["enabled"] for row in committed["runbooks"].values()}, {False})
        self.assertEqual(set(committed["runbooks"]), {name for name, row in BOOK["runbooks"].items() if row["kind"] in ("ssm", "function")})

    def test_impossible_limits(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.errors(approval_seconds=901), ["limits"])
        self.assertEqual(self.errors(max_level=4), ["limits"])
        self.assertEqual(self.errors(circuit={"failures": 9, "window_seconds": 3600}), ["circuit"])
        self.assertEqual(self.errors(runbooks={"RB-07": {"enabled": True, "max_items": 501}}), ["max_items:RB-07"])
        self.assertEqual(self.errors(runbooks={"RB-01": {"enabled": True}}), ["runbook:RB-01"])
        self.assertEqual(self.errors(extra=1), ["fields"])

    def test_exposure_closure_needs_the_owner_decision(self):
        wanted = {"EXPOSURE-CLOSURE": {"enabled": True}}
        self.assertEqual(self.errors(runbooks=wanted), ["decision_missing:EXPOSURE-CLOSURE"])
        self.assertEqual(policy.baseline_errors({**BASELINE, "runbooks": wanted}, BOOK, {"D-10": "OD-EXPOSURE-01"}), [])

    def test_override_stays_inside_the_range(self):
        base, fine = policy.digest(BASELINE), {"runbook": "RB-07", "change": {"max_items": 200}, "expires_at": claim.iso(START + timedelta(hours=1)), "operation": "op"}
        self.assertEqual(policy.effective(BASELINE, [{**fine, "base_sha256": base}], BOOK, {}, START)[0]["runbooks"]["RB-07"], {"enabled": True, "max_items": 200})
        for change, reason in (({"base_sha256": "0" * 64}, "other_baseline"), ({"change": {"max_items": 501}}, "max_items"), ({"change": {"approval_seconds": 900}}, "change"),
                               ({"expires_at": claim.iso(START + timedelta(hours=25))}, "expired_or_too_long"), ({"expires_at": claim.iso(START)}, "expired_or_too_long")):
            with self.subTest(reason=reason):
                result, ignored = policy.effective(BASELINE, [{**fine, "base_sha256": base, **change}], BOOK, {}, START)
                self.assertEqual((result, ignored[0]["errors"]), (BASELINE, [reason]))

    def test_rolled_back_version_stays_refused(self):
        state = None
        for name in ("a", "b", "a"):
            state = policy.observe(state, name)
        self.assertEqual((state["current"], state["withdrawn"], state["rollbacks"]), ("a", ["b"], 1))
        with self.assertRaisesRegex(ValueError, "withdrawn_policy"):
            policy.observe(state, "b")

    def test_validator_function(self):
        event = {"content": base64.b64encode(json.dumps(BASELINE).encode()).decode()}
        settings = {"CATALOG_SHA256": ENVIRONMENT["CATALOG_SHA256"], "DECISIONS": "{}"}
        with mock.patch.dict(os.environ, settings), mock.patch.object(policy, "catalog", lambda expected: BOOK):
            self.assertIsNone(policy.handler(event, None))
            event["content"] = base64.b64encode(json.dumps({**BASELINE, "max_level": 9}).encode()).decode()
            with self.assertRaisesRegex(ValueError, "limits"):
                policy.handler(event, None)

    def test_schema_and_code_know_the_same_fields(self):
        schema = json.loads((MODULE / "policy.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(set(schema["properties"]), policy.FIELDS)
        self.assertEqual(schema["properties"]["approval_seconds"]["maximum"], BOOK["limits"]["approval_seconds"])


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.items, self.notes, self.live = {}, [], {"MetricAlarms": [{"StateValue": "ALARM", "ActionsEnabled": True}], "CompositeAlarms": []}

    def task(self, resource, parameters):
        ask = lambda action, target="*", **context: self.assertEqual(iam_policy.decide(POLICIES["ops-intake"], action, target, **context), "allow", action)  # noqa: E731
        if resource.endswith("describeAlarms"):
            ask("cloudwatch:DescribeAlarms")
            return self.live
        if resource.endswith("putItem"):
            key = parameters["Item"]["PK"]["S"]
            ask("dynamodb:PutItem", VALUES["findings_table"], dynamodb__LeadingKeys=[key])
            if key in self.items:
                raise asl.TaskError("DynamoDB.ConditionalCheckFailedException")
            self.items[key] = {name: value["S"] for name, value in parameters["Item"].items()}
            return {}
        self.assertTrue(resource.endswith("sns:publish"))
        ask("sns:Publish", parameters["TopicArn"])
        self.notes.append(parameters["Message"])
        return {}

    def event(self, **changes):
        return {"id": "e-1", "source": "aws.cloudwatch", "detail-type": "CloudWatch Alarm State Change", "time": "2027-01-04T09:00:00Z",
                "detail": {"alarmName": "project-prod-alarm-api", "state": {"value": "ALARM", "timestamp": "2027-01-04T08:59:58Z"}}, **changes}

    def record(self, event):
        end, _, _ = asl.run(MACHINES["signal-intake"], event, self.task, lambda: "2027-01-04T09:00:01Z")
        return end, [(row["status"], row["reason"]) for row in self.items.values()], len(self.notes)

    def test_alarm_opens_one_finding(self):
        self.assertEqual(self.record(self.event()), ("Recorded", [("OPEN", "ALARM")], 1))
        self.assertEqual(self.record(self.event(id="e-2")), ("AlreadyKnown", [("OPEN", "ALARM")], 1))

    def test_other_signals_are_recorded_only(self):
        for change, live, reason in (
                ({}, {"MetricAlarms": [{"StateValue": "OK", "ActionsEnabled": True}], "CompositeAlarms": []}, "NOT_IN_ALARM_NOW"),
                ({}, {"MetricAlarms": [{"StateValue": "ALARM", "ActionsEnabled": False}], "CompositeAlarms": []}, "NOT_IN_ALARM_NOW"),
                ({}, {"MetricAlarms": [], "CompositeAlarms": []}, "NOT_IN_ALARM_NOW"),
                ({}, {"MetricAlarms": [], "CompositeAlarms": [{"StateValue": "ALARM", "ActionsEnabled": True, "ActionsSuppressedBy": "Alarm"}]}, "SUPPRESSED"),
                ({"replay-name": "replay-1"}, self.live, "REPLAY")):
            with self.subTest(reason=reason, live=live):
                self.items, self.notes, self.live = {}, [], live
                self.assertEqual(self.record(self.event(**change)), ("Recorded", [("RECORDED_ONLY", reason)], 0))

    def test_event_without_an_alarm(self):
        event = {"id": "e-3", "source": "aws.backup", "detail-type": "Backup Job State Change", "time": "2027-01-04T09:00:00Z", "detail": {"state": "FAILED"}}
        self.assertEqual(self.record(event), ("Recorded", [("OPEN", "EVENT")], 1))

    def test_intake_can_start_nothing(self):
        actions = {a for row in POLICIES["ops-intake"] for a in row["Action"]}
        self.assertEqual(actions, {"cloudwatch:DescribeAlarms", "dynamodb:PutItem", "sns:Publish", "kms:Decrypt", "kms:GenerateDataKey"})


class ReportAndExportTests(unittest.TestCase):
    def test_unused_access_is_reported_and_never_changed(self):
        stored, calls = {}, []

        def task(resource, parameters):
            calls.append(resource.rsplit(":", 1)[1])
            if calls[-1] == "listFindingsV2":
                return {"Findings": [{"id": len(calls)}]} | ({} if "NextToken" in parameters else {"NextToken": "next"})
            if calls[-1] == "putObject":
                self.assertEqual(iam_policy.decide(POLICIES["ops-report"], "s3:PutObject", f"arn:aws:s3:::{parameters['Bucket']}/{parameters['Key']}", **{"s3__if-none-match": parameters["IfNoneMatch"]}), "allow")
                stored[parameters["Key"]] = parameters["Body"]
            return {}
        end, _, _ = asl.run(MACHINES["unused-access-report"], {}, task, lambda: "2027-01-04T09:00:00Z", "2027-01")
        self.assertEqual((end, sorted(stored), calls[-1]), ("Reported", ["reports/unused-access/2027-01/1.json", "reports/unused-access/2027-01/2.json"], "publish"))
        self.assertEqual({a for row in POLICIES["ops-report"] for a in row["Action"]}, {"access-analyzer:ListFindingsV2", "s3:PutObject", "sns:Publish", "kms:Decrypt", "kms:GenerateDataKey"})

    def export(self, last, statuses, described=None):
        calls, item = [], []

        def task(resource, parameters):
            calls.append(resource.rsplit(":", 1)[1])
            if calls[-1] == "query":
                return {"Items": last}
            if calls[-1] == "exportTableToPointInTime":
                item.append(parameters["IncrementalExportSpecification"])
                return {"ExportDescription": {"ExportArn": "arn:export"}}
            if calls[-1] == "describeExport":
                return {"ExportDescription": {"ExportArn": "arn:export", "ExportStatus": statuses.pop(0), **({"ExportManifest": "m.json", "ItemCount": 7} if described is None else described)}}
            if calls[-1] == "headObject":
                return {"ETag": "e"}
            item.append(parameters["Item"])
            return {}
        end, _, _ = asl.run(MACHINES["record-export"], {"table": "ops-operations", "window_end": "2027-01-05T03:40:00Z"}, task, lambda: "2027-01-05T03:41:00Z")
        return end, item

    def test_windows_follow_each_other(self):
        end, item = self.export([{"window_end": {"S": "2027-01-04T03:40:00Z"}}], ["IN_PROGRESS", "COMPLETED"])
        self.assertEqual((end, item[0]["ExportFromTime"], item[1]["SK"]["S"], item[1]["window_end"]["S"], item[1]["items"]["N"]),
                         ("Exported", "2027-01-04T03:40:00Z", "2027-01-04T03:40:00Z", "2027-01-05T03:40:00Z", "7"))

    def test_window_stays_open_after_a_problem(self):
        last = [{"window_end": {"S": "2027-01-04T03:40:00Z"}}]
        self.assertEqual(self.export([], [])[0], "NoStart")
        self.assertEqual((self.export(last, ["FAILED"])[0], len(self.export(last, ["FAILED"])[1])), ("NotExported", 1))
        self.assertEqual(self.export(last, ["COMPLETED"], {})[0], "NotExported")


class ContractTests(unittest.TestCase):
    def documents(self):
        for path in sorted((ROOT / "ops/ssm-documents").glob("*.json")):
            document = json.loads(path.read_text(encoding="utf-8"))
            if document.get("schemaVersion"):
                yield path.stem, document

    def test_every_runbook_has_a_complete_contract(self):
        names = {"title", "level", "kind", "trigger", "change", "undo", "source"}
        runs = names | {"decision", "minutes", "target", "parameters", "postcondition"}
        extra = {"ssm": {"document"}, "function": {"duty"}, "record": {"prefix"}, "other": set()}
        for name, row in BOOK["runbooks"].items():
            with self.subTest(runbook=name):
                self.assertEqual(set(row) - {"lease", "max_items", "optional"}, (names if row["kind"] == "other" else runs) | extra[row["kind"]])
                self.assertEqual([path for path in row["source"] if not (ROOT / path).exists()], [])
                self.assertTrue(row["level"] > 1 or row["kind"] == "other")
        self.assertEqual(sorted(name for name, row in BOOK["runbooks"].items() if not row["source"]), BOOK["without_source"])
        self.assertEqual(set(verify.CHECKS), {name for name, row in BOOK["runbooks"].items() if row["kind"] in ("ssm", "function")})

    def test_documents_check_before_they_change(self):
        changes = {"RevokeSecurityGroupIngress": "belongsToGroup", "UpdateAlias": "versionIsReady", "StartReplay": None, "RestoreDBClusterToPointInTime": None, "CreateDBInstance": "waitForCluster"}
        for name, document in self.documents():
            with self.subTest(document=name):
                steps = document["mainSteps"]
                order = [step["name"] for step in steps]
                self.assertNotIn("assumeRole", document)
                for number, step in enumerate(steps):
                    self.assertIn(step["onFailure"], {"Abort"} | {"step:" + later for later in order[number + 1:]})
                    self.assertNotEqual(step["action"], "aws:executeScript")
                    api = step["inputs"]["Api"]
                    if not api.startswith(("Describe", "Get")):
                        self.assertIn(api, changes)
                        self.assertTrue(changes[api] is None or order.index(changes[api]) < number)
                self.assertTrue(steps[-1]["isEnd"])

    def test_document_and_catalog_accept_the_same_values(self):
        found = dict(self.documents())
        for name, row in BOOK["runbooks"].items():
            if row["kind"] == "ssm" and row["document"] in found:
                patterns = {key: spec["allowedPattern"] for key, spec in found[row["document"]]["parameters"].items() if "allowedPattern" in spec}
                self.assertEqual({key: patterns.pop(key) for key in row["parameters"]}, {key: f"^{value}$" for key, value in row["parameters"].items()}, name)
                self.assertEqual(list(patterns.values()), [f"^{row['target']}$"], name)

    def test_steps_are_separated(self):
        def actions(name):
            return {a for row in POLICIES[name] if row["Effect"] == "Allow" for a in row["Action"]}
        reads = re.compile(r"(kms:|dynamodb:|s3:PutObject|sns:Publish|appconfig:|[a-z0-9-]+:(Describe|Get|List))")
        self.assertEqual([a for a in actions("ops-claim") | actions("ops-verify") if not reads.match(a)], [])
        self.assertEqual([name for name in POLICIES if "ssm:StartAutomationExecution" in actions(name)], ["ops-workflow"])
        self.assertEqual([name for name in POLICIES if "events:StartReplay" in actions(name)], ["event-replay"])
        self.assertEqual([name for name in POLICIES if any(a.startswith(("kms:Disable", "kms:Schedule", "iam:Put", "iam:Attach", "iam:Create")) for a in actions(name))], [])

    def test_a_cluster_snapshot_has_a_name_that_the_service_accepts(self):
        seen = []

        def answer(DBClusterSnapshotIdentifier):
            seen.append(DBClusterSnapshotIdentifier)
            return {"DBClusterSnapshots": [{"Status": "available", "StorageEncrypted": True}]}
        operation = {"target": "tenletters-prod-aurora", "execution": "00000000-0000-4000-8000-000000000001"}
        _, passed = verify.snapshot({"rds": mock.Mock(describe_db_cluster_snapshots=answer)}, {}, operation)
        self.assertTrue(passed)
        self.assertEqual(seen, ["tenletters-prod-aurora-pc-00000000-0000-4000-8000-000000000001"])
        self.assertLessEqual(len(seen[0]), 63)
        documents = (ROOT / "infra/modules/ssm_automation_runbooks/main.tf").read_text(encoding="utf-8")
        self.assertIn('db_snapshot_mark = local.db_cluster ? "pc" : "pre-change"', documents)

    def test_no_document_touches_a_group_of_terraform(self):
        group = arn("ec2", "security-group/sg-0123456789abcdef0")
        self.assertEqual(iam_policy.decide(POLICIES["exposure-closure"], "ec2:RevokeSecurityGroupIngress", group, **{"aws__ResourceTag/managed": "terraform"}), "deny")
        self.assertEqual(iam_policy.decide(POLICIES["exposure-closure"], "ec2:RevokeSecurityGroupIngress", group), "allow")

    def test_key_retirement_refuses_every_doubt(self):
        clean = {"key_arn": arn("kms", "key/00000000-0000-4000-8000-000000000001"), "read_at": claim.iso(START), "last_use": claim.iso(START - timedelta(days=120)), "aliases": [], "dependencies": dict.fromkeys(key_retirement.DEPENDENCIES, 0)}
        self.assertEqual(key_retirement.verdict(clean, START), {"retire": True, "reasons": []})
        for change, reason in (({"recovery_points": 1}, "in_use:recovery_points:1"), ({"waiting_messages": 3}, "in_use:waiting_messages:3"), ({"databases": None}, "unknown:databases")):
            self.assertEqual(key_retirement.verdict({**clean, "dependencies": {**clean["dependencies"], **change}}, START), {"retire": False, "reasons": [reason]})
        for change, reason in (({"key_arn": None}, "unknown:key_arn"), ({"key_arn": "arn"}, "unknown:key_arn"), ({"key_arn": arn("kms", "alias/project-prod")}, "unknown:key_arn"),
                               ({"aliases": None}, "unknown:aliases"), ({"aliases": {}}, "unknown:aliases"), ({"aliases": ["alias/project-prod"]}, "alias_present")):
            with self.subTest(change=str(change)):
                self.assertEqual(key_retirement.verdict({**clean, **change}, START), {"retire": False, "reasons": [reason]})
        self.assertFalse(key_retirement.verdict({**clean, "last_use": None}, START)["retire"])
        self.assertFalse(key_retirement.verdict({**clean, "read_at": claim.iso(START - timedelta(days=2))}, START)["retire"])


if __name__ == "__main__":
    unittest.main()
