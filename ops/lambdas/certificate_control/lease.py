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
    state, head, sender = read(db, ("STATE_TABLE", target), ("LEDGER_TABLE", head_key), ("SENDER_TABLE", sender_key))
    check(proof == candidate(state, head, sender, lane, key, proof["start"], proof["nonce"]))
    check(proof["start"] <= time.time() < proof["until"] and state["until_epoch"] < proof["until"])
    mark = {"s": proof["seq"], "id": proof["message_id"], "p": proof["pulse"]}
    db.transact_write_items(TransactItems=[
        change("SENDER_TABLE", sender_key, "seq = :s AND message_id = :id AND issued = :p", mark),
        change("LEDGER_TABLE", head_key, "seq = :s AND applied = :s AND message_id = :id AND pulse = :p", mark),
        change("STATE_TABLE", target, "generation = :g AND received = :s AND applied = :s AND stopped = :no "
               "AND pending = :no AND slots = :set AND until_epoch < :end",
               {"s": proof["seq"], "g": proof["generation"], "no": False, "set": state["slots"],
                "end": proof["until"], "proof": proof, "sig": event["signature"]},
               "SET proof = :proof, signature = :sig, until_epoch = :end")])
    return {"generation": proof["generation"], "seq": proof["seq"]}
