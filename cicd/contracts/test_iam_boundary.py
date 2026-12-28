"""Offline cases for the permissions boundaries, the organization policies and the endpoint perimeter.

Each protection has a pair: the regular path keeps working and the misuse of the same permission is refused.
"""
from pathlib import Path
import unittest

import iam_policy as subject

ROOT = Path(__file__).resolve().parents[2]
ACCOUNT, REGION, VPC = "000000000000", "ca-central-1", "vpc-0123456789abcdef0"
JOB = f"arn:aws:iam::{ACCOUNT}:role/project-prod-role-emr-serverless"
DEPLOY = f"arn:aws:iam::{ACCOUNT}:role/project-prod-role-deploy"
ADMIN = f"arn:aws:iam::{ACCOUNT}:role/project-prod-role-admin"
BUCKET = "arn:aws:s3:::project-prod-s3-app-data/object"
VALUES = {
    "region": REGION, "vpc_id": VPC, "passable": [f"arn:aws:iam::{ACCOUNT}:role/none", JOB], "nat_cidrs": ["192.0.2.10/32"],
    "project": "project", "organization": "o-exampleorgid", "exempt": ["arn:aws:iam::*:role/project-prod-role-deploy"],
    "regions": [REGION, "us-east-1"], "unused": ["bedrock:*", "sagemaker:*"], "account": ACCOUNT,
}


def policy(module, *names):
    folder = ROOT / "infra/modules" / module / "policies"
    return [row for name in names for row in subject.render((folder / (name + ".json.tftpl")).read_text(encoding="utf-8"), VALUES)]


# Request origins with the keys that AWS sets for them.
INSIDE = {"aws__SourceVpc": VPC, "aws__ViaAWSService": "false", "aws__RequestedRegion": REGION}
NAT = {"aws__SourceIp": "192.0.2.10", "aws__ViaAWSService": "false", "aws__RequestedRegion": REGION}
STOLEN = {"aws__SourceIp": "198.51.100.7", "aws__ViaAWSService": "false", "aws__RequestedRegion": REGION}
FOREIGN_VPC = {"aws__SourceVpc": "vpc-0fedcba9876543210", "aws__ViaAWSService": "false", "aws__RequestedRegion": REGION}
FORWARDED = {"aws__SourceIp": "203.0.113.5", "aws__ViaAWSService": "true", "aws__RequestedRegion": REGION}


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.workload = policy("permissions_boundaries", "common", "exposure", "network")
        self.controller = policy("permissions_boundaries", "common", "network")
        self.service = policy("permissions_boundaries", "common", "exposure")

    def test_credentials_work_only_from_the_workload_network(self):
        for origin in (INSIDE, NAT, FORWARDED):
            self.assertEqual(subject.decide(self.workload, "s3:GetObject", BUCKET, **origin), "allow")
        for origin in (STOLEN, FOREIGN_VPC):
            for document in (self.workload, self.controller):
                self.assertEqual(subject.denied_by(document, "s3:GetObject", BUCKET, **origin), ["OnlyFromTheWorkloadNetwork"])
        self.assertEqual(subject.decide(self.service, "s3:GetObject", BUCKET, **FORWARDED), "allow")

    def test_database_login_is_not_broken_by_the_network_rule(self):
        self.assertEqual(subject.decide(self.workload, "rds-db:connect", aws__RequestedRegion=REGION), "allow")

    def test_no_role_change_chain_or_open_pass_role(self):
        for document in (self.workload, self.controller, self.service):
            self.assertEqual(subject.decide(document, "sts:AssumeRole", ADMIN, **INSIDE), "deny")
            self.assertEqual(subject.decide(document, "iam:PutRolePolicy", ADMIN, **INSIDE), "deny")
            self.assertEqual(subject.decide(document, "iam:PassRole", ADMIN, **INSIDE), "deny")
            self.assertEqual(subject.decide(document, "iam:PassRole", JOB, **INSIDE), "allow")
            self.assertEqual(subject.decide(document, "sts:GetCallerIdentity", **INSIDE), "allow")

    def test_a_session_named_by_a_resource_policy_meets_an_explicit_deny(self):
        # An implicit deny of a boundary would not limit such a grant, so the ceiling must deny in words.
        for action in ("kms:PutKeyPolicy", "s3:PutBucketPolicy", "secretsmanager:PutResourcePolicy", "sqs:SetQueueAttributes"):
            self.assertEqual(subject.denied_by(self.workload, action, **INSIDE), ["NoExposureChange"])
            self.assertEqual(subject.denied_by(self.service, action, **INSIDE), ["NoExposureChange"])

    def test_ownership_tags_cannot_be_forged(self):
        self.assertEqual(subject.decide(self.workload, "ec2:CreateTags", aws__TagKeys=["project"], **INSIDE), "deny")
        self.assertEqual(subject.decide(self.workload, "ec2:CreateTags", aws__TagKeys=["note", "response"], **INSIDE), "deny")
        self.assertEqual(subject.decide(self.workload, "ec2:CreateTags", aws__TagKeys=["note"], **INSIDE), "allow")

    def test_people_cannot_change_a_protected_route(self):
        person = policy("permissions_boundaries", "common", "person")
        table = f"arn:aws:ec2:{REGION}:{ACCOUNT}:route-table/rtb-0123456789abcdef0"
        for action in ("ec2:ReplaceRoute", "ec2:DeleteRoute", "ec2:ReplaceRouteTableAssociation", "network-firewall:DeleteFirewall"):
            tagged = dict(INSIDE, aws__ResourceTag="project")
            self.assertEqual(subject.denied_by(person, action, table, **tagged), ["NoProtectedNetworkChange"])
        # Taking the project tag away or giving it to a route table is refused as well.
        self.assertEqual(subject.denied_by(person, "ec2:CreateTags", table, aws__TagKeys=["project"], **INSIDE), ["NoOwnershipTagChange"])
        self.assertEqual(subject.decide(person, "ec2:DescribeRouteTables", **INSIDE), "allow")

    def test_audit_cannot_be_stopped_and_region_stays(self):
        for action in ("cloudtrail:StopLogging", "guardduty:DeleteDetector", "logs:DeleteLogGroup", "s3:BypassGovernanceRetention"):
            self.assertEqual(subject.decide(self.service, action, **INSIDE), "deny")
        elsewhere = dict(INSIDE, aws__RequestedRegion="eu-west-1")
        self.assertEqual(subject.denied_by(self.workload, "s3:GetObject", BUCKET, **elsewhere), ["HomeRegionOnly"])


class OrganizationTests(unittest.TestCase):
    def decide(self, name, action, resource="*", principal=ADMIN, **context):
        context.setdefault("aws__RequestedRegion", REGION)
        return subject.denied_by(policy("org_security_guardrails", name), action, resource, aws__PrincipalArn=principal, **context)

    def test_audit_and_detection(self):
        for action in ("cloudtrail:StopLogging", "guardduty:UpdateDetector", "securityhub:DisableSecurityHub", "ec2:DeleteFlowLogs"):
            self.assertTrue(self.decide("detection", action))
            self.assertEqual(self.decide("detection", action, principal=DEPLOY), [])
        self.assertEqual(self.decide("detection", "guardduty:GetFindings"), [])
        rule = f"arn:aws:events:{REGION}:{ACCOUNT}:rule/project-prod-rule-sec-guardduty"
        self.assertEqual(self.decide("detection", "events:DisableRule", rule), ["KeepSecurityRules"])
        self.assertEqual(self.decide("detection", "events:DisableRule", rule.replace("rule-sec", "rule-app")), [])

    def test_the_agent_exclusion_tag_is_protected(self):
        for action in ("ec2:CreateTags", "eks:TagResource", "eks:UntagResource"):
            self.assertEqual(self.decide("detection", action, aws__TagKeys=["GuardDutyManaged"]), ["KeepAgentCoverage"])
            self.assertEqual(self.decide("detection", action, aws__TagKeys=["Name"]), [])
        self.assertEqual(self.decide("detection", "ec2:CreateTags", principal=DEPLOY, aws__TagKeys=["GuardDutyManaged"]), [])

    def test_identity(self):
        self.assertEqual(self.decide("identity", "ec2:DescribeInstances", principal=f"arn:aws:iam::{ACCOUNT}:root"), ["NoRootUser"])
        self.assertEqual(self.decide("identity", "organizations:LeaveOrganization", principal=DEPLOY), ["StayInOrganization"])
        for action in ("iam:CreateAccessKey", "iam:CreateServiceSpecificCredential", "iam:CreateOpenIDConnectProvider"):
            self.assertTrue(self.decide("identity", action))
        # The response role must still be able to switch a key off.
        self.assertEqual(self.decide("identity", "iam:UpdateAccessKey"), [])
        self.assertEqual(self.decide("identity", "iam:PutRolePolicy", f"arn:aws:iam::{ACCOUNT}:role/project-prod-role-sec-contain"),
                         ["ProtectSecurityRoles"])

    def test_regions_and_unused_services(self):
        self.assertEqual(self.decide("regions", "ec2:RunInstances"), [])
        self.assertEqual(self.decide("regions", "ec2:RunInstances", aws__RequestedRegion="eu-west-1"), ["ApprovedRegionsOnly"])
        self.assertEqual(self.decide("regions", "iam:GetRole", aws__RequestedRegion="us-east-1"), [])
        self.assertEqual(self.decide("regions", "bedrock:InvokeModel", principal=DEPLOY), ["UnusedServices"])

    def test_instances_need_tokens(self):
        instance = f"arn:aws:ec2:{REGION}:{ACCOUNT}:instance/*"
        token = {"ec2__MetadataHttpTokens": "required", "ec2__MetadataHttpPutResponseHopLimit": "1"}
        self.assertEqual(self.decide("exposure", "ec2:RunInstances", instance, **token), [])
        self.assertEqual(self.decide("exposure", "ec2:RunInstances", instance), ["RequireTokenAtLaunch"])
        self.assertEqual(self.decide("exposure", "ec2:RunInstances", instance, **dict(token, ec2__MetadataHttpPutResponseHopLimit="2")),
                         ["RequireShortTokenPath"])
        self.assertEqual(self.decide("exposure", "s3:GetObject", BUCKET, ec2__RoleDelivery="1.0"), ["RefuseTokenlessRoleDelivery"])
        self.assertEqual(self.decide("exposure", "s3:GetObject", BUCKET, ec2__RoleDelivery="2.0"), [])

    def test_data_belongs_to_the_organization(self):
        perimeter = policy("org_security_guardrails", "perimeter")
        own = {"aws__PrincipalOrgID": "o-exampleorgid", "aws__PrincipalIsAWSService": "false", "aws__SecureTransport": "true"}
        self.assertEqual(subject.denied_by(perimeter, "s3:GetObject", BUCKET, **own), [])
        self.assertEqual(subject.denied_by(perimeter, "s3:PutObject", BUCKET, **dict(own, aws__PrincipalOrgID="o-anotherorgid")), ["OwnPrincipalsOnly"])
        anonymous = {"aws__PrincipalIsAWSService": "false", "aws__SecureTransport": "true"}
        self.assertEqual(subject.denied_by(perimeter, "s3:GetObject", BUCKET, **anonymous), ["OwnPrincipalsOnly"])
        delivery = {"aws__PrincipalIsAWSService": "true", "aws__SourceAccount": ACCOUNT, "aws__SourceOrgID": "o-exampleorgid", "aws__SecureTransport": "true"}
        self.assertEqual(subject.denied_by(perimeter, "s3:PutObject", BUCKET, **delivery), [])
        self.assertEqual(subject.denied_by(perimeter, "s3:PutObject", BUCKET, **dict(delivery, aws__SourceOrgID="o-anotherorgid")),
                         ["ServicesActForThisOrganization"])
        self.assertEqual(subject.denied_by(perimeter, "s3:GetObject", BUCKET, **dict(own, aws__SecureTransport="false")), ["EncryptedTransport"])


class EndpointTests(unittest.TestCase):
    def test_only_principals_of_the_account_use_the_endpoint(self):
        perimeter = policy("vpc", "endpoint-perimeter")
        self.assertEqual(subject.decide(perimeter, "logs:PutLogEvents", aws__PrincipalAccount=ACCOUNT), "allow")
        self.assertEqual(subject.decide(perimeter, "logs:PutLogEvents", aws__PrincipalAccount="111111111111"), "none")
        web = "sts:AssumeRoleWithWebIdentity"
        self.assertEqual(subject.decide(perimeter, web, ADMIN, aws__ResourceAccount=ACCOUNT), "allow")
        self.assertEqual(subject.decide(perimeter, web, "arn:aws:iam::111111111111:role/x", aws__ResourceAccount="111111111111"), "none")


class ReaderTests(unittest.TestCase):
    def test_missing_keys_follow_the_published_rule(self):
        row = {"Sid": "S", "Effect": "Deny", "Action": "*", "Resource": "*"}
        cases = {"StringEquals": "none", "StringNotEquals": "deny", "StringNotEqualsIfExists": "deny", "StringEqualsIfExists": "deny",
                 "ForAnyValue:StringEquals": "none", "ForAllValues:StringEquals": "deny"}
        for operator, expected in cases.items():
            with self.subTest(operator):
                self.assertEqual(subject.decide([dict(row, Condition={operator: {"aws:x": "1"}})], "s3:GetObject"), expected)

    def test_unknown_syntax_is_refused(self):
        row = {"Sid": "S", "Effect": "Deny", "Action": "*", "Resource": "*"}
        for change in ({"Condition": {"DateLessThan": {"aws:x": "1"}}}, {"Condition": {"StringEquals": {"aws:x": "${aws:y}"}}},
                       {"Principal": {"AWS": "*"}}, {"Effect": "Maybe"}):
            with self.subTest(str(change)), self.assertRaises(subject.PolicyError):
                subject.decide([dict(row, **change)], "s3:GetObject", aws__x="1")
        with self.assertRaises(subject.PolicyError):
            subject.render("${upper(name)}", {"name": "x"})


if __name__ == "__main__":
    unittest.main()
