"""The signal table against this repository, against changed copies and against small rendered inventories."""
import json
import re
import unittest

import common
import signal_owners as owners

STATE = {"kind": "Deployment", "metadata": {"name": "kps-kube-state-metrics"}, "spec": {"template": {"spec": {"containers": [{"image": "x"}]}}}}


def text(path):
    return (owners.ROOT / path).read_text(encoding="utf-8")


class SourceTests(unittest.TestCase):
    def test_oneagent_is_the_only_injection_for_dynatrace(self):
        import sys
        sys.path.insert(0, str(owners.ROOT / "cicd/promotion"))
        import release_lock

        choices = {k: "unused" for k in ("log_analytics", "artifact_registry", "event_streaming", "metrics_storage",
                                         "visualization", "secrets_management", "relational_database", "ai_search")}
        selection = {"interface_version": 1, "environment": "prod", "sha256": "a" * 64,
                     "or": dict(choices, gitops="flux_cd", apm="dynatrace", siem="unselected"),
                     "and": dict(opentelemetry_adot=True, kustomize=True, prometheus_collector=True,
                                 sonarqube=True, trivy=True, pagerduty=True),
                     "optional": dict(vault_dynamic_credentials=False, solarwinds_observability=False, bmc_helix=False)}
        current = release_lock.resolve_apm_candidate(selection, project="demo", environment="prod", gitops="flux_cd")
        self.assertEqual((current["instrumentation_owner"], current["trace_route"]), ("dynatrace_oneagent",) * 2)
        self.assertEqual(current["java_injection"], "false")
        self.assertFalse(current["requires_adot"] or current["application_signals"] or current["datadog_agent_required"])
        self.assertEqual([path.split("/")[-1] for path in current["candidate_paths"]],
                         ["dynatrace-operator-values.template.yaml", "dynakube.template.yaml"])

    def test_the_selected_agent_is_the_only_new_exit_of_the_application(self):
        def exits(path):
            policies = [item for item in common.docs(text(path)) if item["kind"] == "NetworkPolicy"]
            self.assertEqual(len(policies), 1)
            spec = policies[0]["spec"]
            self.assertEqual((policies[0]["metadata"]["namespace"], spec["podSelector"], spec["policyTypes"]),
                             ("${project}-app", {"matchLabels": {"app": "${project}-sample-api"}}, ["Egress"]))
            return spec["egress"]
        self.assertEqual(exits("kubernetes/gitops/alternatives/apm/dynakube.template.yaml"), [{"ports": [{"protocol": "TCP", "port": 443}]}])
        agent, = exits("kubernetes/addons/cloudwatch-observability/application-signals-egress.template.yaml")
        self.assertEqual(agent["ports"], [{"protocol": "TCP", "port": 4316}, {"protocol": "TCP", "port": 2000}])
        self.assertEqual(agent["to"], [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "amazon-cloudwatch"}},
                                        "podSelector": {"matchLabels": {"app.kubernetes.io/managed-by": "amazon-cloudwatch-agent-operator",
                                                                        "app.kubernetes.io/instance": "amazon-cloudwatch.cloudwatch-agent"}}}])

    def test_sumo_logic_collects_logs_and_events_only(self):
        values = common.docs(text("kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml"))[0]
        for part in (values["sumologic"]["metrics"], values["sumologic"]["traces"], values["kube-prometheus-stack"], values["opentelemetry-operator"]):
            self.assertIs(part["enabled"], False)
        for part in ("logs", "events"):
            self.assertIsNot(values["sumologic"].get(part, {}).get("enabled"), False)

    def test_repository_follows_the_table(self):
        for profile in owners.TABLE["profiles"]:
            with self.subTest(profile=profile):
                self.assertEqual(owners.source(profile), [])

    def test_every_setting_counts_even_when_it_is_missing(self):
        path = "kubernetes/addons/prometheus/values.yaml"

        def changed(old, new):
            original = text(path)
            self.assertIn(old, original)
            return lambda name: original.replace(old, new) if name == path else text(name)
        self.assertEqual(owners.source("aws_native", changed("kubeEtcd:\n  enabled: false\n", "")), [path + ": kubeEtcd.enabled must be false"])
        self.assertEqual(owners.source("aws_native", changed("nodeExporter:\n  enabled: false", "nodeExporter:\n  enabled: true")), [path + ": nodeExporter.enabled must be false"])

        path = "kubernetes/gitops/alternatives/apm/datadog-operator-values.template.yaml"
        for before, after, key in (
            ("datadogCSIDriver:\n  enabled: false", "datadogCSIDriver:\n  enabled: true", "datadogCSIDriver.enabled"),
            ("    datadogCSIDrivers: false\n", "", "datadogCRDs.crds.datadogCSIDrivers"),
            ('operatorMetricsEnabled: "false"', 'operatorMetricsEnabled: false', "operatorMetricsEnabled"),
        ):
            with self.subTest(key=key):
                errors = owners.source("datadog", changed(before, after))
                self.assertTrue(any(key + " must be " in error for error in errors))

    def test_profiles_differ_only_where_the_design_says_so(self):
        native, datadog = owners.owners("aws_native"), owners.owners("datadog")
        self.assertEqual({name for name in native if native[name] != datadog[name]}, {"traces", "service-objectives", "datadog-container-logs"})
        self.assertEqual((native["traces"]["store"], datadog["traces"]["store"]), ("X-Ray", "Datadog (OTLP)"))

    def test_objectives_have_one_owner(self):
        items = common.docs(text("kubernetes/gitops/alternatives/apm/datadog-objectives.template.yaml"))
        self.assertEqual([item["kind"] for item in items], ["DatadogMonitor", "DatadogSLO", "DatadogMonitor"])
        told = [item["metadata"]["name"] for item in items if "datadog_notification_handle" in json.dumps(item)]
        self.assertEqual(told, ["${project}-api-budget-burn"])
        self.assertIn("${datadog_slo_id}", items[2]["spec"]["query"])
        self.assertRegex(text("infra/services/prod/ca-central-1/external-services/main.tf"), r"!var\.datadog\.apm_enabled")

    def test_keys_are_separated(self):
        agent = common.docs(text("kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml"))[0]
        operator = common.docs(text("kubernetes/gitops/alternatives/apm/datadog-operator-values.template.yaml"))[0]
        self.assertEqual(agent["spec"]["global"]["credentials"], {"apiSecret": {"secretName": "datadog-secret", "keyName": "api-key"}})
        self.assertEqual((operator["apiKeyExistingSecret"], operator["appKeyExistingSecret"]), ("datadog-operator-secret", "datadog-operator-secret"))
        delivery = text("kubernetes/gitops/alternatives/credential-delivery/resolve_delivery.py")
        for name, row in owners.TABLE["secrets"].items():
            self.assertRegex(delivery, r'\("datadog", "%s", \[%s\]\)' % (name, r",\s?".join('"%s"' % key for key in row["keys"])))


class CollectorTests(unittest.TestCase):
    items = {item["kind"]: item for item in common.docs(text("kubernetes/addons/k8s-events/collector.template.yaml"))}

    def test_reads_events_only_and_drops_the_text(self):
        self.assertEqual(self.items["ClusterRole"]["rules"], [{"apiGroups": [""], "resources": ["events"], "verbs": ["get", "list", "watch"]}])
        config = self.items["ConfigMap"]["data"]["fluent-bit.conf"]
        self.assertRegex(config, r"Remove_key\s+message")
        self.assertRegex(config, r"auto_create_group\s+false")
        self.assertNotIn("Kube_Token", config)

    def test_one_reader_with_a_lasting_checkpoint(self):
        spec = self.items["Deployment"]["spec"]
        pod = spec["template"]["spec"]
        self.assertEqual((spec["replicas"], spec["strategy"]["type"]), (1, "Recreate"))
        self.assertIn({"name": "checkpoint", "persistentVolumeClaim": {"claimName": "${project}-k8s-events"}}, pod["volumes"])
        container = pod["containers"][0]["securityContext"]
        self.assertTrue(pod["securityContext"]["runAsNonRoot"] and container["readOnlyRootFilesystem"] and not container["allowPrivilegeEscalation"])
        self.assertEqual(self.items["NetworkPolicy"]["spec"]["podSelector"]["matchLabels"], spec["template"]["metadata"]["labels"])

    def test_alarm_filters_use_fields_that_stay(self):
        catalog = json.loads(text("infra/catalog/alarm-catalog.json"))["groups"]["kubernetes"]["log_filters"]
        self.assertEqual({re.search(r"\$\.(\w+)", row["pattern"])[1] for row in catalog.values()} - {"type", "reason"}, set())


class GrafanaTests(unittest.TestCase):
    def test_sign_in_without_a_secret_and_without_a_default_role(self):
        settings = common.docs(text("kubernetes/addons/grafana/values-sign-in.template.yaml"))[0]["grafana.ini"]
        oauth = settings["auth.generic_oauth"]
        self.assertEqual((oauth["client_secret"], oauth["use_pkce"], oauth["role_attribute_strict"], oauth["allow_assign_grafana_admin"]), ("", True, True, False))
        self.assertEqual((oauth["validate_id_token"], oauth["jwk_set_url"]), (True, "${operator_pool_keys_url}"))
        self.assertTrue(settings["auth"]["disable_login_form"] and not settings["auth.basic"]["enabled"])
        self.assertTrue(all(oauth[name].startswith("https://${operator_pool_domain}/") for name in ("auth_url", "token_url", "api_url")))
        groups = set(re.findall(r"'(grafana-[a-z]+)'", oauth["role_attribute_path"]))
        self.assertEqual(groups, set(re.findall(r"grafana-[a-z]+(?= )", text("infra/modules/dashboard_sign_in/main.tf").split("groups = {")[1].split("}")[0])))

    def test_plugins_without_a_digest_are_not_installed(self):
        plugins = json.loads(text("kubernetes/addons/grafana/plugins.candidate.json"))["plugins"]
        open_ones = [name for name, row in plugins.items() if None in (row["version"], row["sha256"], row["signature"])]
        self.assertEqual(sorted(open_ones), ["grafana-amazonprometheus-datasource", "grafana-redshift-datasource"])
        values = common.docs(text("kubernetes/addons/grafana/values.yaml"))[0]
        self.assertEqual((values["plugins"], values["grafana.ini"]["plugins"]["preinstall_disabled"]), ([], True))


class RenderTests(unittest.TestCase):
    def refused(self, reason, *items, profile="datadog"):
        self.assertTrue(any(reason in line for line in owners.rendered(profile, [STATE, *items])), reason)

    def test_clean_inventory(self):
        self.assertEqual(owners.rendered("datadog", [STATE]), [])

    def test_second_collectors_are_found(self):
        def workload(kind, name, **pod):
            return {"kind": kind, "metadata": {"name": name}, "spec": {"template": {"spec": {"containers": [{"image": "x"}], **pod}}}}
        self.refused("windows", workload("DaemonSet", "agent", nodeSelector={"kubernetes.io/os": "windows"}))
        self.refused("windows", workload("DaemonSet", "cloudwatch-agent-windows"))
        self.refused("node exporter", workload("DaemonSet", "kps-node-exporter"))
        self.refused("must run once", workload("Deployment", "datadog-kube-state-metrics"))
        self.refused("instrumentation", {"kind": "Instrumentation", "metadata": {"name": "java"}})
        self.refused("instrumentation", {"kind": "MutatingWebhookConfiguration", "metadata": {"name": "amazon-cloudwatch-operator"}, "webhooks": [{"rules": [{"resources": ["pods"]}]}]})
        self.refused("another profile", {"kind": "DatadogAgent", "metadata": {"name": "datadog"}}, profile="aws_native")
        self.assertIn("must run once", owners.rendered("datadog", [])[0])
        one = [workload("DaemonSet", "fluent-bit"), workload("DaemonSet", "cloudwatch-agent"), {"kind": "Prometheus", "metadata": {"name": "kps"}}, workload("Deployment", "project-k8s-events")]
        self.assertEqual(owners.rendered("aws_native", [STATE, *one]), [])
        two = [workload("DaemonSet", "log-reader", containers=[{"image": "registry.example.invalid/aws-for-fluent-bit:1"}]), workload("DaemonSet", "cloudwatch-agent-2"),
               {"kind": "Prometheus", "metadata": {"name": "other"}}, workload("Deployment", "other-k8s-events")]
        for first, second, signal in zip(one, two, ("container-logs", "container-metrics", "application-metrics", "kubernetes-events")):
            with self.subTest(signal=signal):
                names = sorted(item["metadata"]["name"] for item in (first, second))
                self.assertEqual(owners.rendered("aws_native", [STATE, *one, second]), [f"second collector of {signal}: {names}"])

    def test_the_result_claims_only_what_was_checked(self):
        for profile in owners.TABLE["profiles"]:
            said, left = owners.summary("rendered", profile).split("Not checked in a render: ")
            rows = {name for name, row in owners.owners(profile).items() if isinstance(row, dict)}
            self.assertEqual(rows - set(left.split(", ")), {name for name in rows if name in said})
            self.assertIn("traces", left.split(", "))
        self.assertNotIn("collector", owners.summary("source", "aws_native"))

    def test_rights(self):
        def role(kind, rule, namespace=None):
            return {"kind": kind, "metadata": {"name": "datadog-operator", "namespace": namespace}, "rules": [rule]}
        self.refused("verb escalate", role("ClusterRole", {"resources": ["clusterroles"], "verbs": ["escalate"]}))
        self.refused("resource secrets", role("ClusterRole", {"resources": ["secrets"], "verbs": ["get"]}))
        self.refused("resource secrets", role("Role", {"resources": ["secrets"], "verbs": ["get"]}, "datadog"))
        named = {"resources": ["secrets"], "verbs": ["get"], "resourceNames": ["datadog-operator-secret"]}
        self.assertEqual(owners.rendered("datadog", [STATE, role("Role", named, "datadog")]), [])
        for change in ({"resourceNames": ["other"]}, {"resourceNames": ["datadog-secret", "other"]}, {"resourceNames": []}, {"verbs": ["get", "update"]}, {"verbs": ["delete"]}, {"verbs": ["get", "list"]}):
            with self.subTest(change=str(change)):
                self.refused("resource secrets", role("Role", {**named, **change}, "datadog"))


if __name__ == "__main__":
    unittest.main()
