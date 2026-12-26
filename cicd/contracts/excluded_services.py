"""Exclusion guard: the repository holds nothing of a service that the design leaves out (infra/catalog/excluded-services.json).

It reads Terraform, Kubernetes, workflow and script files. Tests may name a service to prove that it is refused; documents and
vendored files are not part of the running system.
"""
import fnmatch
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CATALOG = "infra/catalog/excluded-services.json"
FOLDERS = (".github", "ansible", "apps", "cicd", "data", "images", "infra", "kubernetes", "ops", "packer", "scripts")
ENDINGS = (".hcl", ".json", ".py", ".sh", ".tf", ".tfvars", ".tftpl", ".toml", ".yaml", ".yml", ".js", ".java", ".xml", ".txt", ".lock")


def texts(root=ROOT):
    root, found = Path(root), {}
    for folder in FOLDERS:
        for path in sorted((root / folder).rglob("*")):
            name = path.relative_to(root).as_posix()
            if path.is_file() and not path.is_symlink() and not re.search(r"(^|/)(tests?|vendor|reviews|node_modules|__pycache__)/|(^|/)test_[^/]*$", name) and name not in (CATALOG, "cicd/contracts/excluded_services.py"):
                found[name] = path.read_text(encoding="utf-8", errors="replace") if name.endswith(ENDINGS) else ""
    return found


def problems(document, files):
    found = []
    for row in document["excluded"]:
        allowed = tuple(row.get("allowed", {}))
        for name, text in files.items():
            if any(fnmatch.fnmatch(name, form) or fnmatch.fnmatch(name.rsplit("/", 1)[-1], form) for form in row.get("files", [])):
                found.append(f"{row['name']}: file {name}")
            elif "text" in row and not (allowed and name.startswith(allowed)) and (match := re.search(row["text"], text)):
                found.append(f"{row['name']}: {match[0]} in {name}")
    return found


if __name__ == "__main__":
    result = problems(json.loads((ROOT / CATALOG).read_text(encoding="utf-8")), texts())
    print("\n".join(result) or "no excluded service")
    raise SystemExit(3 if result else 0)
