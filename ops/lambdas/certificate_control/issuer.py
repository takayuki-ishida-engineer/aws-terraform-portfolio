"""One of two isolated proof issuers. No write authority."""
import base64
import os
import secrets
import time

from intake import ALG, check, clients, digest, encode, read


def candidate(state, head, sender, lane, key, at, nonce):
    check(lane in ("A", "B") and state["stopped"] is False and state["pending"] is False)
    check(0 < len(state["slots"]) <= 2 and state["generation"] == head["generation"] > 0)
    check(state["received"] == state["applied"] == head["seq"] == head["applied"] == sender["seq"])
    check(head["message_id"] == sender["message_id"] and head["pulse"] == sender["issued"])
    check(0 <= at - head["pulse"] <= 10)
    return {"schema": "origin-proof-v1", "env": "prod", "target": state["pk"], "lane": lane, "key": key,
            "generation": state["generation"], "seq": head["seq"], "slots": digest(state["slots"]),
            "stopped": False, "nonce": nonce, "start": at, "until": min(at, head["pulse"]) + 45,
            "pulse": head["pulse"], "message_id": head["message_id"], "alg": ALG}


def handler(event, context):
    db, kms = clients()
    target, key = os.environ["TARGET"], os.environ["PROOF_KEY"]
    at = int(time.time())
    state, head, sender = read(db, ("STATE_TABLE", target), ("LEDGER_TABLE", "head#" + target),
                               ("SENDER_TABLE", "sender#" + target))
    proof = candidate(state, head, sender, os.environ["LANE"], key, at, secrets.token_hex(16))
    result = kms.sign(KeyId=key, Message=encode(proof), MessageType="RAW", SigningAlgorithm=ALG)
    check(result["KeyId"] == key and result["SigningAlgorithm"] == ALG and at <= time.time() < proof["until"])
    return {"proof": proof, "signature": base64.b64encode(result["Signature"]).decode("ascii")}
