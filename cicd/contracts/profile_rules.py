"""The 17 validity rules of an environment profile, its effective flags, and the limits of the account it would use.

A rule answers FAILED (the choice is forbidden) or OPEN (a decision or a fact is missing). OPEN is never a pass.
infra/catalog/profiles/contracts.json holds the eight reviewed profiles. Nothing here selects or activates anything.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = {"profiles": "infra/catalog/profiles/contracts.json", "capabilities": "infra/catalog/capabilities.json",
         "dependencies": "infra/catalog/dependencies.json", "directories": "infra/catalog/directories.json",
         "external": "infra/catalog/external_prerequisites.json", "limits": "infra/catalog/account-limits.json",
         "ownership": "infra/catalog/ownership.json"}
PENDING = "OWNER_DECISION_PENDING"
# A phase that only exists together with another root. The design counts two network phases for the profile minimal.
PARTNER = {"network:protected-routes": "network-protection"}
# Ordered from weak to strong. A strict profile is never below its baseline.
ORDER = {"kms_mode": ["aws_managed", "customer_managed"], "backup.vault_lock_mode": ["governance", "compliance"],
         "k8s.network_policy_mode": ["np1", "np2b"]}
SECURITY = ("backup.air_gapped_vault", "backup.vault_lock_mode", "certificate.p0_03_rotation", "k8s.network_policy_mode", "kms_mode",
            "security.cluster_signature_verification", "security.macie", "security.network_firewall", "security.securityhub_unified",
            "security.waf_bot_control")


def load(root=ROOT):
    return {name: json.loads((Path(root) / path).read_text(encoding="utf-8")) for name, path in FILES.items()}


def decide(expr, profile, catalog):
    """True, False or None (undecided) for one predicate of the dependency catalog."""
    (operator, value), = expr.items()
    if operator == "all":
        answers = [decide(item, profile, catalog) for item in value]
        return False if False in answers else None if None in answers else True
    if operator == "sel":
        return value in profile["roots_selected"]
    if operator == "cap":
        return profile["capabilities"].get(value)
    if operator == "route":
        return profile["profile_id"] in catalog["profiles"]["route_catalog_selection"][value]
    if operator == "eq":
        kind, name = value[0].split(":", 1)
        actual = profile[{"flag": "flags", "identity_source": "identity_sources", "backend_mode": "backend_modes"}[kind]].get(name)
        return None if actual in (None, PENDING) else type(actual) is type(value[1]) and actual == value[1]
    return None  # approved and key_consumer need a record that a profile cannot supply


def missing_producers(profile, catalog):
    """Edges whose consumer is selected and needed while its producer is not selected (PV-16)."""
    roots = {row["root_id"]: row for row in catalog["directories"]["roots"]}
    selected = {f"{root}:{phase}" for root in profile["roots_selected"] for phase in roots[root]["phases"]}
    selected -= {phase for phase, partner in PARTNER.items() if partner not in profile["roots_selected"]}
    predicates = catalog["dependencies"]["predicates"]
    return sorted(edge["edge_id"] for edge in catalog["dependencies"]["phase_edges"]
                  if edge["consumer"] in selected and edge["producer"] not in selected
                  and (edge["required_when"] is None or decide(predicates[edge["required_when"]]["expr"], profile, catalog) is True))


def findings(profile, catalog):
    """{rule: "FAILED" | "OPEN"} for every rule that does not hold."""
    flag, has, roots = profile["flags"], profile["capabilities"], set(profile["roots_selected"])
    approved, strict = set(profile.get("owner_approvals", {})), profile["security_profile"] == "strict"
    region = catalog["external"]["region_capabilities"]
    found = {}

    def rule(name, holds, waits=False):
        if not holds:
            found[name] = "FAILED"
        elif waits:
            found[name] = "OPEN"

    rule("PV-01", not strict or (flag["security.network_firewall"] is flag["security.macie"] is flag["security.cluster_signature_verification"] is True
                                 and flag["kms_mode"] == "customer_managed"))
    rule("PV-02", not flag["security.exposure_findings_automation"] or (flag["security.securityhub_unified"] and "D-10" in approved))
    rule("PV-03", not flag["edge.origin_mtls"] or (flag["edge.cloudfront"] and has["pki"]))
    rule("PV-04", not flag["certificate.origin_mtls_automation"] or flag["edge.origin_mtls"])
    rule("PV-05", not flag["certificate.p0_03_rotation"] or has["pki"])
    vendor = flag["observability.profile"] == "datadog"
    rule("PV-06", not vendor or flag["security.network_firewall"], waits=vendor)  # B-09: the FQDN list is an external input
    rule("PV-07", flag["k8s.network_policy_mode"] == "np1" and flag["k8s.vpc_cni_network_policy"] is False)
    rule("PV-08", flag["database.engine"] == ("rds" if profile["scope"]["environment"] == "dev" else "aurora"))
    rule("PV-09", flag["api.v7_backend"] != "private_nlb" or (has["pki"] and "platform" in roots))
    function = flag["api.v7_backend"] == "lambda"
    rule("PV-10", not function or "serverless-api" in roots, waits=function)  # the accepted reference is an input
    rule("PV-11", flag["backup.vault_lock_mode"] != "compliance" or (strict and "D-13" in approved))
    rule("PV-12", not flag["backup.air_gapped_vault"] or strict)
    wish = flag["observability.investigations"]
    rule("PV-13", wish is not True or region["observability.investigations"].get(profile["scope"]["region"]) == "DOCUMENTED", waits=wish == PENDING)
    rule("PV-14", (not flag["data.glue_data_quality"] or has["data_platform"]) and flag["data.opensearch"] is has["search_analytics"]
         and flag["compute.ec2_service"] is ("ec2-service" in roots))
    rule("PV-15", not flag["edge.cloudfront"] or has["edge"])
    rule("PV-16", not missing_producers(profile, catalog))
    rule("PV-17", not flag["ebs_csi_persistence"] or "OD-R07-EBS" in approved)
    return found


def mode_findings(profile, ownership):
    """Root modes that no approved design covers. Only features of an account or Region can exist before this project (OD-R02)."""
    allowed, selected, found = set(ownership["allowed_existing_mode_roots"]["roots"]), set(profile["roots_selected"]), {}
    for root, mode in profile["root_modes"].items():
        if mode == "existing" and root not in allowed:
            found[root] = "existing reference without an approved design"
        elif (mode == "disabled") is (root in selected):
            found[root] = "mode and selection differ"
    return found


def effective(profile, catalog):
    """What is wished for and what may be used. A pending or refused flag is off, never silently on."""
    refused = {"PV-02": "security.exposure_findings_automation", "PV-06": "observability.profile", "PV-11": "backup.vault_lock_mode",
               "PV-13": "observability.investigations", "PV-17": "ebs_csi_persistence"}
    blocked = {refused[name] for name in findings(profile, catalog) if name in refused}
    result = {}
    for name, value in profile["flags"].items():
        wish = profile.get("desired_flags", {}).get(name, value)
        off = name in blocked or value == PENDING
        result[name] = {"desired": wish, "effective": False if off else value, "state": "BLOCKED" if off else "DISABLED" if value is False else "SELECTED"}
    return result


def weaker(baseline, strict):
    """Security flags of the strict profile that stand below the baseline."""
    def rank(name, profile):
        value = profile["flags"][name]
        return ORDER[name].index(value) if name in ORDER else int(value is True)
    return [name for name in SECURITY if rank(name, strict) < rank(name, baseline)]


def engine_change(before, after, populated):
    """A populated database keeps its engine. Another engine is a migration, never a profile change (PV-08)."""
    return not (populated and before["flags"]["database.engine"] != after["flags"]["database.engine"])


def account_findings(profile, limits):
    """Account form and quotas for one profile. An unconfirmed value is OPEN."""
    form, found = limits["account_form"], {}
    if form is None:
        found["account_form"] = "OPEN"
    for feature in limits["organization_only"]:
        if form == "standalone" and feature["selected_by"] == profile["security_profile"]:
            found[feature["name"]] = "FAILED"
    for quota in limits["quotas"]:
        if not set(quota["roots"]) & set(profile["roots_selected"]):
            continue
        name = quota["service"] + ":" + quota["name"]
        if quota["confirmed"] is None:
            found[name] = "OPEN"
        elif quota["confirmed"] < quota["needed"]:
            found[name] = "FAILED"
    return found


if __name__ == "__main__":
    data = load()
    for item in data["profiles"]["profiles"]:
        print(json.dumps({"profile": item["profile_id"], "rules": findings(item, data), "modes": mode_findings(item, data["ownership"]), "account": account_findings(item, data["limits"])}, sort_keys=True))
