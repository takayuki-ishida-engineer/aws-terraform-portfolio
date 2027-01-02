"""Offline helper for a responder. It reads exported records, checks them and prints text. It calls no AWS API.

  respond.py approval operation.json --user-id AROA...:name --ticket T-1 [--seconds 300]
      the approval record and the message that start one prepared operation
  respond.py recovery operation.json run.json --user-id AROA...:name --statement statement.json [--settled settled.json]
      the recovery statement of one containment and the note that points to it. Another person approves the release.
      A run whose result was unclear also needs the note of the person who settled it as done.
  respond.py hold holds.json --target i-... --target <role name>
      exit code 3 when a contained target belongs to the Terraform root that is about to be applied

operation.json is the document of the item OP#<id>/PLAN, run.json of RUN#<id>/STATE, holds.json the list of sort keys below
HOLD. statement.json holds cause_removed, secrets_rotated, source_updated, difference_checked, reference and restore.
settled.json is the note of the kind settled below CHANGE. The run itself is never rewritten.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import operations
import runtime
from signals import Refused, digest

USER_ID = re.compile(r"AROA[A-Z0-9]{12,28}:[\w+=,.@-]{2,64}")


def approval(plan, user_id, seconds, ticket, now):
    if not operations.intact(plan):
        raise Refused("operation_changed")
    if not USER_ID.fullmatch(user_id) or not ticket.strip():
        raise Refused("user_id_or_ticket")
    given = operations.approval(plan, user_id, now, seconds, ticket.strip())
    item = {"PK": {"S": "APPROVER#" + user_id}, "SK": {"S": "OP#" + plan["id"]}, "version": {"N": "1"},
            "doc": {"S": json.dumps(given, sort_keys=True, separators=(",", ":"))}}
    return {"summary": {name: plan[name] for name in ("incident", "action", "target", "parameters", "requires")}, "item": item,
            "message": {"operation": plan["id"], "approver": user_id}}


def recovery(plan, run, user_id, statement, now, settled=None):
    """Two records: the statement below the own user ID and the note that starts a new look. Nothing is released by them."""
    if not operations.intact(plan) or plan["action"] not in operations.RELEASES or run.get("operation") != plan["id"]:
        raise Refused("operation_changed")
    done = operations.named(settled or {}, "reference") and operations.settled_by_people([settled]).get(plan["id"]) == "done"
    if run.get("status") != "APPLIED" and not done:
        raise Refused("reconcile_first")
    row = {"schema": "recovery-v1", "operation": plan["id"], "digest": plan["digest"], "incident": plan["incident"], "target": plan["target"],
           "by": user_id, "written_at": now.isoformat(), **statement}
    ended = run.get("finished_at") or run["started_at"]  # a run that broke off has no end; the decision side reads it the same way
    errors = operations.statement_errors(row, plan, ended, user_id, [user_id.split(":", 1)[0]] if USER_ID.fullmatch(user_id) else [])
    if errors:
        raise Refused(",".join(errors))
    note = {"kind": "recovery", "operation": plan["id"], "by": user_id, "statement_sha256": digest(row)}

    def item(pk, sk, document):
        return {"PK": {"S": pk}, "SK": {"S": sk}, "version": {"N": "1"}, "doc": {"S": json.dumps(document, sort_keys=True, separators=(",", ":"))}}
    return {"items": [item("APPROVER#" + user_id, "RECOVERY#" + plan["id"], row), item("CHANGE", "recovery-" + plan["id"], note)]}


def held(keys, targets):
    """Targets of this root that are contained. A sort key is <target>/<action>."""
    return sorted(key for key in keys if key.rsplit("/", 1)[0] in set(targets))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("approval")
    first.add_argument("operation", type=Path)
    first.add_argument("--user-id", required=True)
    first.add_argument("--ticket", required=True)
    first.add_argument("--seconds", type=int, default=300)
    third = commands.add_parser("recovery")
    for name in ("operation", "run"):
        third.add_argument(name, type=Path)
    third.add_argument("--user-id", required=True)
    third.add_argument("--statement", type=Path, required=True)
    third.add_argument("--settled", type=Path)
    second = commands.add_parser("hold")
    second.add_argument("holds", type=Path)
    second.add_argument("--target", action="append", required=True)
    options = parser.parse_args(arguments)
    if options.command == "hold":
        found = held(json.loads(options.holds.read_text(encoding="utf-8")), options.target)
        print(json.dumps({"contained": found}))
        return 3 if found else 0
    plan = json.loads(options.operation.read_text(encoding="utf-8"))
    if options.command == "recovery":
        run, statement = (json.loads(path.read_text(encoding="utf-8")) for path in (options.run, options.statement))
        settled = json.loads(options.settled.read_text(encoding="utf-8")) if options.settled else None
        result = recovery(plan, run, options.user_id, statement, runtime.now(), settled)
    else:
        result = approval(plan, options.user_id, options.seconds, options.ticket, runtime.now())
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
