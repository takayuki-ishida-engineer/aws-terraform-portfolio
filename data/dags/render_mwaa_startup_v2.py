"""Review-only renderer for a separate, versioned Trust object. No CLI, upload or execution."""

import base64
from datetime import datetime
import hashlib
import json

from warehouse_dbt_deployment import PackagePin, _digest, _instant, _scope, inspect_package
from warehouse_dbt_discovery import MWAA_DAG_DIRECTORY, _unique_pairs


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def record(raw, reviewed_sha256, schema, fields, limit=8192):
    """The pin is provided by a separate reviewer, never read out of the candidate."""
    require(isinstance(raw, bytes) and 0 < len(raw) <= limit and digest(raw) == reviewed_sha256, "reviewed digest")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    require(type(value) is dict and set(value) == fields | {"schema"} and value["schema"] == schema,
            "unexpected schema or fields")
    return value


def render(pin_bytes, trust_bytes, *, reviewed_trust_sha256, scope, generation, now, package, dag_sha256, mwaa):
    """Bind the private dbt pin and the *independently authorized* job digest to one release.

    This function never reads data_jobs.json. JobConfig cannot choose its own digest.
    """
    trust = record(trust_bytes, reviewed_trust_sha256, "mwaa-startup-trust-v2", {
        "scope", "generation", "pin_sha256", "job_config_sha256", "authority_sha256", "runtime_sha256", "expires_at",
    })
    require(_scope(scope) and scope["environment"] == "prod" and scope["region"] == "ca-central-1"
            and trust["scope"] == scope and type(generation) is int and generation > 0
            and type(trust["generation"]) is int and trust["generation"] == generation
            and all(_digest(trust[k]) for k in ("pin_sha256", "job_config_sha256", "authority_sha256", "runtime_sha256"))
            and isinstance(now, datetime) and now.utcoffset() is not None
            and isinstance(trust["expires_at"], str) and now < _instant(trust["expires_at"]), "stale or invalid Trust")
    pin = record(pin_bytes, trust["pin_sha256"], "warehouse-dbt-active-pin-v1", {
        "scope", "generation", "package_sha256", "dag_commit", "dag_sha256", "expires_at",
    })
    require(pin["scope"] == scope and type(pin["generation"]) is int and pin["generation"] == generation
            and isinstance(pin["expires_at"], str) and _instant(trust["expires_at"]) <= _instant(pin["expires_at"]),
            "different private pin")
    state = inspect_package(package, now=now, pin=PackagePin(
        generation, scope, pin["package_sha256"], pin["dag_commit"], pin["dag_sha256"], _instant(pin["expires_at"])
    ))
    require(state["source"]["sha256"] == dag_sha256 and state["edges"]["E071"]["payload"] == mwaa,
            "dbt source or MWAA binding mismatch")
    require(_instant(trust["expires_at"]) <= _instant(state["expires_at"]), "Trust outlives package")
    valid_from = int(_instant(state["issued_at"]).timestamp())
    valid_until = int(_instant(trust["expires_at"]).timestamp())
    encoded = base64.b64encode(pin_bytes).decode("ascii")
    # The path and digests are constants or validated hex. No user-provided shell fragments.
    names = "V17_WAREHOUSE_TRUST_ROOT V17_WAREHOUSE_PIN_SHA256 V17_WAREHOUSE_DELIVERY_ROOT DATA_JOBS_SHA256"
    script = f"""#!/bin/bash
unset {names} || exit 1
if v2_now=$(date -u +%s) &&
   [[ "$v2_now" =~ ^[0-9]+$ ]] &&
   [ "$v2_now" -ge '{valid_from}' ] && [ "$v2_now" -lt '{valid_until}' ] &&
   v2_private=$(mktemp -d /tmp/mwaa-v2.XXXXXXXX) &&
   (umask 077; printf '%s' '{encoded}' | base64 --decode > "$v2_private/warehouse-dbt.active.json") &&
   chmod 0400 "$v2_private/warehouse-dbt.active.json" &&
   export V17_WAREHOUSE_TRUST_ROOT="$v2_private" &&
   export V17_WAREHOUSE_PIN_SHA256='{trust["pin_sha256"]}' &&
   export V17_WAREHOUSE_DELIVERY_ROOT='{MWAA_DAG_DIRECTORY}' &&
   export DATA_JOBS_SHA256='{trust["job_config_sha256"]}'; then
    unset v2_now v2_private
else
    unset {names} v2_now v2_private
    return 1 2>/dev/null || exit 1
fi
"""
    return script.encode("ascii")
