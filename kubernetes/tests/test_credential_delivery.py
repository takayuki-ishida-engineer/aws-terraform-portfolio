"""Batch 12A N04: credential delivery projection and fixed templates (SA03; written, not run).

Projection only: resolve_delivery is called with a fixed synthetic scope (orion /
000000000000, a synthetic account), a strict selection and the reviewed catalog read from
the repository without modification. Expected deliveries are written here from the SA03
table, never built from the resolver output. Templates are read as text and never rendered
or executed. RT-06/RT-07 are a static lane: the refresher in the registry template is a
script inside a ConfigMap with no reviewed import seam, so its behaviour is not exercised.
Security comparisons (N06) and native policy checks (A08/A09) are separate.

Implemented: CRD-01..10 (CRD-02 and CRD-10 negative part only), RT-06, RT-07 (static).
Held (SOURCE_GAP, reported): rejection of every unknown benign catalog/entry field
(CRD-02) and of nested or arbitrarily named credential fields (CRD-10); the resolver checks
only the listed names at each level.
Tests: NOT EXECUTED / Runtime: NOT VERIFIED / Activation: BLOCKED.
"""
import copy
import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
DELIVERY = ROOT / "kubernetes/gitops/alternatives/credential-delivery"
CSI_TEMPLATE = "kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.template.yaml"
VSO_TEMPLATE = "kubernetes/gitops/alternatives/credential-delivery/vendor-vso-sync.template.yaml"
SCOPE = {"project": "orion", "environment": "dev", "account_id": "000000000000", "region": "ca-central-1",
         "partition": "aws"}
ALWAYS = ["B09_SELECTION_PROJECTION_PENDING", "B10_TRUSTED_HANDOFF_PENDING", "B11_SECURITY_RUNTIME_PENDING"]
# Fixed observation instants for the AppDynamics OTIS cutoff (SA03 CRD-08).
BEFORE_CUTOFF = "2027-03-31T23:59:59Z"
AT_CUTOFF = "2027-04-01T00:00:00Z"
AFTER_CUTOFF = "2027-04-01T00:00:01Z"
ROWS = {
    "datadog-agent": ("datadog", "datadog-secret", ["api-key"]),
    "datadog-operator": ("datadog", "datadog-operator-secret", ["api-key", "app-key"]),
    "datadog-relay": ("orion-observability", "datadog-secret", ["api-key"]),
    "dynatrace": ("dynatrace", "dynakube-tokens", ["apiToken", "dataIngestToken"]),
    "newrelic": ("orion-observability", "newrelic-license", ["license-key"]),
    "splunk-observability": ("orion-observability", "splunk-otel-collector", ["splunk_observability_access_token"]),
    "appdynamics-otis": ("orion-observability", "orion-appdynamics-otel", ["x-api-key"]),
    "pagerduty": ("monitoring", "pagerduty-routing-key", ["routing-key"]),
}


def load_resolver():
    spec = importlib.util.spec_from_file_location("_n04_resolve_delivery", DELIVERY / "resolve_delivery.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.resolve_delivery


def catalog():
    return json.loads((DELIVERY / "vendor-csi-sync.parameters.json").read_text(encoding="utf-8"))


def selection(environment="dev", or_changes=None, pagerduty=False, solarwinds=False, dynamic=False):
    choices = {"apm": "cloudwatch_application_signals", "siem": "unselected",
               "secrets_management": "aws_secrets_manager", "relational_database": "rds_postgresql"}
    choices.update(or_changes or {})
    return {"interface_version": 1, "environment": environment, "or": choices, "and": {"pagerduty": pagerduty},
            "optional": {"solarwinds_observability": solarwinds, "vault_dynamic_credentials": dynamic}}


def delivery(purpose, backend="aws_secrets_manager"):
    namespace, destination, keys = ROWS[purpose]
    return {"purpose": purpose, "namespace": namespace, "service_account": "orion-" + purpose + "-secret-sync",
            "destination": destination, "keys": keys, "backend": backend,
            "template": CSI_TEMPLATE if backend == "aws_secrets_manager" else VSO_TEMPLATE,
            "identity_purpose": purpose}


def result(deliveries=(), extra=(), backend="aws_secrets_manager", dynamic=False):
    vault = backend == "hashicorp_vault"
    csi = backend == "aws_secrets_manager" and bool(deliveries)
    blockers = set(ALWAYS) | set(extra)
    if vault:
        blockers.add("VSO_FIXED_CRD_UNVERIFIED")
    if dynamic:
        blockers.add("O29_SQL_CONTRACT_PENDING")
    if csi:
        blockers.add("B11_CSI_ADMISSION_IMAGE_PENDING")
    components = "kubernetes/apps/sample-api/components/"
    return {"backend": backend, "application_component": components + ("secrets-vault" if vault else "secrets-aws"),
            "database_auth_mode": "vault_dynamic" if dynamic else "iam",
            "database_component": components + ("database-vault" if dynamic else "database-iam"),
            "vendor_deliveries": [delivery(p, backend) for p in deliveries], "csi_vendor_sync_enabled": csi,
            "blockers": sorted(blockers), "activation_permitted": False}


class CredentialProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resolve = staticmethod(load_resolver())

    def setUp(self):
        self.violations = []
        for target in ("subprocess.run", "subprocess.Popen", "subprocess.check_output",
                       "socket.create_connection", "urllib.request.urlopen"):
            patcher = mock.patch(target, side_effect=lambda *a, _t=target, **k: self.violations.append(_t))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: self.assertEqual(self.violations, []))

    def project(self, selection_=None, routes=None, catalog_=None, scope=None):
        return self.resolve(selection=selection_ or selection(), scope=scope or dict(SCOPE),
                            route_context={} if routes is None else routes,
                            catalog=catalog() if catalog_ is None else catalog_)

    def assertCode(self, code, **kwargs):
        with self.assertRaises(ValueError) as caught:
            self.project(**kwargs)
        self.assertEqual(str(caught.exception), code)

    def assertProjection(self, actual, expected):
        self.assertEqual(actual, expected)
        self.assertIs(actual["activation_permitted"], False)
        self.assertEqual(actual["blockers"], sorted(actual["blockers"]))
        self.assertNotIn("arn:aws", json.dumps(actual))

    def test_crd_01(self):
        cases = {
            "unselected": (selection(), {}, ()),
            "datadog_apm": (selection(or_changes={"apm": "datadog"}), {}, ("datadog-agent", "datadog-operator", "datadog-relay")),
            "dynatrace": (selection(or_changes={"apm": "dynatrace"}), {}, ("dynatrace",)),
            "new_relic": (selection(or_changes={"apm": "new_relic"}), {}, ("newrelic",)),
            "splunk_observability": (selection(or_changes={"apm": "splunk_observability_cloud"}), {},
                                     ("splunk-observability",)),
            "appdynamics_otis": (selection(or_changes={"apm": "splunk_appdynamics"}),
                                 {"appdynamics_route": "otis_direct", "as_of_utc": BEFORE_CUTOFF},
                                 ("appdynamics-otis",)),
            "pagerduty": (selection(pagerduty=True), {"pagerduty_alertmanager": True}, ("pagerduty",)),
            "datadog_siem_only": (selection(or_changes={"siem": "datadog_cloud_siem"}), {}, ()),
            "datadog_apm_and_siem": (selection(or_changes={"apm": "datadog", "siem": "datadog_cloud_siem"}), {},
                                     ("datadog-agent", "datadog-operator", "datadog-relay")),
        }
        for case, (selection_, routes, purposes) in cases.items():
            with self.subTest(case_id="CRD-01." + case):
                self.assertProjection(self.project(selection_, routes), result(purposes))
        with self.subTest(case_id="CRD-01.relay_never_app_key"):
            relay = self.project(selection(or_changes={"apm": "datadog"}))["vendor_deliveries"][2]
            self.assertEqual((relay["purpose"], relay["keys"]), ("datadog-relay", ["api-key"]))
        with self.subTest(case_id="CRD-01.agent_key_order"):
            changed = catalog()
            changed["entries"]["datadog-agent"]["keys"] = ["app-key", "api-key"]
            self.assertCode("INVALID_PROJECTION", selection_=selection(or_changes={"apm": "datadog"}), catalog_=changed)
        # Agent and Operator have separate Secrets. The list of each is exact: nothing more, nothing less, no other order.
        wrong = {
            "agent_extra_key": ("datadog-agent", "keys", ["api-key", "app-key"]), "agent_other_key": ("datadog-agent", "keys", ["app-key"]),
            "agent_without_key": ("datadog-agent", "keys", []), "relay_extra_key": ("datadog-relay", "keys", ["api-key", "app-key"]),
            "operator_key_order": ("datadog-operator", "keys", ["app-key", "api-key"]), "operator_missing_key": ("datadog-operator", "keys", ["api-key"]),
            "operator_extra_key": ("datadog-operator", "keys", ["api-key", "app-key", "other-key"]),
            "operator_shares_the_agent_secret": ("datadog-operator", "destination", "datadog-secret"),
            "agent_reads_the_operator_secret": ("datadog-agent", "destination", "datadog-operator-secret"),
        }
        for case, (purpose, field, value) in wrong.items():
            with self.subTest(case_id="CRD-01." + case):
                changed = catalog()
                self.assertNotEqual(changed["entries"][purpose][field], value)
                changed["entries"][purpose][field] = value
                self.assertCode("INVALID_PROJECTION", selection_=selection(or_changes={"apm": "datadog"}), catalog_=changed)

    def test_crd_02(self):
        with self.subTest(case_id="CRD-02.extra_purpose"):
            changed = catalog()
            changed["entries"]["extra"] = copy.deepcopy(changed["entries"]["dynatrace"])
            self.assertCode("INVALID_PURPOSES", catalog_=changed)
        with self.subTest(case_id="CRD-02.selection_match_unknown_key"):
            changed = catalog()
            changed["entries"]["newrelic"]["selection_match"]["note"] = "x"
            self.assertCode("INVALID_MATCH", catalog_=changed)
        with self.subTest(case_id="CRD-02.selection_match_value_type"):
            changed = catalog()
            changed["entries"]["pagerduty"]["selection_match"]["value"] = 1
            self.assertCode("INVALID_MATCH", catalog_=changed)
        with self.subTest(case_id="CRD-02.route_flag_integer"):
            self.assertCode("INVALID_ROUTE_FLAG", selection_=selection(pagerduty=True),
                            routes={"pagerduty_alertmanager": 1})
        with self.subTest(case_id="CRD-02.unknown_route_field"):
            self.assertCode("INVALID_ROUTE_CONTEXT", routes={"pagerduty_alertmanager": True, "override": True})
        with self.subTest(case_id="CRD-02.install_true"):
            changed = catalog()
            changed["install"] = True
            self.assertCode("INVALID_CATALOG", catalog_=changed)
        with self.subTest(case_id="CRD-02.backend_template"):
            changed = catalog()
            changed["backends"]["aws_secrets_manager"] = "kubernetes/other.yaml"
            self.assertCode("INVALID_CATALOG", catalog_=changed)
        with self.subTest(case_id="CRD-02.route_flag_is_not_authority"):
            projected = self.project(selection(pagerduty=True), {"pagerduty_alertmanager": True})
            self.assertIs(projected["activation_permitted"], False)
            self.assertTrue(set(ALWAYS) <= set(projected["blockers"]))

    def test_crd_03(self):
        with self.subTest(case_id="CRD-03.app_component_file_only"):
            self.assertProjection(self.project(), result())
            app_spc = (ROOT / "kubernetes/apps/sample-api/components/secrets-aws/secretproviderclass.yaml").read_text()
            self.assertNotIn("secretObjects", app_spc)
        with self.subTest(case_id="CRD-03.vendor_selects_csi"):
            projected = self.project(selection(or_changes={"apm": "dynatrace"}))
            self.assertIs(projected["csi_vendor_sync_enabled"], True)
        with self.subTest(case_id="CRD-03.vault_backend_not_csi"):
            vault = selection(or_changes={"apm": "dynatrace", "secrets_management": "hashicorp_vault"})
            self.assertProjection(self.project(vault), result(("dynatrace",), backend="hashicorp_vault"))
        lines = (ROOT / CSI_TEMPLATE).read_text(encoding="utf-8").splitlines()
        fixed = {24: "  secretObjects:", 36: "  replicas: 2", 53: "        runAsNonRoot: true",
                 65: "            readOnlyRootFilesystem: true", 78: "              readOnly: true",
                 81: "          csi:", 82: "            driver: secrets-store.csi.k8s.io",
                 83: "            readOnly: true", 93: "  minAvailable: 1"}
        for number, text in fixed.items():
            with self.subTest(case_id="CRD-03.csi_line_{}".format(number)):
                self.assertEqual(lines[number - 1], text)
        with self.subTest(case_id="CRD-03.network_isolated"):
            self.assertEqual(lines[107:109], ["  ingress: []", "  egress: []"])

    def test_crd_04(self):
        """N04 part: the projection carries a dedicated identity purpose; the image is a placeholder."""
        for purpose, apm in (("dynatrace", "dynatrace"), ("newrelic", "new_relic")):
            with self.subTest(case_id="CRD-04.identity." + purpose):
                item, = self.project(selection(or_changes={"apm": apm}))["vendor_deliveries"]
                self.assertEqual((item["identity_purpose"], item["service_account"]),
                                 (purpose, "orion-" + purpose + "-secret-sync"))
        text = (ROOT / CSI_TEMPLATE).read_text(encoding="utf-8")
        with self.subTest(case_id="CRD-04.private_image_placeholder"):
            self.assertIn('          image: "${sync_image}"\n', text)
            self.assertNotIn("public.ecr.aws", text)
            self.assertEqual(catalog()["image"]["binding"],
                             "Require approved private ECR digest, provenance, license, architecture and "
                             "nonroot sleep compatibility. No public fallback.")

    def test_crd_05(self):
        vault = selection(or_changes={"apm": "new_relic", "secrets_management": "hashicorp_vault"})
        with self.subTest(case_id="CRD-05.vault_lane"):
            self.assertProjection(self.project(vault), result(("newrelic",), backend="hashicorp_vault"))
        rules = catalog()["vault_delivery"]
        with self.subTest(case_id="CRD-05.vault_contract"):
            self.assertEqual({k: rules[k] for k in ("backend", "install", "auth_mount", "kv_mount", "audience",
                                                    "path_pattern", "role_pattern", "policy_pattern",
                                                    "connection_ref", "refresh_after")},
                             {"backend": "hashicorp_vault", "install": False, "auth_mount": "kubernetes",
                              "kv_mount": "kv", "audience": "vault", "path_pattern": "vendors/<purpose>/credential",
                              "role_pattern": "vendor-<purpose>", "policy_pattern": "vendor-<purpose>-read",
                              "connection_ref": "vault-secrets-operator-system/default", "refresh_after": "60s"})
        lines = (ROOT / VSO_TEMPLATE).read_text(encoding="utf-8").splitlines()
        fixed = {15: "  vaultConnectionRef: vault-secrets-operator-system/default", 18: "  method: kubernetes",
                 19: "  mount: kubernetes", 21: '    role: "${vault_vendor_role}"', 24: "      - vault",
                 33: "  mount: kv", 34: "  type: kv-v2", 35: '  path: "${vault_vendor_path}"'}
        for number, text in fixed.items():
            with self.subTest(case_id="CRD-05.vso_line_{}".format(number)):
                self.assertEqual(lines[number - 1], text)

    def test_crd_06(self):
        for purpose, apm in (("datadog-agent", "datadog"), ("dynatrace", "dynatrace")):
            with self.subTest(case_id="CRD-06.keys." + purpose):
                items = self.project(selection(or_changes={"apm": apm}))["vendor_deliveries"]
                self.assertEqual(items[0]["keys"], catalog()["entries"][purpose]["keys"])
                self.assertEqual(items[0]["keys"], ROWS[purpose][2])
        with self.subTest(case_id="CRD-06.dynamic"):
            dynamic = selection(or_changes={"secrets_management": "hashicorp_vault"}, dynamic=True)
            self.assertProjection(self.project(dynamic), result(backend="hashicorp_vault", dynamic=True))
        with self.subTest(case_id="CRD-06.dynamic_requires_vault"):
            self.assertCode("DYNAMIC_REQUIRES_VAULT", selection_=selection(dynamic=True))
        text = (ROOT / VSO_TEMPLATE).read_text(encoding="utf-8")
        with self.subTest(case_id="CRD-06.destination_exclusive"):
            self.assertIn("    create: true\n    overwrite: false\n    type: Opaque\n", text)
            self.assertIn("      excludeRaw: true\n", text)

    def test_crd_07(self):
        """N04 part: rotation is metadata only; the projection executes nothing."""
        for purpose, entry in catalog()["entries"].items():
            with self.subTest(case_id="CRD-07.rotation_mode." + purpose):
                self.assertEqual(entry["rotation_mode"], "reviewed_consumer_reload_required")
        with self.subTest(case_id="CRD-07.no_lifecycle_fields"):
            projected = self.project(selection(or_changes={"apm": "dynatrace"}))
            self.assertEqual(set(projected), {"backend", "application_component", "database_auth_mode",
                                              "database_component", "vendor_deliveries", "csi_vendor_sync_enabled",
                                              "blockers", "activation_permitted"})

    def test_crd_08(self):
        otis = selection(or_changes={"apm": "splunk_appdynamics"})
        cases = {
            "sumologic_route_true": (selection(or_changes={"siem": "sumo_logic_cloud_siem"}),
                                     {"sumologic_collector": True}, (), ["NAMESPACE_UNRESOLVED:sumologic"]),
            "sumologic_route_missing": (selection(or_changes={"siem": "sumo_logic_cloud_siem"}), {}, (),
                                        ["NAMESPACE_UNRESOLVED:sumologic", "ROUTE_REQUIRED:sumologic"]),
            "solarwinds_route_true": (selection(solarwinds=True), {"solarwinds_hybrid": True}, (),
                                      ["NAMESPACE_UNRESOLVED:solarwinds"]),
            "pagerduty_route_false": (selection(pagerduty=True), {"pagerduty_alertmanager": False}, (),
                                      ["ROUTE_REQUIRED:pagerduty"]),
            "otis_before_cutoff": (otis, {"appdynamics_route": "otis_direct", "as_of_utc": BEFORE_CUTOFF},
                                   ("appdynamics-otis",), []),
            "otis_at_cutoff": (otis, {"appdynamics_route": "otis_direct", "as_of_utc": AT_CUTOFF}, (),
                               ["OTIS_SCOPE_OR_CUTOFF_BLOCKED:appdynamics-otis"]),
            "otis_after_cutoff": (otis, {"appdynamics_route": "otis_direct", "as_of_utc": AFTER_CUTOFF}, (),
                                  ["OTIS_SCOPE_OR_CUTOFF_BLOCKED:appdynamics-otis"]),
            "otig_gateway": (otis, {"appdynamics_route": "otig_gateway", "as_of_utc": BEFORE_CUTOFF}, (),
                             ["OTIG_EXTERNAL_CONTRACT_PENDING:appdynamics-otis"]),
        }
        for case, (selection_, routes, purposes, extra) in cases.items():
            with self.subTest(case_id="CRD-08." + case):
                self.assertProjection(self.project(selection_, routes), result(purposes, extra))
        with self.subTest(case_id="CRD-08.otis_not_dev"):
            stg = dict(SCOPE, environment="stg")
            projected = self.project(selection("stg", {"apm": "splunk_appdynamics"}),
                                     {"appdynamics_route": "otis_direct", "as_of_utc": BEFORE_CUTOFF}, scope=stg)
            self.assertEqual(projected, result((), ["OTIS_SCOPE_OR_CUTOFF_BLOCKED:appdynamics-otis"]))
        with self.subTest(case_id="CRD-08.appdynamics_context_required"):
            self.assertCode("APPDYNAMICS_CONTEXT_REQUIRED", selection_=otis, routes={"appdynamics_route": "otis_direct"})
        with self.subTest(case_id="CRD-08.timestamp_not_utc"):
            self.assertCode("INVALID_UTC_TIMESTAMP", selection_=otis,
                            routes={"appdynamics_route": "otis_direct", "as_of_utc": "2027-03-31T23:59:59-05:00"})
        with self.subTest(case_id="CRD-08.unknown_route"):
            self.assertCode("INVALID_APPDYNAMICS_ROUTE", selection_=otis,
                            routes={"appdynamics_route": "direct", "as_of_utc": BEFORE_CUTOFF})

    def test_crd_09(self):
        for purpose in ("firehose", "metric-streams", "security-lake", "eck", "jfrog-pull", "jfrog-bootstrap",
                        "bmc", "database-master"):
            with self.subTest(case_id="CRD-09." + purpose):
                changed = catalog()
                changed["entries"][purpose] = copy.deepcopy(changed["entries"]["pagerduty"])
                changed["entries"][purpose]["identity_purpose"] = purpose
                self.assertCode("INVALID_PURPOSES", catalog_=changed)

    def test_crd_10(self):
        """Negative part only: the listed credential names at the levels the resolver checks."""
        selections = {"or.token": ("or", "token"), "and.password": ("and", "password"),
                      "optional.vault_token": ("optional", "vault_token")}
        for case, (section, key) in selections.items():
            with self.subTest(case_id="CRD-10.selection." + case):
                changed = selection()
                changed[section][key] = "dummy"
                self.assertCode("CREDENTIAL_INPUT_FORBIDDEN", selection_=changed)
        with self.subTest(case_id="CRD-10.catalog.credentials"):
            changed = catalog()
            changed["credentials"] = "dummy"
            self.assertCode("CREDENTIAL_INPUT_FORBIDDEN", catalog_=changed)
        with self.subTest(case_id="CRD-10.entry.secret_arn"):
            changed = catalog()
            changed["entries"]["dynatrace"]["secret_arn"] = "dummy"
            self.assertCode("CREDENTIAL_INPUT_FORBIDDEN", catalog_=changed)
        with self.subTest(case_id="CRD-10.entry.secret_value"):
            changed = catalog()
            changed["entries"]["pagerduty"]["secret_value"] = "dummy"
            self.assertCode("CREDENTIAL_INPUT_FORBIDDEN", catalog_=changed)

    def test_rt_06(self):
        """Static lane: the refresher transport rules as fixed text (no import seam, not executed)."""
        text = (ROOT / "kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml").read_text(
            encoding="utf-8")
        fixed = [
            "    def mounted(directory, name, limit):\n",
            "            require(os.readlink(name, dir_fd=base) == \"..data/\" + name)\n",
            "                    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= limit)\n",
            "    class NoRedirect(urllib.request.HTTPRedirectHandler):\n        def redirect_request(self, *args):\n"
            "            raise ValueError()\n",
            "    def send(url, context, method, headers, data, limit):\n"
            "        context.minimum_version = ssl.TLSVersion.TLSv1_2\n"
            "        require(context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED)\n",
            "urllib.request.ProxyHandler({}), NoRedirect(),\n",
            "            require(response.status == 200 and response.geturl() == url)\n",
            "            result = json.loads(raw.decode(\"utf-8\"), object_pairs_hook=unique,\n",
            "            exchange = send(\"https://\" + host + \"/access/api/v1/oidc/token\", ssl.create_default_context(),\n",
            "            require(type(ttl) is int and 2400 < ttl <= 3600 and exchange.get(\"token_type\", \"Bearer\") == \"Bearer\")\n",
            "            require(re.fullmatch(r\"[a-zA-Z0-9._@+-]{1,128}\", user) and re.fullmatch(\"[!-~]{1,65536}\", token))\n",
        ]
        for index, line in enumerate(fixed):
            with self.subTest(case_id="RT-06.fixed_{}".format(index)):
                self.assertEqual(text.count(line), 1, line)
        with self.subTest(case_id="RT-06.no_import_seam"):
            self.assertIn('    if __name__ == "__main__":\n        raise SystemExit(main())\n', text)
            self.assertNotIn("verify_mode = ssl.CERT_NONE", text)
            self.assertNotIn("check_hostname = False", text)

    def test_rt_07(self):
        """Static lane: exact namespaces and verbs, no create, response identity checked per PATCH."""
        text = (ROOT / "kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml").read_text(
            encoding="utf-8")
        rule = ('rules:\n  - apiGroups: [""]\n    resources: ["secrets"]\n'
                '    resourceNames: ["${project}-registry-pull"]\n    verbs: ["get", "patch", "update"]\n')
        with self.subTest(case_id="RT-07.roles"):
            self.assertEqual(text.count(rule), 3)
            self.assertNotIn('"create"', text)
            for namespace in ('"${project}-app"', '"${project}-data"', '"${policy_controller_namespace}"'):
                self.assertIn("kind: Role\nmetadata:\n  name: registry-pull-refresher\n  namespace: " + namespace, text)
        fixed = [
            "            targets = [project + \"-app\", project + \"-data\", \"${policy_controller_namespace}\"]\n",
            "            require(os.environ[\"TARGET_NAMESPACES\"] == \" \".join(targets) and len(set(targets)) == 3)\n",
            "                        and result[\"metadata\"][\"name\"] == name and result[\"metadata\"][\"namespace\"] == ns)\n",
            "            print(\"REFRESHED\", count)\n",
            "            print(\"PATCH_INCOMPLETE\" if patching else \"REFRESH_FAILED\", count)\n",
        ]
        for index, line in enumerate(fixed):
            with self.subTest(case_id="RT-07.fixed_{}".format(index)):
                self.assertEqual(text.count(line), 1, line)


if __name__ == "__main__":
    unittest.main()
