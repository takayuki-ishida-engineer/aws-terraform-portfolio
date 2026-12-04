"""Render a versioned MWAA startup script from an independently approved pin."""

import argparse
import base64
import hashlib
import json
import posixpath
from pathlib import Path
import re

from warehouse_dbt_deployment import _instant, _scope
from warehouse_dbt_discovery import _unique_pairs
from mwaa_delivery_policy import publication_plan


def render(pin_bytes, reviewed_sha256, delivery_bytes, reviewed_delivery_sha256):
    digest = hashlib.sha256(pin_bytes).hexdigest()
    if not 0 < len(pin_bytes) <= 8192 or digest != reviewed_sha256:
        raise ValueError("independent pin approval required")
    record = json.loads(pin_bytes, object_pairs_hook=_unique_pairs)
    if (not isinstance(record, dict) or record.keys() != {
        "schema", "generation", "scope", "package_sha256", "dag_commit", "dag_sha256", "expires_at"
    } or record["schema"] != "warehouse-dbt-active-pin-v1" or not _scope(record["scope"])
            or type(record["generation"]) is not int or record["generation"] < 1
            or not all(isinstance(record[key], str) and re.fullmatch(r"[a-f0-9]{64}", record[key])
                       for key in ("package_sha256", "dag_sha256"))
            or not isinstance(record["dag_commit"], str) or not re.fullmatch(r"[a-f0-9]{40}", record["dag_commit"])):
        raise ValueError("invalid approved pin")
    _instant(record["expires_at"])
    delivery = publication_plan(delivery_bytes, reviewed_delivery_sha256, scope=record["scope"],
                                source_dir=Path(__file__).resolve().parent)
    delivery_root = posixpath.dirname(delivery["package_local_path"])
    payload = base64.b64encode(pin_bytes).decode("ascii")
    # MWAA runs this versioned script before Airflow. A new private directory
    # prevents a previously synced package from replacing the approved pin.
    return f"""#!/bin/bash
unset V17_WAREHOUSE_TRUST_ROOT V17_WAREHOUSE_PIN_SHA256 V17_WAREHOUSE_DELIVERY_ROOT
if v17_trust=$(mktemp -d /tmp/v17-e072.XXXXXXXX) &&
   (umask 077; printf '%s' '{payload}' | base64 --decode > "$v17_trust/warehouse-dbt.active.json") &&
   chmod 0400 "$v17_trust/warehouse-dbt.active.json"; then
    export V17_WAREHOUSE_TRUST_ROOT="$v17_trust"
    export V17_WAREHOUSE_PIN_SHA256='{digest}'
    export V17_WAREHOUSE_DELIVERY_ROOT='{delivery_root}'
else
    unset v17_trust
    return 1 2>/dev/null || exit 1
fi
unset v17_trust
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pin", type=Path)
    parser.add_argument("reviewed_sha256")
    parser.add_argument("delivery_manifest", type=Path)
    parser.add_argument("reviewed_delivery_sha256")
    parser.add_argument("--publication-plan", action="store_true")
    args = parser.parse_args()
    pin = args.pin.read_bytes()
    manifest = args.delivery_manifest.read_bytes()
    script = render(pin, args.reviewed_sha256, manifest, args.reviewed_delivery_sha256)
    if args.publication_plan:
        delivery = publication_plan(manifest, args.reviewed_delivery_sha256,
                                    scope=json.loads(pin)["scope"], source_dir=Path(__file__).resolve().parent)
        print(json.dumps(delivery, indent=2))
    else:
        print(script, end="")
