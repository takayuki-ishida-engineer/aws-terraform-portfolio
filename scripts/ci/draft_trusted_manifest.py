"""Offline exact-manifest verifier proposal for M2a.

This library has no execution route or authorization side effects. Inputs are
records from an independent reader. Calling it is not a trust decision.
"""
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha1, sha256
import json
from pathlib import PurePosixPath
import re


SHA40 = re.compile(r"[0-9a-f]{40}")
SHA64 = re.compile(r"[0-9a-f]{64}")
FUS = frozenset(f"{group}{index}" for group, count in (("S", 8), ("C", 6), ("O", 7), ("A", 6))
                for index in range(1, count + 1))


class Rejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Rejected(message)


@dataclass(frozen=True)
class Blob:
    mode: str
    oid: str
    sha256: str


def identity(raw, mode):
    require(isinstance(raw, bytes), "missing-raw-blob")
    require(mode == "100644", "unsupported-candidate-mode")
    header = f"blob {len(raw)}\0".encode("ascii")
    return Blob(mode, sha1(header + raw).hexdigest(), sha256(raw).hexdigest())


def safe_path(path):
    if not isinstance(path, str) or not path or "\\" in path or any(ord(c) < 32 for c in path):
        return False
    parsed = PurePosixPath(path)
    return not parsed.is_absolute() and parsed.as_posix() == path and path != "." and ".." not in parsed.parts


def verify_manifest(*, base_ref, base_sha, expected_base, pinned_record_sha256, protected_record_bytes,
                    candidate_identities, expected_head_sha, candidate_head_sha, expected_tree,
                    observed_tree, now):
    """Compare complete independently enumerated identities to a protected plan.

    The caller must prove the record came from the protected Base and proved
    the Git tree enumeration complete. The draft has no such hosted adapter.
    """
    require(base_ref == "refs/heads/main" and base_sha == expected_base and SHA40.fullmatch(base_sha),
            "untrusted-protected-base")
    require(SHA40.fullmatch(expected_head_sha) and candidate_head_sha == expected_head_sha,
            "unexpected-head")
    require(SHA40.fullmatch(expected_tree) and observed_tree == expected_tree, "unexpected-tree")
    require(isinstance(protected_record_bytes, bytes) and SHA64.fullmatch(pinned_record_sha256)
            and sha256(protected_record_bytes).hexdigest() == pinned_record_sha256, "protected-record-digest")

    def pairs(items):
        result = dict(items)
        require(len(items) == len(result), "duplicate-record-key")
        return result

    try:
        record = json.loads(protected_record_bytes, object_pairs_hook=pairs)
    except (UnicodeError, ValueError) as exc:
        raise Rejected("invalid-protected-record") from exc
    require(isinstance(record, dict) and set(record) == {"base", "head", "tree", "valid_until", "fus"},
            "protected-record-shape")
    require((record["base"], record["head"], record["tree"]) == (base_sha, candidate_head_sha, observed_tree),
            "protected-record-scope")
    try:
        deadline = datetime.fromisoformat(record["valid_until"])
    except (TypeError, ValueError) as exc:
        raise Rejected("protected-record-expiry") from exc
    require(now.tzinfo is not None and deadline.tzinfo is not None and now < deadline, "expired-protected-record")
    require(isinstance(record["fus"], dict) and set(record["fus"]) == FUS, "incomplete-fu-set")
    registered = {}
    for fu, files in record["fus"].items():
        require(isinstance(files, dict) and files, "empty-fu:" + fu)
        for path, item in files.items():
            require(safe_path(path) and path not in registered and isinstance(item, dict)
                    and set(item) == {"mode", "oid", "sha256"}, "path-or-writer-conflict")
            require(not path.startswith((".github/", "scripts/ci/", "scripts/repository-hygiene/"))
                    and path not in ("AGENTS.md", "tests/expected-counts.json"), "p2-trust-path")
            require(item["mode"] == "100644" and isinstance(item["oid"], str)
                    and SHA40.fullmatch(item["oid"]) and isinstance(item["sha256"], str)
                    and SHA64.fullmatch(item["sha256"]), "invalid-blob-identity")
            registered[path] = Blob(**item)
    require(isinstance(candidate_identities, dict) and candidate_identities == registered, "inexact-manifest")
    return {"fu_count": len(FUS), "paths": len(registered), "tree": observed_tree}


def verify_evidence_scope(raw, *, independently_verified_sha256, subject, paths, supporting_paths):
    """Require the signed scope projection in full, regardless of supplementary E1/E2 evidence."""
    require(isinstance(raw, bytes) and len(raw) <= 65536
            and sha256(raw).hexdigest() == independently_verified_sha256, "scope-floor-digest")
    from integration_catalog import strict_json

    doc = strict_json(raw.decode())
    require(isinstance(doc, dict) and set(doc) == {"schema","subject","required_paths"}
            and doc["schema"] == "protected-evidence-scope-v1" and doc["subject"] == subject,
            "scope-floor-subject")
    rows = doc["required_paths"]
    require(isinstance(rows,list) and rows and all(safe_path(path) for path in rows)
            and len(set(rows)) == len(rows), "scope-floor-inventory")
    require(isinstance(paths,frozenset) and set(rows) <= paths, "scope-floor-reduction")
    require(isinstance(supporting_paths,dict) and set(supporting_paths) <= {"E1","E2"}
            and all(isinstance(items,frozenset) and items <= paths for items in supporting_paths.values()),
            "scope-floor-evidence")
    return {"status":"SCOPE_PRESERVED_OFFLINE","mandatory_paths":len(rows)}
