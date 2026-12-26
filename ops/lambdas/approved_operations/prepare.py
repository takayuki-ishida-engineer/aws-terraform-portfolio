"""Offline helper for the two people of an operation. It prints table items as JSON and calls no AWS API.

  prepare.py request --runbook RB-14 --target project-prod-lambda-api --parameter Version=12 --incident INC-1 --reason "..." \\
             --scope 000000000000/ca-central-1/project/prod --policy deployed-policy.json --user-id AROA...:person-1
  prepare.py approve request.json --user-id AROA...:person-2 --reference T-1 [--seconds 300]

The first person writes the item of `request`, the second one compares it with the live state and writes the item of `approve`.
Each item can be written only by the person whose user ID it carries.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import uuid

import claim
import policy


def item(user_id, sk, document):
    claim.need(claim.USER.fullmatch(user_id), "user_id")
    return {"PK": {"S": "APPROVER#" + user_id}, "SK": {"S": sk}, "version": {"N": "1"}, "doc": {"S": json.dumps(document, sort_keys=True, separators=(",", ":"))}}


def request(options, now, name):
    parameters = dict(pair.split("=", 1) for pair in options.parameter)
    raw = Path(options.catalog).read_bytes()
    return {"id": name, "incident": options.incident, "attempt": 1, "runbook": options.runbook, "target": options.target, "parameters": parameters,
            "reason": options.reason, "requested_at": claim.iso(now), "scope": options.scope,
            "policy_sha256": policy.digest(json.loads(Path(options.policy).read_text(encoding="utf-8"))), "catalog_sha256": hashlib.sha256(raw).hexdigest()}


def approval(document, user_id, reference, seconds, now):
    claim.need(set(document) == claim.REQUEST and 1 <= seconds <= 900 and reference.strip(), "request_or_time")
    return {"approver": user_id, "digest": policy.digest(document), "issued_at": claim.iso(now), "seconds": seconds, "reference": reference.strip()}


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("request")
    for name in ("runbook", "target", "incident", "reason", "scope", "policy", "user-id"):
        first.add_argument("--" + name, required=True)
    first.add_argument("--parameter", action="append", default=[])
    first.add_argument("--catalog", default=str(Path(__file__).with_name("runbooks.json")))
    second = commands.add_parser("approve")
    second.add_argument("request", type=Path)
    second.add_argument("--user-id", required=True)
    second.add_argument("--reference", required=True)
    second.add_argument("--seconds", type=int, default=300)
    options, now = parser.parse_args(arguments), datetime.now(timezone.utc)
    if options.command == "request":
        document = request(options, now, "op-" + uuid.uuid4().hex[:20])
        print(json.dumps({"request": document, "item": item(options.user_id, "REQUEST#" + document["id"], document)}, indent=1, sort_keys=True))
        return 0
    document = json.loads(options.request.read_text(encoding="utf-8"))
    given = approval(document, options.user_id, options.reference, options.seconds, now)
    print(json.dumps({"summary": document, "item": item(options.user_id, "OP#" + document["id"], given),
                      "start": {"operation": document["id"], "requester": "user ID of the first person", "approver": options.user_id}}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
