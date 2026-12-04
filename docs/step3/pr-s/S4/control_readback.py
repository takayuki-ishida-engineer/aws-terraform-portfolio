"""Project regional standard membership and an account-level sensor allowlist."""
from hashlib import sha256
from pathlib import Path
import re

from integration_catalog import strict_json
from regional_control_binding import UNAVAILABLE_CA


SELECTION = Path(__file__).with_name("selected_controls.json")
NAMESPACE = r"[a-z][a-z0-9-]{1,28}"
EXPECTED = {
    "ca-central-1": {"FSBP_1_0_0": (368, 27), "CIS_5_0_0": (40, 1)},
    "us-east-1": {"FSBP_1_0_0": (368, 5), "CIS_5_0_0": (40, 0)},
    "us-east-2": {"FSBP_1_0_0": (368, 25), "CIS_5_0_0": (40, 1)},
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load_selection(raw, *, digest, region="ca-central-1"):
    require(isinstance(raw, bytes) and sha256(raw).hexdigest() == digest, "control-selection-digest")
    doc = strict_json(raw.decode())
    require(isinstance(doc, dict) and doc.get("schema") == "b04-control-selection-v1"
            and doc.get("region") == "ca-central-1" and doc.get("activation") == "BLOCKED"
            and isinstance(region, str) and region in EXPECTED
            and set(doc["standards"]) == set(EXPECTED[region]) and doc["unavailable"] == sorted(UNAVAILABLE_CA)
            and set(doc["reference_region_exceptions"]) == {"us-east-1","us-east-2"},
            "control-selection-boundary")
    exceptions = (UNAVAILABLE_CA if region == "ca-central-1"
                  else doc["reference_region_exceptions"][region])
    if region != "ca-central-1":
        require(isinstance(exceptions,list) and len(exceptions)==len(set(exceptions))==(5 if region=="us-east-1" else 26),
                "control-region-inventory")
    result = {}
    for name, row in doc["standards"].items():
        ids = row["controls"]
        require(isinstance(ids, list) and all(isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9]+\.[0-9]+", item)
                                              for item in ids) and ids == sorted(set(ids)), "control-selection-inventory")
        unavailable = set(ids).intersection(exceptions)
        require((len(ids), len(unavailable)) == EXPECTED[region][name], "control-selection-count")
        result[name] = {"documented_available": sorted(set(ids)-unavailable),
                        "regional_exceptions": sorted(unavailable)}
    return {"region":region, "standards":result, "activation":"BLOCKED", "account_readback":"NOT_TESTED"}


def validate_sensor_plan(observed, *, expected_digest, scope, approved_targets, owner, budget_ref):
    """Require exact ownership and the existing singleton configuration without mutation."""
    require(isinstance(observed, bytes) and sha256(observed).hexdigest() == expected_digest,
            "sensor-readback-digest")
    doc = strict_json(observed.decode())
    require(set(doc) == {"scope","owner","budget_ref","services"} and doc["scope"] == scope
            and doc["owner"] == owner and doc["budget_ref"] == budget_ref
            and isinstance(budget_ref, str) and re.fullmatch(r"EV-[A-Z0-9-]+",budget_ref)
            and isinstance(owner, str) and bool(owner), "sensor-singleton-or-budget")
    require(set(doc["services"]) == set(approved_targets) == {"inspector_ecr","macie_s3"}, "sensor-inventory")
    project = scope["project"]
    require(isinstance(project, str) and re.fullmatch(NAMESPACE, project)
            and scope["account_id"] == "000000000000" and scope["region"] == "ca-central-1"
            and scope["environment"] == "dev", "sensor-scope")
    for service, row in doc["services"].items():
        require(set(row) == {"current_settings_sha256","planned_settings_sha256","targets","target_owners","mode"}
                and row["mode"] == "EXISTING_READ_ONLY"
                and row["current_settings_sha256"] == row["planned_settings_sha256"]
                and re.fullmatch(r"[a-f0-9]{64}", row["current_settings_sha256"]), "sensor-existing-settings")
        targets = row["targets"]
        prefix = (f"arn:aws:ecr:{scope['region']}:{scope['account_id']}:repository/"
                  if service == "inspector_ecr" else "arn:aws:s3:::")
        require(isinstance(targets,list) and bool(targets)
                and all(isinstance(target,str) and target.startswith(prefix+project+"-dev-")
                        and re.fullmatch(r"[a-z0-9-]+",target[len(prefix):])
                        for target in targets)
                and targets == sorted(approved_targets[service]) and len(set(targets)) == len(targets)
                and row["target_owners"] == {target:scope["account_id"] for target in targets},
                "sensor-target-ownership")
    return {"status":"BOUND_OFFLINE","activation":"BLOCKED"}
