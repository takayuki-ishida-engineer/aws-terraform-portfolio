"""Render the SQL projection between independently reviewed Flink table definitions."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", value):
        raise ValueError("invalid Flink table or column identifier")
    return f"`{value}`"


def render(contract_bytes, reviewed_sha256):
    if hashlib.sha256(contract_bytes).hexdigest() != reviewed_sha256:
        raise ValueError("unreviewed Flink route")
    contract = json.loads(contract_bytes)
    if not isinstance(contract, dict) or contract.keys() != {"source", "sink", "columns"}:
        raise ValueError("exact source, sink and projection are required")
    source, sink = identifier(contract["source"]), identifier(contract["sink"])
    if source == sink:
        raise ValueError("Flink route requires distinct tables")
    columns = contract["columns"]
    if not isinstance(columns, list) or not columns:
        raise ValueError("explicit Flink projection is required")
    names = [identifier(column) for column in columns]
    if len(set(names)) != len(names):
        raise ValueError("duplicate Flink projection column")
    return f"INSERT INTO {sink} ({', '.join(names)}) SELECT {', '.join(names)} FROM {source};"


def render_job(route_bytes, *, reviewed_sha256, source_ddl, sink_ddl):
    """Bind the exact operator-reviewed connector DDL to the existing projection."""
    if hashlib.sha256(route_bytes).hexdigest() != reviewed_sha256:
        raise ValueError("unreviewed Flink connector contract")
    route = json.loads(route_bytes)
    if not isinstance(route, dict) or route.keys() != {
        "source", "sink", "columns", "source_ddl_sha256", "sink_ddl_sha256"
    }:
        raise ValueError("connector and projection bindings are required")
    definitions = []
    for side, raw in (("source", source_ddl), ("sink", sink_ddl)):
        if not 0 < len(raw) <= 65536 or hashlib.sha256(raw).hexdigest() != route[f"{side}_ddl_sha256"]:
            raise ValueError(f"{side} connector differs from reviewed DDL")
        ddl = raw.decode("utf-8").strip()
        if not re.match(r"CREATE\s+TABLE\s+" + re.escape(identifier(route[side])) + r"\s*\(", ddl):
            raise ValueError(f"{side} DDL must create the reviewed table")
        if not ddl.endswith(";") or ";" in ddl[:-1]:
            raise ValueError(f"{side} DDL must contain one CREATE TABLE statement")
        definitions.append(ddl)
    projection = json.dumps({key: route[key] for key in ("source", "sink", "columns")}).encode()
    definitions.append(render(projection, hashlib.sha256(projection).hexdigest()))
    return "\n\n".join(definitions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--reviewed-sha256", required=True)
    parser.add_argument("--source-ddl", type=Path)
    parser.add_argument("--sink-ddl", type=Path)
    opts = parser.parse_args()
    if (opts.source_ddl is None) != (opts.sink_ddl is None):
        parser.error("supply both reviewed connector definitions")
    if opts.source_ddl is None:
        print(render(opts.contract.read_bytes(), opts.reviewed_sha256))
    else:
        print(render_job(opts.contract.read_bytes(), reviewed_sha256=opts.reviewed_sha256,
                         source_ddl=opts.source_ddl.read_bytes(), sink_ddl=opts.sink_ddl.read_bytes()))
