"""Run the permanent draft registry while two of its tests keep their registered input bytes.

Registered test C1 compares the interface catalogue, and registered test A6 the image lock with its three raw
manifests, with fixed digests. Their sources stay frozen while those shared files move on. Two steps replace the one:

1. The registration is replayed. Each test runs in a private directory: its own source from this checkout and the input
   bytes of its registration, read from Git by object ID. A missing object or any other byte stops the step.
2. Every condition of the same frozen source judges the present files. Only the digest of the one shared file is bound
   to its present bytes, so a wrong purpose, platform, digest, manifest or schema is refused as before.

What the fixed digest did for the present bytes is done elsewhere: the two network schemas stay equal to the registered
ones (below), and the image lock is part of the reviewed closure, where another byte needs a renewed Security record.
"""
from contextlib import contextmanager
from hashlib import sha1, sha256
from importlib import util
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from integration_catalog import local_suite, require, strict_json
from main_fu_registry import execute_registry

CONTRACTS = "infra/catalog/interfaces/contracts.json"
NETWORK_SCHEMAS = ("network_v1_schema", "network_v2_schema")
INPUTS = {
    "A6": {
        "kubernetes/image-manifests/istio-pilot.index.json": "b15cbd3189157f0483f9888397815dcf0ffc0513",
        "kubernetes/image-manifests/istio-proxy.index.json": "a5e292b589933ef25b4eadfe6808f79816a65cf4",
        "kubernetes/image-manifests/lbc.index.json": "f083acce029fd8e36c3663686f337621628804ef",
        "kubernetes/images.lock.json": "dcd7e9d5a355bc809b773fd70604ced3f2b8f871",
    },
    "C1": {CONTRACTS: "fd2621d1db8e18babf00102bfbe2f528bd9e8b6e"},
}
# Frozen source, the name of its digest constant, the shared file behind it and the number of its tests.
PRESENT = {
    "A6": ("docs/step3/pr-a/A6/draft_registry_invariants.py", "LOCK_SHA256", "kubernetes/images.lock.json", 10),
    "C1": ("docs/step3/pr-c/C1/draft_network_contract.py", "SOURCE_SHA256", CONTRACTS, 10),
}


def git_object(root, oid):
    """Exact bytes of one object. A shallow clone may lack it, which is an error here."""
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(root), "cat-file", "blob", oid],
                            check=False, capture_output=True, timeout=30)
    require(result.returncode == 0, "registered_input_object:" + oid)
    return result.stdout


def registered_bytes(root, fu, path, read=git_object):
    """The bytes that the test was registered with, checked against their object ID."""
    oid = INPUTS[fu][path]
    raw = read(root, oid)
    require(sha1(b"blob %d\0" % len(raw) + raw, usedforsecurity=False).hexdigest() == oid,
            "registered_input_bytes:" + path)
    return raw


@contextmanager
def private_root(root, fu, sources, read=git_object):
    """A directory that holds the frozen test sources and their registered inputs, and nothing else."""
    content = {path: (Path(root) / path).read_bytes() for path in sources}
    content.update({path: registered_bytes(root, fu, path, read) for path in INPUTS[fu]})
    with TemporaryDirectory(prefix="registered-draft-") as directory:
        private = Path(directory).resolve()
        for path, raw in content.items():
            (private / path).parent.mkdir(parents=True, exist_ok=True)
            (private / path).write_bytes(raw)
        yield private


def network_schemas_kept(root, read=git_object):
    """The present catalogue may grow. The two network schemas that C1 protects stay equal."""
    registered = strict_json(registered_bytes(root, "C1", CONTRACTS, read).decode("utf-8"))
    present = strict_json((Path(root) / CONTRACTS).read_text(encoding="utf-8"))
    for name in NETWORK_SCHEMAS:
        require(name in present and json.dumps(present[name], sort_keys=True)
                == json.dumps(registered[name], sort_keys=True), "registered_network_schema:" + name)


def present_files_kept(root, fu, *, observe=None):
    """All tests of the frozen source on the files of this checkout. Only the digest of the shared file is replaced."""
    source, constant, shared, count = PRESENT[fu]
    root = Path(root).resolve()
    require((root / source).is_file() and (root / shared).is_file(), "present_input_missing:" + fu)
    spec = util.spec_from_file_location("registered_draft_" + fu.lower(), root / source)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(Path(module.ROOT) == root and isinstance(getattr(module, constant, None), str), "present_input_source:" + fu)
    setattr(module, constant, sha256((root / shared).read_bytes()).hexdigest())
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(module.Draft)
    result = local_suite(suite, observe, "fu-present", source, stream=io.StringIO())
    names = sorted(test.id().rsplit(".", 1)[-1] for test, _ in result.failures + result.errors)
    require(result.testsRun == count and result.wasSuccessful() and not result.skipped, "present_input_refused:" + fu + ":" + ",".join(names))


def run(root, rows, *, observe=None):
    """Results of every registered row, in the form that execute_registry returns."""
    root = Path(root).resolve()
    network_schemas_kept(root)
    options = {} if observe is None else {"observe": observe}
    results = execute_registry(root, {fu: row for fu, row in rows.items() if fu not in INPUTS}, **options)
    for fu in sorted(set(INPUTS) & set(rows)):
        with private_root(root, fu, rows[fu]["test_sources"]) as private:
            results.update(execute_registry(private, {fu: rows[fu]}, **options))
        present_files_kept(root, fu, **options)  # now the registry has compared the source with its pinned digest
    require(len(results) == len(rows), "registered_result_inventory")
    return results
