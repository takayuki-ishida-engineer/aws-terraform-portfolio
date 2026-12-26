"""Read one object of the raw log archive: gzip records of CloudWatch Logs, written one after the other by Firehose.

Every event is returned with its origin. A record without owner, log group or log stream, of another account or with broken
compression stops the reader, because a log line without origin is no evidence. A record of the delivery itself is a loop.

  read_archive.py <object.gz> <account id>      prints one JSON line per event
"""
import json
import sys
import zlib

LOOPS = ("/aws/kinesisfirehose/",)


class Broken(Exception):
    pass


def members(data):
    """Each gzip member on its own. zlib shows where one ends, so a cut last member is found."""
    while data:
        reader = zlib.decompressobj(wbits=31)
        try:
            text = reader.decompress(data)
        except zlib.error:
            raise Broken("NOT_GZIP") from None
        if not reader.eof:
            raise Broken("CUT_RECORD")
        yield text
        data = reader.unused_data


def events(data, account):
    for text in members(data):
        try:
            record = json.loads(text)
        except ValueError:
            raise Broken("NOT_JSON") from None
        if record.get("messageType") == "CONTROL_MESSAGE":
            continue
        if record.get("messageType") != "DATA_MESSAGE" or not all(record.get(name) for name in ("owner", "logGroup", "logStream")) or not isinstance(record.get("logEvents"), list):
            raise Broken("RECORD_WITHOUT_ORIGIN")
        if record["owner"] != account:
            raise Broken("OTHER_ACCOUNT")
        if record["logGroup"].startswith(LOOPS):
            raise Broken("DELIVERY_ARCHIVES_ITSELF")
        for event in record["logEvents"]:
            yield {"log_group": record["logGroup"], "log_stream": record["logStream"], "id": event["id"], "timestamp": event["timestamp"], "message": event["message"]}


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as file:
        for line in events(file.read(), sys.argv[2]):
            print(json.dumps(line, ensure_ascii=False))
