"""Batch 12A N06: security runtime comparison leaves (SA03; written, not run).

Independent, test-local fixtures only (no N04 import). Scope orion / 204860975312 is
synthetic. Each comparison leaf of scripts/ci/draft_interface_binding.py is called with a
fixed source, review and current document built here; expected values are written from
the SA03 rows and never recomputed from a mutated candidate. Nothing is mocked: the
binder, strict decoder, digest and comparison run as they are. Every subprocess, socket
and URL opener is a forbidden boundary.

Not constructed (reported, not PASS): a complete bound handoff bundle, so the public
bind_security_runtime positive (SECURITY_BOUND_OFFLINE) and the bind_elastic_detection
positive and its elastic-index / elastic-expiry / elastic-owner rows are held; only the
refusal contract of both public entries is asserted. SEC-03 role reuse across
_sec_identities (security-role-generation) needs the identity-ref edge population and is
held. SEC-02 and SEC-07: negative part only (policy body evaluation is the native side,
A08/A09). Signer or reader identity, revocation delivery and live services are not proven.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draft_interface_binding as B  # noqa: E402

ROOT = HERE.parents[1]
SCOPE = {"project": "orion", "environment": "dev", "partition": "aws", "account_id": "204860975312",
         "region": "ca-central-1"}
ACCOUNT = SCOPE["account_id"]
NOW = datetime(2026, 12, 1, 12, 10, tzinfo=timezone.utc)
EXPIRES = "2026-12-01T12:20:00Z"
C, T1 = "a" * 40, "b" * 40
REFUSED = {"status": "BLOCKED", "activation_permitted": False, "reason": "security-comparison-refused"}


def H(marker):
    """Fixed raw SHA-256 of a non-secret purpose marker (domain separated, never a placeholder)."""
    return hashlib.sha256(marker.encode("ascii")).hexdigest()


def HC(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def role(name):
    return "arn:aws:iam::" + ACCOUNT + ":role/orion-dev-role-" + name


BOUNDARY = "arn:aws:iam::" + ACCOUNT + ":policy/orion-dev-policy-boundary"


def service_fixture(purpose, resource, principals, operator=None, arns=None, managed=None):
    """(role, source, current) for _sec_service from fixed literals."""
    name = "orion-dev-role-" + purpose.replace("_", "-")
    arn = "arn:aws:iam::" + ACCOUNT + ":role/" + name
    conditions = {"StringEquals": {"aws:SourceAccount": ACCOUNT}}
    if operator:
        conditions[operator] = {"aws:SourceArn": arns}
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole",
                                                      "Principal": {"Service": principals}, "Condition": conditions}]}
    meta = {"role_arn": arn, "role_name": name, "permissions_boundary_arn": BOUNDARY, "resource_name": resource,
            "trust_policy_sha256": HC(trust)}
    if managed is None:
        if purpose == "ops_helix_bus_forward":
            sha = HC({"Version": "2012-10-17", "Statement": [{
                "Sid": "PutHelixEvents", "Effect": "Allow", "Action": ["events:PutEvents"],
                "Resource": ["arn:aws:events:ca-central-1:" + ACCOUNT + ":event-bus/orion-dev-eventbus-ops"]}]})
        else:
            sha = H("inline-policy:" + purpose)
        permissions = {"role_arn": arn, "policy_sha256": sha, "config_inventory_policy_arn": None}
        inline, managed_ = {"orion-dev-policy-" + purpose.replace("_", "-") + "-runtime": sha}, {}
    else:
        permissions = {"role_arn": arn, "policy_sha256": None,
                       "config_inventory_policy_arn": "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole"}
        inline, managed_ = {}, managed
    source = {"role_metadata": meta, "boundary_policy_version": "v1", "boundary_policy_sha256": H("boundary-policy"),
              "boundary_receipt_sha256": H("boundary-receipt"), "identity_ref": {"permission_boundary_arn": BOUNDARY},
              "permissions": permissions}
    current = {"role_name": name, "role_arn": arn, "trust": trust, "managed": managed_, "inline": inline,
               "boundary_arn": BOUNDARY, "default_version": "v1", "document_sha256": H("boundary-policy"),
               "receipt_sha256": H("boundary-receipt")}
    return arn, source, current


def helix_fixture():
    return service_fixture("ops_helix_bus_forward", "orion-dev-rule-helix-forward", ["events.amazonaws.com"],
                           "ArnEquals", ["arn:aws:events:ca-central-1:" + ACCOUNT + ":rule/orion-dev-rule-helix-forward"])


CONFIG_MANAGED = {"AWS_ConfigRole": {"arn": "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole",
                                     "default_version": "v3", "document_sha256": H("aws-config-role-v3")}}


def config_fixture():
    return service_fixture("config_recorder", None, ["config.amazonaws.com"], "ArnLike",
                           ["arn:aws:config:ca-central-1:" + ACCOUNT + ":*"], managed=deepcopy(CONFIG_MANAGED))


def firehose_fixture():
    return service_fixture("firehose_msk_source", "orion-dev-firehose-msk", ["firehose.amazonaws.com"], "ArnEquals",
                           ["arn:aws:firehose:ca-central-1:" + ACCOUNT + ":deliverystream/orion-dev-firehose-msk"])


DELIVERIES = {
    "datadog-agent": {"purpose": "datadog-agent", "namespace": "datadog",
                      "service_account": "orion-datadog-agent-secret-sync"},
    "datadog-relay": {"purpose": "datadog-relay", "namespace": "orion-observability",
                      "service_account": "orion-datadog-relay-secret-sync"},
}
KEY = "arn:aws:kms:ca-central-1:" + ACCOUNT + ":key/1234abcd-12ab-34cd-56ef-1234567890ab"


def pod_fixture(purpose, suffix, association_id, key=None):
    delivery = DELIVERIES[purpose]
    ns, sa = delivery["namespace"], delivery["service_account"]
    name = "orion/vendor/" + purpose
    secret = "arn:aws:secretsmanager:ca-central-1:" + ACCOUNT + ":secret:" + name + "-" + suffix
    arn = role("vendor-" + purpose)
    tags = {"aws:RequestTag/eks-cluster-arn": "arn:aws:eks:ca-central-1:" + ACCOUNT + ":cluster/orion-dev-eks",
            "aws:RequestTag/eks-cluster-name": "orion-dev-eks", "aws:RequestTag/kubernetes-namespace": ns,
            "aws:RequestTag/kubernetes-service-account": sa}
    statements = [{"Sid": "ReadApplicationSecrets", "Effect": "Allow", "Resource": [secret],
                   "Action": ["secretsmanager:DescribeSecret", "secretsmanager:GetSecretValue"]}]
    if key:
        statements.append({"Sid": "DecryptSecretsViaSecretsManager1", "Effect": "Allow", "Action": ["kms:Decrypt"],
                           "Resource": [key], "Condition": {"StringEquals": {
                               "kms:ViaService": "secretsmanager.ca-central-1.amazonaws.com",
                               "kms:EncryptionContext:SecretARN": [secret]}}})
    details = {"secret_name": name, "secret_arn": secret, "key_arn": key,
               "key_custody": "CUSTOMER_MANAGED" if key else "AWS_MANAGED",
               "association": {"association_id": association_id, "role_arn": arn, "cluster": "orion-dev-eks",
                               "namespace": ns, "service_account": sa, "disable_session_tags": False},
               "role": arn,
               "trust": {"Version": "2012-10-17", "Statement": [{
                   "Sid": "EksPodIdentityForOneServiceAccount", "Effect": "Allow",
                   "Principal": {"Service": "pods.eks.amazonaws.com"}, "Action": ["sts:AssumeRole", "sts:TagSession"],
                   "Condition": {"StringEquals": tags}}]},
               "inline": {"orion-dev-policy-vendor-" + purpose: {"Version": "2012-10-17", "Statement": statements}},
               "managed": {}}
    return delivery, details


class SecurityRuntime(unittest.TestCase):
    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def assertReason(self, reason, call, *args):
        with self.assertRaises(B.BindingError) as caught:
            call(*args)
        self.assertEqual(str(caught.exception), reason)

    def test_sec_01(self):
        arn, source, current = helix_fixture()
        with self.subTest(case_id="SEC-01.helix_service"):
            self.assertIsNone(B._sec_service(SCOPE, "ops_helix_bus_forward", arn, source, current))
        with self.subTest(case_id="SEC-01.role_metadata_arn"):
            changed = deepcopy(source)
            changed["role_metadata"]["role_arn"] = role("other")
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.role_argument"):
            self.assertReason("security-role", B._sec_service, SCOPE, "ops_helix_bus_forward", role("other"),
                              source, current)
        with self.subTest(case_id="SEC-01.helix_rule_source"):
            changed = deepcopy(source)
            changed["role_metadata"]["resource_name"] = "orion-dev-rule-other"
            self.assertReason("helix-role-source", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.boundary_version"):
            changed = deepcopy(source)
            changed["boundary_policy_version"] = "1"
            self.assertReason("security-policy-version", B._sec_service, SCOPE, "ops_helix_bus_forward", arn,
                              changed, current)
        with self.subTest(case_id="SEC-01.source_fields"):
            changed = deepcopy(source)
            del changed["boundary_receipt_sha256"]
            self.assertReason("security-fields", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed, current)
        with self.subTest(case_id="SEC-01.placeholder_hash"):
            changed, now_current = deepcopy(source), deepcopy(current)
            changed["boundary_policy_sha256"] = now_current["document_sha256"] = "0" * 64
            self.assertReason("security-placeholder", B._sec_service, SCOPE, "ops_helix_bus_forward", arn, changed,
                              now_current)

    def test_sec_02(self):
        """Negative part: exact managed inventory and the fixed Helix PutEvents policy."""
        arn, source, current = config_fixture()
        with self.subTest(case_id="SEC-02.config_role_positive"):
            self.assertIsNone(B._sec_service(SCOPE, "config_recorder", arn, source, current))
        with self.subTest(case_id="SEC-02.managed_extra"):
            changed = deepcopy(current)
            changed["managed"]["Extra"] = {"arn": "arn:aws:iam::aws:policy/Extra", "default_version": "v1",
                                           "document_sha256": H("extra-policy")}
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "config_recorder", arn, source, changed)
        with self.subTest(case_id="SEC-02.helix_policy_other"):
            arn, source, current = helix_fixture()
            changed_source, changed_current = deepcopy(source), deepcopy(current)
            changed_source["permissions"]["policy_sha256"] = H("other-helix-policy")
            changed_current["inline"] = {"orion-dev-policy-ops-helix-bus-forward-runtime": H("other-helix-policy")}
            self.assertReason("helix-forward-only", B._sec_service, SCOPE, "ops_helix_bus_forward", arn,
                              changed_source, changed_current)

    def test_sec_03(self):
        arn, source, current = firehose_fixture()
        with self.subTest(case_id="SEC-03.firehose_positive"):
            self.assertIsNone(B._sec_service(SCOPE, "firehose_msk_source", arn, source, current))
        with self.subTest(case_id="SEC-03.principal"):
            changed = deepcopy(current)
            changed["trust"]["Statement"][0]["Principal"]["Service"] = ["events.amazonaws.com"]
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "firehose_msk_source", arn, source, changed)
        with self.subTest(case_id="SEC-03.source_account"):
            changed = deepcopy(current)
            changed["trust"]["Statement"][0]["Condition"]["StringEquals"]["aws:SourceAccount"] = "888888888888"
            self.assertReason("security-mismatch", B._sec_service, SCOPE, "firehose_msk_source", arn, source, changed)
        emr = service_fixture("emr_serverless", None, ["emr-serverless.amazonaws.com"])
        with self.subTest(case_id="SEC-03.emr_no_source_arn"):
            self.assertIsNone(B._sec_service(SCOPE, "emr_serverless", *emr))
        with self.subTest(case_id="SEC-03.emr_resource"):
            changed = deepcopy(emr[1])
            changed["role_metadata"]["resource_name"] = "orion-dev-emr"
            self.assertReason("security-resource", B._sec_service, SCOPE, "emr_serverless", emr[0], changed, emr[2])

    def test_sec_04(self):
        agent = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
        relay = pod_fixture("datadog-relay", "XyZ789", "a-datadogrelay1")
        with self.subTest(case_id="SEC-04.two_datadog_deliveries"):
            seen = set()
            self.assertIsNone(B._sec_pod(SCOPE, *agent, seen))
            self.assertIsNone(B._sec_pod(SCOPE, *relay, seen))
            self.assertEqual(len(seen), 6)
        with self.subTest(case_id="SEC-04.association_namespace"):
            delivery, details = deepcopy(agent)
            details["association"]["namespace"] = "orion-observability"
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-04.secret_reuse"):
            seen = set()
            B._sec_pod(SCOPE, *agent, seen)
            delivery, details = deepcopy(relay)
            details["secret_name"], details["secret_arn"] = agent[1]["secret_name"], agent[1]["secret_arn"]
            details["inline"]["orion-dev-policy-vendor-datadog-relay"]["Statement"][0]["Resource"] = [agent[1]["secret_arn"]]
            self.assertReason("security-reuse", B._sec_pod, SCOPE, delivery, details, seen)
        with self.subTest(case_id="SEC-04.association_reuse"):
            seen = set()
            B._sec_pod(SCOPE, *agent, seen)
            delivery, details = deepcopy(relay)
            details["association"]["association_id"] = "a-datadogagent1"
            self.assertReason("security-reuse", B._sec_pod, SCOPE, delivery, details, seen)
        with self.subTest(case_id="SEC-04.database_action"):
            delivery, details = deepcopy(agent)
            details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][0]["Action"].append("rds-db:connect")
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-04.rds_secret_name"):
            delivery, details = deepcopy(agent)
            details["secret_name"] = "rds!db-orion"
            self.assertReason("security-secret", B._sec_pod, SCOPE, delivery, details, set())

    def test_sec_05(self):
        cmk = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1", KEY)
        with self.subTest(case_id="SEC-05.customer_managed"):
            self.assertIsNone(B._sec_pod(SCOPE, *cmk, set()))
        with self.subTest(case_id="SEC-05.aws_managed_no_grant"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
            self.assertEqual(len(details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"]), 1)
            self.assertIsNone(B._sec_pod(SCOPE, delivery, details, set()))
        with self.subTest(case_id="SEC-05.encryption_context"):
            delivery, details = deepcopy(cmk)
            condition = details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][1]["Condition"]
            condition["StringEquals"]["kms:EncryptionContext:SecretARN"] = [
                "arn:aws:secretsmanager:ca-central-1:" + ACCOUNT + ":secret:orion/vendor/other-AbC123"]
            self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-05.custody_mismatch"):
            delivery, details = deepcopy(cmk)
            details["key_custody"] = "AWS_MANAGED"
            self.assertReason("security-cmk", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-05.managed_custody"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1")
            details["key_custody"] = "CUSTOMER_MANAGED"
            self.assertReason("security-managed-key", B._sec_pod, SCOPE, delivery, details, set())

    def test_sec_06(self):
        payload = {"scope": SCOPE, "application_roles": {"orion-app": "orion-app-app"}, "database_roles": {},
                   "database_mount_path": None, "vault_address": "https://vault.vault.svc.cluster.local:8200",
                   "kubernetes_auth_path": "kubernetes", "kv_mount_path": "kv"}
        fields = {"connection": {"address": "https://vault.vault.svc.cluster.local:8200", "ca_cert_secret": "vault-ca",
                                 "skip_tls_verify": False},
                  "auth": {"name": "app", "namespace": "orion-app", "method": "kubernetes", "mount": "kubernetes",
                           "role": "orion-app-app", "service_account": "orion-application", "audiences": ["vault"]},
                  "static_secret": {"name": "app-config", "namespace": "orion-app", "vault_auth_ref": "app",
                                    "mount": "kv", "type": "kv-v2", "path": "apps/orion-app/config",
                                    "refresh_after": "60s", "destination_name": "app-config", "create": True},
                  "dynamic_secret": None}
        reference = {"namespace": "vault-secrets-operator-system", "name": "vault-ca", "key": "ca.crt",
                     "ca_bundle_sha256": H("vault-ca-bundle")}
        details = {"address": "https://vault.vault.svc.cluster.local:8200", "ca_bundle_sha256": H("vault-ca-bundle"),
                   "ca_secret_ref": reference, "server_initialized": True, "server_unsealed": True,
                   "server_tls_verified": True, "cluster_binding_sha256": H("vault-cluster-binding"),
                   "auth_mount": "kubernetes", "kv_mount": "kv", "kv_version": 2,
                   "application_role": {"namespace": "orion-app", "service_account": "orion-application",
                                        "role": "orion-app-app", "audience": "vault", "policy_name": "orion-app-app-read",
                                        "read_path": "kv/data/apps/orion-app/*",
                                        "metadata_path": "kv/metadata/apps/orion-app/*", "read_capabilities": ["read"],
                                        "metadata_capabilities": ["read", "list"]},
                   "database": None}
        expected = {"vault_address": "https://vault.vault.svc.cluster.local:8200", "ca_secret_ref": reference,
                    "kubernetes_auth_path": "kubernetes", "kv_mount_path": "kv", "application_role": "orion-app-app",
                    "application_namespace": "orion-app", "service_account": "orion-application",
                    "kv_path": "apps/orion-app/config", "database_mount_path": None, "database_role_path": None}
        static = {"optional": {"vault_dynamic_credentials": False}}
        dynamic = {"optional": {"vault_dynamic_credentials": True}}
        with self.subTest(case_id="SEC-06.vault_static_iam"):
            identity, hashes = {}, []
            self.assertEqual(B._vault_application(payload, static, fields, details, identity, hashes), expected)
            self.assertEqual(hashes, [H("vault-ca-bundle"), H("vault-cluster-binding")])
        dyn_payload = dict(payload, database_mount_path="database", database_roles={
            "orion-app-db": {"mount": "database", "path": "creds/orion-app-db", "application": "orion-app"}})
        dyn_fields = dict(fields, dynamic_secret={
            "name": "app-db-credentials", "namespace": "orion-app", "vault_auth_ref": "app", "mount": "database",
            "path": "creds/orion-app-db", "renewal_percent": 67, "revoke": False, "destination_name": "app-db-credentials",
            "create": True, "overwrite": False, "type": "Opaque", "exclude_raw": True,
            "includes": ["^username$", "^password$"]})
        dyn_details = dict(details, database={
            "mount": "database", "role": "orion-app-db", "path": "creds/orion-app-db", "application": "orion-app",
            "connection_name": "orion-app-postgres", "connection_registered": True, "bootstrap_rotated": True,
            "role_bound": True, "read_policy_path": "database/creds/orion-app-db", "read_capabilities": ["read"],
            "connection_binding_sha256": H("vault-database-connection")})
        with self.subTest(case_id="SEC-06.vault_dynamic_role"):
            identity, hashes = {}, []
            self.assertEqual(B._vault_application(dyn_payload, dynamic, dyn_fields, dyn_details, identity, hashes),
                             dict(expected, database_mount_path="database", database_role_path="creds/orion-app-db"))
            self.assertEqual(identity["database_connection_binding_sha256"], H("vault-database-connection"))
        with self.subTest(case_id="SEC-06.static_with_database_roles"):
            self.assertReason("vault-static-only", B._vault_application, dyn_payload, static, fields, details, {}, [])
        with self.subTest(case_id="SEC-06.dynamic_other_role"):
            other = deepcopy(dyn_fields)
            other["dynamic_secret"]["path"] = "creds/orion-other-db"
            self.assertReason("vault-role-binding", B._vault_application, dyn_payload, dynamic, other, dyn_details, {}, [])
        spec = importlib.util.spec_from_file_location(
            "_n06_resolve_delivery", ROOT / "kubernetes/gitops/alternatives/credential-delivery/resolve_delivery.py")
        resolver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resolver)
        catalog = json.loads((ROOT / "kubernetes/gitops/alternatives/credential-delivery/"
                              "vendor-csi-sync.parameters.json").read_text(encoding="utf-8"))
        selection = {"interface_version": 1, "environment": "dev",
                     "or": {"apm": "cloudwatch_application_signals", "siem": "unselected",
                            "secrets_management": "aws_secrets_manager", "relational_database": "rds_postgresql"},
                     "and": {"pagerduty": False},
                     "optional": {"solarwinds_observability": False, "vault_dynamic_credentials": False}}
        with self.subTest(case_id="SEC-06.secrets_manager_iam"):
            plan = resolver.resolve_delivery(selection=selection, scope=SCOPE, route_context={}, catalog=catalog)
            self.assertEqual((plan["backend"], plan["database_auth_mode"]), ("aws_secrets_manager", "iam"))
        with self.subTest(case_id="SEC-06.dynamic_on_aws_lane"):
            changed = deepcopy(selection)
            changed["optional"]["vault_dynamic_credentials"] = True
            with self.assertRaises(ValueError) as caught:
                resolver.resolve_delivery(selection=changed, scope=SCOPE, route_context={}, catalog=catalog)
            self.assertEqual(str(caught.exception), "DYNAMIC_REQUIRES_VAULT")

    def test_sec_07(self):
        """Negative part (vendor Pod KMS only, not CodeBuild): a foreign SecretARN in the encryption context."""
        delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1", KEY)
        condition = details["inline"]["orion-dev-policy-vendor-datadog-agent"]["Statement"][1]["Condition"]
        condition["StringEquals"]["kms:EncryptionContext:SecretARN"] = [
            "arn:aws:secretsmanager:ca-central-1:888888888888:secret:orion/vendor/datadog-agent-AbC123"]
        self.assertReason("security-mismatch", B._sec_pod, SCOPE, delivery, details, set())
        with self.subTest(case_id="SEC-07.foreign_key"):
            delivery, details = pod_fixture("datadog-agent", "AbC123", "a-datadogagent1",
                                            "arn:aws:kms:ca-central-1:888888888888:key/1234abcd-12ab-34cd-56ef-1234567890ab")
            self.assertReason("storage-logs-key", B._sec_pod, SCOPE, delivery, details, set())

    def records_fixture(self):
        generations = {"E036": H("generation-e036")}
        identity = {"scope": SCOPE, "consumer_commit": C, "consumer_tree": T1, "bundle_sha256": H("bundle"),
                    "profile_binding_sha256": H("profile-binding"), "selection_payload_sha256": H("selection-payload")}
        current = {"role": role("ops-helix-bus-forward"), "default_version": "v1"}
        source_raw = json.dumps({"kind": "source", "purpose": "ops_helix_bus_forward",
                                 "producer_generation_sha256": generations, "details": {"candidate": "v1"}})
        review_raw = json.dumps({"kind": "review", "purpose": "ops_helix_bus_forward",
                                 "producer_generation_sha256": generations,
                                 "details": {"source_sha256": hashlib.sha256(source_raw.encode()).hexdigest(),
                                             "expected": current}})
        current_raw = json.dumps({"kind": "current", "purpose": "ops_helix_bus_forward",
                                  "producer_generation_sha256": generations, "details": current})
        lanes = {"source": (source_raw, "EV-SEC-SOURCE"), "review": (review_raw, "EV-SEC-REVIEW"),
                 "current": (current_raw, "EV-SEC-CURRENT")}
        entry = {lane: {"raw": raw, "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(), "evidence_ref": ref}
                 for lane, (raw, ref) in lanes.items()}
        doc = dict(identity, version=1, identity_readbacks={"ops_helix_bus_forward": entry}, credential_readbacks={})
        raw_sha = H("security-observation-raw")
        subject = dict(identity, kind="security-runtime-offline-v1", security_observation_raw_sha256=raw_sha,
                       security_observation_sha256=HC(doc), purpose_ids=["ops_helix_bus_forward"],
                       producer_generation_sha256=generations)
        record = {"scope": SCOPE, "subject": subject, "expires_at": EXPIRES}
        evidence = {"EV-SEC-COVER": dict(record, status="VERIFIED", sha256=raw_sha, **{"class": "OFFLINE"})}
        for raw, ref in lanes.values():
            evidence[ref] = dict(record, status="VERIFIED", sha256=hashlib.sha256(raw.encode()).hexdigest(),
                                 **{"class": "OFFLINE"})
        context = {"approvals": {"AP-SEC-1": dict(record, status="APPROVED")}, "evidence_catalog": evidence}
        bundle = dict(identity, reserved_refs=["AP-BUNDLE-1", "EV-BUNDLE-1"])
        refs = ["EV-SEC-COVER", "EV-SEC-SOURCE", "EV-SEC-REVIEW", "EV-SEC-CURRENT"]
        return dict(context=context, bundle=bundle, doc=doc, raw_sha=raw_sha, refs=refs, generations=generations,
                    identity=identity, current=current)

    def call_records(self, f):
        return B._sec_records(f["context"], f["bundle"], NOW, f["doc"], f["raw_sha"], "AP-SEC-1", f["refs"],
                              f["generations"])

    def test_sec_08(self):
        f = self.records_fixture()
        with self.subTest(case_id="SEC-08.separated_lanes"):
            result, summary = self.call_records(f)
            self.assertEqual(result, {"ops_helix_bus_forward": ({"candidate": "v1"}, f["current"])})
            self.assertEqual(summary, dict(f["identity"], purpose_ids=["ops_helix_bus_forward"],
                                           security_observation_sha256=HC(f["doc"])))
        with self.subTest(case_id="SEC-08.expiry_equals_now"):
            changed = self.records_fixture()
            changed["context"]["approvals"]["AP-SEC-1"]["expires_at"] = "2026-12-01T12:10:00Z"
            self.assertReason("security-subject", self.call_records, changed)
        with self.subTest(case_id="SEC-08.unused_evidence"):
            changed = self.records_fixture()
            record = deepcopy(changed["context"]["evidence_catalog"]["EV-SEC-CURRENT"])
            changed["context"]["evidence_catalog"]["EV-SEC-EXTRA"] = dict(record, sha256=H("unreferenced-evidence"))
            changed["refs"] = changed["refs"] + ["EV-SEC-EXTRA"]
            self.assertReason("security-unused-evidence", self.call_records, changed)
        with self.subTest(case_id="SEC-08.raw_digest"):
            changed = self.records_fixture()
            changed["doc"]["identity_readbacks"]["ops_helix_bus_forward"]["current"]["raw_sha256"] = H("other-raw")
            self.assertReason("security-readback-anchor", self.call_records, changed)
        with self.subTest(case_id="SEC-08.reserved_reference"):
            changed = self.records_fixture()
            changed["bundle"]["reserved_refs"] = ["AP-BUNDLE-1", "EV-SEC-COVER"]
            self.assertReason("security-reference-reuse", self.call_records, changed)
        with self.subTest(case_id="SEC-08.coverage_missing"):
            changed = self.records_fixture()
            changed["context"]["evidence_catalog"]["EV-SEC-COVER"]["sha256"] = H("not-the-observation")
            self.assertReason("security-coverage", self.call_records, changed)
        with self.subTest(case_id="SEC-08.not_offline"):
            changed = self.records_fixture()
            changed["context"]["evidence_catalog"]["EV-SEC-CURRENT"]["class"] = "LIVE"
            self.assertReason("security-evidence", self.call_records, changed)
        observation_bytes = json.dumps(f["doc"]).encode("utf-8")
        public = dict(expected_scope=SCOPE, root_phases={}, observation={}, now=NOW,
                      security_observation_bytes=observation_bytes,
                      security_observation_sha256=hashlib.sha256(observation_bytes).hexdigest(),
                      approval_ref="AP-SEC-1", evidence_refs=f["refs"])
        for case, changes in (("unbound_bundle", {}), ("naive_now", {"now": datetime(2026, 12, 1, 12, 10)}),
                              ("oversized", {"security_observation_bytes": b" " * 4_000_001})):
            with self.subTest(case_id="SEC-08.public." + case):
                self.assertEqual(B.bind_security_runtime(**dict(public, **changes)), REFUSED)

    def domains_fixture(self, pagerduty=True, domain="events.pagerduty.com"):
        selection_sha = H("selection-payload")
        data = {"payload": {"scope": SCOPE, "allowed_domains": [domain], "reviewed_suffixes": [],
                            "routes": {"pd": {"selection_id": "and.pagerduty=true",
                                              "domains": {domain: {"evidence_ref": "EV-DOMAIN-1",
                                                                   "suffix_approved": False}}}}},
                "selection_payload_sha256": selection_sha, "approval_ref": "AP-EGRESS-1", "evidence_refs": ["EV-EGRESS-1"]}
        selection = {"or": {"apm": "cloudwatch_application_signals", "siem": "unselected"},
                     "and": {"pagerduty": pagerduty}, "optional": {"bmc_helix": False}}
        observation = {"envelope_bytes": json.dumps({"approval_ref": "AP-ENVELOPE-1",
                                                     "evidence_refs": ["EV-ENVELOPE-1"]}).encode("utf-8"),
                       "profile_approval_ref": "AP-PROFILE-1", "profile_evidence_refs": ["EV-PROFILE-1"]}
        subject = {"kind": "o23-domain-review-v1", "scope": SCOPE, "selection_payload_sha256": selection_sha,
                   "route_id": "pd", "selection_id": "and.pagerduty=true", "domain": domain, "suffix_approved": False}
        context = {"evidence_catalog": {"EV-DOMAIN-1": {"class": "OFFLINE", "status": "VERIFIED", "scope": SCOPE,
                                                        "expires_at": EXPIRES, "subject": subject,
                                                        "sha256": H("o23-domain-review")}}}
        return data, selection, context, observation

    def test_rt_01(self):
        data, selection, context, observation = self.domains_fixture()
        with self.subTest(case_id="RT-01.pagerduty_review"):
            self.assertEqual(B._o23_domains(data, selection, context, observation, NOW), "pd")
        with self.subTest(case_id="RT-01.review_scope"):
            changed = deepcopy(context)
            changed["evidence_catalog"]["EV-DOMAIN-1"]["scope"] = dict(SCOPE, account_id="888888888888")
            self.assertReason("egress-domain-review", B._o23_domains, data, selection, changed, observation, NOW)
        with self.subTest(case_id="RT-01.review_expired"):
            changed = deepcopy(context)
            changed["evidence_catalog"]["EV-DOMAIN-1"]["expires_at"] = "2026-12-01T12:10:00Z"
            self.assertReason("egress-domain-review", B._o23_domains, data, selection, changed, observation, NOW)
        with self.subTest(case_id="RT-01.review_missing"):
            self.assertIsNone(B._o23_domains(data, selection, {"evidence_catalog": {}}, observation, NOW))
        with self.subTest(case_id="RT-01.inventory"):
            changed = deepcopy(data)
            changed["payload"]["allowed_domains"] = []
            self.assertReason("egress-domain-inventory", B._o23_domains, changed, selection, context, observation, NOW)

    def test_rt_02(self):
        subnet, az = "subnet-0123456789abcdef0", "ca-central-1a"
        private = {subnet: {"subnet_id": subnet, "cidr_block": "10.0.0.0/20", "availability_zone": az}}
        payload = {"endpoint_ids_by_az": {az: "vpce-0123456789abcdef0"},
                   "firewall_subnet_ids_by_az": {az: "subnet-0fedcba9876543210"}}
        path = {"private_route_table_id": "rtb-0123456789abcdef0", "firewall_route_table_id": "rtb-1123456789abcdef0",
                "nat_route_table_id": "rtb-2123456789abcdef0", "nat_subnet_id": "subnet-1fedcba9876543210",
                "nat_gateway_id": "nat-0123456789abcdef0", "nat_ipv4_default_target": "igw-0123456789abcdef0",
                "availability_zone": az, "private_ipv4_default_target": "vpce-0123456789abcdef0",
                "firewall_ipv4_default_target": "nat-0123456789abcdef0", "nat_return_cidr": "10.0.0.0/20",
                "nat_return_target": "vpce-0123456789abcdef0", "ipv6_default_route": None,
                "alternate_egress_targets": []}
        with self.subTest(case_id="RT-02.full_path"):
            self.assertIs(B._o23_paths({subnet: path}, private, payload), True)
        with self.subTest(case_id="RT-02.empty"):
            self.assertIs(B._o23_paths({}, private, payload), False)
        variants = {"private_target_kind": ("private_ipv4_default_target", "nat-0123456789abcdef0"),
                    "ipv6_default_route": ("ipv6_default_route", "eigw-0123456789abcdef0"),
                    "alternate_egress": ("alternate_egress_targets", ["igw-0123456789abcdef0"])}
        for case, (field, value) in variants.items():
            with self.subTest(case_id="RT-02." + case):
                self.assertReason("egress-route-path", B._o23_paths, {subnet: dict(path, **{field: value})},
                                  private, payload)
        with self.subTest(case_id="RT-02.route_table_id_type"):
            self.assertReason("egress-route-id", B._o23_paths,
                              {subnet: dict(path, private_route_table_id="tgw-0123456789abcdef0")}, private, payload)
        with self.subTest(case_id="RT-02.unknown_subnet"):
            self.assertReason("egress-route-inventory", B._o23_paths, {"subnet-9999999999abcdef0": path}, private,
                              payload)

    def test_rt_03(self):
        """PagerDuty exact-host lane (the Helix single-host lane is _helix_egress, not constructed here)."""
        with self.subTest(case_id="RT-03.other_domain"):
            data, selection, context, observation = self.domains_fixture(domain="events.eu.pagerduty.com")
            self.assertReason("egress-pagerduty-domain", B._o23_domains, data, selection, context, observation, NOW)
        with self.subTest(case_id="RT-03.not_selected"):
            data, selection, context, observation = self.domains_fixture(pagerduty=False)
            self.assertReason("egress-route-selection", B._o23_domains, data, selection, context, observation, NOW)

    def registry_fixture(self, lane):
        repos = {"registry-auth": {
            "repository_url": ACCOUNT + ".dkr.ecr.ca-central-1.amazonaws.com/orion-dev-ecr-registry-auth"}}
        payloads = {"E056": {"repositories": repos}}
        if lane == "amazon_ecr":
            doc = {"lane": lane, "inventory_sha256": HC(repos), "pull_config": {"auths": {}},
                   "node_read_sha256": H("ecr-node-read"), "public_fallback": False}
            return doc, {}, payloads
        payloads["E135"] = {"local": "orion-dev-docker-local"}
        application = {"artifactory_host": "artifacts.example.invalid"}
        names = ("cluster_issuer provider_mapping readonly_group tls_ca tls_readback o23_fqdn firewall_route "
                 "bootstrap_ownership policy_namespace private_image").split()
        doc = {"lane": lane, "application": application, "inventory_sha256": HC(repos),
               "domain": "artifacts.example.invalid", "path": "/access/api/v1/oidc/token", "direct_nat": False,
               "public_fallback": False, "group_permissions": ["read"], "repository": "orion-dev-docker-local",
               "ttl_seconds": 3600, "subject": "system:serviceaccount:orion-registry-auth:registry-pull-refresher",
               "destinations": [{"namespace": n, "name": "orion-registry-pull"}
                                for n in ("orion-app", "orion-data", "cosign-system")],
               "issuer": "https://oidc.eks.ca-central-1.amazonaws.com/id/EXAMPLE0123456789",
               "audience": "artifactory", "provider": "orion-dev-eks", "read_group": "orion-readers",
               "policy_controller_namespace": "cosign-system",
               "image": repos["registry-auth"]["repository_url"] + "@sha256:" + H("registry-auth-image"),
               "attestation": {name: H("attestation:" + name) for name in names}}
        return doc, {"comparisons": {"E135": application}}, payloads

    def test_rt_04(self):
        doc, bundle, payloads = self.registry_fixture("jfrog_artifactory")
        with self.subTest(case_id="RT-04.jfrog_lane"):
            self.assertIsNone(B._sec_registry(SCOPE, "jfrog_artifactory", doc, bundle, payloads))
        with self.subTest(case_id="RT-04.ttl"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, ttl_seconds=3599), bundle, payloads)
        with self.subTest(case_id="RT-04.issuer_form"):
            self.assertReason("security-oidc", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, issuer="https://issuer.example.invalid"), bundle, payloads)
        with self.subTest(case_id="RT-04.policy_namespace"):
            self.assertReason("security-registry-target", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, policy_controller_namespace="orion-registry-auth"), bundle, payloads)
        with self.subTest(case_id="RT-04.image_repository"):
            other = ACCOUNT + ".dkr.ecr.ca-central-1.amazonaws.com/orion-dev-ecr-other@sha256:" + H("registry-auth-image")
            self.assertReason("security-private-image", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, image=other), bundle, payloads)
        with self.subTest(case_id="RT-04.attestation_missing"):
            changed = deepcopy(doc)
            del changed["attestation"]["private_image"]
            self.assertReason("security-fields", B._sec_registry, SCOPE, "jfrog_artifactory", changed, bundle, payloads)

    def test_rt_05(self):
        doc, bundle, payloads = self.registry_fixture("amazon_ecr")
        with self.subTest(case_id="RT-05.ecr_lane"):
            self.assertIsNone(B._sec_registry(SCOPE, "amazon_ecr", doc, bundle, payloads))
        with self.subTest(case_id="RT-05.e135_added"):
            self.assertReason("security-ecr-exclusive", B._sec_registry, SCOPE, "amazon_ecr", doc, bundle,
                              dict(payloads, E135={"local": "orion-dev-docker-local"}))
        with self.subTest(case_id="RT-05.pull_config"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "amazon_ecr",
                              dict(doc, pull_config={"auths": {"x.example.invalid": {}}}), bundle, payloads)

    def test_rt_08(self):
        """Python part only (selector exclusivity); CodeBuild permissions are the native A08/A09 lane."""
        doc, bundle, payloads = self.registry_fixture("jfrog_artifactory")
        with self.subTest(case_id="RT-08.jfrog_without_e135"):
            self.assertReason("security-registry", B._sec_registry, SCOPE, "jfrog_artifactory", doc, bundle,
                              {"E056": payloads["E056"]})
        with self.subTest(case_id="RT-08.direct_nat"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "jfrog_artifactory",
                              dict(doc, direct_nat=True), bundle, payloads)
        ecr, ecr_bundle, ecr_payloads = self.registry_fixture("amazon_ecr")
        with self.subTest(case_id="RT-08.ecr_public_fallback"):
            self.assertReason("security-mismatch", B._sec_registry, SCOPE, "amazon_ecr",
                              dict(ecr, public_fallback=True), ecr_bundle, ecr_payloads)

    def test_native_elastic_e113(self):
        """NAT-ELA: refusal before any comparison when E113 is not bound; positive rows are held."""
        with self.assertRaises(B.BindingError) as caught:
            B.bind_elastic_detection(expected_scope=SCOPE, root_phases={}, observation={}, now=NOW,
                                     detection_bytes=b"{}", mapping_bytes=b"{}", approval_ref="AP-ELASTIC-1",
                                     evidence_refs=["EV-ELASTIC-1"])
        self.assertEqual(str(caught.exception), "elastic-transport")


if __name__ == "__main__":
    unittest.main()
