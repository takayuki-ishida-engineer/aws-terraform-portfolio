"""Claim, start note and final note of one approved operation. This role can change records only, never a target.

  request   written by the requester under the own user ID    APPROVER#<user id> / REQUEST#<operation>
  approval  written by a second person under the own user ID  APPROVER#<user id> / OP#<operation>
  claim     one transaction: approval used up, target locked with a new fence, stop flag unchanged, operation created
  started   notes the execution ID of the automation
  settle    final state; frees the target, or keeps it locked when the result is unclear

States: CLAIMED -> EXECUTING -> VERIFIED | FAILED | RECONCILE. A refused claim leaves no record that could start anything.
"""
from datetime import datetime, timedelta, timezone
import json
import os
import re
import uuid

import policy as limits

SETTINGS = ("SCOPE", "REQUEST_TABLE", "RECORD_TABLE", "LOCK_TABLE", "APPLICATION", "ENVIRONMENT_NAME", "PROFILE", "TOPIC", "CATALOG_SHA256")
LISTS = ("APPROVER_ROLE_IDS", "DECISIONS", "TARGETS", "DOCUMENTS")
USER = re.compile(r"(AROA[A-Z0-9]{12,28}):([\w+=,.@-]{2,64})")
REQUEST = {"id", "incident", "attempt", "runbook", "target", "parameters", "reason", "requested_at", "scope", "policy_sha256", "catalog_sha256"}
APPROVAL = {"approver", "digest", "issued_at", "seconds", "reference"}
OPEN = ("CLAIMED", "EXECUTING", "RECONCILE")


class Refused(Exception):
    """Nothing was claimed and nothing may start."""


def need(condition, reason):
    if not condition:
        raise Refused(reason)


def code(error):
    return getattr(error, "response", {}).get("Error", {}).get("Code", "")


def iso(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(environment=os.environ):
    config = {name.lower(): environment[name] for name in SETTINGS}
    config.update({name.lower(): json.loads(environment[name]) for name in LISTS})
    config["catalog"] = limits.catalog(environment.get("CATALOG_PATH"), config["catalog_sha256"])
    return config


# --- records ----------------------------------------------------------------------------------------------------------
def read(clients, table, pk, sk=None):
    key = {"PK": {"S": pk}, **({"SK": {"S": sk}} if sk else {})}
    item = clients["dynamodb"].get_item(TableName=table, Key=key, ConsistentRead=True).get("Item")
    return (json.loads(item["doc"]["S"]), int(item["version"]["N"])) if item else (None, 0)


def expected(version):
    """Condition for an item that was read as `version`; 0 means that it did not exist."""
    if not version:
        return {"ConditionExpression": "attribute_not_exists(PK)"}
    return {"ConditionExpression": "#v = :v", "ExpressionAttributeNames": {"#v": "version"}, "ExpressionAttributeValues": {":v": {"N": str(version)}}}


def put(table, pk, sk, document, version=0):
    item = {"PK": {"S": pk}, **({"SK": {"S": sk}} if sk else {}), "version": {"N": str(version + 1)},
            "doc": {"S": json.dumps(document, sort_keys=True, separators=(",", ":"))}}
    return {"Put": {"TableName": table, "Item": item, **expected(version)}}


def event(config, operation, state, moment, **facts):
    """One item per transition. The operation item changes, this one never does, so an incremental export keeps every step."""
    name = f"EVENT#{iso(moment)}#{operation['operation']}#{operation['attempt']}#{state}"
    return put(config["record_table"], "INC#" + operation["incident"], name, {"state": state, "fence": operation["fence"], **facts})


def commit(clients, rows):
    try:
        clients["dynamodb"].transact_write_items(TransactItems=rows)
    except Exception as error:
        need(code(error) != "TransactionCanceledException", "claimed_used_or_stopped_meanwhile")
        raise


# --- request, approval and policy ---------------------------------------------------------------------------------------
def people(clients, config, message):
    """Both records with their writers. The IAM policy binds the partition key to the user ID, so a name cannot be borrowed."""
    who = {role: USER.fullmatch(str(message.get(role))) for role in ("requester", "approver")}
    need(all(who.values()) and all(m[1] in config["approver_role_ids"] for m in who.values()), "unknown_person")
    need(who["requester"][2].casefold() != who["approver"][2].casefold(), "same_person")
    request, _ = read(clients, config["request_table"], "APPROVER#" + message["requester"], "REQUEST#" + str(message.get("operation")))
    given, _ = read(clients, config["request_table"], "APPROVER#" + message["approver"], "OP#" + str(message.get("operation")))
    need(request is not None and set(request) == REQUEST and request["id"] == message["operation"], "request_missing")
    need(given is not None and set(given) == APPROVAL and given["approver"] == message["approver"], "approval_missing")
    return request, given


def fits(config, request):
    """The runbook contract, after every field of the request was compared with it."""
    row = config["catalog"]["runbooks"].get(request["runbook"])
    need(row is not None and row["kind"] in limits.RUNS and type(request["attempt"]) is int and 1 <= request["attempt"] <= 9, "runbook")
    need(request["scope"] == config["scope"] and request["catalog_sha256"] == config["catalog_sha256"], "other_scope_or_catalog")
    need(re.fullmatch(r"[a-z0-9-]{8,64}", request["id"]) and re.fullmatch(r"[A-Za-z0-9-]{3,64}", request["incident"]) and request["incident"] != "POLICY", "identity")
    names, given = set(row["parameters"]), request["parameters"]
    need(re.fullmatch(row["target"], str(request["target"])) and names - set(row.get("optional", [])) <= set(given) <= names
         and all(re.fullmatch(row["parameters"][name], str(value)) for name, value in given.items()), "parameters")
    listed = config["targets"].get(request["runbook"], [])  # "*" only where the role itself limits the target by tag or by rule
    need(row["kind"] == "record" or request["target"] in listed or "*" in listed, "target_not_listed")
    return row


def valid(given, request, maximum, moment):
    start = limits.utc(given["issued_at"])
    need(given["digest"] == limits.digest(request), "another_request_was_approved")
    need(type(given["seconds"]) is int and 1 <= given["seconds"] <= maximum and start <= moment < start + timedelta(seconds=given["seconds"]), "approval_expired")
    need(str(given["reference"]).strip() != "" and limits.utc(request["requested_at"]) <= start, "approval_order")
    return start + timedelta(seconds=given["seconds"])


def baseline(clients, config):
    data = clients["appconfigdata"]
    session = data.start_configuration_session(ApplicationIdentifier=config["application"], EnvironmentIdentifier=config["environment_name"],
                                               ConfigurationProfileIdentifier=config["profile"])
    current = json.loads(data.get_latest_configuration(ConfigurationToken=session["InitialConfigurationToken"])["Configuration"].read())
    need(limits.baseline_errors(current, config["catalog"], config["decisions"]) == [], "policy_invalid")
    return current


def in_force(clients, config, base, runbook, moment):
    """(policy with a valid override, ignored overrides, rows for a baseline that was not seen before)."""
    state, version = read(clients, config["record_table"], "INC#POLICY", "EVENT#STATE")
    try:
        seen = limits.observe(state, limits.digest(base))
    except ValueError as error:
        raise Refused(str(error)) from error
    override, _ = read(clients, config["record_table"], "INC#POLICY", "OVERRIDE#" + runbook)
    result, ignored = limits.effective(base, [override] if override else [], config["catalog"], config["decisions"], moment)
    return result, ignored, [] if seen == state else [put(config["record_table"], "INC#POLICY", "EVENT#STATE", seen, version)]


# --- claim ------------------------------------------------------------------------------------------------------------
def record_rows(clients, config, request, base, moment):
    """Rows of the runbooks that only write a record."""
    given, table, incident = request["parameters"], config["record_table"], "INC#" + request["incident"]
    if request["runbook"] == "POLICY-OVERRIDE":
        change = {**({"enabled": given["enabled"] == "true"} if "enabled" in given else {}), **({"max_items": int(given["max_items"])} if "max_items" in given else {})}
        override = {"runbook": request["target"], "change": change, "base_sha256": given["base_sha256"], "expires_at": given["expires_at"], "operation": request["id"]}
        errors = limits.override_errors(override, limits.digest(base), config["catalog"], config["decisions"], moment)
        need(not errors, "override:" + ",".join(errors))
        _, version = read(clients, table, "INC#POLICY", "OVERRIDE#" + request["target"])
        return [put(table, "INC#POLICY", "OVERRIDE#" + request["target"], override, version)]
    if request["runbook"] == "RUNTIME-EXCEPTION":
        need(moment < limits.utc(given["expires_at"]) <= moment + timedelta(days=config["catalog"]["limits"]["exception_days"]), "exception_time")
        return [put(table, incident, "EXCEPTION#" + request["id"], {"scope": request["target"], "reason": request["reason"], "expires_at": given["expires_at"]})]
    need(request["runbook"] == "RECONCILE", "record_without_code")
    key = f"EXEC#{request['target']}#{given['attempt']}"
    old, version = read(clients, table, incident, key)
    need(old is not None and old["state"] in OPEN and (old["state"] == "RECONCILE" or limits.utc(old["answer"]["give_up_at"]) < moment), "nothing_to_reconcile")
    lock, held = read(clients, config["lock_table"], "LEASE#" + old["lease"])
    need(lock is not None and lock["fence"] == old["answer"]["fence"], "lock_changed")
    state = "VERIFIED" if given["outcome"] == "SUCCEEDED" else "FAILED"
    return [put(table, incident, key, {**old, "state": state, "settled_by": request["id"], "settled_at": iso(moment), "evidence_sha256": given["evidence_sha256"]}, version),
            event(config, old["answer"], state, moment, settled_by=request["id"]),
            put(config["lock_table"], "LEASE#" + old["lease"], None, {**lock, "held": False}, held)]


def claim(clients, config, message, moment):
    request, given = people(clients, config, message)
    incident, name = "INC#" + str(request["incident"]), f"{request['id']}#{request['attempt']}"
    earlier, _ = read(clients, config["record_table"], incident, "EXEC#" + name)
    if earlier and earlier["workflow"] == message["workflow"] and earlier["state"] == "CLAIMED":
        return earlier["answer"]  # the first answer was lost on its way to the workflow

    row, base = fits(config, request), baseline(clients, config)
    need(request["policy_sha256"] == limits.digest(base), "other_policy")
    control, control_version = read(clients, config["request_table"], "CONTROL", "operations")
    need(control is not None and control.get("mode") == "run", "stopped")
    current, ignored, extra, record = base, [], [], row["kind"] == "record"
    if not record:
        current, ignored, extra = in_force(clients, config, base, request["runbook"], moment)
        allowed = current["runbooks"].get(request["runbook"], {})
        need(allowed.get("enabled") is True and row["level"] <= current["max_level"], "runbook_disabled")
        need("max_items" not in row or int(request["parameters"]["max_items"]) <= allowed["max_items"], "too_many_items")
    until = valid(given, request, current["approval_seconds"], moment)
    circuit, _ = read(clients, config["lock_table"], "CIRCUIT#" + request["runbook"])
    recent = [t for t in (circuit or {}).get("failures", []) if limits.utc(t) > moment - timedelta(seconds=current["circuit"]["window_seconds"])]
    need(len(recent) < current["circuit"]["failures"], "circuit_open")
    lease = row.get("lease", request["runbook"]) + "/" + request["target"]
    lock, lock_version = read(clients, config["lock_table"], "LEASE#" + lease)
    need(lock is None or not lock["held"], "target_locked")

    answer = {"operation": request["id"], "attempt": request["attempt"], "incident": request["incident"], "runbook": request["runbook"], "kind": row["kind"],
              "target": request["target"], "parameters": request["parameters"], "fence": (lock["fence"] if lock else 0) + 1, "claimed_at": iso(moment),
              "start_before": iso(until), "give_up_at": iso(until + timedelta(minutes=row["minutes"]))}
    if row["kind"] == "ssm":
        document = config["documents"][request["runbook"]]
        answer.update(document=document["name"], version=document["version"], token=str(uuid.uuid5(uuid.NAMESPACE_URL, given["digest"])),
                      input={document["target_parameter"]: [request["target"]], **{key: [value] for key, value in request["parameters"].items()}})
    if row["kind"] == "function":
        answer["duty"] = row["duty"]
    execution = {"state": "VERIFIED" if record else "CLAIMED", "workflow": message["workflow"], "answer": answer, "lease": lease, "request_sha256": given["digest"],
                 "policy_sha256": limits.digest(current), "ignored_overrides": ignored, "requester": message["requester"], "approver": given["approver"]}
    commit(clients, [
        put(config["lock_table"], "CONSUMED#" + name, None, {"digest": given["digest"], "at": iso(moment)}),
        put(config["lock_table"], "LEASE#" + lease, None, {"operation": request["id"], "fence": answer["fence"], "held": not record}, lock_version),
        {"ConditionCheck": {"TableName": config["request_table"], "Key": {"PK": {"S": "CONTROL"}, "SK": {"S": "operations"}}, **expected(control_version)}},
        put(config["record_table"], incident, "EXEC#" + name, execution),
        put(config["record_table"], incident, "APPROVAL#" + name, {**given, "requester": message["requester"], "consumed_at": iso(moment)}),
        event(config, answer, execution["state"], moment, policy_sha256=execution["policy_sha256"]),
        *extra, *(record_rows(clients, config, request, base, moment) if record else []),
    ])
    return answer


# --- later notes ------------------------------------------------------------------------------------------------------
def own(clients, config, operation, states):
    key = f"EXEC#{operation['operation']}#{operation['attempt']}"
    row, version = read(clients, config["record_table"], "INC#" + operation["incident"], key)
    need(row is not None and row["answer"]["fence"] == operation["fence"] and row["state"] in states, "stale_fence_or_state")
    return key, row, version


def claimed(clients, config, operation, moment):
    """For a function that acts: the record of its claim, while the approval is still valid. A function never trusts its input alone."""
    _, row, _ = own(clients, config, operation, ("CLAIMED",))
    need(row["answer"] == operation, "stale_fence_or_state")
    need(moment < limits.utc(operation["start_before"]), "approval_expired")
    return row


def started(clients, config, message, moment):
    operation = message["operation"]
    key, row, version = own(clients, config, operation, ("CLAIMED",))
    commit(clients, [put(config["record_table"], "INC#" + operation["incident"], key, {**row, "state": "EXECUTING", "execution": message["execution"], "started_at": iso(moment)}, version),
                     event(config, operation, "EXECUTING", moment, execution=message["execution"])])
    return {"status": "EXECUTING"}


def settle(clients, config, message, moment):
    """VERIFIED needs the pointer to the evidence of the independent check. An unclear result keeps the target locked."""
    operation, result, evidence = message["operation"], message["result"], message.get("evidence")
    need(result in ("VERIFIED", "FAILED", "RECONCILE") and (result != "VERIFIED" or set(evidence or {}) == {"bucket", "key", "version", "sha256"}), "result")
    key, row, version = own(clients, config, operation, ("CLAIMED", "EXECUTING"))
    rows = [put(config["record_table"], "INC#" + operation["incident"], key,
                {**row, "state": result, "evidence": evidence, "reason": str(message.get("reason"))[:300], "finished_at": iso(moment)}, version),
            event(config, operation, result, moment, evidence=evidence)]
    if result != "RECONCILE":
        lock, held = read(clients, config["lock_table"], "LEASE#" + row["lease"])
        need(lock is not None and lock["fence"] == operation["fence"], "stale_fence_or_state")
        rows.append(put(config["lock_table"], "LEASE#" + row["lease"], None, {**lock, "held": False}, held))
    if result != "VERIFIED":
        circuit, seen = read(clients, config["lock_table"], "CIRCUIT#" + operation["runbook"])
        rows.append(put(config["lock_table"], "CIRCUIT#" + operation["runbook"], None, {"failures": [*(circuit or {}).get("failures", []), iso(moment)][-10:]}, seen))
    commit(clients, rows)
    note = {name: operation[name] for name in ("operation", "attempt", "incident", "runbook", "target")} | {"result": result}
    try:
        clients["sns"].publish(TopicArn=config["topic"], Subject="Operation " + result, Message=json.dumps(note, sort_keys=True))
    except Exception:  # noqa: BLE001 - the result is recorded; the workflow ends as failed and its alarm reports it
        return {"status": "NOTIFICATION_FAILED"}
    return {"status": result}


class Clients(dict):
    """SDK clients on first use. A name is a service or service:region."""

    def __missing__(self, name):
        import boto3  # noqa: PLC0415 - tests pass their own clients
        service, _, region = name.partition(":")
        self[name] = boto3.client(service, **({"region_name": region} if region else {}))
        return self[name]


CLIENTS = Clients()
STEPS = {"claim": claim, "started": started, "settle": settle}


def handler(event, context):
    need(event.get("step") in STEPS, "step")
    return STEPS[event["step"]](CLIENTS, load(), event, datetime.now(timezone.utc))
