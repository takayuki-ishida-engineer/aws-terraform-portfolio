"""Compare the asynchronous routes of the PROD source with infra/catalog/event-routes.json. Text only.

A route in the Source without a row, a row without its route, a sender that cannot use its queue type, a missing role or an
undecided place for lost messages is a finding.
"""
import json
from pathlib import Path
import posixpath
import re

ROOT = Path(__file__).resolve().parents[2]
CATALOG = "infra/catalog/event-routes.json"
KINDS = ("cloudwatch_event_target", "pipes_pipe", "scheduler_schedule", "sns_topic_subscription", "cloudwatch_log_subscription_filter", "lambda_event_source_mapping",
         "lambda_function_event_invoke_config", "s3_bucket_notification")
FIELDS = {"id", "source", "producer", "principal", "target", "queue", "role", "key", "kept_in"}
TARGETS = {"bus", "bus or queue", "function", "people", "queue", "stream", "topic", "workflow"}
PRINCIPALS = {"events.amazonaws.com", "lambda", "logs.amazonaws.com", "pipes.amazonaws.com", "s3.amazonaws.com", "scheduler.amazonaws.com", "sns.amazonaws.com"}
NEEDS_ROLE = {"logs.amazonaws.com", "pipes.amazonaws.com", "scheduler.amazonaws.com", "lambda"}


def files(root=ROOT):
    """Text of every file of the PROD roots and of the modules that they use."""
    root, found = Path(root), {}
    queue = [path for path in sorted((root / "infra/services/prod").rglob("*")) if path.name.endswith((".tf", ".tf.json")) and "tests" not in path.parts]
    while queue:
        path = queue.pop()
        name = path.relative_to(root).as_posix()
        if name in found:
            continue
        found[name] = path.read_text(encoding="utf-8")
        for source in re.findall(r'"?source"?\s*[=:]\s*"(\.\.?/[^"]+)"', found[name]):
            folder = root / posixpath.normpath(posixpath.join(posixpath.dirname(name), source))
            queue += [item for item in sorted(folder.glob("*")) if item.name.endswith((".tf", ".tf.json"))]
    return found


def routes(texts):
    found = set()
    for name, text in texts.items():
        if name.endswith(".json"):
            resources = json.loads(text).get("resource", {})
            found |= {f"{name}#{kind}.{label}" for kind in KINDS for label in resources.get("aws_" + kind, {})}
        else:
            found |= {f"{name}#{kind}.{label}" for kind, label in re.findall(r'(?m)^resource "aws_(%s)" "([^"]+)"' % "|".join(KINDS), text)}
    return found


def problems(document, source):
    rows, found = document["routes"], []
    listed = [row.get("source") for row in rows]
    found += [f"not listed: {name}" for name in sorted(source - set(listed))]
    found += [f"without source: {name}" for name in sorted(set(listed) - source)]
    if len(set(listed)) != len(listed) or len({row.get("id") for row in rows}) != len(rows):
        found.append("a route or an ID stands twice")
    for row in rows:
        label = str(row.get("id"))
        if set(row) != FIELDS or row["target"] not in TARGETS or row["principal"] not in PRINCIPALS or row["queue"] not in (None, "standard", "fifo") or not str(row["kept_in"]).strip():
            found.append(f"{label}: fields")
            continue
        if ("queue" in row["target"] or row["principal"] == "pipes.amazonaws.com") and row["queue"] is None:
            found.append(f"{label}: queue type is missing")
        if row["queue"] == "fifo" and row["principal"] in ("events.amazonaws.com", "sns.amazonaws.com", "s3.amazonaws.com"):
            found.append(f"{label}: {row['principal']} does not keep the order of a FIFO queue")
        if row["principal"] in NEEDS_ROLE and not row["role"]:
            found.append(f"{label}: execution role is missing")
        if row["target"] in ("queue", "topic", "bus", "bus or queue", "workflow") and row["key"] is None and row["principal"] != "s3.amazonaws.com":
            found.append(f"{label}: key is missing")
    return found


def envelope(document, event):
    """What a receiver of the normalized event accepts."""
    rule = document["envelope"]
    missing = [name for name in rule["required"] if event.get(name) in (None, "")]
    if missing:
        return "MISSING:" + ",".join(missing)
    version = event["schema_version"]  # True and 1.0 are equal to 1 in Python, but no version
    return "OK" if type(version) is int and version == rule["schema_version"] else "OTHER_VERSION"


def catalog(root=ROOT):
    return json.loads((Path(root) / CATALOG).read_text(encoding="utf-8"))


if __name__ == "__main__":
    result = problems(catalog(), routes(files()))
    print("\n".join(result) or "every route is listed")
    raise SystemExit(3 if result else 0)
