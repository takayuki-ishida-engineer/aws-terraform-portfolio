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
    check(row["result_code"] == "accepted" and re.fullmatch("[0-9a-f]{64}", leaf))
    check(all(type(n) is int and n > 0 for n in (seq, gen, req["t0"])))
    marker = "retired#" + target + "#" + leaf
    prior, = read(db, ("LEDGER_TABLE", marker))
    # First retirement and a later, independently accepted request have distinct receipts.
    # Never recreate, replace or retime a retirement. No counters advance on a contradiction.
    guard = "received = :s AND applied = :prev AND generation = :g AND pending = :yes"
    update = "SET generation = :next, applied = :s, pending = :no"
    values = {"g": gen, "next": gen + 1, "prev": seq - 1, "s": seq}
    state_values = dict(values, yes=True, no=False, maptype="M")
    guard += " AND attribute_type(slots, :maptype)"
    if prior is None:
        first_seq, first_t0 = seq, req["t0"]
        retirement = append("LEDGER_TABLE", {"pk": marker, "seq": seq, "t0": first_t0})
        update += " REMOVE slots.#leaf"
    else:
        check(set(prior) == {"pk", "seq", "t0"} and prior["pk"] == marker)
        first_seq, first_t0 = prior["seq"], prior["t0"]
        check(type(first_seq) is int and 0 < first_seq < seq)
        check(type(first_t0) is int and 0 < first_t0 <= req["t0"])
        guard += " AND attribute_not_exists(slots.#leaf)"
        retirement = change("LEDGER_TABLE", marker, "seq = :first AND t0 = :original",
                            {"first": first_seq, "original": first_t0})
    action = change("STATE_TABLE", target, guard, state_values, update)
    action["Update"]["ExpressionAttributeNames"]["#leaf"] = leaf
    db.transact_write_items(TransactItems=[
        action,
        change("LEDGER_TABLE", "head#" + target, "seq = :s AND applied = :prev AND generation = :g",
               dict(values, zero=0), "SET applied = :s, generation = :next, pulse = :zero"),
        change("LEDGER_TABLE", receipt, "result_code = :accepted AND request_record = :request",
               {"accepted": "accepted", "request": req, "done": "applied", "now": int(time.time()),
                "first": first_seq, "original": first_t0},
               "SET result_code = :done, completed_at = :now, retired_seq = :first, retired_t0 = :original"),
        retirement])
    return {"status": "applied", "seq": seq}
