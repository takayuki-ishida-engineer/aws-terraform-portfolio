"""Release provenance of one artifact (function ZIP, image, stream job): who, from which Source, with which inputs.

record() writes it, verify() recomputes it. A synthetic record comes from a test or a rehearsal and is refused as evidence
for a release. No signature is made here: the workflow signs the digest of the record with its own short-lived identity.
"""
import hashlib
import json
import re

FIELDS = {"schema", "kind", "name", "sha256", "materials", "source_commit", "source_tree", "builder", "synthetic"}
KINDS = {"zip", "image", "jar", "dag"}
HEX = re.compile(r"[0-9a-f]{64}")
GIT = re.compile(r"[0-9a-f]{40}")


class ProvenanceError(ValueError):
    """The record does not describe the artifact."""


def require(condition, reason):
    if not condition:
        raise ProvenanceError(reason)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def digest(document):
    return sha256(json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def record(kind, name, artifact_sha256, materials, *, source_commit, source_tree, builder, synthetic):
    document = {"schema": "release-provenance-v1", "kind": kind, "name": name, "sha256": artifact_sha256, "materials": materials,
                "source_commit": source_commit, "source_tree": source_tree, "builder": builder, "synthetic": synthetic}
    check(document)
    return document


def check(document):
    require(isinstance(document, dict) and set(document) == FIELDS and document["schema"] == "release-provenance-v1", "fields")
    require(document["kind"] in KINDS and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", document["name"] or ""), "subject")
    require(HEX.fullmatch(str(document["sha256"])) and HEX.fullmatch(str(document["builder"])), "digest")
    require(GIT.fullmatch(str(document["source_commit"])) and GIT.fullmatch(str(document["source_tree"])), "source")
    require(isinstance(document["materials"], dict) and document["materials"]
            and all(HEX.fullmatch(str(value)) for value in document["materials"].values()), "materials")
    require(type(document["synthetic"]) is bool, "synthetic")


def verify(document, *, artifact_sha256, materials, source_commit, source_tree, expected_digest=None, release=True):
    """The record names exactly this artifact, these inputs and this Source. Returns the digest of the record."""
    check(document)
    require(document["sha256"] == artifact_sha256, "other_artifact")
    require(document["materials"] == materials, "other_materials")
    require((document["source_commit"], document["source_tree"]) == (source_commit, source_tree), "other_source")
    require(not (release and document["synthetic"]), "synthetic_record")
    require(expected_digest is None or digest(document) == expected_digest, "record_changed")
    return digest(document)
