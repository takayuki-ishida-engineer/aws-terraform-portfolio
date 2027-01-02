"""Check who collects which signal (infra/catalog/signal-owners.json). Offline: files in, findings out, exit code 3.

  signal_owners.py source <profile>                      values and templates of this repository
  signal_owners.py rendered <profile> <manifests.json>   reviewed render of all monitoring add-ons, as one JSON list

One signal has one collector per profile. A feature that would collect it a second time must be switched off in writing; a
missing setting counts as a finding, because a chart default can change. A render shows only a part of the signals: the
result names them. It proves no collector that AWS installs itself and no collector of another signal.
"""
import json
from pathlib import Path
import sys

import common

ROOT = Path(__file__).resolve().parents[2]
TABLE = json.loads((ROOT / "infra/catalog/signal-owners.json").read_text(encoding="utf-8"))


# Collectors that a render can show twice: kind of the object, and a word in its name or its images.
COUNTED = {"container-metrics": ("DaemonSet", "cloudwatch-agent"), "application-metrics": ("Prometheus", ""), "container-logs": ("DaemonSet", "fluent-bit"),
           "kubernetes-events": ("Deployment", "k8s-events")}


def value(document, path):
    for name in path.split("."):
        if not isinstance(document, dict) or name not in document:
            return None
        document = document[name]
    return document


def owners(profile):
    """Table of one profile. A text instead of a row is another profile or a written refusal."""
    rows = {}
    for name, row in TABLE["signals"].items():
        entry = row[profile]
        rows[name] = row[entry] if isinstance(entry, str) and entry in TABLE["profiles"] else entry
    return rows


def source(profile, read=None):
    read = read or (lambda path: (ROOT / path).read_text(encoding="utf-8"))
    found = []
    for path, settings in {**TABLE["settings"]["both"], **TABLE["settings"].get(profile, {})}.items():
        document = common.docs(read(path))[0]
        found += [f"{path}: {name} must be {json.dumps(wanted)}" for name, wanted in settings.items() if type(value(document, name)) is not type(wanted) or value(document, name) != wanted]
    if profile == "datadog" and "X-Ray" in json.dumps(owners(profile)):
        found.append("X-Ray belongs to the AWS native profile")
    return found


def rendered(profile, items):
    found, state_metrics = [], []
    for item in items:
        kind, name = item["kind"], item["metadata"]["name"]
        text = json.dumps(item.get("spec", {})).lower()
        pod = item.get("spec", {}).get("template", {}).get("spec", {})
        if kind in ("DaemonSet", "Deployment", "StatefulSet"):
            if "windows" in name.lower() or pod.get("nodeSelector", {}).get("kubernetes.io/os") == "windows" or "windows" in json.dumps([c.get("image", "") for c in pod.get("containers", [])]).lower():
                found.append(f"windows workload: {kind}/{name}")
            if "node-exporter" in name:
                found.append(f"node exporter: {kind}/{name}")
            if kind == "Deployment" and "kube-state-metrics" in name:
                state_metrics.append(name)
        if kind == "Instrumentation":
            found.append(f"automatic instrumentation: {name}")
        if kind == "MutatingWebhookConfiguration" and "cloudwatch" in name and any("pods" in rule.get("resources", []) for hook in item.get("webhooks", []) for rule in hook.get("rules", [])):
            found.append(f"automatic instrumentation: {name}")
        if kind == "DatadogAgent" and profile != "datadog":
            found.append(f"Datadog in another profile: {name}")
        if kind in ("ClusterRole", "Role"):
            found += rights(kind, name, item["metadata"].get("namespace"), item.get("rules") or [])
        if '"auto_monitor": true' in text or '"monitorallservices": true' in text:
            found.append(f"automatic instrumentation: {kind}/{name}")
    for signal, (wanted, word) in COUNTED.items():
        names = sorted(item["metadata"]["name"] for item in items if item["kind"] == wanted and word in " ".join(
            [item["metadata"]["name"], *(c.get("image", "") for c in value(item, "spec.template.spec.containers") or [])]))
        if len(names) > 1:
            found.append(f"second collector of {signal}: {names}")
    if len(state_metrics) != 1:
        found.append(f"kube-state-metrics must run once, found {sorted(state_metrics)}")
    return found


def rights(kind, name, namespace, rules):
    limits, found = TABLE["rights"], []
    for rule in rules:
        for word in sorted(set(rule.get("verbs", [])) & set(limits["refused_verbs"])):
            found.append(f"rights: {kind}/{name} verb {word}")
        for word in sorted(set(rule.get("resources", [])) & set(limits["refused_resources"])):
            names = set(rule.get("resourceNames") or [])
            if not (word == "secrets" and kind == "Role" and namespace == limits["secrets_namespace"] and names and names <= set(TABLE["secrets"]) and set(rule["verbs"]) == {"get"}):
                found.append(f"rights: {kind}/{name} resource {word}")
    return found


def summary(mode, profile):
    """What a result without a finding says, and what it leaves open."""
    if mode == "source":
        return "no finding: every file has the settings of infra/catalog/signal-owners.json"
    rest = sorted(name for name, row in owners(profile).items() if isinstance(row, dict) and name not in {*COUNTED, "kubernetes-state"})
    return f"no finding: one collector of kubernetes-state, no second one of {', '.join(sorted(COUNTED))}. Not checked in a render: {', '.join(rest)}"


if __name__ == "__main__":
    mode, chosen = sys.argv[1:3]
    result = source(chosen) if mode == "source" else rendered(chosen, common.parse(Path(sys.argv[3]).read_text(encoding="utf-8")))
    print("\n".join(result) or summary(mode, chosen))
    sys.exit(3 if result else 0)
