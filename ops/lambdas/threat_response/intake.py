"""Decision side: take a signal, look at everything known about its subject, decide, tell people and issue at most one approval.

It has no permission to change a target. An event that cannot be read raises, so that the queue keeps it and finally
moves it to the dead letter queue. An event that arrives twice, late or after a failure is reviewed again: the stored
signal, the fingerprint of the last decision and the conditional writes keep the result the same.

An incident is APPLIED when all settings were read back. It is CONTAINED only when a person has checked that no traffic or
call of the actor is left and that the way in is closed. A release is prepared only from a settled containment and only
from the statement of a person about the removed cause and the reviewed end state.
"""
from datetime import timedelta
import json

import decide
import facts
import operations
import runtime
import signals
from signals import Refused
from store import Table, error_code

CLIENTS = runtime.Clients()
ISSUER = "response-decision"
SIGNAL_DAYS = 30
WAITING = {"AWAITING_APPROVAL", "AWAITING_PEOPLE"}
STATES_WITHOUT_STEP = {"RECONCILE": "earlier_operation_is_not_settled", "RECOVERING": "recovery_is_running", "RELEASED": "released_by_people",
                       "DISMISSED": "dismissed_by_people"}


def remember(table, row, now):
    """Keep the newest version of a signal and the moment of its first arrival. An older version that arrives later changes nothing."""
    def change(old):
        if old is None:
            return dict(row, seen_at=now.isoformat())
        return dict(row, seen_at=old["seen_at"]) if row["version"] > old["version"] else None
    table.save("SUBJECT#" + decide.key_of(row), "SIGNAL#" + row["id"], change, expires_at=(now + timedelta(days=SIGNAL_DAYS)).timestamp())


def read_facts(clients, config, table, key, rows, now):
    """Facts per candidate action. A failed read leaves the facts empty, which blocks every automatic action."""
    running = any(decide.apply_running(change, now) for _, change in table.rows("CHANGE"))
    role = next((row["role"] for row in reversed(rows) if row.get("role")), None)
    found = {}
    for name, target in decide.actions_for(key, rows):
        try:
            found[name] = dict(facts.for_action(clients, config, name, target, role), change_running=running)
        except Exception as error:  # noqa: BLE001 - reported as a missing fact, never as a permission to go on
            print(json.dumps({"facts": name, "error": error_code(error) or type(error).__name__}))
            found[name] = {}
    return found


def parameters(clients, config, incident, action, known, now):
    """Exact parameters of one action; KeyError when a needed fact is missing, Refused when no approval could cover it.

    `accepted` names the impacts that a person takes over with the approval, and healthy_peers the number that is shown.
    For a session deny the policy is created here without any effect. The executing side compares and attaches it.
    """
    name, target = action["name"], action["target"]
    accepted = {}
    if action["approval"] == "human":
        hard = set(action["blockers"]) - decide.ACCEPTABLE
        if hard:
            raise Refused("no_approval_covers:" + ",".join(sorted(hard)))
        accepted = {"accepted": sorted(set(action["blockers"]) & decide.ACCEPTABLE), "healthy_peers": known.get("healthy_peers", 0)}
    if name == "disable_access_key":
        return {"access_key_id": target, "user_name": known["user_name"], **accepted}
    if name == "isolate_instance":
        return {"instance_id": target, **{field: known[field] for field in ("security_groups", "private_ip", "availability_zone", "scaling_group", "volumes")}, **accepted}
    p = {"role_name": known["role_name"], "role_id": known["role_id"], **accepted}
    if name == "deny_instance_session":
        document = operations.deny_document("instance", p["role_id"], target)
        p["instance_id"] = target
    else:
        p["before"] = now.isoformat()
        document = operations.deny_document("before", p["role_id"], p["before"])
    policy = operations.deny_policy(config["prefix"], incident, document)
    try:
        clients["iam"].create_policy(PolicyName=policy["name"], Path=config["policy_path"], PolicyDocument=json.dumps(document, separators=(",", ":")),
                                     Description="Incident containment. Denies only.",
                                     Tags=[{"Key": "project", "Value": config["project"]}, {"Key": "response", "Value": "deny"}])
    except Exception as error:  # noqa: BLE001
        if error_code(error) != "EntityAlreadyExists":
            raise
    return dict(p, policy_name=policy["name"], policy_sha256=policy["sha256"])


def within_limit(table, config, incident, now):
    """At most `automatic_per_hour` incidents of one hour are contained without a person."""
    accepted = []

    def change(old):
        used = (old or {"incidents": []})["incidents"]
        accepted[:] = [incident in used or len(used) < config["policy"]["automatic_per_hour"]]
        return {"incidents": sorted({*used, incident})} if accepted[0] and incident not in used else None
    table.save("LIMIT#" + now.strftime("%Y-%m-%dT%H"), "AUTO", change, expires_at=(now + timedelta(days=SIGNAL_DAYS)).timestamp())
    return accepted[0]


def carried_out(table, incident, records):
    """Runs of this incident by action. What a person has settled replaces an unknown result. A refused run changed nothing."""
    settled, confirmed, done = operations.settled_by_people(records), operations.confirmed_by_people(records), {}
    for name in incident["operations"]:
        state, _ = table.get("RUN#" + name, "STATE")
        if state is None or state["status"] == "REFUSED" or settled.get(name) == "unchanged":
            continue
        done[state["action"]] = dict(state, status="APPLIED" if settled.get(name) == "done" else state["status"], confirmed=name in confirmed)
    return done


def offer_releases(table, config, incident, done, records):
    """Prepare the way back of a settled containment, and only from the statement of a person. Returns the operations and what is missing.

    An unknown result is reconciled first. The prepared operation is no permission: another person approves it.
    """
    offered, missing = {}, {}
    for action, state in done.items():
        release = operations.RELEASES.get(action)
        if not release or release in done or state["status"] != "APPLIED":
            continue
        plan, _ = table.get("OP#" + state["operation"], "PLAN")
        errors = ["no_statement"]
        for change in records:
            if change.get("kind") != "recovery" or change.get("operation") != plan["id"]:
                continue
            person = str(change.get("by", ""))
            statement, _ = table.get("APPROVER#" + person, "RECOVERY#" + plan["id"])
            errors = operations.statement_errors(statement, plan, state.get("finished_at") or state["started_at"], person, config["approver_role_ids"])
            if not errors and change.get("statement_sha256") != signals.digest(statement):
                errors = ["statement_differs_from_its_note"]
            if errors:
                continue
            wanted = statement["restore"]
            if release == "release_instance":
                wanted = dict(wanted, security_groups=sorted(set(wanted["security_groups"])))
            p = {k: v for k, v in plan["parameters"].items() if k not in ("accepted", "healthy_peers")}
            row = operations.operation(incident["id"], release, plan["target"], dict(p, contained_by=plan["id"], stated_by=person, restore=wanted,
                                                                                    statement_sha256=signals.digest(statement)), "human", decide.moment(statement["written_at"]))
            if table.get("RUN#" + row["id"], "STATE")[0] is not None:
                errors = ["statement_already_used"]  # a refused or failed release needs a new look and a new statement
                continue
            table.create("OP#" + row["id"], "PLAN", row)
            if table.get("OP#" + row["id"], "PLAN")[0] != row:
                raise Refused("operation_changed")
            offered[release] = row["id"]
            break
        if release not in offered:
            missing[release] = errors
    return offered, missing


def current(table, key, rows, now):
    """The open incident of a subject. After its end only later signals count, and they open a new one."""
    place = "INC#" + signals.digest(key)[:24]
    incident, version = table.get(place, "STATE")
    number = 1
    if incident and incident["status"] in operations.CLOSED:
        rows = [row for row in rows if decide.moment(row["time"]) > decide.moment(incident["closed_at"])]
        if not rows:
            return place, incident, version, rows
        number = incident["number"] + 1
        table.create(place, f"CLOSED#{incident['number']}", incident)
        incident = None
    if incident is None:
        incident = {"id": f"inc-{place[4:]}-{number}", "place": place, "number": number, "key": key, "opened_at": now.isoformat(), "status": "OPEN",
                    "operations": [], "round": 1, "last": None, "answer_by": None, "closed_at": None, "notice_open": False, "notice": None, "noted": []}
    return place, incident, version, rows


def standing(incident, done, records, holds=()):
    """State of an incident from its runs, the notes of people and the holds that still exist, without a new step."""
    containments = [name for name in done if name not in operations.CONTAINED_BY]
    if any(state["status"] in operations.UNSETTLED for state in done.values()):
        return "RECONCILE"
    held = operations.held(incident, holds)  # also the hold of a run that a person has settled as unchanged
    if not containments:
        return "DISMISSED" if not held and incident["id"] in operations.dismissed_by_people(records) else "NOTIFIED"
    released = all(operations.RELEASES[name] in done for name in containments if name in operations.RELEASES)
    if released and not held and incident["id"] in operations.recovered_by_people(records):
        return "RELEASED"
    if any(name in operations.CONTAINED_BY for name in done):
        return "RECOVERING"
    return "CONTAINED" if all(done[name]["confirmed"] for name in containments) else "APPLIED"


def review(clients, config, table, key, now, retry=False):
    """Decide about one subject with all its signals and carry the incident at most one step further."""
    stored = sorted((row for _, row in table.rows("SUBJECT#" + key)), key=lambda row: row["time"])
    place, incident, version, rows = current(table, key, stored, now)
    records = [change for _, change in table.rows("CHANGE")]
    done = carried_out(table, incident, records)
    control = table.get("CONTROL", "automation")[0] or {}
    changes = [change for change in records if change.get("kind") == "admin"]
    known = read_facts(clients, config, table, key, rows, now)
    # The evidence of an incident that waits for people or runs does not grow old. A new automatic step still needs fresh proof.
    since = None if incident["status"] in {"OPEN", "NOTIFIED", *operations.CLOSED} else decide.moment(incident["opened_at"]) - timedelta(seconds=config["policy"]["window_seconds"])
    result = decide.decide(key, rows, known, control, changes, config["policy"], now, since)
    holds = operations.holding(table)
    state, held = standing(incident, done, records, holds), operations.held(incident, holds)
    if incident["status"] in operations.CLOSED or (result["outcome"] == decide.RECORD and not done and not held and state != "DISMISSED"):
        return result

    noted = operations.notes_about(incident, records, holds)
    step = next((action for action in result["actions"] if action["name"] not in done), None)
    if state in STATES_WITHOUT_STEP:
        step, result = None, dict(result, outcome=decide.NOTIFY, reasons=[STATES_WITHOUT_STEP[state]])
    elif held and not done:  # a person settled the run as unchanged, but its hold is still there
        step, result = None, dict(result, outcome=decide.NOTIFY, reasons=["hold_without_a_containment"])
    if incident["status"] in WAITING and step is None and state == "NOTIFIED":
        return result  # a weaker later signal never ends the wait for people
    if step and step["approval"] == "machine" and not within_limit(table, config, incident["id"], now):
        step = dict(step, approval="human", reasons=["hourly_limit_reached"])
    if step and retry:
        incident["round"] += 1
    if step and step["approval"] == "machine" and incident["round"] > config["policy"]["rounds"]:  # a later signal gives no new attempts
        step = dict(step, approval="human", reasons=["automatic_attempts_used_up"])
    releases, missing = offer_releases(table, config, incident, done, records)
    fingerprint = signals.digest([result["outcome"], result["evidence"], step, {name: [row["status"], row["confirmed"]] for name, row in done.items()},
                                  incident["round"], noted, releases, missing])
    if fingerprint == incident["last"]:
        return result
    print(json.dumps({"incident": incident["id"], "decision": result}, sort_keys=True))

    plan = None
    if step:
        try:
            p = parameters(clients, config, incident["id"], step, known[step["name"]], now)
            plan = operations.operation(incident["id"], step["name"], step["target"], p, step["approval"], now, incident["round"])
        except (KeyError, Refused):  # people still hear about it, with the runbook instead of a prepared operation
            step = dict(step, approval="human", reasons=sorted({*step["reasons"], "operation_cannot_be_prepared"}))
        else:
            if not table.create("OP#" + plan["id"], "PLAN", plan) and table.get("OP#" + plan["id"], "PLAN")[0] != plan:
                raise RuntimeError("operation_exists_with_other_content")
    incident["operations"] += [name for name in ([plan["id"]] if plan else []) + sorted(releases.values()) if name not in incident["operations"]]
    waiting = step is not None and step["approval"] == "human"
    status = ("AWAITING_APPROVAL" if plan else "AWAITING_PEOPLE") if waiting else "CONTAINING" if plan else state
    incident.update(last=fingerprint, status=status, noted=noted, closed_at=now.isoformat() if status in operations.CLOSED else None, notice_open=True,
                    answer_by=(now + timedelta(seconds=config["policy"]["answer_seconds"])).isoformat() if waiting else None)
    unproven = sorted(f"{name}:{question}={answer}" for name, row in done.items() for question, answer in row.get("after", {}).get("checks", {}).items()
                      if answer == "unverified" and not row["confirmed"])
    notice = {"incident": incident["id"], "subject": key, "outcome": result["outcome"], "status": status, "evidence": result["groups"],
              "reasons": step["reasons"] if step else result["reasons"], "action": step and step["name"], "approval": step and step["approval"],
              "operation": plan and plan["id"], "releases_for_people": releases, "release_waits_for": missing, "unproven": unproven,
              "answer_by": incident["answer_by"], "runbook": "docs/threat-response.md"}
    incident["notice"] = notice
    # The incident and its mark for the watch are stored first, together. If the notice, the approval or the message then fails, the watch
    # function finds it open: it repeats the notice and reports an operation that never started.
    if not table.save_open(place, incident, version, {"since": incident["opened_at"], "last": fingerprint}):
        raise RuntimeError("incident_changed")  # another event of the same subject was faster; the queue delivers this one again
    if plan and plan["requires"] == "machine":
        given = operations.approval(plan, ISSUER, now, config["policy"]["approval_seconds"], "policy " + config["policy"]["version"])
        if table.create("APPROVAL#" + plan["id"], "MACHINE", given):
            runtime.send(clients, config["action_queue"], {"operation": plan["id"]})
    if runtime.tell(clients, config, f"Security incident {status}: {incident['id']}", notice, waiting):
        table.save(place, "STATE", lambda old: dict(old, notice_open=False) if old["last"] == fingerprint else None)
    return result


def handle(clients, config, table, body, clock=runtime.now):
    now = clock()
    if body.get("source") == "response":
        if body["kind"] == "heartbeat":
            table.save("BEAT", "INTAKE", lambda old: {"sent": body["sent"], "seen": now.isoformat()})
            return []
        incident, _ = table.get("INC#" + body["incident"].split("-")[1], "STATE")
        if incident is None:
            raise Refused("incident_unknown")
        # Only the newest operation can be tried again. An old message cannot start another round.
        retry = body["kind"] == "reconsider" and incident["id"] == body["incident"] and incident["operations"][-1:] == [body.get("operation")]
        return [review(clients, config, table, incident["key"], now, retry=retry)]
    if body.get("account") != config["account"]:
        raise Refused("foreign_account")
    keys = []
    for row in signals.normalize(body, names=config["framework_names"], own_names=config["own_names"]):
        remember(table, row, now)
        keys += [decide.key_of(row)] if decide.key_of(row) not in keys else []
    return [review(clients, config, table, key, now) for key in keys]


def handler(event, context):
    config = runtime.load()
    table = Table(CLIENTS["dynamodb"], config["table"])
    failures = []
    for row in event.get("Records", []):
        try:
            handle(CLIENTS, config, table, json.loads(row["body"]))
        except Exception as error:  # noqa: BLE001 - the queue delivers again and finally keeps the event in the dead letter queue
            print(json.dumps({"message": row["messageId"], "error": str(error)[:200] if isinstance(error, Refused) else type(error).__name__}))
            runtime.metric(CLIENTS, config, "EventNotProcessed")
            failures.append({"itemIdentifier": row["messageId"]})
    return {"batchItemFailures": failures}
