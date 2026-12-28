"""Out-of-band stop only. No restart or recovery entry point."""
import os

from intake import attrs, check, clients


def handler(event, context):
    db, _ = clients()
    key = attrs({"pk": os.environ["TARGET"]})
    db.update_item(TableName=os.environ["STATE_TABLE"], Key=key,
                   ConditionExpression="attribute_exists(pk)", UpdateExpression="SET #halt = :yes",
                   ExpressionAttributeNames={"#halt": "stopped"},
                   ExpressionAttributeValues=attrs({":yes": True}))
    observed = db.get_item(TableName=os.environ["STATE_TABLE"], Key=key, ConsistentRead=True)["Item"]
    check(observed["stopped"] == {"BOOL": True})
    return {"status": "stopped"}
