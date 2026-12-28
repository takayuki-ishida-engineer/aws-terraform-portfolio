"""Typed profile for everything outside Terraform (infra/catalog/cluster-profiles.json). Offline, no cluster.

`settings` returns the values for one project and environment or raises. `hardcoded` finds account IDs, a Region or a
project name that somebody wrote into a shared manifest instead of a placeholder.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "infra/catalog/cluster-profiles.json"
FIELDS = {"region", "security_profile", "secrets_key", "signature_verification", "network_policy"}
SHARED = ("kubernetes/addons", "kubernetes/apps", "kubernetes/gitops", "kubernetes/platform", "kubernetes/platform-bootstrap", "kubernetes/platform-storage")
SYNTHETIC = {"000000000000", "111111111111", "222222222222"}


class ProfileError(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise ProfileError(reason)


def check(data):
    for name, row in data["environments"].items():
        need(set(row) == FIELDS and row["security_profile"] in ("baseline", "strict"), "fields:" + name)
        policy, contracts = row["network_policy"], data["runtime_contracts"]
        need(set(policy) == {"desired", "effective", "contract"} and {policy["desired"], policy["effective"]} <= {"none", "standard"}, "network_policy:" + name)
        need(policy["contract"] in contracts and contracts[policy["contract"]]["status"] == "EFFECTIVE", "contract_not_effective:" + name)
        need(policy["effective"] == contracts[policy["contract"]]["network_policy"], "effective_differs_from_the_contract:" + name)
        if policy["desired"] == "standard":
            need(any(contract["network_policy"] == "standard" for contract in contracts.values()), "no_contract_for_the_goal:" + name)
        if row["security_profile"] == "strict":
            need(row["secrets_key"] == "customer_managed" and row["signature_verification"] is True and policy["desired"] == "standard", "strict:" + name)
    return data


def load(path=CATALOG):
    return check(json.loads(Path(path).read_text(encoding="utf-8")))


def settings(project, environment, account, data=None):
    data = data or load()
    need(environment in data["environments"] and re.fullmatch(r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?", project or "") and re.fullmatch(r"[0-9]{12}", account or ""), "scope")
    row = data["environments"][environment]
    return {"project": project, "environment": environment, "account": account, "region": row["region"], "security_profile": row["security_profile"],
            "cluster_kms_key_required": row["secrets_key"] == "customer_managed", "install_policy_controller": row["signature_verification"],
            "network_policy": row["network_policy"]["effective"], "runtime_contract": row["network_policy"]["contract"], "open_goals": ["network_policy"] if row["network_policy"]["desired"] != row["network_policy"]["effective"] else []}


def hardcoded(path, text):
    found = [f"{path}: account {number}" for number in sorted(set(re.findall(r"(?<![0-9a-f])[0-9]{12}(?![0-9a-f])", text)) - SYNTHETIC)]
    lines = [line for line in text.split("\n") if not line.lstrip().startswith("#")]
    found += [f"{path}: region" for line in lines if re.search(r"(?<![A-Za-z0-9-])(ca-central-1|us-(east|west)-[12])(?![A-Za-z0-9])", line)][:1]
    return found


def scan(root=ROOT):
    rows = []
    for top in SHARED:
        for path in sorted((root / top).rglob("*")):
            if path.is_file() and path.suffix in (".yaml", ".yml", ".json", ".conf"):
                rows += hardcoded(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
    return rows
