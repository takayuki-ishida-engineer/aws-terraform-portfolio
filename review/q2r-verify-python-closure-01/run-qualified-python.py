"""Entry point for the approved network-none launcher."""
import importlib.util
import json
import os
import sys
from importlib import metadata
from pathlib import Path

INPUT = Path("/mnt/in")
CODE = INPUT / "code"
SITE = Path("/mnt/site")
BINARY = Path("/mnt/cosign-binary")


def load(file_path):
    spec = importlib.util.spec_from_file_location(file_path.stem, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, message):
    if not condition:
        raise ValueError(message)


def package_name(name):
    return name.lower().replace("_", "-").replace(".", "-")


def main():
    isolation = load(INPUT / "reused_isolation.py").check()
    isolation["read_only_mounts"] = {}
    for mount in (INPUT, SITE, BINARY):
        readonly = bool(os.statvfs(mount).f_flag & os.ST_RDONLY)
        require(readonly, "mutable verifier input")
        isolation["read_only_mounts"][str(mount)] = readonly
    isolation["tmp_noexec"] = bool(os.statvfs("/tmp").f_flag & os.ST_NOEXEC)
    require(isolation["tmp_noexec"], "executable tmp")
    sys.path.insert(0, str(SITE))
    expected = json.loads((CODE / "expected-matrix.json").read_text())
    ledger = json.loads((INPUT / "retained-packages.json").read_text())
    wanted = {package_name(item["name"]): item["version"] for item in ledger}
    actual = {package_name(dist.metadata["Name"]): dist.version
              for dist in metadata.distributions(path=[str(SITE)])}
    require(len(wanted) == len(actual) == 29 and wanted == actual, "installed package ledger mismatch")
    require({name: actual[name] for name in expected["versions"]} == expected["versions"],
            "verifier version mismatch")
    print(json.dumps({"isolation": isolation, "python": sys.version.split()[0],
                      "installed_package_identity_count": len(actual), "verifier_versions": expected["versions"]}),
          flush=True)

    failed = False
    fixtures = INPUT / "fixtures"
    cases = (
        ("python-tuf", "python-v05-09.py", (fixtures, expected["tuf"])),
        ("AC-V02-PY-01", "publisher-verification.py",
         (BINARY, INPUT / "cosign-linux-amd64.sigstore.json",
          fixtures / expected["trusted_root_filename"], expected["publisher"])),
    )
    for lane, source, args in cases:
        try:
            result = load(CODE / source).main(*args)
        except Exception as exc:
            failed = True
            print(json.dumps({"lane": lane, "status": "FAIL", "error_type": type(exc).__name__,
                              "diagnostic": str(exc)}, ensure_ascii=True), flush=True)
        else:
            print(json.dumps({"lane": lane, "status": "PASS", **result}, ensure_ascii=True), flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
