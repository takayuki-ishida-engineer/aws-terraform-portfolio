"""Offline verdict: may an encryption key be disabled or scheduled for deletion? It reads one JSON inventory and calls nothing.

  key_retirement.py inventory.json      exit code 0 = no dependency left, 3 = refused

The key policies give nobody the right to disable or delete a key. A positive verdict is only the evidence for the pull
request that would add this right for one key. Without the key, everything encrypted with it is lost.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys

# Everything that stays encrypted with a key after nobody writes with it any more.
DEPENDENCIES = ("recovery_points", "bucket_object_versions", "volumes", "snapshots", "databases", "tables", "streams", "waiting_messages", "secrets", "parameters",
                "log_groups", "images", "indexes", "grants")
UNUSED_DAYS = 90
KEY = re.compile(r"arn:aws:kms:[a-z]{2}(?:-[a-z]+)+-[0-9]:[0-9]{12}:key/(?:mrk-[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})")


def verdict(inventory, now):
    reasons = []
    if set(inventory) != {"key_arn", "read_at", "last_use", "aliases", "dependencies"} or set(inventory["dependencies"]) != set(DEPENDENCIES):
        return {"retire": False, "reasons": ["incomplete_inventory"]}
    age = now - datetime.fromisoformat(inventory["read_at"].replace("Z", "+00:00"))
    if not timedelta(0) <= age <= timedelta(hours=24):
        reasons.append("old_inventory")
    if not isinstance(inventory["key_arn"], str) or not KEY.fullmatch(inventory["key_arn"]):
        reasons.append("unknown:key_arn")
    for name in DEPENDENCIES:
        count = inventory["dependencies"][name]
        if type(count) is not int or count < 0:
            reasons.append("unknown:" + name)
        elif count:
            reasons.append(f"in_use:{name}:{count}")
    if not isinstance(inventory["aliases"], list):
        reasons.append("unknown:aliases")
    elif inventory["aliases"]:
        reasons.append("alias_present")
    if inventory["last_use"] is None or now - datetime.fromisoformat(inventory["last_use"].replace("Z", "+00:00")) < timedelta(days=UNUSED_DAYS):
        reasons.append("used_or_unknown_in_the_last_90_days")
    return {"retire": not reasons, "reasons": reasons}


if __name__ == "__main__":
    answer = verdict(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), datetime.now(timezone.utc))
    print(json.dumps(answer, indent=1))
    sys.exit(0 if answer["retire"] else 3)
