"""Fixed account IDs, Regions and project names in the Source that another project would have to change (GAP-07).

infra/catalog/reuse.json lists every place that may hold one, with the reason. A new place fails, and so does an entry that
no longer has one, so the list can only shrink. The runner of the PROD source tests repeats the module fixtures for a second
project and account; this scan covers what a plan cannot see.
"""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TABLE = "infra/catalog/reuse.json"
SCOPES = ("ansible", "apps", "cicd", "data", "images", "infra/modules", "infra/stacks", "kubernetes", "ops", "packer")
SKIP = re.compile(r"(?:^|/)tests?/|/test_[^/]*$|/check_[^/]*$|/fake_[^/]*$|^kubernetes/(?:vendor|image-manifests)/|\.(?:md|tgz|zip|lock)$|/src/test/"
                  r"|^cicd/mirror/|\.example\.|/fixtures/|/__pycache__/|/\.terraform/")
KINDS = {
    "region": re.compile(r"(?<![a-z0-9-])(?:af|ap|ca|eu|il|me|mx|sa|us)-(?:central|north|south|east|west|northeast|northwest|southeast|southwest)-\d(?![a-z0-9-])"),
    "account": re.compile(r"(?<![0-9a-fA-F-])\d{12}(?![0-9a-fA-F])"),
    "project": re.compile(r"(?<![a-z0-9${}<>-])(?:acme|fixture|myproj|portfolio|project|sample|test)-(?:dev|stg|prod)-[a-z]"),
}
DUMMIES = {"000000000000", "111111111111", "222222222222"}
EXAMPLES = {"111122223333", "123456789012"}  # examples of the AWS documentation, allowed only where the code refuses them
COMMENTED = (".tf", ".py", ".yaml", ".yml", ".hcl", ".sh", ".toml", ".js")


class ReuseError(ValueError):
    """A fixed value stands where the list does not allow one."""


def plain(path, text):
    """The text without comments and docstrings: they may name an example."""
    if path.endswith(COMMENTED):
        text = re.sub(r"(?m)^\s*(?:#|//).*$", "", text)
        text = re.sub(r"(?m)\s#\s.*$", "", text)
    return re.sub(r'"""[\s\S]*?"""', "", text) if path.endswith(".py") else text


def place(path):
    """A module is one place. Every other file stands for itself."""
    return "/".join(path.split("/")[:3]) if path.startswith("infra/modules/") else path


def fixed(files):
    """{kind: {place: [values]}} of {path: text}."""
    found = {kind: {} for kind in KINDS}
    for path, text in files.items():
        if not SKIP.search(path):
            for kind, pattern in KINDS.items():
                values = set(pattern.findall(plain(path, text)))
                if values:
                    found[kind].setdefault(place(path), set()).update(values)
    return {kind: {name: sorted(values) for name, values in sorted(rows.items())} for kind, rows in found.items()}


def refused(path, text):
    """Example accounts that this Python file names only as members of a "not in" test, so that it accepts none of them."""
    if not path.endswith(".py"):
        return set()
    tree = ast.parse(text)
    named = [node for node in ast.walk(tree) if isinstance(node, ast.Constant) and any(value in str(node.value) for value in EXAMPLES)]
    tested = {id(item) for node in ast.walk(tree) if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.NotIn)
              and isinstance(node.comparators[0], ast.Tuple) for item in node.comparators[0].elts}
    return {node.value for node in named} if all(id(node) in tested and node.value in EXAMPLES for node in named) else set()


def read(root=ROOT):
    files = {}
    for scope in SCOPES:
        for path in sorted((Path(root) / scope).rglob("*")):
            if path.is_file():
                try:
                    files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
    return files


def problems(table, found, examples=None):
    if table.get("schema") != "fixed-values-v1" or set(table) != {"schema", "status", "about", *KINDS}:
        return ["fields"]
    result = []
    for kind in KINDS:
        listed = {name: reason for reason, names in table[kind].items() for name in names}
        if len(listed) != sum(len(names) for names in table[kind].values()) or any(len(reason) < 20 for reason in table[kind]):
            result.append(kind + ":listed twice or without a reason")
        result += [f"{kind}:new place:{name}:{','.join(values)}" for name, values in found[kind].items() if name not in listed]
        result += [f"{kind}:entry without a use:{name}" for name in sorted(set(listed) - set(found[kind]))]
    result += [f"account:not a dummy:{name}" for name, values in found["account"].items()
               if set(values) - DUMMIES - (examples or {}).get(name, set())]
    return result


def check(root=ROOT):
    files = read(root)
    examples = {path: refused(path, files[path]) for path in files if any(value in files[path] for value in EXAMPLES) and not SKIP.search(path)}
    examples["cicd/contracts/reuse.py"] = EXAMPLES  # the definition above
    return problems(json.loads((Path(root) / TABLE).read_text(encoding="utf-8")), fixed(files), examples)


if __name__ == "__main__":
    issues = check()
    print("\n".join(issues) or "ok")
    raise SystemExit(bool(issues))
