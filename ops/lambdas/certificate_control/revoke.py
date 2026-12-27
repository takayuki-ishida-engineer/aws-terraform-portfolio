"""Complete the accepted request and quarantine its digest atomically."""
import os
import re
import time

from intake import append, change, check, clients, read


def handler(event, context):
    db, _ = clients()
    target, ident = os.environ["TARGET"], event["id"]
    check(re.fullmatch("[0-9a-f]{32}", ident))
    receipt = "request#" + target + "#" + ident
    row, = read(db, ("LEDGER_TABLE", receipt))
    req = row["request_record"]
    check(req["target"] == target and req["id"] == ident)
    if row["result_code"] == "applied":
        return {"status": "applied", "seq": req["seq"]}
    seq, gen, leaf = req["seq"], req["generation"], req["leaf"]
    values = {"g": gen, "next": gen + 1, "prev": seq - 1, "s": seq}
    action = change("STATE_TABLE", target, "received = :s AND applied = :prev AND generation = :g AND pending = :yes",
                    dict(values, yes=True, no=False, zero=0),
                    "SET generation = :next, applied = :s, pending = :no, until_epoch = :zero "
                    "REMOVE slots.#leaf, proof, signature")
    action["Update"]["ExpressionAttributeNames"]["#leaf"] = leaf
    db.transact_write_items(TransactItems=[
        action,
        change("LEDGER_TABLE", "head#" + target, "seq = :s AND applied = :prev AND generation = :g",
               dict(values, zero=0), "SET applied = :s, generation = :next, pulse = :zero"),
        change("LEDGER_TABLE", receipt, "result_code = :accepted AND request_record = :request",
               {"accepted": "accepted", "request": req, "done": "applied", "now": int(time.time())},
               "SET result_code = :done, completed_at = :now"),
        append("LEDGER_TABLE", {"pk": "retired#" + target + "#" + leaf, "seq": seq, "t0": req["t0"]})])
    return {"status": "applied", "seq": seq}
