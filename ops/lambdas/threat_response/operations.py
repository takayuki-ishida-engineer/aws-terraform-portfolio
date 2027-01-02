"""Operations, approvals, statements of people and their exact binding. Pure functions; the store writes them with conditions.

An operation is immutable. Its digest covers the action, the target, the parameters and the incident. An approval names
one operation digest, is valid for 1 to 900 seconds and is used once. The issuing side (decision role or a person) and
the executing side have different roles, and neither can write the records of the other one.

States of one run:
  EXECUTING    the single transition was made, the end is not recorded yet
  REFUSED      a condition was gone before the first effect. Nothing was changed.
  BLOCKED      the record of the state before could not be kept. Nothing was changed.
  RECONCILE    an effect may exist and the end is unknown. A person looks it up.
  UNCONFIRMED  the settings could not be read back, or an effect that can be read is not complete
  APPLIED      every setting was read back. This is no proof that the attacker is cut off.
A release keeps three facts apart: its steps are done (`steps`), the end state was read back and kept (after.json,
`effect`), and normal work may resume (`resume` = permitted). The last one is written only together with the end of the hold.
"""
from datetime import timedelta
import re

from decide import moment
from signals import Refused, digest

ACTIONS = {"disable_access_key", "deny_instance_session", "isolate_instance", "revoke_role_sessions", "release_instance_session",
           "release_role_sessions", "release_instance"}
RELEASES = {"deny_instance_session": "release_instance_session", "isolate_instance": "release_instance",
            "revoke_role_sessions": "release_role_sessions"}  # a disabled key is replaced, never enabled again
CONTAINED_BY = {release: action for action, release in RELEASES.items()}
UNSETTLED = {"EXECUTING", "RECONCILE", "BLOCKED", "UNCONFIRMED"}
CLOSED = {"RELEASED", "DISMISSED"}  # states of an incident that only later signals open again
CONTENT = ("schema", "incident", "action", "target", "parameters", "requires", "created_at", "round")
IDENT = re.compile(r"[a-z0-9-]{1,80}")
REFERENCE = re.compile(r"[\w./:#-]{3,200}")
GROUP = re.compile(r"sg-(?:[0-9a-f]{8}|[0-9a-f]{17})")
STATEMENT = {"schema", "operation", "digest", "incident", "target", "by", "written_at", "restore", "reference", "cause_removed",
             "secrets_rotated", "source_updated", "difference_checked"}


def operation(incident, action, target, parameters, requires, now, round_number=1):
    if action not in ACTIONS or requires not in ("machine", "human") or (action.startswith("release_") and requires != "human"):
        raise Refused("operation_form")
    row = {"schema": "operation-v1", "incident": incident, "action": action, "target": target, "parameters": parameters,
           "requires": requires, "created_at": now.isoformat(), "round": round_number}
    row["digest"] = digest({name: row[name] for name in CONTENT})
    row["id"] = "op-" + row["digest"][:24]
    return row


def intact(row):
    """The stored operation is exactly what was decided."""
    return (row.get("digest") == digest({name: row.get(name) for name in CONTENT}) and row.get("id") == "op-" + row["digest"][:24]
            and row.get("action") in ACTIONS)


# --- what people write ------------------------------------------------------------------------------------------------

def named(change, *fields):
    return all(isinstance(change.get(name), str) and REFERENCE.fullmatch(change[name]) for name in fields)


def settled_by_people(changes):
    """Operations whose unknown result a person has looked up: unchanged (it may be proposed again) or done."""
    return {change["operation"]: change["result"] for change in changes if change.get("kind") == "settled" and change.get("result") in ("unchanged", "done")}


def confirmed_by_people(changes):
    """Containments that a person has checked: no traffic or call of the actor is left, and the way in is closed."""
    return {change["operation"] for change in changes if change.get("kind") == "confirmed" and named(change, "traffic", "way_in")}


def recovered_by_people(changes):
    """Incidents after which a person has checked rights, availability and log delivery."""
    return {change["incident"] for change in changes if change.get("kind") == "recovered" and named(change, "rights", "availability", "logs")}


def dismissed_by_people(changes):
    """Incidents without a containment that a person has judged as no attack."""
    return {change["incident"] for change in changes if change.get("kind") == "dismissed" and named(change, "reference")}


def notes_about(incident, changes, holds):
    """Digest of every note of a person about this incident, and its holds. A new note or a hold that ended leads to a new look."""
    return sorted([digest(change)[:16] for change in changes
                   if change.get("kind") in ("settled", "confirmed", "recovery", "recovered", "dismissed")
                   and (change.get("operation") in incident["operations"] or change.get("incident") == incident["id"])]
                  + ["hold:" + name for name in incident["operations"] if name in holds])


def holding(table):
    """Operations whose containment still has a hold."""
    return {row.get("operation") for _, row in table.rows("HOLD")}


def held(incident, holds):
    """True while an operation of this incident still has a hold. Such an incident is never closed."""
    return not set(incident["operations"]).isdisjoint(holds)


def statement_errors(row, plan, finished_at, person, approvers):
    """Why the statement of a person permits no prepared release.

    It lies in the person's own partition. It names the containment, the removed cause, the secrets, the Source, the
    compared difference and the reviewed end state. The end state is never taken from the time before the attack.
    """
    if not isinstance(row, dict) or set(row) != STATEMENT:
        return ["statement_missing_or_incomplete"]
    errors = []
    if (row["schema"], row["operation"], row["digest"], row["incident"], row["target"]) != ("recovery-v1", plan["id"], plan["digest"], plan["incident"], plan["target"]):
        errors.append("statement_for_another_operation")
    if row["by"] != person or person.split(":", 1)[0] not in approvers:
        errors.append("statement_by_an_unknown_person")
    errors += ["statement_without_" + name for name in ("cause_removed", "secrets_rotated", "source_updated", "difference_checked", "reference")
               if not named(row, name)]
    try:
        if moment(row["written_at"]) < moment(finished_at):
            errors.append("statement_older_than_the_containment")
    except ValueError:
        errors.append("statement_time")
    wanted = row["restore"]
    if plan["action"] != "isolate_instance":
        errors += [] if wanted == {} else ["statement_restore"]
    elif (not isinstance(wanted, dict) or set(wanted) != {"security_groups", "termination_protection", "in_service"}
          or not isinstance(wanted["security_groups"], list) or not wanted["security_groups"]
          or not all(GROUP.fullmatch(str(group)) for group in wanted["security_groups"])
          or type(wanted["termination_protection"]) is not bool or type(wanted["in_service"]) is not bool):
        errors.append("statement_restore")
    return errors


# --- approvals --------------------------------------------------------------------------------------------------------

def approval(row, approver, now, seconds, reference):
    if type(seconds) is not int or not 1 <= seconds <= 900:
        raise Refused("approval_seconds")
    return {"schema": "approval-v1", "operation": row["id"], "digest": row["digest"], "approver": approver, "issued_at": now.isoformat(),
            "seconds": seconds, "reference": reference}


def check_approval(row, given, now, *, issuer, approvers):
    """Raise unless this approval permits this operation right now."""
    if not isinstance(given, dict) or set(given) != {"schema", "operation", "digest", "approver", "issued_at", "seconds", "reference"}:
        raise Refused("approval_missing")
    if (given["schema"], given["operation"], given["digest"]) != ("approval-v1", row["id"], row["digest"]):
        raise Refused("approval_for_another_operation")
    if type(given["seconds"]) is not int or not 1 <= given["seconds"] <= 900:
        raise Refused("approval_seconds")
    issued = moment(given["issued_at"])
    if not issued <= now < issued + timedelta(seconds=given["seconds"]):
        raise Refused("approval_expired")
    if row["requires"] == "machine":
        if given["approver"] != issuer:
            raise Refused("approval_by_the_wrong_side")
    elif given["approver"] == issuer or given["approver"].split(":", 1)[0] not in approvers:
        raise Refused("approval_needs_an_authorized_person")
    elif given["approver"] == row["parameters"].get("stated_by"):
        raise Refused("approval_by_the_author_of_the_statement")
    return given


# --- the only two policies --------------------------------------------------------------------------------------------

def deny_document(kind, role_id, value):
    """The only two forms of a containment policy. Both deny and can never grant."""
    if not re.fullmatch(r"AROA[A-Z0-9]{12,28}", role_id):
        raise Refused("role_id")
    if kind == "instance" and re.fullmatch(r"i-(?:[0-9a-f]{8}|[0-9a-f]{17})", value):
        condition = {"StringEquals": {"aws:userid": role_id + ":" + value}}
    elif kind == "before":
        condition = {"DateLessThan": {"aws:TokenIssueTime": moment(value).strftime("%Y-%m-%dT%H:%M:%SZ")}}
    else:
        raise Refused("deny_form")
    return {"Version": "2012-10-17", "Statement": [{"Sid": "ResponseDeny", "Effect": "Deny", "Action": "*", "Resource": "*", "Condition": condition}]}


def deny_policy(prefix, incident, document):
    """Name and digest of the managed policy that the decision role creates and the executing role attaches after a comparison."""
    text = digest(document)
    name = f"{prefix}-deny-{digest(incident)[:8]}-{text[:12]}"
    if len(name) > 128 or not IDENT.fullmatch(name):
        raise Refused("policy_name")
    return {"name": name, "sha256": text}
