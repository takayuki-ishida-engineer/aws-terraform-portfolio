"""The rotation functions with their committed role policies and an account in memory. No AWS call and no real key.

The certificate texts are synthetic markers, and `Crypto` stands in for x509.py, which needs the pinned cryptography
package of the function artifact. Every fake call is judged by infra/modules/certificate_rotation/policies.
"""
import base64
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "cicd/contracts"), str(ROOT / "ops/lambdas/approved_operations")]
import iam_policy  # noqa: E402

import chain  # noqa: E402
import claim  # noqa: E402
import rotate  # noqa: E402
import verify  # noqa: E402

ACCOUNT, REGION, START = "000000000000", "ca-central-1", datetime(2027, 1, 4, 5, 10, tzinfo=timezone.utc)
BUCKET, PATH = "project-prod-s3-evidence", "/project/prod/ca-central-1/pki/%s-certificate-arn"
CA = {name: f"arn:aws:acm-pca:{REGION}:{ACCOUNT}:certificate-authority/00000000-0000-0000-0000-0000000000{n}" for name, n in (("origin-client", 11), ("backend-client", 12))}
TEMPLATE = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1"
RULES = {name: {"authority_arn": CA[name], "template_arn": TEMPLATE, "leaf_days": 90, "common_name": name + ".project-prod", "region": region, "parameter_name": PATH % name}
         for name, region in (("origin-client", "us-east-1"), ("backend-client", REGION))}
ORIGIN = "origin.invalid"
CONFIG = {"origin_target": ORIGIN, "project": "project", "environment": "prod", "evidence_bucket": BUCKET, "record_table": "ops-operations", "sections": RULES}
VALUES = {"account": ACCOUNT, "origin_target": ORIGIN, "region": REGION, "project": "project", "evidence_bucket": BUCKET, "evidence_key": "key", "operations_key": "key", "sections": sorted(RULES),
          "record_table": f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/ops-operations", "authorities": sorted(CA.values()),
          "certificates": [f"arn:aws:acm:{r}:{ACCOUNT}:certificate/*" for r in (REGION, "us-east-1")],
          "parameters": [f"arn:aws:ssm:{REGION}:{ACCOUNT}:parameter{PATH % name}" for name in RULES]}
PARTS = iam_policy.render((ROOT / "infra/modules/certificate_rotation/policies/functions.json.tftpl").read_text(encoding="utf-8"), VALUES)
POLICIES = {duty: PARTS["read"] + rows for duty, rows in PARTS.items() if duty != "read"}


def pem(text):
    return "-----BEGIN CERTIFICATE-----\n" + base64.b64encode(text.encode()).decode() + "\n-----END CERTIFICATE-----"


class AwsError(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.response = {"Error": {"Code": name}}


class Crypto:
    """Same functions as x509.py. `facts` can be bent to a wrong certificate."""

    def __init__(self, clock, **wrong):
        self.clock, self.wrong, self.count = clock, wrong, 0

    def new_request(self, common_name):
        self.count += 1
        return f"secret-{common_name}-{self.count}".encode(), common_name.encode()

    def facts(self, certificate, key):
        body = base64.b64decode("".join(certificate.split("\n")[1:-1]))
        return {"common_name": body.decode().split("|")[0], "client_auth_only": True, "is_authority": False, "key_matches": True,
                "certificate_sha256": hashlib.sha256(body).hexdigest(), "spki_sha256": hashlib.sha256(key).hexdigest(),
                "not_after": (self.clock() + timedelta(days=90)).isoformat()} | self.wrong


class Account:
    def __init__(self):
        self.objects, self.items, self.calls, self.fail, self.issued = {}, {}, [], {}, 0
        self.certificates = {REGION: {}, "us-east-1": {}}
        self.parameters = {PATH % name: [chain.SENTINEL, 1] for name in RULES}

    def clients(self, duty):
        return {name: Client(self, duty, name.partition(":")[2]) for name in ("s3", "ssm", "dynamodb", "acm-pca", "acm:" + REGION, "acm:us-east-1")}


class Client:
    def __init__(self, account, duty, region):
        self.a, self.duty, self.region = account, duty, region

    def ask(self, action, resource="*", **context):
        self.a.calls.append(action)
        if iam_policy.decide(POLICIES[self.duty], action, resource, **context) != "allow":
            raise AwsError("AccessDenied")
        if action in self.a.fail:
            raise AwsError(self.a.fail[action])

    def list_objects_v2(self, Bucket, Prefix, ContinuationToken="0"):
        """Two objects per page, so that the paging is used."""
        self.ask("s3:ListBucket", "arn:aws:s3:::" + Bucket, s3__prefix=Prefix)
        names, start = sorted(k for k in self.a.objects if k.startswith(Prefix)), int(ContinuationToken)
        more = {"IsTruncated": True, "NextContinuationToken": str(start + 2)} if start + 2 < len(names) else {"IsTruncated": False}
        return {"Contents": [{"Key": k} for k in names[start:start + 2]], **more}

    def get_object(self, Bucket, Key):
        self.ask("s3:GetObject", f"arn:aws:s3:::{Bucket}/{Key}")
        return {"Body": io.BytesIO(self.a.objects[Key])}

    def put_object(self, Bucket, Key, Body, ContentType, IfNoneMatch):
        self.ask("s3:PutObject", f"arn:aws:s3:::{Bucket}/{Key}", **{"s3__if-none-match": IfNoneMatch})
        if Key in self.a.objects:
            raise AwsError("PreconditionFailed")
        self.a.objects[Key] = Body

    def get_item(self, TableName, Key, ConsistentRead):
        self.ask("dynamodb:GetItem", VALUES["record_table"], dynamodb__LeadingKeys=[Key["PK"]["S"]])
        row = self.a.items.get((Key["PK"]["S"], Key["SK"]["S"]))
        return {"Item": {"doc": {"S": json.dumps(row)}, "version": {"N": "1"}}} if row else {}

    def transact_get_items(self, TransactItems):
        for request in TransactItems:
            get = request["Get"]
            self.ask("dynamodb:GetItem", f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/" + get["TableName"],
                     dynamodb__LeadingKeys=[get["Key"]["pk"]["S"]])
        if self.a.snapshot is None:
            raise TimeoutError
        return self.a.snapshot

    def get_parameter(self, Name):
        self.ask("ssm:GetParameter", f"arn:aws:ssm:{REGION}:{ACCOUNT}:parameter{Name}")
        value, version = self.a.parameters[Name]
        return {"Parameter": {"Value": value, "Version": version}}

    def put_parameter(self, Name, Value, Type, Overwrite):
        self.ask("ssm:PutParameter", f"arn:aws:ssm:{REGION}:{ACCOUNT}:parameter{Name}")
        self.a.parameters[Name] = [Value, self.a.parameters[Name][1] + 1]
        return {"Version": self.a.parameters[Name][1]}

    def issue_certificate(self, CertificateAuthorityArn, Csr, SigningAlgorithm, TemplateArn, Validity, IdempotencyToken):
        self.ask("acm-pca:IssueCertificate", CertificateAuthorityArn, **{"acm-pca__TemplateArn": TemplateArn})
        assert len(IdempotencyToken) <= 36
        self.a.issued += 1
        self.a.last = f"{Csr.decode()}|{self.a.issued}"
        return {"CertificateArn": "pca"}

    def get_waiter(self, name):
        assert name == "certificate_issued"
        return type("Waiter", (), {"wait": lambda *a, **k: None})()

    def get_certificate(self, CertificateArn, CertificateAuthorityArn=None):
        if CertificateAuthorityArn:
            self.ask("acm-pca:GetCertificate", CertificateAuthorityArn)
            return {"Certificate": pem(self.a.last), "CertificateChain": pem("issuing") + "\n" + pem("root")}
        self.ask("acm:GetCertificate", CertificateArn)
        return {"Certificate": self.a.certificates[self.region][CertificateArn]["pem"]}

    def import_certificate(self, Certificate, PrivateKey, CertificateChain, Tags):
        tags = {row["Key"]: row["Value"] for row in Tags}
        self.ask("acm:ImportCertificate", **{"aws__RequestTag/" + k: v for k, v in tags.items()})
        arn = f"arn:aws:acm:{self.region}:{ACCOUNT}:certificate/00000000-0000-0000-0000-{self.a.issued:012d}"
        self.a.certificates[self.region][arn] = {"pem": Certificate.decode(), "tags": tags, "used": []}
        return {"CertificateArn": arn}

    def list_certificates(self, NextToken=None):
        self.ask("acm:ListCertificates")
        return {"CertificateSummaryList": [{"CertificateArn": arn} for arn in self.a.certificates[self.region]]}

    def list_tags_for_certificate(self, CertificateArn):
        self.ask("acm:ListTagsForCertificate", CertificateArn)
        return {"Tags": [{"Key": k, "Value": v} for k, v in self.a.certificates[self.region][CertificateArn]["tags"].items()]}

    def describe_certificate(self, CertificateArn):
        self.ask("acm:DescribeCertificate", CertificateArn)
        if CertificateArn not in self.a.certificates[self.region]:
            raise AwsError("ResourceNotFoundException")
        return {"Certificate": {"Status": "ISSUED", "InUseBy": self.a.certificates[self.region][CertificateArn]["used"]}}

    def delete_certificate(self, CertificateArn):
        self.ask("acm:DeleteCertificate", CertificateArn, **{"aws__ResourceTag/" + k: v for k, v in self.a.certificates[self.region][CertificateArn]["tags"].items()})
        del self.a.certificates[self.region][CertificateArn]


class RotationTests(unittest.TestCase):
    section, region = "backend-client", REGION

    def setUp(self):
        self.a, self.time, self.number = Account(), START, 0
        self.config = CONFIG.copy()
        self.crypto = Crypto(lambda: self.time)

    # helpers
    def rows(self):
        return [json.loads(self.a.objects[key]) for key in sorted(self.a.objects) if key.startswith(f"certificates/{self.section}/")]

    def schedule(self):
        return rotate.issue_all(self.a.clients("cert-issue"), CONFIG, self.crypto, {}, self.time)[self.section]

    def step(self, duty, seconds=300, **parameters):
        """One approved operation with its claim record, then the independent check."""
        self.number += 1
        operation = {"operation": f"op-{self.number:08d}", "attempt": 1, "incident": "INC-1", "target": self.section, "fence": self.number,
                     "start_before": claim.iso(self.time + timedelta(seconds=seconds)), "parameters": {"receipt_sha256": chain.digest(self.rows()[-1]), **parameters}}
        self.a.items["INC#INC-1", f"EXEC#{operation['operation']}#1"] = {"state": "CLAIMED", "answer": operation, "requester": "AROA1:a", "approver": "AROA1:b", "request_sha256": "a" * 64}
        self.operation = operation
        return self.act(duty, operation)

    def act(self, duty, operation):
        clients = self.a.clients(duty)
        run = {"cert-observe": rotate.dual, "cert-switch": rotate.switch, "cert-retire": rotate.retire}[duty]
        result = run(clients, self.config, operation, self.time)
        config = {"certificate_parameters": {name: row["parameter_name"] for name, row in RULES.items()}}
        self.assertTrue(verify.certificate(self.a.clients("cert-observe"), config, {**operation, "outputs": result})[1])
        return result

    def look(self):
        return rotate.observe(self.a.clients("cert-observe"), CONFIG, self.section, self.time)

    def register(self, which):
        leaf = self.rows()[-1][which]["certificate_sha256"]
        slot = {"ca": {"S": "a" * 64}, "serial": {"S": "1"}, "status": {"S": "approved"},
                "issued_generation": {"N": "1"}, "until": {"N": "2000000000"}}
        state = {"pk": {"S": ORIGIN}, "generation": {"N": "2"}, "stopped": {"BOOL": False},
                 "pending": {"BOOL": False}, "received": {"N": "1"}, "applied": {"N": "1"},
                 "slots": {"M": {leaf: {"M": slot}}}}
        head = {"pk": {"S": "head#" + ORIGIN}, "seq": {"N": "1"}, "generation": {"N": "2"}, "applied": {"N": "1"}}
        self.a.snapshot = {"Responses": [{"Item": state}, {"Item": head}, {}]}
        return leaf

    def first(self):
        self.schedule()
        self.step("cert-observe", evidence_sha256="b" * 64)
        if self.section == "origin-client":
            self.register("new")
        self.step("cert-switch", step="switch")

    def refused(self, reason, duty, **parameters):
        before = copy.deepcopy((self.a.certificates, self.a.parameters, self.a.objects))
        with self.assertRaisesRegex((chain.ChainError, claim.Refused), reason):
            self.step(duty, **parameters)
        self.assertEqual((self.a.certificates, self.a.parameters, self.a.objects), before)

    # regular rotation
    def test_two_rotations(self):
        self.first()
        reference = self.look()["reference"]
        self.assertEqual((reference["status"], reference["parameter_version"], self.look()["status"]), ("READY", 2, "MATCHES"))
        self.time += timedelta(days=20)
        self.assertIsNone(self.schedule())
        self.time += timedelta(days=12)
        self.assertEqual(self.schedule(), "PREPARED")
        self.assertEqual(self.look()["reference"], reference)
        self.step("cert-observe", evidence_sha256="c" * 64)
        self.step("cert-switch", step="switch")
        self.step("cert-retire", step="retire")
        self.assertEqual([row["state"] for row in self.rows()], ["PREPARED", "DUAL", "ACTIVE", "PREPARED", "DUAL", "ACTIVE", "RETIRED"])
        self.assertEqual((len(self.a.certificates[self.region]), self.look()["reference"]["parameter_version"], self.look()["differences"]), (1, 3, []))

    def test_rollback_and_new_start(self):
        self.first()
        old = self.a.parameters[PATH % self.section][0]
        self.time += timedelta(days=32)
        self.schedule()
        self.step("cert-observe", evidence_sha256="c" * 64)
        self.step("cert-switch", step="switch")
        self.step("cert-switch", step="rollback")
        self.assertEqual(self.a.parameters[PATH % self.section], [old, 4])
        self.assertIsNone(self.schedule())
        self.step("cert-retire", step="abandon")
        self.time += timedelta(days=7)  # a rotation ID holds its day, so the next attempt needs another day
        self.assertEqual((self.schedule(), len(self.a.certificates[self.region])), ("PREPARED", 2))

    def test_the_origin_certificate_lives_in_us_east_1(self):
        self.section, self.region = "origin-client", "us-east-1"
        self.first()
        self.assertTrue(self.look()["reference"]["certificate_arn"].startswith("arn:aws:acm:us-east-1:"))

    def test_origin_rollback_reads_the_old_leaf(self):
        self.section, self.region = "origin-client", "us-east-1"
        self.first()
        old = self.a.parameters[PATH % self.section][0]
        self.time += timedelta(days=32)
        self.schedule()
        self.step("cert-observe", evidence_sha256="c" * 64)
        self.register("new")
        self.step("cert-switch", step="switch")
        self.refused("origin_admission_unconfirmed", "cert-switch", step="rollback")
        self.register("old")
        self.step("cert-switch", step="rollback")
        self.assertEqual(self.a.parameters[PATH % self.section], [old, 4])

    def test_origin_uncertain_snapshot_blocks_writes(self):
        self.section, self.region = "origin-client", "us-east-1"
        self.schedule()
        self.step("cert-observe", evidence_sha256="b" * 64)
        leaf = self.register("new")
        original = self.a.snapshot
        for index, key, value in [
            (0, "stopped", {"BOOL": True}), (0, "pending", {"BOOL": True}), (0, "pending", {"N": "0"}),
            (0, "received", {"N": "2"}), (0, "applied", None), (0, "generation", {"N": "2.0"}),
            (1, "seq", {"N": "2"}), (1, "applied", {"N": "0"}), (1, "generation", {"N": "3"}),
            (1, "pk", {"S": "head#other.invalid"}), (0, "slots", {"M": {}}),
        ]:
            with self.subTest(key=key, value=value):
                self.a.snapshot = copy.deepcopy(original)
                item = self.a.snapshot["Responses"][index]["Item"]
                if value is None:
                    del item[key]
                else:
                    item[key] = value
                self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        rows = original["Responses"]
        self.a.snapshot = original
        rows[0]["Item"]["received"] = rows[1]["Item"]["seq"] = {"N": "2"}
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        self.register("new")
        self.a.snapshot["Responses"][2] = {"Item": {"pk": {"S": "retired#" + ORIGIN + "#" + leaf},
                                                   "seq": {"N": "1"}, "t0": {"N": "1"}}}
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        self.register("new")
        self.a.snapshot["Responses"][0]["Item"]["slots"]["M"][leaf]["M"]["status"] = {"S": "pending"}
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        self.register("new")
        del self.config["origin_target"]
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        self.config["origin_target"] = ORIGIN
        self.a.snapshot["Responses"].pop()
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")
        self.a.snapshot = None
        self.refused("origin_admission_unconfirmed", "cert-switch", step="switch")

    # refusals
    def test_steps_in_another_order_are_refused(self):
        self.schedule()
        self.refused("another_state", "cert-switch", step="switch")
        self.refused("another_state", "cert-retire", step="retire")
        self.step("cert-observe", evidence_sha256="b" * 64)
        self.refused("another_state", "cert-switch", step="switch", receipt_sha256="0" * 64)
        self.step("cert-switch", step="switch")
        self.refused("certificate_in_use", "cert-retire", step="retire")

    def test_claim_is_needed_for_every_step(self):
        self.schedule()
        self.refused("approval_expired", "cert-observe", seconds=0, evidence_sha256="b" * 64)
        self.step("cert-observe", evidence_sha256="b" * 64)
        operation = {**self.operation, "target": "origin-client", "parameters": {**self.operation["parameters"], "step": "switch"}}
        with self.assertRaisesRegex(claim.Refused, "stale_fence_or_state"):
            rotate.switch(self.a.clients("cert-switch"), CONFIG, operation, self.time)

    def test_used_certificate_is_never_deleted(self):
        self.first()
        self.time += timedelta(days=32)
        self.schedule()
        self.step("cert-observe", evidence_sha256="c" * 64)
        self.step("cert-switch", step="switch")
        for row in self.a.certificates[self.region].values():
            row["used"] = ["arn:aws:apigateway:stage"]
        self.refused("certificate_in_use", "cert-retire", step="retire")

    def test_wrong_certificate_is_not_imported(self):
        for wrong in ({"client_auth_only": False}, {"is_authority": True}, {"key_matches": False}, {"common_name": "other"}, {"not_after": (START + timedelta(days=400)).isoformat()}):
            with self.subTest(wrong=wrong):
                self.crypto = Crypto(lambda: self.time, **wrong)
                with self.assertRaisesRegex(chain.ChainError, "issued_certificate"):
                    self.schedule()
                self.assertEqual(self.a.certificates, {REGION: {}, "us-east-1": {}})

    # crash between effect and receipt
    def test_missing_receipt_is_added_without_a_second_effect(self):
        self.schedule()
        self.step("cert-observe", evidence_sha256="b" * 64)
        self.a.fail["s3:PutObject"] = "InternalError"
        with self.assertRaises(AwsError):
            self.step("cert-switch", step="switch")
        self.a.fail.clear()
        self.assertEqual(self.look()["differences"], ["parameter"])
        self.step("cert-switch", step="switch")
        self.assertEqual((self.a.calls.count("ssm:PutParameter"), self.look()["status"]), (1, "MATCHES"))

    def test_orphan_blocks_the_next_issue_until_people_remove_it(self):
        self.a.fail["s3:PutObject"] = "InternalError"
        with self.assertRaises(AwsError):
            self.schedule()
        self.a.fail.clear()
        self.assertEqual(self.look()["differences"], ["unknown_certificate"])
        with self.assertRaisesRegex(chain.ChainError, "unknown_certificate"):
            self.schedule()
        orphan = next(iter(self.a.certificates[REGION]))
        self.rows = lambda: [{}]
        name = orphan.rsplit("/", 1)[1]
        for used in (["listener"], None):  # None: ACM did not say whether something uses it
            self.a.certificates[REGION][orphan]["used"] = used
            self.refused("not_an_unused_orphan", "cert-retire", step="orphan", certificate=name)
        self.a.certificates[REGION][orphan]["used"] = []
        self.a.parameters[PATH % self.section] = [orphan, 2]
        self.refused("certificate_in_use", "cert-retire", step="orphan", certificate=name)
        self.a.parameters[PATH % self.section] = [chain.SENTINEL, 1]
        self.number = 0
        self.step("cert-retire", step="orphan", certificate=name)
        self.assertEqual((self.a.certificates[REGION], [k for k in self.a.objects if "orphans" in k]), ({}, ["certificates/orphans/op-00000001.json"]))

    def test_foreign_certificate_without_the_tags_is_left_alone(self):
        foreign = f"arn:aws:acm:{REGION}:{ACCOUNT}:certificate/00000000-0000-0000-0000-00000000ffff"
        self.a.certificates[REGION][foreign] = {"pem": pem("foreign"), "tags": {"project": "other"}, "used": []}
        self.first()
        self.assertEqual(self.look()["differences"], [])
        with self.assertRaisesRegex(chain.ChainError, "not_an_unused_orphan"):
            self.step("cert-retire", step="orphan", certificate="00000000-0000-0000-0000-00000000ffff")

    def test_daily_look_reports_expiry_and_manual_changes(self):
        self.first()
        self.time += timedelta(days=50)
        with self.assertRaisesRegex(rotate.Differences, "expires_soon"):
            rotate.observe_all(self.a.clients("cert-observe"), CONFIG, {}, self.time)
        self.a.parameters[PATH % self.section][0] = "arn:aws:acm:other"
        self.assertIn("parameter", self.look()["differences"])

    # rights and secrets
    def test_origin_read_scope(self):
        target = VALUES["origin_target"]
        for role, policy in POLICIES.items():
            expected = "allow" if role == "cert-switch" else "none"
            for table, key in [("state", target), ("ledger", "head#" + target), ("ledger", "retired#" + target + "#" + "a" * 64)]:
                resource = f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/project-prod-ddb-origin-{table}"
                with self.subTest(role=role, key=key):
                    self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource, dynamodb__LeadingKeys=[key]), expected)
                    self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource), "none")
                    for wrong in ["proof#" + target, "head#other.invalid", "retired#" + target + "#short"]:
                        self.assertEqual(iam_policy.decide(policy, "dynamodb:GetItem", resource, dynamodb__LeadingKeys=[key, wrong]), "none")
                    for action in ["PutItem", "UpdateItem", "DeleteItem"]:
                        self.assertEqual(iam_policy.decide(policy, "dynamodb:" + action, resource, dynamodb__LeadingKeys=[key]), "none")

    def test_each_duty_has_only_its_own_right(self):
        effects = {"acm-pca:IssueCertificate": "cert-issue", "acm:ImportCertificate": "cert-issue", "ssm:PutParameter": "cert-switch", "acm:DeleteCertificate": "cert-retire"}
        for duty, rows in POLICIES.items():
            granted = {action for row in rows for action in row["Action"]}
            self.assertEqual({action for action in effects if action in granted}, {action for action, owner in effects.items() if owner == duty})
        server = TEMPLATE.replace("Client", "Server")
        self.assertEqual(iam_policy.decide(POLICIES["cert-issue"], "acm-pca:IssueCertificate", CA["origin-client"], **{"acm-pca__TemplateArn": server}), "none")
        self.assertEqual(iam_policy.decide(POLICIES["cert-issue"], "acm:ImportCertificate"), "none")

    def test_the_key_never_leaves_the_call(self):
        self.first()
        self.assertNotIn(b"secret-", b"".join(self.a.objects.values()))
        self.assertNotIn("secret-", json.dumps(self.look()))


class AdmissionTests(unittest.TestCase):
    def test_rollback_cannot_readmit_revoked_leaf(self):
        receipt = dict(stopped=False, pending=False, received=3, applied=3, generation=2,
                       observed_generation=2, active=["A"], retired=[])
        target = {"certificate_sha256": "A"}
        rotate.origin_target(receipt, target)
        for update in (dict(stopped=True), dict(pending=True), dict(received=4), dict(retired=["A"]),
                       dict(active=["B"]), dict(observed_generation=1)):
            with self.assertRaises(chain.ChainError):
                rotate.origin_target(dict(receipt, **update), target)


class ChainTests(unittest.TestCase):
    def certificate(self, number):
        return {"certificate_arn": f"arn:aws:acm:{REGION}:{ACCOUNT}:certificate/00000000-0000-0000-0000-{number:012d}", "certificate_sha256": f"{number:064x}",
                "spki_sha256": f"{number + 1000:064x}", "not_after": (START + timedelta(days=90)).isoformat()}

    def chain(self):
        given = {"operation": "op-1", "requester": "a", "approver": "b", "request_sha256": "a" * 64}
        rows = [chain.successor([], "PREPARED", section="origin-client", rotation_id="rotation-1", transition_id="rotation-1-issue", old=None, new=self.certificate(1), created_at=claim.iso(START),
                                base_receipt={"format": 1, "registration_uid": "uid", "sha256": "f" * 64})]
        rows.append(chain.successor(rows, "DUAL", approval=given, transition_id="op-00000001", route_evidence_sha256="b" * 64, created_at=claim.iso(START)))
        rows.append(chain.successor(rows, "ACTIVE", approval=given, transition_id="op-00000002", parameter={"name": "p", "version": 2}, created_at=claim.iso(START)))
        return rows

    def test_chain_keeps_the_older_receipt_untouched(self):
        self.assertEqual({row["base_receipt"]["sha256"] for row in self.chain()}, {"f" * 64})
        self.assertEqual(chain.reference(self.chain(), "p")["parameter_version"], 2)

    def test_every_change_of_a_receipt_is_found(self):
        for change in ({"sequence": 3}, {"previous_sha256": "0" * 64}, {"state": "ACTIVE"}, {"fence": 0}, {"new": self.certificate(2)}, {"approval": None}, {"section": "mesh"},
                       {"created_at": claim.iso(START - timedelta(days=1))}, {"parameter": {"name": "p", "version": 1}}, {"route_evidence_sha256": None}):
            rows = self.chain()
            rows[1] = {**rows[1], **change}
            with self.subTest(change=change), self.assertRaises(chain.ChainError):
                chain.verify(rows)
        with self.assertRaises(chain.ChainError):
            chain.verify(self.chain()[1:])

    def test_same_person_and_same_key_are_refused(self):
        rows = self.chain()
        with self.assertRaisesRegex(chain.ChainError, "approval"):
            chain.successor(rows[:1], "DUAL", approval={**rows[1]["approval"], "approver": "a"}, transition_id="op-00000001", route_evidence_sha256="b" * 64, created_at=claim.iso(START))
        with self.assertRaisesRegex(chain.ChainError, "same_key_twice"):
            chain.successor(rows, "PREPARED", section="origin-client", rotation_id="rotation-2", transition_id="rotation-2-issue", old=rows[0]["new"],
                            new={**self.certificate(2), "spki_sha256": rows[0]["new"]["spki_sha256"]}, created_at=claim.iso(START))

    def test_no_reference_before_the_first_switch(self):
        with self.assertRaisesRegex(chain.ChainError, "no_active_certificate"):
            chain.reference(self.chain()[:2], "p")


if __name__ == "__main__":
    unittest.main()
