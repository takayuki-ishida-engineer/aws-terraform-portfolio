#!/usr/bin/env python3
"""Drop the repeated provider schema from `terraform test -json -verbose` events.

Terraform prints the whole AWS provider schema (about 20 MB) in every test_plan event.
The checks need each schema at most once, so the first copy passes through unchanged and
a later byte-identical copy becomes null. Every other byte is kept, a line that is not
rewritten is passed on as it is, and a rewritten line must still be one strict test_plan
event. Any surprise is an error: with pipefail the calling step then fails.
"""
import json
import sys

KEY = b'"provider_schemas":'


class EventError(ValueError):
    """The stream does not have the expected shape."""


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise EventError("duplicate_json_key")
    return result


def schema(line, start):
    """The exact bytes of the JSON value that begins at start."""
    text = line[start:].decode("utf-8")
    _value, end = json.JSONDecoder(object_pairs_hook=unique).raw_decode(text)
    return text[:end].encode("utf-8")


def compact(lines):
    seen = []
    for line in lines:
        at = line.find(KEY)
        if at < 0:
            yield line
            continue
        start = at + len(KEY)
        known = next((value for value in seen if line.startswith(value, start)), None)
        if known is None:
            value = schema(line, start)
            if value.startswith(b"{"):
                seen.append(value)
            yield line
            continue
        line = line[:start] + b"null" + line[start + len(known):]
        event = json.loads(line, object_pairs_hook=unique)
        if event.get("type") != "test_plan" or event["test_plan"].get("provider_schemas", "") is not None:
            raise EventError("unexpected_provider_schema_position")
        yield line


def main():
    try:
        for line in compact(sys.stdin.buffer):
            sys.stdout.buffer.write(line)
        sys.stdout.buffer.flush()
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print("Plan event filter failed closed: " + type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
