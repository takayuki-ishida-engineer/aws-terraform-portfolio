"""RB-07: send messages of one dead letter queue back to its source queue, inside an approved and claimed operation.

Order for every message: note SENDING, send the copy, note SENT, delete the original. A message is deleted only after the
send was acknowledged. When a send ends without a clear answer, the original stays, the note stays SENDING and the run
stops: a person compares both queues. Delivery is at least once, so consumers must recognize a repeated message.

A copy carries the attribute redriven-from. A dead letter that already has it came back a second time and stops the run.
"""
from datetime import datetime, timezone
import json
import os

import claim

MARK = "redriven-from"


class Unclear(Exception):
    """The effect of the last call is unknown."""


def note(clients, config, key, document, version):
    claim.commit(clients, [claim.put(config["lock_table"], key, None, document, version)])
    return version + 1


def run(clients, config, operation, clock):
    queue = config["queues"][operation["target"]]
    moment = clock()
    claim.claimed(clients, config, operation, moment)
    limit, key = int(operation["parameters"]["max_items"]), f"REDRIVE#{operation['operation']}#{operation['attempt']}"
    messages, stopped = {}, None
    version = note(clients, config, key, {"queue": operation["target"], "messages": messages}, 0)
    while len(messages) < limit and stopped is None:
        page = clients["sqs"].receive_message(QueueUrl=queue["dead_letter_url"], MaxNumberOfMessages=min(10, limit - len(messages)), WaitTimeSeconds=5, VisibilityTimeout=300,
                                              MessageAttributeNames=["All"], MessageSystemAttributeNames=["SentTimestamp", "MessageGroupId", "MessageDeduplicationId"]).get("Messages", [])
        if not page:
            break
        for message in page:
            name, attributes, system = message["MessageId"], message.get("MessageAttributes", {}), message.get("Attributes", {})
            if name in messages:
                continue
            if MARK in attributes or int(system["SentTimestamp"]) / 1000 > moment.timestamp():
                stopped = "returned_again" if MARK in attributes else "new_failures_during_the_run"
                break
            if len(attributes) >= 10:
                stopped = "no_room_for_the_mark"
                break
            messages[name] = "SENDING"
            version = note(clients, config, key, {"queue": operation["target"], "messages": messages}, version)
            order = {"MessageGroupId": system["MessageGroupId"], "MessageDeduplicationId": name} if "MessageGroupId" in system else {}
            try:
                clients["sqs"].send_message(QueueUrl=queue["source_url"], MessageBody=message["Body"], MessageAttributes={**attributes, MARK: {"DataType": "String", "StringValue": name}}, **order)
            except Exception as error:
                raise Unclear("send:" + name) from error
            messages[name] = "SENT"
            version = note(clients, config, key, {"queue": operation["target"], "messages": messages}, version)
            clients["sqs"].delete_message(QueueUrl=queue["dead_letter_url"], ReceiptHandle=message["ReceiptHandle"])
    note(clients, config, key, {"queue": operation["target"], "messages": messages, "stopped": stopped or "END"}, version)
    print(json.dumps({"operation": operation["operation"], "sent": len(messages), "stopped": stopped}))
    return {"sent": len(messages), "stopped": stopped}


def handler(event, context):
    config = {"lock_table": os.environ["LOCK_TABLE"], "record_table": os.environ["RECORD_TABLE"], "queues": json.loads(os.environ["QUEUES"])}
    return run(claim.CLIENTS, config, event["operation"], lambda: datetime.now(timezone.utc))
