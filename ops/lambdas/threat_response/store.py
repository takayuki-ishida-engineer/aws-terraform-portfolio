"""DynamoDB records of the threat response. One JSON document per item, written only with a condition.

Partition keys carry the owner, because the IAM policies of the three functions and of the approvers are limited by
the leading key:
  decision role   SUBJECT# INC# OPEN KEY# OP# APPROVAL# LIMIT# BEAT
  executing role  RUN# USED# TARGET# HOLD
  person          APPROVER#<own user ID>, CONTROL and CHANGE (responder permission set)
Signals expire. Operations, approvals and results never do. Every write returns whether it was made, and every caller
looks at the answer.
"""
import json


def error_code(error):
    return getattr(error, "response", {}).get("Error", {}).get("Code", "")


class Table:
    def __init__(self, client, name):
        self.client, self.name = client, name

    def _item(self, pk, sk, document, version, expires_at):
        item = {"PK": {"S": pk}, "SK": {"S": sk}, "version": {"N": str(version)},
                "doc": {"S": json.dumps(document, sort_keys=True, separators=(",", ":"))}}
        return item | ({"expires_at": {"N": str(int(expires_at))}} if expires_at else {})

    def _put(self, **arguments):
        try:
            self.client.put_item(TableName=self.name, **arguments)
        except Exception as error:  # noqa: BLE001 - only a failed condition has a meaning here
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise
        return True

    def read(self, pk, sk):
        """(exact text, version); (None, 0) when the item does not exist."""
        item = self.client.get_item(TableName=self.name, Key={"PK": {"S": pk}, "SK": {"S": sk}}, ConsistentRead=True).get("Item")
        return (item["doc"]["S"], int(item["version"]["N"])) if item else (None, 0)

    def get(self, pk, sk):
        """(document, version); (None, 0) when the item does not exist."""
        text, version = self.read(pk, sk)
        return (json.loads(text), version) if version else (None, 0)

    def create(self, pk, sk, document, expires_at=None):
        """True only for the first writer."""
        return self._put(Item=self._item(pk, sk, document, 1, expires_at), ConditionExpression="attribute_not_exists(PK)")

    def create_all(self, rows):
        """Write several new items or none of them. Returns the keys that exist already; an empty list means that all were written."""
        puts = [{"Put": {"TableName": self.name, "Item": self._item(pk, sk, document, 1, None), "ConditionExpression": "attribute_not_exists(PK)"}}
                for pk, sk, document in rows]
        try:
            self.client.transact_write_items(TransactItems=puts)
        except Exception as error:  # noqa: BLE001 - only an existing item has a meaning here
            codes = [reason.get("Code") for reason in getattr(error, "response", {}).get("CancellationReasons", [])]
            taken = [row[:2] for row, code in zip(rows, codes, strict=False) if code == "ConditionalCheckFailed"]
            if error_code(error) != "TransactionCanceledException" or not taken:
                raise
            return taken
        return []

    def save_open(self, pk, document, version, mark):
        """Write an own incident and its mark below OPEN: both or neither. False when somebody changed the incident since it was read.

        The mark is always written anew, so a watch function that has read the old one cannot remove it.
        """
        condition = ({"ConditionExpression": "#v = :v", "ExpressionAttributeNames": {"#v": "version"}, "ExpressionAttributeValues": {":v": {"N": str(version)}}}
                     if version else {"ConditionExpression": "attribute_not_exists(PK)"})
        try:
            self.client.transact_write_items(TransactItems=[
                {"Put": {"TableName": self.name, "Item": self._item(pk, "STATE", document, version + 1, None), **condition}},
                {"Put": {"TableName": self.name, "Item": self._item("OPEN", pk, mark, 1, None)}}])
        except Exception as error:  # noqa: BLE001 - only a changed incident has a meaning here
            codes = [reason.get("Code") for reason in getattr(error, "response", {}).get("CancellationReasons", [])]
            if error_code(error) == "TransactionCanceledException" and codes[:1] == ["ConditionalCheckFailed"]:
                return False
            raise
        return True

    def replace(self, pk, sk, document, version, expires_at=None):
        """True only when nobody changed the item since it was read with this version."""
        return self._put(Item=self._item(pk, sk, document, version + 1, expires_at), ConditionExpression="#v = :v",
                         ExpressionAttributeNames={"#v": "version"}, ExpressionAttributeValues={":v": {"N": str(version)}})

    def save(self, pk, sk, change, tries=5, expires_at=None):
        """Read, change and write one own item. `change` gets the old document and returns the new one or None."""
        for _ in range(tries):
            old, version = self.get(pk, sk)
            new = change(old)
            if new is None:
                return old
            if self.replace(pk, sk, new, version, expires_at) if version else self.create(pk, sk, new, expires_at):
                return new
        raise RuntimeError("store_conflict:" + pk)

    def rows(self, pk):
        found, start = [], None
        while True:
            page = self.client.query(TableName=self.name, KeyConditionExpression="PK = :p", ExpressionAttributeValues={":p": {"S": pk}},
                                     ConsistentRead=True, **({"ExclusiveStartKey": start} if start else {}))
            found += [(item["SK"]["S"], json.loads(item["doc"]["S"])) for item in page["Items"]]
            start = page.get("LastEvaluatedKey")
            if not start:
                return found

    def _exact(self, pk, sk, text, version):
        """A delete that hits only the record that was read. Every new record has version 1, so the version alone is not enough."""
        return {"TableName": self.name, "Key": {"PK": {"S": pk}, "SK": {"S": sk}}, "ConditionExpression": "#v = :v AND #d = :d",
                "ExpressionAttributeNames": {"#v": "version", "#d": "doc"}, "ExpressionAttributeValues": {":v": {"N": str(version)}, ":d": {"S": text}}}

    def remove(self, pk, sk, text, version):
        try:
            self.client.delete_item(**self._exact(pk, sk, text, version))
        except Exception as error:  # noqa: BLE001
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise
        return True

    def remove_own(self, pk, sk, operation):
        """Delete a lock or a hold of exactly this operation. The record of another operation stays."""
        text, version = self.read(pk, sk)
        return text is not None and json.loads(text).get("operation") == operation and self.remove(pk, sk, text, version)

    def finish(self, pk, sk, document, version, hold, owner, writer):
        """Write the last record of a release and end the hold of `owner`: both or neither. True only when the table holds the record.

        One call on a dedicated one-attempt client. An uncertain result is reconciled by two strong reads, not a snapshot.
        """
        text, held = self.read("HOLD", hold)
        if text is None or json.loads(text).get("operation") != owner:
            return False
        item = self._item(pk, sk, document, version + 1, None)
        try:
            writer.transact_write_items(TransactItems=[
                {"Put": {"TableName": self.name, "Item": item, "ConditionExpression": "#v = :v", "ExpressionAttributeNames": {"#v": "version"},
                         "ExpressionAttributeValues": {":v": {"N": str(version)}}}}, {"Delete": self._exact("HOLD", hold, text, held)}])
        except Exception as error:  # noqa: BLE001 - a cancelled transaction wrote nothing; after every other error only the table knows
            if error_code(error) == "TransactionCanceledException":
                return False
            actual = self.read(pk, sk)
            remaining = self.read("HOLD", hold)
            return actual == (item["doc"]["S"], version + 1) and remaining == (None, 0)
        return True
