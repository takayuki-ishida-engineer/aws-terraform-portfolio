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


def trace_egress(raw, *, endpoint_sha256, site, url, flow_bytes, flow_sha256, scope, approved_auth_ref):
    """Bind an independent DD-F02 Offline readback to the trace-only endpoint contract."""
    endpoint = trace_endpoint(raw, expected_sha256=endpoint_sha256, site=site, configured_url=url)
    if not isinstance(flow_bytes, bytes) or len(flow_bytes) > 32768 or sha256(flow_bytes).hexdigest() != flow_sha256:
        raise ValueError("trace-flow-digest")
    observed = strict_json(flow_bytes.decode())
    if not isinstance(scope, dict) or set(scope) != {"project","environment","partition","account_id","region"}:
        raise ValueError("trace-flow-scope")
    if not isinstance(approved_auth_ref, str) or not re.fullmatch(
        rf"arn:aws:secretsmanager:{re.escape(scope['region'])}:{re.escape(scope['account_id'])}:secret:[a-zA-Z0-9/_+=.@-]+",
        approved_auth_ref
    ):
        raise ValueError("trace-flow-auth-reference")
    host = url.removeprefix("https://").partition("/")[0]
    if not isinstance(observed, dict) or set(observed) != {"scope","site","flow_id","destination_host",
            "destination_port","protocol","source","direction","tls_sni","ca_verified","auth_reference",
            "auth_header","same_az_nfw","return_path","activation"}:
        raise ValueError("trace-flow-shape")
    if observed != {"scope":scope,"site":site,"flow_id":"DD-F02","destination_host":host,
                    "destination_port":443,"protocol":"TCP","source":"ADOT_COLLECTOR","direction":"EGRESS",
                    "tls_sni":host,"ca_verified":True,"auth_reference":approved_auth_ref,
                    "auth_header":"dd-api-key","same_az_nfw":True,"return_path":"SAME_AZ",
                    "activation":"BLOCKED"} or any(observed[key] is not True for key in ("ca_verified","same_az_nfw")):
        raise ValueError("trace-flow-binding")
    return endpoint | {"status":"BOUND_OFFLINE", "direction":"EGRESS", "port":443}
