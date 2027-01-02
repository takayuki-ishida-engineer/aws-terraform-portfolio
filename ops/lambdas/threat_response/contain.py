"""Executing side: one approved operation, one time, on the exact target. It decides nothing and issues no approval.

The message names an operation and, for a person's approval, the user ID of the approver. Everything else is read from
the table and from the account.

1. Everything that permits the operation is read: control record, approval, hourly limit, target, redundancy, running
   changes, protected paths. A refusal here writes nothing and uses up nothing.
2. One transaction writes the lock of the target, the used approval, the run and the hold. All four are new or none is
   written, so a second message, another operation or an old run can never start an effect.
3. The state before is kept in the locked bucket.
4. The reads of 1 and the owner of lock and hold are read again right before every single step. A condition that is gone
   stops the remaining steps.
5. The end is read back and kept in the locked bucket: the effect is confirmed or not.
6. A confirmed release repeats the reads of 4 once more. Then one transaction writes the end of the run with
   resume = permitted and removes the hold. Neither can exist without the other, and a lost answer is only looked up.
After the first effect no error is repeated or rolled back: a person reconciles it, and lock and hold stay.
"""
import json

import actions
import decide
import operations
import runtime
from signals import Refused
from store import Table

CLIENTS = runtime.Clients()
ISSUER = "response-decision"
DETAILS = {"snapshots", "flow_operation", "flow_flush"}
TAKEN = (("USED#", "approval_already_used"), ("RUN#", "operation_already_ran"), ("TARGET#", "target_is_busy"), ("HOLD", "target_is_held_by_another_operation"))


def refuse(clients, config, operation_id, reason):
    """Nothing was changed and nothing was used up."""
    runtime.metric(clients, config, "OperationRefused")
    runtime.tell(clients, config, "Containment refused: " + reason, {"operation": operation_id, "reason": reason, "changed": "nothing"})
    return {"operation": operation_id, "status": "REFUSED", "reason": reason}


def reconsider(clients, config, plan):
    """The decision side looks at all facts again. It never extends an approval."""
    runtime.send(clients, config["intake_queue"], {"source": "response", "kind": "reconsider", "incident": plan["incident"], "operation": plan["id"]})


def approval_of(table, plan, message):
    if plan["requires"] == "machine":
        return table.get("APPROVAL#" + plan["id"], "MACHINE")[0]
    approver = message.get("approver", "")
    given, _ = table.get("APPROVER#" + approver, "OP#" + plan["id"])
    if given is not None and given.get("approver", approver) != approver:
        raise Refused("approval_identity")
    return given


def permitted(clients, config, table, plan, message, clock, *, lock=None, held=None, done=()):
    """The approval, when everything permits this operation at this moment. Raises Refused with the reasons otherwise.

    `held` names a hold and the operation that must own it: the containment that is released, or the running one itself.
    """
    control = table.get("CONTROL", "automation")[0] or {}
    now = clock()
    given = approval_of(table, plan, message)
    operations.check_approval(plan, given, now, issuer=ISSUER, approvers=config["approver_role_ids"])
    if lock and (table.get(lock, "LOCK")[0] or {}).get("operation") != plan["id"]:
        raise Refused("lock_lost")
    if held and (table.get("HOLD", held[0])[0] or {}).get("operation") != held[1]:
        raise Refused("hold_of_another_operation")
    if plan["requires"] == "machine":
        reserved, _ = table.get("LIMIT#" + decide.moment(given["issued_at"]).strftime("%Y-%m-%dT%H"), "AUTO")
        if plan["incident"] not in (reserved or {}).get("incidents", []):
            raise Refused("limit_not_reserved")
    facts = {}
    if control.get("mode") in ("enforce", "observe"):  # with any other record no fact can help
        running = any(decide.apply_running(change, now) for _, change in table.rows("CHANGE"))
        facts = dict(actions.TABLE[plan["action"]].live(clients, config, plan["parameters"], done), change_running=running)
    reasons = decide.open_reasons(plan, facts, control, config["policy"])
    if reasons:
        raise Refused(",".join(reasons))
    return given


def hold_of(plan):
    """While a hold exists, no Terraform apply and no schedule may touch the target (respond.py hold). None for a key."""
    contained = operations.CONTAINED_BY.get(plan["action"], plan["action"])
    return actions.lock_name(plan["action"], plan["parameters"]) + "/" + contained if contained in operations.RELEASES else None


def end_own(clients, config, table, pk, sk, operation):
    """Remove an own lock or hold. One that stays only keeps later operations away, so the result of the run does not change."""
    try:
        gone = table.remove_own(pk, sk, operation)
    except Exception as error:  # noqa: BLE001 - reported below; nothing is repeated
        print(json.dumps({"operation": operation, "not_removed": pk, "error": type(error).__name__}))
        gone = False
    if not gone:
        runtime.metric(clients, config, "OperationFailed")
    return gone


def run(clients, config, table, message, clock=runtime.now):
    if not isinstance(message, dict) or not {"operation"} <= set(message) <= {"operation", "approver"} or not all(isinstance(v, str) for v in message.values()):
        return refuse(clients, config, "unknown", "message_form")
    name = message["operation"]
    plan, _ = table.get("OP#" + name, "PLAN")
    if plan is None or not operations.intact(plan) or plan["id"] != name:
        return refuse(clients, config, name, "operation_unknown_or_changed")
    p, action = plan["parameters"], actions.TABLE[plan["action"]]
    hold, release = hold_of(plan), plan["action"] in operations.CONTAINED_BY
    held = (hold, p["contained_by"] if release else name) if hold else None
    if release:
        try:
            writer = runtime.checked_writer(clients["dynamodb-finish"])
        except Exception:  # noqa: BLE001 - no approval consumption or release action without an effective budget
            return refuse(clients, config, name, "release_writer_unavailable")
    try:
        given = permitted(clients, config, table, plan, message, clock, held=held if release else None)
    except Refused as error:
        used = table.get("USED#" + name, "APPROVAL")[0] is not None
        expired = str(error) == "approval_expired" and plan["requires"] == "machine"
        if (expired or "service_impact_grew" in str(error).split(",")) and not used:  # people get a new operation with the present number
            reconsider(clients, config, plan)
        return refuse(clients, config, name, "approval_already_used" if used else str(error))

    lock = "TARGET#" + actions.lock_name(plan["action"], p)
    record = {"operation": name, "incident": plan["incident"], "action": plan["action"], "status": "EXECUTING", "started_at": clock().isoformat(),
              "approver": given["approver"], "reference": given["reference"], "steps": [], "changed": False,
              **({"resume": "withheld"} if release else {})}  # only the last transaction of a release says permitted
    own = {"operation": name, "incident": plan["incident"], "since": record["started_at"]}
    taken = table.create_all([(lock, "LOCK", own), ("USED#" + name, "APPROVAL", dict(own, approver=given["approver"])), ("RUN#" + name, "STATE", record)]
                             + ([("HOLD", hold, own)] if hold and not release else []))
    if taken:
        return refuse(clients, config, name, next(reason for start, reason in TAKEN if any(pk.startswith(start) for pk, _ in taken)))

    version, folder, done, details = 1, f"incidents/{plan['incident']}/{name}/", [], {}

    def note(**values):
        nonlocal version
        record.update(values)
        if not table.replace("RUN#" + name, "STATE", record, version):
            raise RuntimeError("run_record_changed")
        version += 1

    try:
        before = action.before(clients, config, p)
        actions.keep(clients, config, folder + "before.json", {"plan": plan, "approval": given, "before": before, "taken_at": clock().isoformat()})
        for step, call in action.steps(clients, config, p, before):
            permitted(clients, config, table, plan, message, clock, lock=lock, held=held, done=done)
            note(steps=record["steps"] + [{"step": step, "state": "started", "at": clock().isoformat()}], changed=True)
            answer = call()
            detail = {key: value for key, value in answer.items() if key in DETAILS} if isinstance(answer, dict) else {}
            details.update(detail)
            done.append(step)
            note(steps=record["steps"][:-1] + [dict(record["steps"][-1], state="done", **detail)])
        after = action.after(clients, config, p, before, *([details] if plan["action"] in actions.WITH_DETAILS else []))
        status = "APPLIED" if after["applied"] else "UNCONFIRMED"
        actions.keep(clients, config, folder + "after.json",
                     dict(record, effect="confirmed" if after["applied"] else "unconfirmed", after=after, before=before, taken_at=clock().isoformat()))
        if release and status == "APPLIED":
            permitted(clients, config, table, plan, message, clock, lock=lock, held=held, done=done)
            end = dict(record, status=status, after=after, finished_at=clock().isoformat(), resume="permitted")
            try:
                final_writer = runtime.checked_writer(writer)
            except ValueError as error:
                raise Refused("release_retry_policy_changed") from error
            if not table.finish("RUN#" + name, "STATE", end, version, hold, p["contained_by"], final_writer):
                raise Refused("end_of_the_release_not_recorded")
            record = end
        else:
            note(status=status, after=after, finished_at=clock().isoformat())
    except Exception as error:  # noqa: BLE001 - after the approval is used every failure is a state that a person must look at
        return stop(clients, config, table, plan, record, note, str(error)[:200] if isinstance(error, Refused) else type(error).__name__, isinstance(error, Refused),
                    (lock, hold if not release else None), clock)
    # The result is recorded. An unclear end keeps the lock, so no other operation starts on the target before a person has looked.
    free = status == "APPLIED" and end_own(clients, config, table, lock, "LOCK", name)
    runtime.send(clients, config["intake_queue"], {"source": "response", "kind": "continue", "incident": plan["incident"], "operation": name})
    runtime.tell(clients, config, f"Containment step {plan['action']}: {status}",
                 {"operation": name, "incident": plan["incident"], "status": status, "checks": after["checks"], "limits": after["limits"],
                  "lock": "removed" if free else "kept", **({"resume": record["resume"]} if release else {})}, not free)
    return {"operation": name, "status": status}


def stop(clients, config, table, plan, record, note, reason, refused, places, clock):
    """The run ends early. Without an effect the own lock and hold go away; after an effect both stay until a person has looked."""
    status = "RECONCILE" if record["changed"] else "REFUSED" if refused else "BLOCKED"
    try:
        note(status=status, error=reason, finished_at=clock().isoformat())
        if status == "RECONCILE":
            actions.keep(clients, config, f"incidents/{plan['incident']}/{plan['id']}/stopped.json", record)
    except Exception as error:  # noqa: BLE001 - the lock stays, and the watch function reports the unfinished run
        print(json.dumps({"operation": plan["id"], "not_recorded": type(error).__name__}))
    finally:
        runtime.metric(clients, config, "OperationRefused" if status == "REFUSED" else "OperationFailed")
        runtime.tell(clients, config, ("Containment refused: " if status == "REFUSED" else "Containment needs a person: ") + reason[:60],
                     {"operation": plan["id"], "incident": plan["incident"], "status": status, "changed": "see steps" if record["changed"] else "nothing",
                      "steps": [step["step"] + ":" + step["state"] for step in record["steps"]]}, status != "REFUSED")
    if not record["changed"]:
        lock, hold = places
        end_own(clients, config, table, lock, "LOCK", plan["id"])
        if hold:
            end_own(clients, config, table, "HOLD", hold, plan["id"])
    if status == "REFUSED":
        reconsider(clients, config, plan)
    else:
        runtime.send(clients, config["intake_queue"], {"source": "response", "kind": "continue", "incident": plan["incident"], "operation": plan["id"]})
    return {"operation": plan["id"], "status": status, "reason": reason}


def handler(event, context):
    config = runtime.load()
    table = Table(CLIENTS["dynamodb"], config["table"])
    for row in event.get("Records", []):  # batch size 1: an exception before the transaction returns the message to the queue
        try:
            message = json.loads(row["body"])
        except ValueError:
            message = None
        print(json.dumps(run(CLIENTS, config, table, message), sort_keys=True))
