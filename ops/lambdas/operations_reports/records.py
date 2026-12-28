"""Shared parts of the report functions: structured log lines, analysis records and clients.

A log line is one JSON object with fixed names. Free text of an event is never logged, and a field whose name points to a
credential is replaced, so that a later search finds operations and never a secret.
"""
from datetime import datetime, timezone
import json
import re
import sys

SECRET = re.compile(r"(?i)(pass(word|wd)?|secret|token|authorization|credential|api[_-]?key|private[_-]?key|cookie)")


def iso(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc(text):
    """Time stamp of a service or of our own records. Anything else is None, never a guessed time."""
    try:
        value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return value.astimezone(timezone.utc) if value.tzinfo else None


def clean(value):
    if isinstance(value, dict):
        return {key: "[removed]" if SECRET.search(str(key)) else clean(inner) for key, inner in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(inner) for inner in value]
    return value if isinstance(value, (int, float, bool, type(None))) else str(value)[:300]


def note(step, result, operation, out=None, **facts):
    """`operation` is the ID that connects all lines of one run: execution, message or window."""
    print(json.dumps({"level": "ERROR" if result == "FAILED" else "INFO", "step": step, "result": result, "operation_id": str(operation), **clean(facts)}, sort_keys=True), file=out or sys.stdout)


class Records:
    """Items of the analysis table: PK ANALYSIS#<definition>, SK <window start>. Every write names the version that it read."""

    def __init__(self, client, table):
        self.client, self.table = client, table

    def get(self, definition, start):
        item = self.client.get_item(TableName=self.table, Key={"PK": {"S": "ANALYSIS#" + definition}, "SK": {"S": start}}, ConsistentRead=True).get("Item")
        return (json.loads(item["doc"]["S"]), int(item["version"]["N"])) if item else (None, 0)

    def put(self, definition, start, document, version):
        """False when somebody else wrote first."""
        condition = {"ConditionExpression": "attribute_not_exists(PK)"} if not version else {
            "ConditionExpression": "#v = :v", "ExpressionAttributeNames": {"#v": "version"}, "ExpressionAttributeValues": {":v": {"N": str(version)}}}
        item = {"PK": {"S": "ANALYSIS#" + definition}, "SK": {"S": start}, "version": {"N": str(version + 1)}, "doc": {"S": json.dumps(document, sort_keys=True, separators=(",", ":"))}}
        try:
            self.client.put_item(TableName=self.table, Item=item, **condition)
        except Exception as error:
            if getattr(error, "response", {}).get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise
        return True


def everything(client, table, pages=200):
    """All documents of a small table. More than the agreed size is an error, a cut list would look complete."""
    rows, start = [], {}
    for _ in range(pages):
        answer = client.scan(TableName=table, ConsistentRead=True, **start)
        rows += answer["Items"]
        if "LastEvaluatedKey" not in answer:
            return rows
        start = {"ExclusiveStartKey": answer["LastEvaluatedKey"]}
    raise RuntimeError("TABLE_LARGER_THAN_AGREED")


class Clients(dict):
    def __missing__(self, name):
        import boto3
        self[name] = boto3.client(name)
        return self[name]
