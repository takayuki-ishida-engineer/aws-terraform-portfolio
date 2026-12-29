"""Synthetic events against the committed security rule patterns. No event is sent and no AWS decision is claimed."""
import copy
import json
from pathlib import Path
import re
import unittest

import event_pattern as subject

ROOT = Path(__file__).resolve().parents[2]
READER = "arn:aws:iam::000000000000:role/project-prod-role-csi"


def rules():
    text = (ROOT / "infra/modules/security_event_rules/patterns/rules.json.tftpl").read_text(encoding="utf-8")
    text = text.replace("${jsonencode(secret_readers)}", json.dumps([READER])).replace("${prefix}", "project-prod")
    assert "${" not in text
    return json.loads(text)


def event(source, detail_type, detail, region="ca-central-1"):
    return {"version": "0", "id": "synthetic", "source": source, "detail-type": detail_type, "account": "000000000000",
            "region": region, "time": "2000-01-01T00:00:00Z", "resources": [], "detail": detail}


def call(source, name, user="AssumedRole", role="arn:aws:iam::000000000000:role/project-prod-role-app", region="ca-central-1"):
    return event("aws." + source, "AWS API Call via CloudTrail", {
        "eventSource": source + ".amazonaws.com", "eventName": name, "eventType": "AwsApiCall",
        "userIdentity": {"type": user, "sessionContext": {"sessionIssuer": {"arn": role}}}}, region)


def bare(name, identity):
    """A Secrets Manager call whose identity has exactly these fields."""
    sample = call("secretsmanager", name)
    sample["detail"]["userIdentity"] = identity
    return sample


CASES = {  # rule: (events that must match, events that must not match)
    "guardduty": (
        [event("aws.guardduty", "GuardDuty Finding", {"severity": 8, "service": {"archived": False}}),
         event("aws.guardduty", "GuardDuty Finding", {"severity": 4.0, "service": {"archived": False}}, "us-east-1")],
        [event("aws.guardduty", "GuardDuty Finding", {"severity": 2, "service": {"archived": False}}),
         event("aws.guardduty", "GuardDuty Finding", {"severity": 8, "service": {"archived": True}}),
         event("custom.guardduty", "GuardDuty Finding", {"severity": 8, "service": {"archived": False}})]),
    "securityhub-cspm": (
        [event("aws.securityhub", "Security Hub Findings - Imported", {"findings": [
            {"ProductName": "Security Hub", "RecordState": "ACTIVE", "Severity": {"Label": "HIGH"}, "Workflow": {"Status": "NEW"}}]})],
        [event("aws.securityhub", "Security Hub Findings - Imported", {"findings": [
            {"ProductName": "GuardDuty", "RecordState": "ACTIVE", "Severity": {"Label": "HIGH"}, "Workflow": {"Status": "NEW"}}]}),
         event("aws.securityhub", "Security Hub Findings - Imported", {"findings": [
             {"ProductName": "Security Hub", "RecordState": "ACTIVE", "Severity": {"Label": "MEDIUM"}, "Workflow": {"Status": "NEW"}}]}),
         event("aws.securityhub", "Security Hub Findings - Imported", {"findings": [
             {"ProductName": "Security Hub", "RecordState": "ACTIVE", "Severity": {"Label": "HIGH"}, "Workflow": {"Status": "SUPPRESSED"}}]})]),
    "securityhub-exposure": (
        [event("aws.securityhub", "Findings Imported V2", {"findings": [
            {"metadata": {"product": {"name": "Security Hub"}}, "severity": "Critical", "status": "New"}]})],
        [event("aws.securityhub", "Findings Imported V2", {"findings": [
            {"metadata": {"product": {"name": "GuardDuty"}}, "severity": "Critical", "status": "New"}]}),
         event("aws.securityhub", "Security Hub Findings - Imported", {"findings": [
             {"metadata": {"product": {"name": "Security Hub"}}, "severity": "Critical", "status": "New"}]})]),
    "inspector": (
        [event("aws.inspector2", "Inspector2 Finding", {"severity": "CRITICAL", "status": "ACTIVE"})],
        [event("aws.inspector2", "Inspector2 Finding", {"severity": "CRITICAL", "status": "CLOSED"}),
         event("aws.inspector2", "Inspector2 Scan", {"severity": "CRITICAL", "status": "ACTIVE"})]),
    "access-analyzer": (
        [event("aws.access-analyzer", "Access Analyzer Finding", {"status": "ACTIVE", "isDeleted": False})],
        [event("aws.access-analyzer", "Access Analyzer Finding", {"status": "ARCHIVED", "isDeleted": False})]),
    "macie": (
        [event("aws.macie", "Macie Finding", {"severity": {"description": "High", "score": 3}})],
        [event("aws.macie", "Macie Finding", {"severity": {"description": "Low", "score": 1}})]),
    "config": (
        [event("aws.config", "Config Rules Compliance Change", {"newEvaluationResult": {"complianceType": "NON_COMPLIANT"}})],
        [event("aws.config", "Config Rules Compliance Change", {"newEvaluationResult": {"complianceType": "COMPLIANT"}})]),
    "audit-tampering": (
        [call("cloudtrail", "StopLogging"), call("guardduty", "DeleteDetector"), call("kms", "ScheduleKeyDeletion"), call("wafv2", "DeleteLoggingConfiguration")],
        [call("cloudtrail", "LookupEvents"), call("guardduty", "GetFindings")]),
    "identity-change": (
        [call("iam", "CreateAccessKey", region="us-east-1"), call("iam", "UpdateAssumeRolePolicy", region="us-east-1")],
        [call("iam", "GetRole", region="us-east-1"), call("lex", "CreateRole")]),
    "root-use": (
        [call("s3", "ListBuckets", user="Root"),
         event("aws.signin", "AWS Console Sign In via CloudTrail", {"eventType": "AwsConsoleSignIn", "userIdentity": {"type": "Root"}}, "us-east-1")],
        [call("s3", "ListBuckets"),
         event("aws.iam", "AWS API Call via CloudTrail", {"eventType": "AwsServiceEvent", "userIdentity": {"type": "Root"}})]),
    "exposure-change": (
        [call("ec2", "AuthorizeSecurityGroupIngress"), call("s3", "DeleteBucketPublicAccessBlock"), call("ec2", "ModifyInstanceMetadataOptions")],
        [call("ec2", "DescribeSecurityGroups")]),
    "secret-read": (
        [call("secretsmanager", "GetSecretValue"), call("secretsmanager", "BatchGetSecretValue"),
         bare("GetSecretValue", {"type": "IAMUser", "arn": "arn:aws:iam::000000000000:user/synthetic"}),
         bare("BatchGetSecretValue", {"type": "IAMUser", "arn": "arn:aws:iam::000000000000:user/synthetic"}),
         bare("GetSecretValue", {"type": "Root", "arn": "arn:aws:iam::000000000000:root"}),
         bare("GetSecretValue", {"type": "IAMUser", "sessionContext": {"attributes": {"mfaAuthenticated": "true"}}}),
         bare("GetSecretValue", {"type": "AWSAccount", "accountId": "111111111111"})],
        [call("secretsmanager", "GetSecretValue", role=READER), call("secretsmanager", "DescribeSecret"),
         bare("DescribeSecret", {"type": "IAMUser", "arn": "arn:aws:iam::000000000000:user/synthetic"})]),
    "credentials-exposed": (
        [event("aws.health", "AWS Health Event", {"service": "RISK", "eventTypeCode": "AWS_RISK_CREDENTIALS_EXPOSED"}, "us-east-1")],
        [event("aws.health", "AWS Health Event", {"service": "EC2", "eventTypeCode": "AWS_EC2_OPERATIONAL_ISSUE"})]),
    "call-rate": (
        [event("aws.cloudtrail", "AWS Insight via CloudTrail", {"insightDetails": {"state": "Start"}})],
        [event("aws.cloudtrail", "AWS Insight via CloudTrail", {"insightDetails": {"state": "End"}})]),
    "alarm": (
        [event("aws.cloudwatch", "CloudWatch Alarm State Change", {"alarmName": "project-prod-alarm-sec-dns-blocked", "state": {"value": "ALARM"}})],
        [event("aws.cloudwatch", "CloudWatch Alarm State Change", {"alarmName": "project-prod-alarm-sec-dns-blocked", "state": {"value": "OK"}}),
         event("aws.cloudwatch", "CloudWatch Alarm State Change", {"alarmName": "project-prod-alarm-sig-guardduty", "state": {"value": "ALARM"}})]),
}


class SecurityEventTests(unittest.TestCase):
    def test_every_rule_has_cases_and_a_valid_pattern(self):
        catalog = rules()
        self.assertEqual(set(catalog), set(CASES))
        for name, row in catalog.items():
            with self.subTest(name):
                self.assertEqual(set(row), {"global", "read_only", "notify", "pattern"})
                self.assertRegex(name, re.compile(r"^[a-z][a-z-]+$"))
                self.assertLessEqual(len(json.dumps(row["pattern"], separators=(",", ":"))), 2048)

    def test_selected_and_ignored_events(self):
        catalog = rules()
        for name, (wanted, unwanted) in CASES.items():
            for number, sample in enumerate(wanted):
                with self.subTest(rule=name, wanted=number):
                    self.assertTrue(subject.matches(catalog[name]["pattern"], sample))
            for number, sample in enumerate(unwanted):
                with self.subTest(rule=name, unwanted=number):
                    self.assertFalse(subject.matches(catalog[name]["pattern"], sample))

    def test_one_service_event_selects_one_rule(self):
        # The same finding through Security Hub must not count as a second signal.
        catalog = rules()
        for name in ("guardduty", "inspector", "macie", "access-analyzer", "alarm", "call-rate", "credentials-exposed"):
            for sample in CASES[name][0]:
                self.assertEqual([key for key, row in catalog.items() if subject.matches(row["pattern"], sample)], [name])

    def test_events_that_exist_only_in_us_east_1_are_forwarded(self):
        catalog = rules()
        for name, (wanted, _) in CASES.items():
            if any(sample["region"] == "us-east-1" for sample in wanted):
                self.assertTrue(catalog[name]["global"], name)

    def test_an_absent_field_matches_only_the_explicit_rule(self):
        listed = {"a": {"b": [{"exists": False}, {"anything-but": ["x"]}]}}
        for sample, wanted in (({}, True), ({"a": {}}, True), ({"a": {"b": "y"}}, True), ({"a": {"b": "x"}}, False)):
            with self.subTest(str(sample)):
                self.assertEqual(subject.matches(listed, sample), wanted)
        # Without the explicit rule a caller that has no session is missed.
        self.assertFalse(subject.matches({"a": {"b": [{"anything-but": ["x"]}]}}, {}))
        self.assertFalse(subject.matches({"a": {"b": ["y"]}}, {}))
        self.assertFalse(subject.matches({"a": {"b": [{"exists": True}]}}, {"a": {}}))

    def test_matcher_rules(self):
        self.assertTrue(subject.matches({"a": [{"exists": False}]}, {}))
        self.assertFalse(subject.matches({"a": [{"exists": False}]}, {"a": 1}))
        self.assertFalse(subject.matches({"a": [{"anything-but": ["x"]}]}, {}))
        self.assertTrue(subject.matches({"a": {"b": ["y"]}}, {"a": [{"b": "x"}, {"b": "y"}]}))
        self.assertFalse(subject.matches({"a": ["1"]}, {"a": 1}))
        self.assertFalse(subject.matches({"a": [{"numeric": [">", 0]}]}, {"a": True}))
        for pattern in ({"a": [{"wildcard": "*"}]}, {"$or": []}, {"a": "x"}, {"a": []}):
            with self.subTest(str(pattern)), self.assertRaises(subject.PatternError):
                subject.matches(copy.deepcopy(pattern), {"a": "x"})


if __name__ == "__main__":
    unittest.main()
