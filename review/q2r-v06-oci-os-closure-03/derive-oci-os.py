"""Emit the supplemental verdict for the documented stopped preflight."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


CASES = {
    "COV-GO": "PASS", "COV-OS": "PARTIAL", "COV-PY": "PASS",
    "COV-ACTION": "PASS", "COV-JAR": "PASS", "COV-OCI": "HOLD",
    "COV-SBOM": "PASS", "NEG-INPUT": "PASS", "NEG-DB-MISSING": "PASS",
    "NEG-DB-EXPIRED": "PASS", "REPRO": "PASS",
}
BASE_RECEIPT_DIGEST = "c0bcbebc0cffb40d5db2c7e80f3208783e9ad9e33c8611c82b7243747db3371e"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def derive(records, previous_path):
    previous_raw = previous_path.read_bytes()
    require(hashlib.sha256(previous_raw).hexdigest() == BASE_RECEIPT_DIGEST,
            "Published predecessor receipt mismatch")
    previous = json.loads(previous_raw)
    rows = previous["cases"]
    require(len(rows) == len(CASES)
            and {row["case"]: row["supplement"] for row in rows} == CASES
            and previous["gate"] == "HOLD" and previous["exit"] == 1,
            "Fixed case set or verdict mismatch")

    guard = load(records / "small-safety.json")
    link = load(records / "link-diagnostic.json")
    f11 = load(records / "f11-result.json")
    require((guard["status"], guard["phase"], guard["layer_index"], guard["reason"])
            == ("HOLD", "small", 2, "UNSAFE_LINK"), "Unexpected safety result")
    require(link["layer_index"] == guard["layer_index"]
            and link["scanner_launches"] == link["extracted_files"] == 0
            and link["actual_guard_failures"] == [{
                "entry_name": "usr/share/zoneinfo/localtime",
                "entry_name_absolute": False,
                "link_target": "/etc/localtime",
                "link_type": "symlink",
                "link_target_absolute": True,
            }], "Link observation mismatch")
    require(f11["F11"] == "PASS" and f11["new_scanner_runs"] == 0
            and f11["direct_bundle_cataloging"] is False
            and f11["matches"] == previous["axios_matching_tuple"]
            and f11["effective_cataloger"]["used"] == ["javascript-package-cataloger"],
            "F11 receipt mismatch")

    return {
        "gate": "HOLD",
        "exit": 1,
        "counts": dict(Counter(CASES.values())),
        "cases": [{"case": case, "prior": status, "supplement": status}
                  for case, status in CASES.items()],
        "closed_scope": {"F11": "PASS_RETAINED_METADATA_ONLY"},
        "unmet": {
            "COV-OCI": "UNSAFE_LINK before layout assembly, cataloging, matching or repeat",
            "COV-OS": "Retained Ubuntu control only; real Debian inventory and matching not tested",
        },
        "execution": {
            "full_layout": "NOT_CREATED",
            "syft": "NOT_RUN",
            "grype": "NOT_RUN",
            "db": "NO_NEW_DB_USED_OR_FETCHED",
            "go_binary_identity": "NOT_TESTED",
            "new_repro": "NOT_TESTED",
        },
        "historical_limits": {
            "F09": previous["checks"]["F09"]["historical"],
            "F10": "Historical repeat receipts retained; full per-repeat tuples are unavailable",
        },
        "publication": "LOCAL_REVIEW_CANDIDATE",
        "technical_acceptance": "PENDING_INDEPENDENT_REVIEW",
    }


def main():
    try:
        result = derive(Path(sys.argv[1]), Path(sys.argv[2]))
    except (KeyError, ValueError, OSError, IndexError, TypeError) as error:
        print(f"Invalid supplement inputs: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return result["exit"]


if __name__ == "__main__":
    sys.exit(main())
