"""Every chart and program that a delivery uses is locked or named as not fixed (AUD-68, AUD-73).

installable() accepts a chart only with its archive: digest, Chart.yaml and definitions must match kubernetes/addon-charts.lock.json.
Without an archive nothing passes.
    python3 cicd/contracts/supply_inventory.py
"""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CHARTS, PINS = "kubernetes/addon-charts.lock.json", "kubernetes/gitops/pins.preimplementation.json"
IMAGES, RUNNER, TOOLS = "kubernetes/image-generations.json", "cicd/runner-tools.json", "cicd/tool-images.lock.json"
FIELDS = {"version", "app_version", "source", "archive_sha256", "values", "images", "archive", "crds_sha256"}
HEX = re.compile(r"[0-9a-f]{64}")
# Programs that change or prove a delivery. Shell words and file helpers of the runner are not listed.
WATCHED = ("aws", "bash", "checkov", "cosign", "cosign3", "crane", "curl", "docker", "gh", "git", "gitleaks", "helm", "jq", "kubectl", "node", "npm", "openssl", "oras",
           "packer", "pip", "pip3", "python3", "sha256sum", "skopeo", "sonar-scanner", "syft", "tar", "terraform", "trivy", "wget", "yq")
COMMAND = re.compile(r"(?m)(?:^\s*(?:- )?(?:run: )?|[|;&(]\s*|\b(?:then|do|else|if|while|!)\s+)(?:[A-Z_]+=\S+\s+)*(" + "|".join(sorted(WATCHED, key=len, reverse=True)) + r")(?=\s)")
MEMBERS, SIZE = 4096, 32 * 1024 * 1024


class SupplyError(ValueError):
    """The chart is not locked, not supplied or another one."""


def require(condition, reason):
    if not condition:
        raise SupplyError(reason)


def read(path, root=ROOT):
    return json.loads((Path(root) / path).read_text(encoding="utf-8"))


def scalar(text, key):
    found = re.findall(r"(?m)^" + key + r":[ \t]*[\"']?([^\"'\n#]*?)[\"']?[ \t]*(?:#.*)?$", text)
    require(len(found) == 1, "chart_metadata:" + key)
    return found[0]


def contents(data):
    """Chart.yaml text and the digest of all definitions of an archive. The archive is only read."""
    definitions, metadata = {}, None
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        members = archive.getmembers()
        require(0 < len(members) <= MEMBERS and sum(m.size for m in members) <= SIZE, "chart_size")
        for member in members:
            parts = member.name.split("/")
            require((member.isfile() or member.isdir()) and not member.name.startswith("/") and ".." not in parts, "chart_member:" + member.name)
            if member.isdir():
                continue
            body = archive.extractfile(member).read()
            if parts[1:] == ["Chart.yaml"]:
                metadata = body.decode("utf-8")
            if "crds" in parts[1:-1] or b"kind: CustomResourceDefinition" in body:
                definitions["/".join(parts[1:])] = hashlib.sha256(body).hexdigest()
    require(metadata is not None, "chart_metadata")
    return metadata, hashlib.sha256(json.dumps(definitions, sort_keys=True).encode()).hexdigest()


def installable(name, row, data):
    """Refuses a chart without a recorded digest, without an archive or with other contents."""
    require(row["archive_sha256"] is not None and HEX.fullmatch(row["archive_sha256"]), "chart_digest_not_recorded:" + name)
    require(row["archive"] is not None and data is not None, "chart_archive_not_supplied:" + name)
    require(hashlib.sha256(data).hexdigest() == row["archive_sha256"], "chart_archive_other_bytes:" + name)
    metadata, definitions = contents(data)
    require((scalar(metadata, "name"), scalar(metadata, "version")) == (name, row["version"]), "chart_other_version:" + name)
    require(row["app_version"] is None or scalar(metadata, "appVersion") == row["app_version"], "chart_other_app_version:" + name)
    require(row["crds_sha256"] == definitions, "chart_other_definitions:" + name)
    return True


def recorded(pins):
    """Chart to version, application version and digest as the pin record of the design states them."""
    rows = {}
    for kind in ("helm_https_charts", "oci_charts", "git_charts"):
        for item in pins[kind]:
            digest = item.get("sha256") or (item.get("chart_layer_digest") or "").removeprefix("sha256:") or None
            rows[item["chart"]] = (item["version"], item.get("app_version"), digest)
    return rows


def commands(root=ROOT):
    """Watched programs per workflow candidate or script."""
    found = {}
    for path in sorted((Path(root) / "cicd/github-actions").rglob("*")):
        if path.suffix not in (".yml", ".yaml", ".sh"):
            continue
        text = re.sub(r"(?m)^\s*(?:#|description:).*$", "", path.read_text(encoding="utf-8"))
        for name in COMMAND.findall(text):
            found.setdefault(name, set()).add(path.relative_to(root).as_posix())
    return found


def chart_problems(lock, pins, images, root=ROOT):
    problems, record = [], recorded(pins)
    for name, row in lock["charts"].items():
        if set(row) - {"manifest_digest"} != FIELDS:
            problems.append(name + ": fields")
            continue
        if name in record and record[name] != (row["version"], row["app_version"], row["archive_sha256"]):
            problems.append(name + ": other than the pin record")
        if row["archive_sha256"] is None and row["archive"] is not None:
            problems.append(name + ": archive without a recorded digest")
        if not (Path(root) / row["values"]).is_file():
            problems.append(name + ": values file")
        problems += [f"{name}: unknown image {purpose}" for purpose in row["images"] if purpose not in images]
        if row["archive"] is not None:
            try:
                installable(name, row, (Path(root) / row["archive"]).read_bytes())
            except (OSError, SupplyError, tarfile.TarError) as error:
                problems.append(f"{name}: {error}")
    problems += [name + ": recorded chart without a lock row" for name in sorted(set(record) - set(lock["charts"]))]
    served = {purpose for row in lock["charts"].values() for purpose in row["images"]}
    problems += [purpose + ": image without a chart" for purpose, row in sorted(images.items()) if row["group"] != "core" and purpose not in served]
    waiting = sorted(name for name, row in lock["charts"].items() if row["archive"] is None)
    if (lock["status"] == "BLOCKED_ARCHIVES_NOT_SUPPLIED") != bool(waiting):
        problems.append("status: " + str(len(waiting)) + " charts without an archive")
    return problems


def tool_problems(found, pinned, runner):
    names = {name.replace("_v3", "3") for name in pinned["tools"]}
    problems = [f"{name}: pinned and taken from the runner" for name in sorted(names & set(runner["tools"]))]
    problems += [f"{name}: neither pinned nor named ({', '.join(sorted(found[name]))})" for name in sorted(set(found) - names - set(runner["tools"]))]
    problems += [f"{name}: named but not used" for name in sorted(set(runner["tools"]) - set(found))]
    problems += [f"{name}: image without a digest" for name, row in pinned["tools"].items() if not re.fullmatch(r"sha256:[0-9a-f]{64}", str(row.get("digest")))]
    return problems


def check(root=ROOT):
    return (chart_problems(read(CHARTS, root), read(PINS, root), read(IMAGES, root)["images"], root)
            + tool_problems(commands(root), read(TOOLS, root), read(RUNNER, root)))


if __name__ == "__main__":
    problems = check()
    print("\n".join(problems) or "ok")
    raise SystemExit(bool(problems))
