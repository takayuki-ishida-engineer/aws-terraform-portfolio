"""Verify locally staged files against the reviewed Spark job manifest."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from validate_parquet import read_contract


def verify_staged_handoff(raw_manifest, manifest_sha256, entry_point, contract):
    """Validate the two files exported by Object Version before handing them off."""
    if hashlib.sha256(raw_manifest).hexdigest() != manifest_sha256:
        raise ValueError("unreviewed Spark job manifest")
    manifest = json.loads(raw_manifest)
    if not isinstance(manifest, dict) or manifest.get("schema") != "emr-spark-versioned-job-v1":
        raise ValueError("invalid Spark job manifest")

    contract_name = manifest.get("contract_filename")
    if not isinstance(contract_name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+[.]json", contract_name):
        raise ValueError("invalid staged Spark contract filename")
    artifacts = (
        (entry_point, "validate_parquet.py", "key", "sha256", "version_id"),
        (contract, contract_name, "contract_key", "contract_sha256", "contract_version_id"),
    )
    for path, filename, key_field, digest_field, version_field in artifacts:
        key = manifest.get(key_field)
        expected_digest = manifest.get(digest_field)
        version = manifest.get(version_field)
        if (not isinstance(expected_digest, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_digest)
                or not isinstance(key, str) or not key.endswith(f"/{expected_digest}/{filename}")
                or not isinstance(version, str) or version == "null"
                or not 0 < len(version) <= 1024 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+", version)):
            raise ValueError(f"invalid versioned artifact coordinates for {filename}")
        if path.name != filename or path.is_symlink() or not path.is_file():
            raise ValueError(f"expected a staged regular file named {filename}")

    with entry_point.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["sha256"]:
            raise ValueError("staged Spark entry point differs from the reviewed file")
    read_contract(contract.read_bytes(), manifest["contract_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--reviewed-manifest-sha256", required=True)
    parser.add_argument("--entry-point", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    args = parser.parse_args()
    try:
        verify_staged_handoff(args.manifest.read_bytes(), args.reviewed_manifest_sha256,
                              args.entry_point, args.contract)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print("Spark entry point and contract verified offline")


if __name__ == "__main__":
    main()
