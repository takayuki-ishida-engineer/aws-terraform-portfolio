"""What a vulnerability in an image means for this portfolio: which released workload uses the digest and what must happen.

Inspector finds a package. The release index (made by the artifact builder from the release files of the repository) says
where the digest runs. The result is one record per digest and vulnerability. The report lists the images to rebuild, a person
opens the change on GitHub, the normal scan and release follow. AWS holds no GitHub credential and starts no build.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re

from records import Clients, Records, iso, note, utc

CLIENTS = Clients()
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def index(path=None, expected=None):
    raw = Path(path or Path(__file__).with_name("release-index.json")).read_bytes()
    if expected is not None and hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("INDEX_DIFFERS_FROM_REVIEW")
    return json.loads(raw)["images"]


def facts(event):
    """The five facts that count, from one Inspector finding about an image. Anything else is refused, not ignored."""
    detail = event["detail"]
    images = [row["details"]["awsEcrContainerImage"] for row in detail["resources"] if row["type"] == "AWS_ECR_CONTAINER_IMAGE"]
    if detail["type"] != "PACKAGE_VULNERABILITY" or len(images) != 1 or not DIGEST.fullmatch(images[0]["imageHash"]):
        raise ValueError("NOT_AN_IMAGE_VULNERABILITY")
    packages = detail["packageVulnerabilityDetails"]["vulnerablePackages"]
    return {"digest": images[0]["imageHash"], "vulnerability": detail["packageVulnerabilityDetails"]["vulnerabilityId"], "severity": detail["severity"], "status": detail["status"],
            "fixed_in": sorted({row["fixedInVersion"] for row in packages if row.get("fixedInVersion")}), "seen_at": event["time"]}


def judge(found, images):
    """CLOSED, UNUSED, REBUILD or NO_FIX_YET. An image without an entry in the index is reported as unknown, never as unused."""
    row = images.get(found["digest"])
    if found["status"] == "CLOSED":
        state = "CLOSED"
    elif row is None:
        state = "NOT_IN_INDEX"
    elif not row["used_by"]:
        state = "UNUSED"
    else:
        state = "REBUILD" if found["fixed_in"] else "NO_FIX_YET"
    return {**found, "state": state, "used_by": sorted(row["used_by"]) if row else [], "image": row["name"] if row else None}


def run(clients, config, event, moment):
    found = judge(facts(event), config["images"])
    records, key = Records(clients["dynamodb"], config["table"]), found["digest"] + "#" + found["vulnerability"]
    known, version = records.get("image-impact", key)
    if known and utc(known["seen_at"]) is not None and utc(found["seen_at"]) is not None and utc(known["seen_at"]) >= utc(found["seen_at"]):
        return "OLDER_EVENT"
    if not records.put("image-impact", key, {**found, "first_seen_at": (known or found).get("first_seen_at", found["seen_at"]), "updated_at": iso(moment)}, version):
        raise RuntimeError("RECORD_CHANGED_MEANWHILE")  # Lambda repeats the event, then the failure queue keeps it
    note("image-impact", "COMPLETE", key, state=found["state"], severity=found["severity"], uses=len(found["used_by"]))
    return found["state"]


def handler(event, context):
    config = {"images": index(expected=os.environ["RELEASE_INDEX_SHA256"]), "table": os.environ["ANALYSIS_TABLE"]}
    return {"status": run(CLIENTS, config, event, datetime.now(timezone.utc))}
