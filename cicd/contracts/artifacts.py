"""Every deployable artifact of the design: its files, its format, and a ZIP that is the same on every machine.

ops/lambdas/artifacts.json lists what belongs into each function ZIP and what the other artifacts still wait for.
    python3 cicd/contracts/artifacts.py check
    python3 cicd/contracts/artifacts.py build <name> <output.zip> <40-hex commit> <40-hex tree>
build refuses an artifact with a dependency that has no reviewed version and digest. Nothing is uploaded.
"""
import ast
import base64
import io
import json
from pathlib import Path
import re
import sys
import zipfile

import provenance

ROOT = Path(__file__).resolve().parents[2]
TABLE = "ops/lambdas/artifacts.json"
GENERATIONS = "kubernetes/image-generations.json"
RUNTIME_PACKAGES = {"boto3", "botocore"}  # part of the Lambda runtime
SOURCES = ("ops/lambdas", "ops/canaries")
SKIP = re.compile(r"/(?:test_|fake_)[^/]*$|/m2a_[^/]*$")


class ArtifactError(ValueError):
    """The artifact is incomplete or not fixed."""


def require(condition, reason):
    if not condition:
        raise ArtifactError(reason)


def load(root=ROOT):
    return json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))


def handler_exists(root, row, handler):
    name, function = handler.rsplit(".", 1)
    path = next((source for target, source in row["files"].items() if target.rsplit("/", 1)[-1].rsplit(".", 1)[0] == name), None)
    if path is None:
        return False
    text = (root / path).read_text(encoding="utf-8")
    if path.endswith(".js"):
        return re.search(rf"module\.exports\s*=\s*\{{[^}}]*\b{function}\b", text) is not None
    return any(isinstance(node, ast.FunctionDef) and node.name == function for node in ast.parse(text).body)


def missing_imports(root, row):
    """Imported modules that neither the artifact, the runtime nor a listed dependency supplies."""
    own = {Path(target).stem for target in row["files"]} | set(row["dependencies"]) | RUNTIME_PACKAGES | sys.stdlib_module_names
    found = set()
    for path in row["files"].values():
        if path.endswith(".py"):
            for node in ast.walk(ast.parse((root / path).read_text(encoding="utf-8"))):
                names = [item.name for item in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                found |= {name.split(".")[0] for name in names} - own
    return sorted(found)


def problems(root=ROOT):
    root, table, found = Path(root), load(root), []
    if table.get("schema") != "deployable-artifacts-v1" or table.get("region") != "ca-central-1":
        found.append("table")
    for name, row in table["zip"].items():
        absent = [path for path in row["files"].values() if not (root / path).is_file()]
        found += [f"{name}:missing file:{path}" for path in absent]
        if absent:
            continue
        found += [f"{name}:handler:{handler}" for handler in row["handlers"] if not handler_exists(root, row, handler)]
        found += [f"{name}:import:{module}" for module in missing_imports(root, row)]
        found += [f"{name}:test file:{path}" for path in row["files"].values() if SKIP.search("/" + path)]
    used = {path for row in table["zip"].values() for path in row["files"].values()} | set(table["operator_tools"])
    for folder in SOURCES:
        for path in sorted((root / folder).rglob("*")):
            name = str(path.relative_to(root))
            if path.suffix in (".py", ".js") and not SKIP.search("/" + name) and name not in used:
                found.append("unlisted source:" + name)
    for name, row in table["other"].items():
        if row["sha256"] is None and not row["waits_for"]:
            found.append(name + ":neither fixed nor waiting")
    return found


def build(root, name, generated=None):
    """The bytes of one ZIP: stored entries, sorted names, one fixed time and mode. Returns (bytes, materials)."""
    root, row = Path(root), load(root)["zip"][name]
    require(all(isinstance(pin, dict) and pin.get("version") and re.fullmatch(r"[0-9a-f]{64}", str(pin.get("sha256")))
                for pin in row["dependencies"].values()), "dependency_not_pinned:" + name)
    require(set(generated or {}) == set(row["generated"]), "generated_files:" + name)
    require(not row["dependencies"], "dependency_wheels_are_added_by_the_reviewed_image:" + name)
    entries = {target: (root / path).read_bytes() for target, path in row["files"].items()} | dict(generated or {})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for target in sorted(entries):
            info = zipfile.ZipInfo(target, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system, info.external_attr = 3, 0o100644 << 16
            archive.writestr(info, entries[target])
    return buffer.getvalue(), {target: provenance.sha256(data) for target, data in sorted(entries.items())}


def reviewed_origin_zip(root, config, wheels, signed_record, verify_record):
    """Build only inside the reviewed, offline Python 3.13 arm64 image. No download or installation."""
    row = load(root)["zip"]["origin-admission"]
    # The image supplies a verifier bound to its pinned trust roots. No caller-controlled key URI.
    record = verify_record(signed_record)
    require(record["target"] == "origin-admission" and record["runtime"] == "python3.13"
            and record["architecture"] == "arm64" and record["network"] == "none"
            and record["image"] == record["approved_image"] and re.fullmatch("sha256:[0-9a-f]{64}", record["image"])
            and record["closure_verified"] is True and record["config_sha256"] == provenance.sha256(config),
            "origin_image")
    lock = record["wheels"]
    require(set(wheels) == set(lock) and lock and record["sbom_verified"] is True, "origin_closure")
    for pin in row["dependencies"].values():
        require(pin["version"] and pin["sha256"] and sum(
            x["distribution"] == pin["distribution"] and x["version"] == pin["version"]
            and x["sha256"] == pin["sha256"] for x in lock.values()) == 1, "origin_dependency")
    entries = {target: (Path(root) / path).read_bytes() for target, path in row["files"].items()}
    entries["auth-config.json"] = config
    require(record["sources"] == {key: provenance.sha256(data) for key, data in entries.items()}, "origin_sources")
    size = sum(map(len, entries.values()))
    for filename, data in sorted(wheels.items()):
        facts = lock[filename]
        require(re.fullmatch(r"[A-Za-z0-9_.+-]+\.whl", filename) and facts["compatible"] is True
                and facts["signature_verified"] is True and provenance.sha256(data) == facts["sha256"], "origin_wheel")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for part in archive.infolist():
                name = part.filename
                require(name and not name.startswith("/") and "\\" not in name and ":" not in name
                        and not set(name.rstrip("/").split("/")) & {"", ".", ".."}
                        and ((part.external_attr >> 16) & 0o170000) in (0, 0o100000, 0o040000)
                        and not part.flag_bits & 1, "origin_entry")
                if part.is_dir():
                    continue
                size += part.file_size
                require(size < 250 * 1024 * 1024 and ".data/" not in name and not name.endswith((".pth", ".pyc"))
                        and name not in entries and not name.split("/")[0] in {"sitecustomize.py", "usercustomize.py"},
                        "origin_collision")
                entries[name] = archive.read(part)
    material = {n: provenance.sha256(b) for n, b in sorted(entries.items())}
    require(record["materials"] == material, "origin_contents")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_STORED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system, info.external_attr = 3, 0o100644 << 16
            archive.writestr(info, entries[name])
    require(provenance.sha256(stream.getvalue()) == record["output_sha256"], "origin_output")
    return stream.getvalue(), material


def code_sha256(data):
    """The form in which Lambda reports the digest of its code (code_sha256 of the function version)."""
    return base64.b64encode(bytes.fromhex(provenance.sha256(data))).decode()


def release(root, name, commit, tree, *, generated=None, synthetic=False):
    data, materials = build(root, name, generated)
    builder = provenance.sha256(Path(__file__).read_bytes())
    return data, provenance.record("zip", name, provenance.sha256(data), materials, source_commit=commit, source_tree=tree,
                                   builder=builder, synthetic=synthetic)


def release_index(root=ROOT):
    """Images in use by digest, for the function image-impact: {"images": {digest: {"name", "used_by"}}}."""
    images = json.loads((Path(root) / GENERATIONS).read_text(encoding="utf-8"))["images"]
    index = {row["active"]: {"name": purpose, "used_by": row["used_by"]} for purpose, row in sorted(images.items()) if row["approved"]}
    return json.dumps({"images": index}, sort_keys=True, indent=1).encode() + b"\n"


def main(arguments):
    if arguments == ["check"]:
        found = problems()
        print("\n".join(found) or "ok")
        return int(bool(found))
    require(len(arguments) == 5 and arguments[0] == "build", "usage")
    _, name, output, commit, tree = arguments
    generated = {"release-index.json": release_index()} if "release-index.json" in load()["zip"][name]["generated"] else None
    data, document = release(ROOT, name, commit, tree, generated=generated)
    Path(output).write_bytes(data)
    print(json.dumps({"provenance": document, "provenance_sha256": provenance.digest(document), "code_sha256": code_sha256(data)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
