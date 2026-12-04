"""Check a pre-staged dbt build context without pulling, building, or executing images."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected an ordinary staged file: {path.name}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(context, raw, expected_manifest_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_manifest_sha256:
        raise ValueError("unreviewed image input manifest")
    cfg = json.loads(raw)
    if not isinstance(cfg, dict) or cfg.keys() != {"base_image", "platform", "files"}:
        raise ValueError("invalid image input manifest")
    if cfg["platform"] != "linux/amd64" or not re.fullmatch(
        r"[a-z0-9-]+(?:[.][a-z0-9-]+)+(?:/[a-z0-9][a-z0-9_.-]*)+@sha256:[a-f0-9]{64}", cfg["base_image"]
    ):
        raise ValueError("expected a fully qualified, digest-pinned linux/amd64 base image")
    files = cfg["files"]
    required = {"Dockerfile", "requirements.lock", "project/dbt_project.yml", "project/models/sources.yml",
                "project/models/warehouse_projection.sql"}
    if not isinstance(files, dict) or not required <= files.keys() or not any(
        name.startswith("wheelhouse/") for name in files
    ):
        raise ValueError("incomplete dbt build context")
    for name in files:
        if name not in required and not re.fullmatch(r"wheelhouse/[A-Za-z0-9_.+-]+\.whl", name):
            raise ValueError("unexpected build context input")
    actual = set()
    for path in context.rglob("*"):
        if path.is_symlink() or (not path.is_file() and not path.is_dir()):
            raise ValueError("unsafe build context entry")
        if path.is_file():
            actual.add(path.relative_to(context).as_posix())
    if actual != files.keys() or any(digest(context / name) != pin for name, pin in files.items()):
        raise ValueError("staged build context differs from reviewed inventory")
    return cfg["base_image"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("context", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("expected_manifest_sha256")
    args = parser.parse_args()
    print(check(args.context, args.manifest.read_bytes(), args.expected_manifest_sha256))
