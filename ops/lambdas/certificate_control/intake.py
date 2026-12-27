"""Origin ledger. Each request and heartbeat arrives from the independent sender."""
import base64
import hashlib
import json
import os
import re
import time

ALG = "RSASSA_PSS_SHA_256"


def check(ok):
    if not ok:
        raise ValueError("origin_control_refused")


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def clients():
    import boto3
    return (boto3.client("dynamodb", region_name=os.environ["AWS_REGION"]), boto3.client("kms", region_name=os.environ["AWS_REGION"]))


def attrs(row):
    from boto3.dynamodb.types import TypeSerializer
    return {k: TypeSerializer().serialize(v) for k, v in row.items()}


def decode(row):
    from boto3.dynamodb.types import TypeDeserializer
    def integer(value):
        check(value == int(value))
        return int(value)
    return json.loads(json.dumps({k: TypeDeserializer().deserialize(v) for k, v in row.items()}, default=integer))


def read(db, *pairs):
    replies = db.transact_get_items(TransactItems=[
        {"Get": {"TableName": os.environ[table], "Key": attrs({"pk": key})}} for table, key in pairs])
    check(len(replies["Responses"]) == len(pairs))
    return [decode(r["Item"]) if "Item" in r else None for r in replies["Responses"]]


def change(table, key, condition, values, update=None):
    body = {"TableName": os.environ[table], "Key": attrs({"pk": key}), "ConditionExpression": condition,
            "ExpressionAttributeValues": attrs({":" + name: v for name, v in values.items()})}
    # Alias attribute names even when an input name is an expression keyword.
    names = {}
    def alias(match):
        token = match[0]
        if token in {"AND", "OR", "SET", "REMOVE", "attribute_not_exists", "attribute_type"}:
            return token
        names["#a_" + token] = token
        return "#a_" + token
    pattern = r"(?<![:#a-zA-Z0-9_])[A-Za-z_][A-Za-z_0-9]*"
    body["ConditionExpression"] = re.sub(pattern, alias, condition)
    body["ExpressionAttributeNames"] = names
    if update:
        update = re.sub(pattern, alias, update)
        return {"Update": dict(body, UpdateExpression=update)}
    return {"ConditionCheck": body}


def append(table, row):
    return {"Put": {"TableName": os.environ[table], "Item": attrs(row), "ConditionExpression": "attribute_not_exists(pk)"}}


def check_stamp(message, target, now):
    check(message["target"] == target and message["environment"] == "prod")
    check(type(message["seq"]) is int and message["seq"] >= 0)
    check(type(message["issued"]) is int and message["issued"] <= now <= message["issued"] + 10)
    check(type(message["generation"]) is int and message["generation"] > 0)
    check(re.fullmatch("[a-f0-9]{32}", message["id"]))
    if message["kind"] == "revoke":
        check(re.fullmatch("[a-f0-9]{64}", message["leaf"]))
        check(type(message["t0"]) is int and 0 < message["t0"] <= message["issued"] and message["seq"] > 0)
    else:
        check(message["kind"] == "heartbeat")


def handler(event, context):
    db, kms = clients()
    target, msg = os.environ["TARGET"], event["message"]
    key = os.environ["SENDER_KEY"]
    checked = kms.verify(KeyId=key, Message=encode(msg), MessageType="RAW", SigningAlgorithm=ALG,
                         Signature=base64.b64decode(event["signature"], validate=True))
    check(checked["SignatureValid"] is True and checked["KeyId"] == key)
    check_stamp(msg, target, time.time())
    check(checked["SigningAlgorithm"] == ALG)
    counter, generation = msg["seq"], msg["generation"]
    head, receipt, sender = "head#" + target, "request#" + target + "#" + msg["id"], "sender#" + target
    if msg["kind"] == "heartbeat":
        # A delayed heartbeat cannot restart the clock. The origin of time is the sender.
        db.transact_write_items(TransactItems=[
            change("SENDER_TABLE", sender, "seq = :seq AND issued = :issued AND message_id = :id",
                   {"seq": counter, "issued": msg["issued"], "id": msg["id"]}),
            change("LEDGER_TABLE", head, "seq = :seq AND applied = :seq AND generation = :gen AND pulse < :at",
                   {"seq": counter, "gen": generation, "at": msg["issued"], "id": msg["id"]},
                   "SET pulse = :at, message_id = :id")])
        return {"status": "observed", "seq": counter}
    stable = {k: msg[k] for k in ("id", "target", "generation", "leaf", "seq", "t0")}
    row, = read(db, ("LEDGER_TABLE", receipt))
    if row is not None:
        check(row["request_record"] == stable)
        return {"status": row["result_code"], "seq": counter}
    values = {"prev": counter - 1, "seq": counter, "gen": generation}
    db.transact_write_items(TransactItems=[
        change("SENDER_TABLE", sender, "seq = :seq AND request_hash = :hash", {"seq": counter, "hash": digest(stable)}),
        append("LEDGER_TABLE", {"pk": receipt, "request_record": stable, "result_code": "accepted"}),
        change("LEDGER_TABLE", head, "seq = :prev AND applied = :prev AND generation = :gen", values, "SET seq = :seq"),
        change("STATE_TABLE", target, "received = :prev AND applied = :prev AND generation = :gen",
               dict(values, yes=True), "SET received = :seq, pending = :yes"),
        # Only the separate proof can be removed. Registration and stop data live on target.
        {"Delete": {"TableName": os.environ["STATE_TABLE"], "Key": attrs({"pk": "proof#" + target})}}])
    return {"status": "accepted", "seq": counter}
