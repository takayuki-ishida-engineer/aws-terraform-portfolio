"""Fail-closed review harness for a fixed catalog and scan measurement."""
import re

CASES = ("COV-GO","COV-OS","COV-PY","COV-ACTION","COV-JAR","COV-OCI","COV-SBOM",
         "NEG-INPUT","NEG-DB-MISSING","NEG-DB-EXPIRED","REPRO")

def finalize(results):
    if not isinstance(results, list):
        raise ValueError("INVALID_RESULTS")
    ids=[row.get("id") for row in results if isinstance(row,dict)]
    if tuple(ids) != CASES or len(results) != len(CASES):
        raise ValueError("UNEXPECTED_CASE_SET")
    if any(row.get("status") != "PASS" or row.get("evaluated") is not True for row in results):
        return 1
    for row in results:
        if row["id"] == "NEG-INPUT":
            expected = {"forbidden_input", "missing_input", "unrecognized_sbom", "unpinned_digest", "forbidden_cataloger"}
            controls = row.get("prelaunch_controls")
            if (not isinstance(controls, dict) or set(controls) != expected or
                not all(value is True for value in controls.values()) or row.get("scanner_launches") != 0):
                return 1
        if row["id"] in ("NEG-DB-MISSING", "NEG-DB-EXPIRED"):
            if type(row.get("exit")) is not int or not row["exit"] or row.get("expected_reason_match") is not True:
                return 1
        if row["id"] == "REPRO" and row.get("fixed_result_sets_equal") is not True:
            return 1
        if row["id"] in ("COV-GO", "COV-OS", "COV-PY", "COV-ACTION", "COV-JAR", "COV-OCI", "COV-SBOM"):
            if row.get("expected_assertions_matched") is not True:
                return 1
    return 0

def validate_catalogers(requested, exact):
    if tuple(requested) != tuple(exact) or any(name in {"deb-archive-cataloger","archive-cataloger"} for name in requested):
        raise ValueError("CATALOGER_REJECTED")

def validate_subject(path, expected):
    import hashlib
    if path.is_symlink() or not path.is_file() or not re.fullmatch(r"[0-9a-f]{64}",expected):
        raise ValueError("SUBJECT_REJECTED")
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
            raise ValueError("DIGEST_REJECTED")

def validate_syft_json(raw, expected_sha, fixed_source_name):
    import hashlib
    import json
    if not re.fullmatch(r"[0-9a-f]{64}",expected_sha) or hashlib.sha256(raw).hexdigest()!=expected_sha:
        raise ValueError("SBOM_DIGEST_REJECTED")
    if not 0 < len(raw) < 60_000_000:
        raise ValueError("SBOM_LIMIT")
    value=json.loads(raw)
    if (not isinstance(value,dict) or value.get("descriptor",{}).get("name")!="syft" or
        value.get("descriptor",{}).get("version")!="1.57.2" or
        value.get("schema")!={"version":"16.1.13",
            "url":"https://raw.githubusercontent.com/anchore/syft/main/schema/json/schema-16.1.13.json"} or
        value.get("source",{}).get("name")!=fixed_source_name or
        not isinstance(value.get("artifacts"),list) or not value["artifacts"]):
        raise ValueError("SBOM_PROFILE_REJECTED")
    return value
