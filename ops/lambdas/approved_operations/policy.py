"""Limits of the approved operations in three layers. Pure functions and the AppConfig validator.

  layer 0  runbook catalog and this file: upper limits that nothing at run time can change
  layer 1  baseline policy: reviewed in Git, written by Terraform, deployed by AppConfig after this validator
  layer 2  override records: one runbook, inside the range of the catalog, at most 24 hours, bound to one baseline

An override that is unknown, late, without end or made for another baseline is ignored and named in the result.
"""
import base64
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path

FIELDS = {"schema", "version", "max_level", "approval_seconds", "circuit", "runbooks"}
RUNS = ("ssm", "function", "record")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def utc(text):
    value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if value.utcoffset() != timedelta(0):
        raise ValueError("time_without_utc")
    return value


def catalog(path=None, expected=None):
    raw = Path(path or Path(__file__).with_name("runbooks.json")).read_bytes()
    if expected and hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("catalog_digest")
    return json.loads(raw)


def whole(value, low, high):
    return type(value) is int and low <= value <= high


def baseline_errors(policy, book, decisions):
    """Everything that is wrong with a baseline. `decisions` are the Owner decisions that Terraform passes."""
    if not isinstance(policy, dict) or set(policy) != FIELDS or policy["schema"] != "operations-policy-v1" or not isinstance(policy["runbooks"], dict):
        return ["fields"]
    errors, limits = [], book["limits"]
    if not whole(policy["max_level"], 1, limits["max_level"]) or not whole(policy["approval_seconds"], 1, limits["approval_seconds"]):
        errors.append("limits")
    circuit = policy["circuit"]
    if not isinstance(circuit, dict) or set(circuit) != {"failures", "window_seconds"} or not whole(circuit["failures"], 1, 5) or not whole(circuit["window_seconds"], 600, 86400):
        errors.append("circuit")
    for name, row in sorted(policy["runbooks"].items()):
        known = book["runbooks"].get(name)
        if known is None or known["kind"] not in RUNS or not isinstance(row, dict) or not {"enabled"} <= set(row) <= {"enabled", "max_items"} or type(row["enabled"]) is not bool:
            errors.append("runbook:" + name)
        elif row["enabled"] and known["decision"] and known["decision"] not in decisions:
            errors.append("decision_missing:" + name)
        elif ("max_items" in row) != ("max_items" in known) or ("max_items" in row and not whole(row["max_items"], 1, known["max_items"])):
            errors.append("max_items:" + name)
    return errors


def override_errors(override, baseline_sha256, book, decisions, moment):
    known = book["runbooks"].get(override.get("runbook"))
    if set(override) != {"runbook", "change", "base_sha256", "expires_at", "operation"} or known is None or known["kind"] not in RUNS:
        return ["fields"]
    change, errors = override["change"], []
    if not change or not set(change) <= {"enabled", "max_items"}:
        errors.append("change")
    if change.get("enabled") is True and known["decision"] and known["decision"] not in decisions:
        errors.append("decision_missing")
    if "max_items" in change and not whole(change["max_items"], 1, known.get("max_items", 0)):
        errors.append("max_items")
    if override["base_sha256"] != baseline_sha256:
        errors.append("other_baseline")
    if not moment < utc(override["expires_at"]) <= moment + timedelta(hours=book["limits"]["override_hours"]):
        errors.append("expired_or_too_long")
    return errors


def effective(policy, overrides, book, decisions, moment):
    """(policy in force, ignored overrides). The digest of the result goes into the record of every operation."""
    result, ignored, base = json.loads(json.dumps(policy)), [], digest(policy)
    for override in overrides:
        errors = override_errors(override, base, book, decisions, moment)
        if errors:
            ignored.append({"operation": override.get("operation"), "errors": errors})
        else:
            result["runbooks"].setdefault(override["runbook"], {"enabled": False}).update(override["change"])
    return result, ignored


def observe(state, sha256):
    """Baselines in the order in which they were seen. After a rollback the newer ones are withdrawn and stay refused."""
    state = state or {"seen": [], "withdrawn": [], "current": None, "rollbacks": 0}
    if sha256 in state["withdrawn"]:
        raise ValueError("withdrawn_policy")
    if sha256 == state["current"]:
        return state
    if sha256 not in state["seen"]:
        return {**state, "seen": [*state["seen"], sha256][-50:], "current": sha256}
    newer = state["seen"][state["seen"].index(sha256) + 1:]
    return {"seen": state["seen"][:-len(newer)] if newer else state["seen"], "withdrawn": [*state["withdrawn"], *newer][-50:], "current": sha256,
            "rollbacks": state["rollbacks"] + 1}


def handler(event, context):
    """AppConfig calls this before it deploys a version. An exception refuses the version."""
    text = base64.b64decode(event["content"], validate=True).decode("utf-8")
    errors = baseline_errors(json.loads(text), catalog(expected=os.environ["CATALOG_SHA256"]), json.loads(os.environ["DECISIONS"]))
    if errors:
        raise ValueError("operations_policy:" + ",".join(errors))
