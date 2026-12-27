"""Proof installer. Sign, invoke and role delegation are outside its authority."""
import base64
import os
import time

from intake import ALG, change, check, clients, encode, read
from issuer import candidate


def handler(event, context):
    db, kms = clients()
    target, key, lane = os.environ["TARGET"], os.environ["PROOF_KEY"], os.environ["LANE"]
    proof = event["proof"]
    valid = kms.verify(KeyId=key, Message=encode(proof), Signature=base64.b64decode(event["signature"], validate=True),
                       MessageType="RAW", SigningAlgorithm=ALG)
    check(valid["KeyId"] == key and valid["SignatureValid"] is True and valid["SigningAlgorithm"] == ALG)
    head_key, sender_key = "head#" + target, "sender#" + target
    proof_key = "proof#" + target
    state, head, sender, current = read(db, ("STATE_TABLE", target), ("LEDGER_TABLE", head_key),
                                       ("SENDER_TABLE", sender_key), ("STATE_TABLE", proof_key))
    check(state["pk"] == target and proof == candidate(state, head, sender, lane, key, proof["start"], proof["nonce"]))
    check(proof["start"] <= time.time() < proof["until"])
    if current is not None:
        check(current["pk"] == proof_key and type(current["until_epoch"]) is int
              and current["until_epoch"] < proof["until"])
    mark = {"s": proof["seq"], "id": proof["message_id"], "p": proof["pulse"]}
    # Recheck the protected item with read authority. Only the distinct proof key is writable.
    db.transact_write_items(TransactItems=[
        change("SENDER_TABLE", sender_key, "seq = :s AND message_id = :id AND issued = :p", mark),
        change("LEDGER_TABLE", head_key,
               "seq = :s AND applied = :s AND message_id = :id AND pulse = :p AND generation = :g",
               dict(mark, g=proof["generation"])),
        change("STATE_TABLE", target, "generation = :g AND received = :s AND applied = :s AND stopped = :no "
               "AND pending = :no AND slots = :set",
               {"s": proof["seq"], "g": proof["generation"], "no": False, "set": state["slots"]}),
        change("STATE_TABLE", proof_key, "attribute_not_exists(pk) OR until_epoch < :end",
               {"end": proof["until"], "proof": proof, "sig": event["signature"]},
               "SET proof = :proof, signature = :sig, until_epoch = :end")])
    return {"generation": proof["generation"], "seq": proof["seq"]}
