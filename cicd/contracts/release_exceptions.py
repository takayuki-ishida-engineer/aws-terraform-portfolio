"""Time-limited exceptions for one vulnerability in one image digest, kept in Git (cicd/release-exceptions.json).

The digest is that of a mirrored image or of the pinned base image of an own image, because only these are known before a
build. A new base image ends the exception by itself.

Two kinds of exceptions exist and never mix. A release exception decides whether an image may be published. A runtime
exception (table of the approved operations) decides whether a finding of a running image is worked on later. The release
path reads no table, and the functions read no release exception. A critical finding or one that is known to be exploited
never gets an exception.
    python3 cicd/contracts/release_exceptions.py trivyignore <sha256:digest> > .trivyignore
"""
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TABLE = "cicd/release-exceptions.json"
FIELDS = {"id", "finding", "severity", "known_exploited", "purpose", "digest", "reason", "protection", "decision", "approved_on", "expires_on"}
LONGEST = {"HIGH": 30, "MEDIUM": 90}
PATTERNS = {"id": r"RX-\d{4}-\d{3}", "finding": r"(?:CVE-\d{4}-\d{4,7}|GHSA(?:-[0-9a-z]{4}){3})", "purpose": r"[a-z][a-z0-9-]{0,39}",
            "digest": r"sha256:[0-9a-f]{64}", "decision": r"OD-[A-Z0-9-]{3,40}", "approved_on": r"20\d\d-\d\d-\d\d", "expires_on": r"20\d\d-\d\d-\d\d"}


def load(root=ROOT):
    return json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))


def problems(document, today):
    if not isinstance(document, dict) or set(document) != {"schema", "about", "exceptions"} or document["schema"] != "release-exceptions-v1":
        return ["fields"]
    found, seen = [], set()
    for row in document["exceptions"]:
        name = str(row.get("id"))
        if set(row) != FIELDS or not all(re.fullmatch(pattern, str(row[field])) for field, pattern in PATTERNS.items()):
            found.append(name + ":fields")
            continue
        if row["severity"] not in LONGEST or row["known_exploited"] is not False:
            found.append(name + ":never excepted")
            continue
        start, end = date.fromisoformat(row["approved_on"]), date.fromisoformat(row["expires_on"])
        if not start <= today < end or end - start > timedelta(days=LONGEST[row["severity"]]):
            found.append(name + ":expired or too long")
        if len(row["reason"].strip()) < 20 or len(row["protection"].strip()) < 20:
            found.append(name + ":reason and protection")
        subject = (row["finding"], row["digest"])
        if subject in seen or name in {item["id"] for item in document["exceptions"] if item is not row}:
            found.append(name + ":twice")
        seen.add(subject)
    return found


def trivyignore(document, digest, today):
    """Lines for Trivy, only for this digest. Any problem in the table stops the scan instead of ignoring more."""
    if problems(document, today):
        raise ValueError("release_exceptions_invalid")
    return "".join(f"{row['finding']} exp:{row['expires_on']}\n" for row in document["exceptions"] if row["digest"] == digest)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "trivyignore" or not re.fullmatch(PATTERNS["digest"], sys.argv[2]):
        raise SystemExit("usage: release_exceptions.py trivyignore sha256:<digest>")
    sys.stdout.write(trivyignore(load(), sys.argv[2], date.today()))
