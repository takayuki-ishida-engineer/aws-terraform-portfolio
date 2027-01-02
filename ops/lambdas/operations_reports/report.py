"""Daily and weekly report: open decisions, unclear results, times to detect and to repair. It reads records and changes nothing.

Rules of the design (Alarm, suppression and report): the time to detect uses only known times of occurrence, the time to repair
only verified repairs. A missing time is counted as unknown and never as zero. The report needs no data platform.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from statistics import median

from records import Clients, Records, everything, iso, note, utc

CLIENTS = Clients()
DAYS = {"daily": 1, "weekly": 7}
WAITING = ("CLAIMED", "EXECUTING", "RECONCILE")


def spread(pairs):
    """Median and longest duration of the known pairs. Unknown ends, unknown starts and negative values are counted apart."""
    known = [(end - start).total_seconds() for start, end in pairs if start is not None and end is not None and end >= start]
    return {"known": len(known), "unknown": len(pairs) - len(known), "median_seconds": median(known) if known else None, "longest_seconds": max(known) if known else None}


def plain(item):
    """String attributes of a finding, or the document of an operation."""
    row = {name: next(iter(value.values())) for name, value in item.items()}
    return {**(json.loads(row["doc"]) if "doc" in row else row), "PK": row["PK"], "SK": row.get("SK", "")}


def approved_now(row, moment):
    """An approval counts only while it is valid. After its seconds the operation needs a new one."""
    start = utc(row.get("issued_at"))
    return start is not None and type(row.get("seconds")) is int and start <= moment < start + timedelta(seconds=row["seconds"])


def ended(row):
    """End of an operation. People settle an unclear result later, and only then the repair is known."""
    return utc(row.get("settled_at") or row.get("finished_at"))


def build(kind, end, findings, operations, requests, images, moment):
    start = end - timedelta(days=DAYS[kind])

    def inside(value):
        return value is not None and start <= value < end
    fresh = [row for row in findings if inside(utc(row.get("recorded_at")))]
    runs = [row for row in operations if row["SK"].startswith("EXEC#")]
    used = {row["SK"].split("#")[1] for row in runs}
    waiting = [row for row in requests if row["SK"].startswith("REQUEST#") and row["SK"].split("#")[1] not in used]
    approved = {row["SK"].split("#")[1] for row in requests if row["SK"].startswith("OP#") and approved_now(row, moment)}
    started = {row["PK"].removeprefix("FINDING#")[:24]: utc(row.get("occurred_at")) for row in findings}
    repaired = [row for row in runs if row["state"] == "VERIFIED" and inside(ended(row))]
    counts = {}
    for row in fresh:
        counts[row.get("reason", "UNKNOWN")] = counts.get(row.get("reason", "UNKNOWN"), 0) + 1
    return {
        "kind": kind, "window_start": iso(start), "window_end": iso(end),
        "signals": {"new": len(fresh), "by_reason": dict(sorted(counts.items()))},
        "decisions": sorted(({"operation": row["SK"].split("#")[1], "runbook": row["runbook"], "requested_at": row["requested_at"], "state": "APPROVED_NOT_STARTED" if row["SK"].split("#")[1] in approved else "WAITS_FOR_APPROVAL"}
                             for row in waiting), key=lambda row: (row["requested_at"], row["operation"])),
        "open_operations": sorted(({"operation": row["SK"].split("#")[1], "state": row["state"], "claimed_at": row["answer"]["claimed_at"]} for row in runs if row["state"] in WAITING), key=lambda row: (row["claimed_at"], row["operation"])),
        "time_to_detect": spread([(utc(row.get("occurred_at")), utc(row.get("recorded_at"))) for row in fresh]),
        "time_to_repair": spread([(started.get(row["PK"].removeprefix("INC#")[:24]), ended(row)) for row in repaired]),
        "images_to_rebuild": sorted(row["digest"] + " " + row["vulnerability"] for row in images if row["state"] == "REBUILD"),
    }


def message(report):
    def duration(row):
        return f"{int(row['median_seconds'] // 60)} min (known {row['known']}, unknown {row['unknown']})" if row["known"] else f"unknown ({row['unknown']} without a time)"
    return "\n".join([
        f"Operations report {report['kind']} {report['window_start']} to {report['window_end']}", f"New signals: {report['signals']['new']}", f"Decisions waiting: {len(report['decisions'])}",
        f"Operations without a final state: {len(report['open_operations'])}", "Time to detect, median: " + duration(report["time_to_detect"]), "Time to repair, median: " + duration(report["time_to_repair"]),
        f"Images to rebuild: {len(report['images_to_rebuild'])}"])


def run(clients, config, event, moment):
    kind, end = event["kind"], utc(event["scheduled_at"])
    if kind not in DAYS or end is None or end > moment + timedelta(minutes=5):
        raise ValueError("REPORT_INPUT")
    end = end.replace(hour=0, minute=0, second=0, microsecond=0)
    records, definition = Records(clients["dynamodb"], config["analysis_table"]), "report-" + kind
    known, version = records.get(definition, iso(end - timedelta(days=DAYS[kind])))
    if known and known.get("sent"):
        return "ALREADY_SENT"
    tables = {name: [plain(item) for item in everything(clients["dynamodb"], config[name + "_table"])] for name in ("findings", "operations", "request")}
    images = [row for row in map(plain, everything(clients["dynamodb"], config["analysis_table"])) if row["PK"] == "ANALYSIS#image-impact"]
    report = build(kind, end, tables["findings"], tables["operations"], tables["request"], images, moment)
    if not records.put(definition, report["window_start"], {**report, "sent": False}, version):
        raise RuntimeError("REPORT_WRITTEN_MEANWHILE")
    clients["sns"].publish(TopicArn=config["topic"], Subject=f"Operations report {kind}", Message=message(report))
    records.put(definition, report["window_start"], {**report, "sent": True}, version + 1)
    note("report", "COMPLETE", f"{definition}/{report['window_start']}", signals=report["signals"]["new"], decisions=len(report["decisions"]))
    return "SENT"


def handler(event, context):
    config = {name.lower(): os.environ[name] for name in ("ANALYSIS_TABLE", "FINDINGS_TABLE", "OPERATIONS_TABLE", "REQUEST_TABLE", "TOPIC")}
    return {"status": run(CLIENTS, config, event, datetime.now(timezone.utc))}
