"""Queries, reports and image impact with small service doubles. No AWS call."""
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import re
import unittest

import impact
import queries
import records
import report

ROOT = Path(__file__).resolve().parents[3]
NOW = datetime(2027, 1, 4, 10, 2, tzinfo=timezone.utc)
CATALOG = queries.definitions(ROOT / "infra/catalog/log-queries.json")
DIGEST = "sha256:" + "a" * 64


class Conflict(Exception):
    response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class Table:
    """The calls of the functions on DynamoDB, with versions."""

    def __init__(self):
        self.items, self.pages = {}, 0

    def get_item(self, TableName, Key, ConsistentRead):
        item = self.items.get((TableName, Key["PK"]["S"], Key["SK"]["S"]))
        return {"Item": item} if item else {}

    def put_item(self, TableName, Item, ConditionExpression, ExpressionAttributeNames=None, ExpressionAttributeValues=None):
        key = (TableName, Item["PK"]["S"], Item["SK"]["S"])
        old = self.items.get(key)
        if (old is not None) if ExpressionAttributeValues is None else (old is None or old["version"] != ExpressionAttributeValues[":v"]):
            raise Conflict()
        self.items[key] = Item

    def scan(self, TableName, ConsistentRead, **start):
        self.pages += 1
        return {"Items": [item for key, item in self.items.items() if key[0] == TableName]}

    def doc(self, definition, start):
        return json.loads(self.items[("ops-analysis", "ANALYSIS#" + definition, start)]["doc"]["S"])


class Service:
    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __getattr__(self, name):
        def call(**arguments):
            self.calls.append((name, arguments))
            answer = self.answers.get(name, {})
            if isinstance(answer, list):
                answer = answer.pop(0) if len(answer) > 1 else answer[0]
            if isinstance(answer, Exception):
                raise answer
            return answer
        return call

    def count(self, name):
        return sum(call[0] == name for call in self.calls)


def row(**cells):
    return [{"field": name, "value": value} for name, value in cells.items()]


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.table = Table()
        self.config = {"queries": CATALOG, "groups": {"api_access": "arn:aws:logs:ca-central-1:000000000000:log-group:/project/prod/api", "kubernetes_events": "x"}, "table": "ops-analysis", "bus": "bus", "prefix": "project-prod", "limit_seconds": 10}
        self.event = {"query": "api-errors", "scheduled_at": "2027-01-04T10:00:30Z"}

    def run_it(self, statuses=("Running", "Complete"), results=None, moment=NOW, events=None):
        self.logs = Service(start_query={"queryId": "q"}, get_query_results=[{"status": s, "results": results or [], "statistics": {"bytesScanned": 5.0}} for s in statuses])
        self.events = events or Service()
        ticks = iter(range(0, 1000, 4))
        return queries.run({"dynamodb": self.table, "logs": self.logs, "events": self.events}, self.config, self.event, moment, sleep=lambda seconds: None, clock=lambda: next(ticks))

    def test_closed_window_and_named_fields_only(self):
        self.assertEqual(self.run_it(results=[row(errors="3", status="502", clientIp="192.0.2.1")]), "COMPLETE")
        call = dict(self.logs.calls)["start_query"]
        self.assertEqual((call["startTime"], call["endTime"]), (int(datetime(2027, 1, 4, 9, tzinfo=timezone.utc).timestamp()), int(datetime(2027, 1, 4, 10, tzinfo=timezone.utc).timestamp()) - 1))
        self.assertEqual(self.table.doc("api-errors", "2027-01-04T09:00:00Z")["rows"], [{"errors": "3", "status": "502"}])
        self.assertEqual(self.events.count("put_events"), 0)

    def test_repeated_start_does_nothing(self):
        self.run_it(results=[row(errors="50")])
        self.assertEqual(self.events.count("put_events"), 1)
        self.assertEqual(self.run_it(results=[row(errors="50")], moment=NOW + timedelta(minutes=5)), "ALREADY_DONE")
        self.assertEqual((self.logs.calls, self.events.calls), ([], []))

    def test_signal_names_the_window_and_is_sent_again_after_a_failure(self):
        with self.assertRaisesRegex(RuntimeError, "SIGNAL_NOT_ACCEPTED"):
            self.run_it(results=[row(errors="50")], events=Service(put_events={"FailedEntryCount": 1}))
        self.assertEqual(self.run_it(), "SIGNAL")
        self.assertEqual(self.logs.count("start_query"), 0)
        detail = json.loads(self.events.calls[0][1]["Entries"][0]["Detail"])
        self.assertEqual((detail["value"], detail["runbook"], detail["window_start"]), (50, "RB-01", "2027-01-04T09:00:00Z"))

    def test_failed_query_is_no_empty_result(self):
        for statuses, reason in ((("Failed",), "QUERY_FAILED"), (("Unknown",), "QUERY_UNKNOWN"), (("Running",), "QUERY_TOO_SLOW")):
            with self.subTest(reason=reason):
                self.table.items.clear()
                with self.assertRaisesRegex(RuntimeError, reason):
                    self.run_it(statuses)
                self.assertEqual(self.table.doc("api-errors", "2027-01-04T09:00:00Z")["state"], "FAILED")
        self.assertEqual(self.logs.count("stop_query"), 1)
        self.assertEqual(self.run_it(), "COMPLETE")
        self.assertEqual(self.table.doc("api-errors", "2027-01-04T09:00:00Z")["attempt"], 2)

    def test_two_failures_end_the_attempts_of_a_window(self):
        for statuses in (("Failed",), ("Cancelled",)):
            with self.assertRaisesRegex(RuntimeError, "QUERY_(FAILED|CANCELLED)"):
                self.run_it(statuses)
        kept = self.table.doc("api-errors", "2027-01-04T09:00:00Z")
        with self.assertRaisesRegex(RuntimeError, "QUERY_ATTEMPTS_USED_UP"):
            self.run_it()
        self.assertEqual((self.logs.calls, self.table.doc("api-errors", "2027-01-04T09:00:00Z"), kept["attempt"]), ([], kept, 2))
        self.event = {**self.event, "scheduled_at": "2027-01-04T11:00:30Z"}
        self.assertEqual(self.run_it(moment=NOW + timedelta(hours=1)), "COMPLETE")  # the next window has its own attempts

    def test_two_starts_at_once(self):
        records.Records(self.table, "ops-analysis").put("api-errors", "2027-01-04T09:00:00Z", {"state": "RUNNING", "started_at": records.iso(NOW)}, 0)
        self.assertEqual(self.run_it(), "IN_PROGRESS")
        self.assertEqual(self.logs.calls, [])
        self.assertEqual(self.run_it(moment=NOW + timedelta(minutes=10)), "COMPLETE")

    def test_catalog(self):
        books = json.loads((ROOT / "infra/catalog/runbooks.json").read_text(encoding="utf-8"))["runbooks"]
        for name, query in CATALOG.items():
            with self.subTest(name=name):
                self.assertIn(query["runbook"], books)
                self.assertIn("infra/modules/operations_reports", books[query["runbook"]]["source"])
                self.assertIn(query["signal"]["field"], query["fields"])
                self.assertEqual(1440 % query["period_minutes"], 0)
                self.assertRegex(query["query"], r"\| limit \d+$")
                self.assertNotRegex(query["query"], r"(?i)@message|unmask|authorization|clientIp|userAgent")


def finding(name, reason="ALARM", occurred="2027-01-03T08:00:00Z", recorded="2027-01-03T08:10:00Z"):
    cells = {"PK": "FINDING#" + name, "SK": "v#1", "reason": reason, "recorded_at": recorded, **({"occurred_at": occurred} if occurred else {})}
    return {key: {"S": value} for key, value in cells.items()}


def document(pk, sk, **facts):
    return {"PK": {"S": pk}, "SK": {"S": sk}, "version": {"N": "1"}, "doc": {"S": json.dumps(facts)}}


class ReportTests(unittest.TestCase):
    def build(self, findings=(), operations=(), requests=(), images=(), kind="daily"):
        return report.build(kind, datetime(2027, 1, 4, tzinfo=timezone.utc), *([report.plain(item) for item in rows] for rows in (findings, operations, requests, images)), NOW)

    def test_missing_times_are_unknown_not_zero(self):
        result = self.build([finding("a" * 64), finding("b" * 64, occurred=None), finding("c" * 64, occurred="2027-01-03T09:00:00Z")])
        self.assertEqual(result["time_to_detect"], {"known": 1, "unknown": 2, "median_seconds": 600.0, "longest_seconds": 600.0})
        self.assertEqual(self.build()["time_to_detect"], {"known": 0, "unknown": 0, "median_seconds": None, "longest_seconds": None})
        self.assertIn("unknown (0 without a time)", report.message(self.build()))

    def test_repair_counts_only_after_its_check(self):
        incident, answer = "INC#" + "a" * 24, {"claimed_at": "2027-01-03T09:00:00Z"}
        done = document(incident, "EXEC#op-00000001#1", state="VERIFIED", finished_at="2027-01-03T10:00:00Z", answer=answer)
        failed = document(incident, "EXEC#op-00000002#1", state="FAILED", finished_at="2027-01-03T10:00:00Z", answer=answer)
        other = document("INC#manual", "EXEC#op-00000003#1", state="VERIFIED", finished_at="2027-01-03T10:00:00Z", answer=answer)
        unclear = document(incident, "EXEC#op-00000004#1", state="RECONCILE", answer=answer)
        result = self.build([finding("a" * 64)], [done, failed, other, unclear])
        self.assertEqual((result["time_to_repair"]["known"], result["time_to_repair"]["unknown"], result["time_to_repair"]["median_seconds"]), (1, 1, 7200.0))
        self.assertEqual([entry["operation"] for entry in result["open_operations"]], ["op-00000004"])
        # An unclear result that people settled: the repair ends with their check, not when the result became unclear.
        settled = document(incident, "EXEC#op-00000005#1", state="VERIFIED", finished_at="2027-01-02T10:00:00Z", settled_at="2027-01-03T12:00:00Z", answer=answer)
        self.assertEqual(self.build([finding("a" * 64)], [settled])["time_to_repair"]["median_seconds"], 14400.0)
        later = document(incident, "EXEC#op-00000005#1", state="VERIFIED", finished_at="2027-01-03T10:00:00Z", settled_at="2027-01-04T12:00:00Z", answer=answer)
        self.assertEqual(self.build([finding("a" * 64)], [later])["time_to_repair"]["known"], 0)  # it belongs to the next window

    def test_open_decisions(self):
        def request(name):
            return document("APPROVER#AROAX:a", "REQUEST#" + name, runbook="RB-07", requested_at="2027-01-03T09:00:00Z")
        def approval(name, **facts):
            return document("APPROVER#AROAX:b", "OP#" + name, **{"issued_at": records.iso(NOW - timedelta(seconds=299)), "seconds": 300, **facts})
        used = document("INC#x", "EXEC#op-00000001#1", state="FAILED", answer={"claimed_at": "2027-01-03T09:00:00Z"})
        result = self.build(operations=[used], requests=[request("op-00000001"), request("op-00000002"), request("op-00000003"), approval("op-00000003")])
        self.assertEqual([(entry["operation"], entry["state"]) for entry in result["decisions"]], [("op-00000002", "WAITS_FOR_APPROVAL"), ("op-00000003", "APPROVED_NOT_STARTED")])
        for wrong in ({"issued_at": records.iso(NOW - timedelta(seconds=300))}, {"issued_at": records.iso(NOW + timedelta(seconds=1))}, {"issued_at": None}, {"seconds": "300"}):
            with self.subTest(wrong=str(wrong)):  # an approval that ended, or that cannot be read, starts nothing
                self.assertEqual(self.build(requests=[request("op-00000003"), approval("op-00000003", **wrong)])["decisions"][0]["state"], "WAITS_FOR_APPROVAL")

    def test_one_report_per_window(self):
        table, topic = Table(), Service()
        table.items[("ops-findings", "a", "b")] = finding("a" * 64)
        config = {"analysis_table": "ops-analysis", "findings_table": "ops-findings", "operations_table": "ops-operations", "request_table": "requests", "topic": "t"}
        clients, event = {"dynamodb": table, "sns": topic}, {"kind": "daily", "scheduled_at": "2027-01-04T06:00:00Z"}
        self.assertEqual([report.run(clients, config, event, NOW) for _ in range(2)], ["SENT", "ALREADY_SENT"])
        self.assertEqual(topic.count("publish"), 1)
        self.assertNotIn("a" * 24, topic.calls[0][1]["Message"])
        with self.assertRaisesRegex(ValueError, "REPORT_INPUT"):
            report.run(clients, config, {"kind": "daily", "scheduled_at": "2027-02-04T06:00:00Z"}, NOW)

    def test_table_that_grew_is_an_error(self):
        class Endless(Table):
            def scan(self, **arguments):
                return {"Items": [], "LastEvaluatedKey": {"PK": {"S": "x"}}}
        with self.assertRaisesRegex(RuntimeError, "LARGER"):
            records.everything(Endless(), "ops-findings", pages=3)


def inspector(status="ACTIVE", fixed="1.2.3", time="2027-01-04T09:00:00Z", digest=DIGEST, kind="PACKAGE_VULNERABILITY"):
    return {"time": time, "detail": {"type": kind, "severity": "HIGH", "status": status, "resources": [{"type": "AWS_ECR_CONTAINER_IMAGE", "details": {"awsEcrContainerImage": {"imageHash": digest}}}],
                                     "packageVulnerabilityDetails": {"vulnerabilityId": "CVE-2027-0001", "vulnerablePackages": [{"name": "p", "fixedInVersion": fixed}]}}}


class ImpactTests(unittest.TestCase):
    images = {DIGEST: {"name": "sample-api", "used_by": ["prod/sample-api"]}, "sha256:" + "b" * 64: {"name": "old", "used_by": []}}

    def judge(self, **changes):
        return impact.judge(impact.facts(inspector(**changes)), self.images)["state"]

    def test_states(self):
        self.assertEqual([self.judge(), self.judge(fixed=None), self.judge(status="CLOSED"), self.judge(digest="sha256:" + "b" * 64), self.judge(digest="sha256:" + "c" * 64)],
                         ["REBUILD", "NO_FIX_YET", "CLOSED", "UNUSED", "NOT_IN_INDEX"])
        for changes in ({"kind": "NETWORK_REACHABILITY"}, {"digest": "latest"}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "NOT_AN_IMAGE"):
                self.judge(**changes)

    def test_late_event_changes_nothing(self):
        table, config = Table(), {"images": self.images, "table": "ops-analysis"}
        clients = {"dynamodb": table}
        self.assertEqual(impact.run(clients, config, inspector(time="2027-01-04T09:00:00Z", status="CLOSED"), NOW), "CLOSED")
        self.assertEqual(impact.run(clients, config, inspector(time="2027-01-04T08:00:00Z"), NOW), "OLDER_EVENT")
        self.assertEqual(impact.run(clients, config, inspector(time="2027-01-04T09:30:00Z"), NOW), "REBUILD")
        self.assertEqual(table.doc("image-impact", DIGEST + "#CVE-2027-0001")["first_seen_at"], "2027-01-04T09:00:00Z")


class LogTests(unittest.TestCase):
    def test_lines_are_json_without_credentials(self):
        out = io.StringIO()
        records.note("step", "FAILED", "op-1", out=out, api_key="value-1", nested={"Authorization": "value-2", "count": 2}, text="x" * 500)
        line = json.loads(out.getvalue())
        self.assertEqual((line["level"], line["operation_id"], line["api_key"], line["nested"]), ("ERROR", "op-1", "[removed]", {"Authorization": "[removed]", "count": 2}))
        self.assertEqual(len(line["text"]), 300)

    def test_functions_print_only_through_the_log_helper(self):
        for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
            if not path.name.startswith("test_") and path.name != "records.py":
                self.assertIsNone(re.search(r"\bprint\(|\blogging\b", path.read_text(encoding="utf-8")), path.name)


if __name__ == "__main__":
    unittest.main()
