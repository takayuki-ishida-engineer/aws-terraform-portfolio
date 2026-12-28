"""Read one origin control snapshot. Proof verification belongs to the authorizer."""
import re


def require(condition):
    if not condition:
        raise ValueError("origin_admission_unconfirmed")


def field(item, key, tag):
    value = item[key]
    require(type(value) is dict and set(value) == {tag})
    raw = value[tag]
    require(type(raw) is {"M": dict, "S": str, "BOOL": bool, "N": str}[tag])
    if tag == "N":
        require(re.fullmatch("0|[1-9][0-9]*", raw))
        return int(raw)
    return raw


def read(clients, config, digest):
    target = config["origin_target"]
    require(len(target) <= 253 and "." in target and all(
        re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in target.split(".")))
    require(re.fullmatch("[0-9a-f]{64}", digest))
    prefix = config["project"]
    require(type(prefix) is str and prefix)
    base = prefix + "-prod-ddb-origin-"
    head_key, marker = "head#" + target, "retired#" + target + "#" + digest
    keys = [("state", target), ("ledger", head_key), ("ledger", marker)]
    rows = clients["dynamodb"].transact_get_items(TransactItems=[
        {"Get": {"TableName": base + table, "Key": {"pk": {"S": key}}}} for table, key in keys
    ])["Responses"]
    require(type(rows) is list and len(rows) == 3 and all(type(row) is dict for row in rows))
    state, head = rows[0]["Item"], rows[1]["Item"]
    require(field(state, "pk", "S") == target and field(head, "pk", "S") == head_key)
    require(not {"proof", "signature", "until_epoch"}.intersection(state))
    generation = field(state, "generation", "N")
    received, applied = field(state, "received", "N"), field(state, "applied", "N")
    require(field(head, "seq", "N") == received and field(head, "applied", "N") == applied)
    slots = field(state, "slots", "M")
    require(0 < len(slots) <= 2)
    active = set()
    for leaf in slots:
        require(re.fullmatch("[0-9a-f]{64}", leaf))
        slot = field(slots, leaf, "M")
        require(0 < field(slot, "issued_generation", "N") <= generation and field(slot, "until", "N") > 0)
        require(re.fullmatch("[0-9a-f]{64}", field(slot, "ca", "S")))
        require(re.fullmatch("[1-9a-f][0-9a-f]*", field(slot, "serial", "S")))
        status = field(slot, "status", "S")
        require(status)
        if status == "approved":
            active.add(leaf)
    retired = set()
    if rows[2] != {}:
        item = rows[2]["Item"]
        require(set(item) == {"pk", "seq", "t0"} and field(item, "pk", "S") == marker)
        require(0 < field(item, "seq", "N") <= applied and field(item, "t0", "N") > 0)
        retired.add(digest)
    return {"stopped": field(state, "stopped", "BOOL"), "pending": field(state, "pending", "BOOL"),
            "generation": generation, "observed_generation": field(head, "generation", "N"),
            "received": received, "applied": applied, "active": active, "retired": retired}


def admitted(state, digest):
    return (state["stopped"] is False and state["pending"] is False
            and state["generation"] == state["observed_generation"] > 0
            and state["received"] == state["applied"]
            and digest in state["active"] and digest not in state["retired"])
