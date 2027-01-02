"""Run one reviewed log query over one closed window (runbooks RB-01 and RB-03). It reads logs and writes records only.

The window comes from the scheduled time, not from the clock, so a repeated start works on the same window and finds the
record of the first one. A query that failed, timed out or was cancelled is recorded as FAILED. It is never an empty result.
After two attempts nothing starts the query of this window again (docs/monitoring.md, stop conditions).
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import time

from records import Clients, Records, iso, note, utc

CLIENTS = Clients()
ATTEMPTS = 2
ENDED = {"Complete": True, "Failed": False, "Cancelled": False, "Timeout": False, "Unknown": False}


def definitions(path=None, expected=None):
    raw = Path(path or Path(__file__).with_name("log-queries.json")).read_bytes()
    if expected is not None and hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("QUERIES_DIFFER_FROM_REVIEW")
    return json.loads(raw)["queries"]


def window(scheduled_at, minutes):
    end = utc(scheduled_at)
    if end is None:
        raise ValueError("SCHEDULED_TIME")
    minute = (end.hour * 60 + end.minute) // minutes * minutes
    end = end.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(minutes=minute)
    return end - timedelta(minutes=minutes), end


def answer(logs, group, row, start, end, limit_seconds, sleep, clock):
    name = logs.start_query(logGroupIdentifiers=[group], startTime=int(start.timestamp()), endTime=int(end.timestamp()) - 1, queryString=row["query"], limit=50)["queryId"]
    begin = clock()
    while True:
        found = logs.get_query_results(queryId=name)
        if found["status"] in ENDED:
            if not ENDED[found["status"]]:
                raise RuntimeError("QUERY_" + found["status"].upper())
            return [{cell["field"]: cell["value"] for cell in line if cell["field"] in row["fields"]} for line in found["results"]], found.get("statistics", {})
        if clock() - begin > limit_seconds:
            logs.stop_query(queryId=name)
            raise RuntimeError("QUERY_TOO_SLOW")
        sleep(2)


def signal(events, bus, prefix, name, row, start, lines):
    """One event per window when a value passes the limit. It names the window, never the log text."""
    values = [int(float(line[row["signal"]["field"]])) for line in lines if row["signal"]["field"] in line]
    highest = max(values, default=0)
    if highest <= row["signal"]["above"]:
        return None
    sent = events.put_events(Entries=[{"EventBusName": bus, "Source": prefix + ".analysis", "DetailType": "Analysis Signal",
                                       "Detail": json.dumps({"definition": name, "runbook": row["runbook"], "window_start": iso(start), "value": highest, "limit": row["signal"]["above"]})}])
    if sent.get("FailedEntryCount"):
        raise RuntimeError("SIGNAL_NOT_ACCEPTED")
    return highest


def run(clients, config, event, moment, sleep=time.sleep, clock=time.monotonic):
    name = event["query"]
    row, group = config["queries"][name], config["groups"][config["queries"][name]["log_group"]]
    start, end = window(event["scheduled_at"], row["period_minutes"])
    records, key = Records(clients["dynamodb"], config["table"]), iso(start)
    known, version = records.get(name, key)
    if known and known["state"] == "COMPLETE" and known.get("signalled", True):
        return "ALREADY_DONE"
    if known and known["state"] == "RUNNING" and utc(known["started_at"]) > moment - timedelta(seconds=config["limit_seconds"] + 120):
        return "IN_PROGRESS"
    document = known if known and known["state"] == "COMPLETE" else None
    if document is None:
        if (known or {}).get("attempt", 0) >= ATTEMPTS:
            note("log-query", "FAILED", f"{name}/{key}", reason="attempts_used_up")
            raise RuntimeError("QUERY_ATTEMPTS_USED_UP")  # an error like the failures before it, never a result
        document = {"state": "RUNNING", "definition": name, "window_start": key, "window_end": iso(end), "started_at": iso(moment), "attempt": (known or {}).get("attempt", 0) + 1}
        if not records.put(name, key, document, version):
            return "IN_PROGRESS"
        version += 1
        try:
            lines, facts = answer(clients["logs"], group, row, start, end, config["limit_seconds"], sleep, clock)
        except Exception as error:
            records.put(name, key, {**document, "state": "FAILED", "reason": str(error)[:200]}, version)
            note("log-query", "FAILED", f"{name}/{key}", reason=type(error).__name__)
            raise
        document = {**document, "state": "COMPLETE", "rows": lines, "scanned_bytes": facts.get("bytesScanned"), "signalled": False}
        if not records.put(name, key, document, version):
            raise RuntimeError("RECORD_CHANGED_MEANWHILE")
        version += 1
    value = signal(clients["events"], config["bus"], config["prefix"], name, row, start, document["rows"])
    records.put(name, key, {**document, "signalled": True, "value": value}, version)
    note("log-query", "COMPLETE", f"{name}/{key}", rows=len(document["rows"]), signal=value)
    return "SIGNAL" if value is not None else "COMPLETE"


def handler(event, context):
    config = {"queries": definitions(expected=os.environ["QUERIES_SHA256"]), "groups": json.loads(os.environ["LOG_GROUPS"]), "table": os.environ["ANALYSIS_TABLE"],
              "bus": os.environ["OPERATIONS_BUS"], "prefix": os.environ["PREFIX"], "limit_seconds": 300}
    return {"status": run(CLIENTS, config, event, datetime.now(timezone.utc))}
