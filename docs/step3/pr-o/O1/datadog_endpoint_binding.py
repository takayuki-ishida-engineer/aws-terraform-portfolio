"""Resolve a documented Datadog OTLP endpoint without enabling a route."""

from hashlib import sha256
import re

from integration_catalog import strict_json


def trace_endpoint(raw, *, expected_sha256, site, configured_url):
    """Require an exact reviewed host, protocol, path and authentication header name."""
    if not isinstance(raw, bytes) or sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("endpoint-evidence-integrity")
    rows = strict_json(raw.decode("utf-8"))["improved_rows"]
    matches = [row for row in rows if row["site"] == site and row["signal"] == "OTLP_HTTP_TRACES"]
    if len(matches) != 1:
        raise ValueError("endpoint-site-inventory")
    row = matches[0]
    if re.fullmatch(r"otlp(?:\.[a-z0-9]+)?\.datadoghq\.(?:com|eu)", row["host"]) is None:
        raise ValueError("endpoint-host")
    documented = f"https://{row['host']}/v1/traces"
    if (row["url"] != documented or configured_url != documented
            or row["auth_header_name"] != "dd-api-key"):
        raise ValueError("endpoint-binding")
    return {"status": "DOCUMENTARY_ENDPOINT", "activation": "BLOCKED", "url": documented,
            "runtime": "NOT_TESTED"}
