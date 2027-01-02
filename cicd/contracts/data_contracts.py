"""Rules between the data services (infra/catalog/data-contracts.json) as small checks. Text and values only, no service call.

Each function takes a readback or a planned value and raises Refused with a reason. A rule whose fact is not confirmed (null in
the catalog) refuses as well: an unknown is never a yes.
"""
import json
from pathlib import Path
import re

CATALOG = Path(__file__).resolve().parents[2] / "infra/catalog/data-contracts.json"


class Refused(Exception):
    pass


def need(condition, reason):
    if not condition:
        raise Refused(reason)


def catalog(path=CATALOG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def version(text):
    need(isinstance(text, str) and re.fullmatch(r"[0-9]+(\.[0-9]+){1,2}(\.kraft|\.x\.kraft|\.x)?", text), "VERSION_FORM")
    return tuple(int(part) for part in re.findall(r"[0-9]+", text))


# --- Zones --------------------------------------------------------------------------------------------------------------
def zones(rules, service, zone_ids):
    """All or nothing: the caller gets the same zones back or an error."""
    confirmed = rules["zones"]["confirmed"].get(service)
    need(confirmed, f"ZONES_NOT_CONFIRMED:{service}")
    need(len(set(zone_ids)) == len(zone_ids) >= 2, "ZONES_REPEAT_OR_TOO_FEW")
    need(set(zone_ids) <= set(confirmed), "ZONE_NOT_SUPPORTED:" + ",".join(sorted(set(zone_ids) - set(confirmed))))
    return list(zone_ids)


# --- MSK and Firehose ---------------------------------------------------------------------------------------------------
def firehose_source(rules, cluster):
    rule = rules["firehose_from_msk"]
    need(version(cluster["kafka_version"]) >= version(rule["minimum_kafka_version"]), "BROKER_VERSION")
    need(cluster["instance_type"] not in rule["refused_instance_types"], "BROKER_INSTANCE")
    need(cluster["state"] == "ACTIVE" and cluster["authentication"] == [rule["client_authentication"]] and cluster["private_connectivity"] is True, "CLUSTER_NOT_READY")


def cluster_policy(rules, document, account_id, cluster_arn):
    """Exactly one statement: the Firehose service, one action, this cluster, this account."""
    rule, rows = rules["firehose_from_msk"]["cluster_policy"], document["Statement"]
    need(rows == [{"Effect": "Allow", "Principal": {"Service": rule["principal"]}, "Action": rule["action"], "Resource": cluster_arn,
                   "Condition": {"StringEquals": {rule["condition"]: account_id}}}], "CLUSTER_POLICY")


def stream_change(rules, old, new):
    """What a changed stream needs. A topic is part of the identity of a stream."""
    if (old["topic"], old["cluster_arn"]) != (new["topic"], new["cluster_arn"]):
        return rules["firehose_from_msk"]["topic_change"]
    return "UPDATE" if old != new else "NO_OP"


# --- Flink --------------------------------------------------------------------------------------------------------------
def flink_start(rules, request):
    """Start settings of one application version. State is never thrown away without a decision."""
    rule = rules["flink"]
    kind, restore = request["kind"], request["restore_type"]
    need(rule["restore_types"].get(kind) == restore, "RESTORE_TYPE")
    need((kind == "first_start") == (request["snapshots"] == 0), "SNAPSHOT_HISTORY")
    need(kind != "roll_back" or re.fullmatch(r"[A-Za-z0-9_.-]{1,256}", request.get("snapshot_name") or ""), "SNAPSHOT_NAME")
    need(request["allow_non_restored_state"] is False or re.fullmatch(r"OD-[A-Z0-9-]{3,40}", request.get("decision") or ""), "STATE_LOSS_WITHOUT_DECISION")
    return {"ApplicationRestoreConfiguration": {"ApplicationRestoreType": restore, **({"SnapshotName": request["snapshot_name"]} if kind == "roll_back" else {})},
            "FlinkRunConfiguration": {"AllowNonRestoredState": request["allow_non_restored_state"]}}


def without_duplicates(rules, rows):
    """What every reader of the sink does: the first row per event ID stays, a second one with other content is an error."""
    key, seen = rules["flink"]["duplicate_key"], {}
    for row in rows:
        need(isinstance(row.get(key), str) and row[key], "EVENT_ID_MISSING")
        need(seen.setdefault(row[key], row) == row, "EVENT_ID_WITH_OTHER_CONTENT")
    return list(seen.values())


# --- Schemas ------------------------------------------------------------------------------------------------------------
WIDER = {("int", "long"), ("int", "float"), ("int", "double"), ("long", "float"), ("long", "double"), ("float", "double"), ("string", "bytes"), ("bytes", "string")}


def fields(schema):
    need(isinstance(schema, dict) and schema.get("type") == "record" and isinstance(schema.get("fields"), list) and schema["fields"], "SCHEMA_MALFORMED")
    rows = {}
    for row in schema["fields"]:
        need(isinstance(row, dict) and isinstance(row.get("name"), str) and "type" in row and row["name"] not in rows, "SCHEMA_MALFORMED")
        rows[row["name"]] = row
    return rows


def reads(reader, writer):
    """Whether a program with `reader` understands data written with `writer` (flat Avro records)."""
    new, old = fields(reader), fields(writer)
    for name, row in new.items():
        if name not in old:
            need("default" in row, f"FIELD_WITHOUT_DEFAULT:{name}")
        else:
            wanted, given = [t if isinstance(t, list) else [t] for t in (row["type"], old[name]["type"])]
            need(all(isinstance(g, str) and any(g == w or (g, w) in WIDER for w in wanted if isinstance(w, str)) or g in wanted for g in given), f"TYPE_CHANGED:{name}")


def schema_change(mode, old, new):
    base = mode.removesuffix("_ALL")
    need(base in ("BACKWARD", "FORWARD", "FULL"), "COMPATIBILITY_MODE")
    if base in ("BACKWARD", "FULL"):
        reads(new, old)
    if base in ("FORWARD", "FULL"):
        reads(old, new)


def record(rules, topic_format, consumer, payload):
    """One raw record against the format of its topic. The registry format starts with a version byte 3 and the schema version ID."""
    need(consumer in rules["schemas"]["consumers"].get(topic_format, ()), f"CONSUMER_CANNOT_DECODE:{consumer}")
    if topic_format == "registry":
        need(len(payload) > rules["schemas"]["wire_header_bytes"] and payload[0] == 3 and payload[1] in (0, 5), "REGISTRY_HEADER")
        return payload[2:18].hex()
    try:
        value = json.loads(payload)
    except ValueError:
        raise Refused("PAYLOAD_NOT_JSON") from None
    need(isinstance(value, dict), "PAYLOAD_NOT_JSON")
    return value


def listed(value):
    """An IAM element as a list. A statement without it (NotAction, NotResource) is not one that these rules can read."""
    values = [value] if isinstance(value, str) else value
    need(isinstance(values, list) and values and all(isinstance(item, str) and item for item in values), "STATEMENT_FORM")
    return values


def covers(pattern, text):
    """IAM wildcards: * for any text, ? for one character."""
    return re.fullmatch(re.escape(pattern).replace(r"\*", ".*").replace(r"\?", "."), text, re.S) is not None


def stream_role(statements):
    """No transaction right, no wildcard and no write to the registry in a consumer role."""
    for row in statements:
        for action in map(str.lower, listed(row.get("Action"))):
            need("*" not in action and "?" not in action and "transactionalid" not in action, "TRANSACTION_OR_WILDCARD_RIGHT")
            need(not re.match(r"glue:(register|put|update|delete|create)", action), "REGISTRY_WRITE_RIGHT")


# --- EMR Serverless, Redshift Serverless, OpenSearch, MWAA --------------------------------------------------------------
def spark_application(rules, application):
    rule = rules["emr_serverless"]
    need(application["releaseLabel"] == rule["release_label"], "RELEASE_LABEL")
    need(not application.get("imageConfiguration"), "CUSTOM_IMAGE")
    need(application["autoStartConfiguration"]["enabled"] is False and application["autoStopConfiguration"]["enabled"] is True and application.get("maximumCapacity"), "CAPACITY_OR_STOP")
    need(application.get("networkConfiguration", {}).get("subnetIds"), "PRIVATE_NETWORK")


def warehouse_caller(rules, statements, region, keys):
    """The role that creates or changes the namespace: exact key rights through the service, grants only for AWS resources."""
    rule = rules["redshift_serverless"]
    wanted = {action.lower() for action in rule["caller_actions"]}
    for part in ("namespace_key", "admin_secret_key"):
        key, via, granted = keys[rule[part]["domain"]], f"{rule[part]['service']}.{region}.amazonaws.com", set()
        for row in statements:
            actions, resources = {action.lower() for action in listed(row.get("Action"))}, listed(row.get("Resource"))
            rights = {action for action in actions if action.startswith("kms:") or any(covers(action, one) for one in wanted)}
            if not rights or not any(covers(resource, key) for resource in resources):
                continue
            if row.get("Effect") == "Deny":
                need(not any(covers(action, one) for action in rights for one in wanted), f"CALLER_ACTIONS:{part}")
                continue
            need(row.get("Effect") == "Allow" and rights <= wanted, f"CALLER_ACTIONS:{part}")
            need(set(resources) <= set(keys.values()), f"CALLER_RESOURCE:{part}")
            condition = row.get("Condition", {})
            need(rights == {"kms:describekey"} or condition.get("StringEquals", {}).get("kms:ViaService") == via, f"CALLER_SERVICE:{part}")
            need("kms:creategrant" not in rights or condition.get("Bool", {}).get("kms:GrantIsForAWSResource") == "true", f"CALLER_GRANT:{part}")
            granted |= rights
        need(granted == wanted, f"CALLER_ACTIONS:{part}")


def search_restore(request, existing_indexes):
    """A restore writes beside, never over."""
    names = {re.sub(request["rename_pattern"], request["rename_replacement"], name) for name in request["indexes"]}
    need(request["indexes"] and not any("*" in name or name.startswith(".") for name in request["indexes"]), "RESTORE_SELECTION")
    need(len(names) == len(request["indexes"]) and not names & set(existing_indexes), "RESTORE_OVER_EXISTING")
    need(request.get("include_global_state") is False and request.get("include_aliases") is False, "RESTORE_GLOBAL_STATE")
    return sorted(names)


def workflow_network(rules, endpoints, jobs):
    wanted = set(rules["mwaa"]["required_endpoints"]).union(*(rules["mwaa"]["job_endpoints"][job] for job in jobs))
    need(wanted <= set(endpoints), "ENDPOINT_MISSING:" + ",".join(sorted(wanted - set(endpoints))))
    need(rules["mwaa"]["constraints"] is not None, "AIRFLOW_CONSTRAINTS_NOT_CONFIRMED")
