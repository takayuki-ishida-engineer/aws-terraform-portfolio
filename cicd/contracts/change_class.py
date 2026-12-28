"""Class E0 to E4 of a change, and the evidence that its acceptance needs (EXC-01, X20, AUD-84).

E0 repairs, E1 stays inside one owner's files, E2 touches a shared contract, E3 changes architecture, security, State or
scope, E4 touches a protected boundary. Supplementary evidence of class E1 or E2 never replaces what E3 or E4 needs.
    git diff --name-status --no-renames <base> <head> | python3 cicd/contracts/change_class.py
The class goes into the report of the pull request. It adds no required check and grants nothing.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
MAP = "scripts/ci/impact_map.json"
PROTECTED = re.compile(r"(?:AGENTS|CLAUDE)\.md$|\.claude/|docs/evidence/|.*(?:\.tfstate|\.tfplan|\.pem|/\.env)(?:\..*)?$|.*\.terraform\.lock\.hcl$")
SECURITY = re.compile(r"iam|kms|security|guard|threat|firewall|waf|access|identity|boundar|certificate|pki|secrets?[-_/]|admission|policy|audit|detection|network|backend\.tf|providers?\.tf|versions\.tf")
SHARED = re.compile(r"infra/catalog/|infra/modules/context/|scripts/ci/(?!README)|cicd/contracts/|tests/|\.github/workflows/")
REPAIR = re.compile(r"docs/|.*\.md$|.*/tests?/|.*/test_[^/]+$")
NEEDS = {
    "E0": ["PR Safety CI on the exact HEAD"],
    "E1": ["PR Safety CI on the exact HEAD", "independent review"],
    "E2": ["PR Safety CI on the exact HEAD", "independent review", "check of every consumer of the shared contract"],
    "E3": ["Full CI on the exact HEAD", "independent review", "Owner decision for the change"],
    "E4": ["Full CI on the exact HEAD", "independent review", "Owner decision that names each protected path"],
}


class ClassError(ValueError):
    """The change or its evidence is not described completely."""


def level(path, high_risk, status="M"):
    """The highest class that one path asks for. A deletion of anything but documentation counts as a change of scope."""
    if PROTECTED.match(path) and not (path.startswith("docs/evidence/") and status == "A"):
        return 4
    if status.startswith("D") and not path.startswith("docs/"):
        return 3
    if REPAIR.match(path) and not path.startswith("tests/"):
        return 0
    if any(re.fullmatch(pattern, path) for pattern in high_risk) or (path.startswith(("infra/", "kubernetes/", "ops/", "cicd/")) and SECURITY.search(path)):
        return 3
    return 2 if SHARED.match(path) else 1


def translated(pattern):
    """The glob form of scripts/ci/impact_map.json as a regular expression."""
    return re.escape(pattern).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")


def risk_patterns(root=ROOT):
    categories = json.loads((Path(root) / MAP).read_text(encoding="utf-8"))["high_risk"]
    return [translated(pattern) for patterns in categories.values() for pattern in patterns]


def classify(changes, high_risk):
    """changes: [(status, path)]. Returns the class, the paths that decided it, and the evidence it needs."""
    if not changes:
        raise ClassError("no_changes")
    rows = [(level(path, high_risk, status), path) for status, path in changes]
    top = max(row[0] for row in rows)
    name = f"E{top}"
    return {"class": name, "decided_by": sorted(path for value, path in rows if value == top)[:20], "needs": NEEDS[name]}


def accept(result, evidence):
    """Refuses evidence that covers less than the class needs, however much supplementary evidence stands next to it."""
    missing = [item for item in result["needs"] if evidence.get(item) != "PASSED"]
    if missing:
        raise ClassError("missing:" + "; ".join(missing))
    return result["class"]


if __name__ == "__main__":
    lines = [line.rstrip("\n").split("\t") for line in sys.stdin if line.strip()]
    print(json.dumps(classify([(line[0], line[-1]) for line in lines], risk_patterns()), indent=1))
