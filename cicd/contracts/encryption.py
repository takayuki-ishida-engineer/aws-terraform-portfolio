"""Encryption of every storage resource of the PROD source, and changes of it in a saved plan.

infra/catalog/encryption.json says, per resource type, which setting names the key, which key domain it uses and what a
change of that setting means. source_problems() compares the table with the Source. plan_problems() reads the JSON form
of a saved plan and refuses a weaker setting and an implicit replacement of stored data. Nothing is read from AWS.
"""
import json
from pathlib import Path
import re
import sys

import source_prevention as source

ROOT = Path(__file__).resolve().parents[2]
TABLE = "infra/catalog/encryption.json"
DOMAINS = {"logs", "data", "ops", "security", "backup", "eks-secrets"}
CHANGES = {"in_place", "new_data", "replace", "once"}
FIELDS = {"settings", "domain", "without", "change"}
# Words that only a storage resource or a key setting of one uses. A new type with one of them needs a row.
KEY_WORDS = re.compile(r'(?<![a-z_])"?(?:[a-z_]*kms_[a-z_]*key[a-z_]*|sse_algorithm|storage_encrypted|encryption_key(?:_arn)?)"?\s*[=:]')
NOT_STORAGE = re.compile(r"aws_(?:iam_|kms_|acm|lambda_permission|route53_key_signing_key)")


def load(root=ROOT):
    return json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))


def table_problems(table):
    found = []
    if table.get("schema") != "encryption-matrix-v1" or set(table) != {"schema", "status", "about", "domains", "types", "without_key", "kept"}:
        found.append("table:fields")
    if set(table["domains"]) != DOMAINS:
        found.append("table:domains")
    for kind, row in table["types"].items():
        if set(row) != FIELDS or not row["settings"] or row["change"] not in CHANGES or not row["without"].strip():
            found.append("table:" + kind)
        elif row["domain"] is not None and row["domain"] not in DOMAINS:
            found.append("table:domain:" + kind)
    if any(not reason.strip() for reason in [*table["without_key"].values(), *table["kept"].values()]):
        found.append("table:reason")
    return found


def named(body, settings):
    return any(re.search(rf'(?<![a-z_])"?{name}"?\s*[=:{{ ]', body) for name in settings)


def source_problems(files, table):
    """files: {path: text}. Every storage resource names its key setting or stands in the list of reviewed exceptions."""
    found, used, seen = [], set(), set()
    for path, text in sorted(files.items()):
        for kind, name, body in source.resources(path, text):
            row, place = table["types"].get(kind), f"{path}#{kind}.{name}"
            if row is None:
                if KEY_WORDS.search(body) and not NOT_STORAGE.match(kind):
                    found.append((place, "type is missing in the encryption table"))
                continue
            seen.add(kind)
            if named(body, row["settings"]):
                continue
            if place in table["without_key"]:
                used.add(place)
            else:
                found.append((place, "no key setting: " + ", ".join(row["settings"])))
    found += [(place, "exception without a use") for place in sorted(set(table["without_key"]) - used)]
    found += [(kind, "row without a resource") for kind in sorted(set(table["types"]) - seen)]
    return found


def check(root=ROOT):
    root, files = Path(root), {}
    for scope in source.SCOPES:
        for path in sorted((root / scope).rglob("*")):
            if path.is_file() and path.name.endswith((".tf", ".tf.json")) and "tests" not in path.parts:
                files[str(path.relative_to(root))] = path.read_text(encoding="utf-8")
    table = load(root)
    return [(problem, "table") for problem in table_problems(table)] + source_problems(files, table)


def leaves(value):
    if isinstance(value, (dict, list)):
        for item in value.values() if isinstance(value, dict) else value:
            yield from leaves(item)
    else:
        yield value


def values(document, settings):
    """Every single value under the encryption settings of one planned resource, wherever the block stands."""
    if isinstance(document, dict):
        for name, value in document.items():
            yield from leaves(value) if name in settings else values(value, settings)
    elif isinstance(document, list):
        for item in document:
            yield from values(item, settings)


def strength(found):
    """A key ARN counts more than a method or a switch, and anything counts more than nothing."""
    return sum(2 if str(value).startswith("arn:") else 1 for value in found
               if str(value).lower() == "true" or re.match(r"arn:|aws:kms|KMS$|CUSTOMER_MANAGED", str(value)))


def plan_problems(document, table):
    """Changes that no plan may carry: stored data replaced, a customer managed key removed, a key set twice."""
    found = []
    for item in document.get("resource_changes", []):
        row = table["types"].get(item.get("type"))
        if item.get("mode") != "managed" or row is None:
            continue
        change = item["change"]
        before, after = change.get("before") or {}, change.get("after") or {}
        old, new = list(values(before, row["settings"])), list(values(after, row["settings"]))
        unknown = any(values(change.get("after_unknown") or {}, row["settings"]))
        if "delete" in change["actions"] and row["change"] in ("replace", "once"):
            found.append((item["address"], "stored data would be replaced or deleted"))
        elif before and after and not unknown and sorted(map(str, old)) != sorted(map(str, new)):
            if strength(new) < strength(old):
                found.append((item["address"], "the encryption setting becomes weaker"))
            elif strength(old) and row["change"] in ("replace", "once"):
                found.append((item["address"], "a key change needs a migration"))
    return found


if __name__ == "__main__":
    problems = plan_problems(json.load(sys.stdin), load()) if sys.argv[1:] == ["plan"] else check()
    print("\n".join(f"{place}: {reason}" for place, reason in problems) or "ok")
    raise SystemExit(bool(problems))
