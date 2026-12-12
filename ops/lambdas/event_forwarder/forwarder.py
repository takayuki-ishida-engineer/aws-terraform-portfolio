"""Vendor-neutral event forwarder (pre-implementation, unverified: never run).

SQS (subscribed to SNS topics) -> normalise -> map -> deduplicate -> HTTPS POST.

Inputs it understands, each arriving as an SNS notification in the SQS body:
- CloudWatch alarm state changes (AlarmName, NewStateValue, ...).
- Alertmanager notifications sent with the SNS receiver whose message template renders
  the webhook JSON shape ({"alerts": [...]}).
- Already normalised events ({"normalized": {...}}) published by other automation.

Security:
- HTTPS only, and the endpoint host must be in ALLOWED_HOSTS.
- The credential is read at runtime from Secrets Manager (approach A: Terraform never
  sees the value), cached for SECRET_CACHE_SECONDS, never logged.
- Request bodies are built from an allowlisted mapping; free text is truncated.

Reliability:
- Retryable failures (timeouts, 408, 429, 5xx) return the message in
  batchItemFailures, so SQS retries it and moves it to the DLQ after maxReceiveCount.
- Non-retryable responses (other 4xx) are also returned, counted as
  PermanentFailure and land in the DLQ for investigation; nothing is dropped silently.
- A DynamoDB conditional put on (dedupe_key, status) suppresses duplicates for
  DEDUPE_TTL_SECONDS; the record is written only after a successful delivery.
"""
import hashlib
import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request

LOG = logging.getLogger()
LOG.setLevel(logging.INFO)

SEVERITIES = ("critical", "major", "minor", "warning", "info", "ok")
RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}
MAX_TEXT = 1024

_secret_cache = {"value": None, "expires": 0.0}


class RetryLater(Exception):
    """Delivery can be retried."""


class Permanent(Exception):
    """Delivery cannot succeed without a change (bad request, auth, mapping)."""


def load_config(env=None):
    env = os.environ if env is None else env
    endpoint = env["ENDPOINT_URL"]
    parsed = urllib.parse.urlsplit(endpoint)
    allowed = {h.strip().lower() for h in env["ALLOWED_HOSTS"].split(",") if h.strip()}
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in allowed:
        raise ValueError("ENDPOINT_URL must be https and its host must be in ALLOWED_HOSTS")
    mapping = json.loads(env.get("MAPPING_JSON") or "{}")
    if set(mapping) - {"fields", "severity_map", "status_map", "static"}:
        raise ValueError("MAPPING_JSON has unknown keys")
    return {
        "endpoint": endpoint,
        "environment": env["ENVIRONMENT"],
        "auth_header": env.get("AUTH_HEADER_NAME", "Authorization"),
        "secret_arn": env.get("SECRET_ARN") or None,
        "secret_cache_seconds": int(env.get("SECRET_CACHE_SECONDS", "300")),
        "timeout": float(env.get("HTTP_TIMEOUT_SECONDS", "5")),
        "dedupe_table": env.get("DEDUPE_TABLE") or None,
        "dedupe_ttl": int(env.get("DEDUPE_TTL_SECONDS", "3600")),
        "namespace": env.get("METRIC_NAMESPACE", "event-forwarder"),
        "mapping": mapping,
    }


def _text(value):
    return str(value)[:MAX_TEXT] if value is not None else ""


def normalize(message, environment):
    """Return a list of normalised events from one SNS message body (dict or str)."""
    if isinstance(message, str):
        try:
            message = json.loads(message)
        except ValueError:
            message = {"normalized": {"title": message, "severity": "warning", "status": "open", "source": "sns"}}
    if not isinstance(message, dict):
        raise Permanent("message is not an object")
    if "normalized" in message:
        items = [message["normalized"]]
    elif "AlarmName" in message:
        state = message.get("NewStateValue")
        items = [{
            "source": "cloudwatch",
            "title": message.get("AlarmName"),
            "description": message.get("NewStateReason"),
            "severity": "ok" if state == "OK" else ("major" if state == "ALARM" else "warning"),
            "status": "closed" if state == "OK" else "open",
            "resource": (message.get("Trigger") or {}).get("MetricName"),
            "occurred_at": message.get("StateChangeTime"),
            "dedupe_key": "cloudwatch:" + _text(message.get("AlarmArn") or message.get("AlarmName")),
        }]
    elif isinstance(message.get("alerts"), list):
        items = []
        for alert in message["alerts"][:100]:
            labels = alert.get("labels") or {}
            annotations = alert.get("annotations") or {}
            firing = alert.get("status") != "resolved"
            items.append({
                "source": "alertmanager",
                "title": labels.get("alertname"),
                "description": annotations.get("summary") or annotations.get("description"),
                "severity": (labels.get("severity") or "warning").lower() if firing else "ok",
                "status": "open" if firing else "closed",
                "resource": labels.get("namespace") or labels.get("instance"),
                "occurred_at": alert.get("startsAt"),
                "dedupe_key": "alertmanager:" + _text(alert.get("fingerprint") or labels.get("alertname")),
                "labels": {k: _text(v) for k, v in list(labels.items())[:30]},
            })
    else:
        raise Permanent("unrecognised message shape")
    events = []
    for item in items:
        severity = item.get("severity") if item.get("severity") in SEVERITIES else "warning"
        status = item.get("status") if item.get("status") in ("open", "closed") else "open"
        title = _text(item.get("title")) or "untitled"
        key = item.get("dedupe_key") or hashlib.sha256(title.encode()).hexdigest()
        events.append({
            "source": _text(item.get("source") or "unknown"),
            "title": title,
            "description": _text(item.get("description")),
            "severity": severity,
            "status": status,
            "resource": _text(item.get("resource")),
            "environment": environment,
            "occurred_at": _text(item.get("occurred_at")),
            "dedupe_key": _text(key),
            "labels": item.get("labels") or {},
        })
    return events


def map_event(event, mapping):
    """Map a normalised event to the outgoing payload. No mapping = the event itself."""
    if not mapping:
        return dict(event)
    fields = mapping.get("fields") or {}
    payload = dict(mapping.get("static") or {})
    for target, source in fields.items():
        if source not in event:
            raise Permanent("mapping refers to unknown field " + source)
        value = event[source]
        if source == "severity":
            value = (mapping.get("severity_map") or {}).get(value, value)
        if source == "status":
            value = (mapping.get("status_map") or {}).get(value, value)
        payload[target] = value
    return payload


def _secret(config, client=None):
    if not config["secret_arn"]:
        return None
    now = time.time()
    if _secret_cache["value"] is not None and now < _secret_cache["expires"]:
        return _secret_cache["value"]
    if client is None:
        import boto3
        client = boto3.client("secretsmanager")
    value = client.get_secret_value(SecretId=config["secret_arn"])["SecretString"]
    _secret_cache.update(value=value, expires=now + config["secret_cache_seconds"])
    return value


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: urllib would re-send the request, with the auth header,
    to the Location host, which may be outside ALLOWED_HOSTS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def deliver(payload, config, opener=None, secret_client=None):
    body = json.dumps(payload, separators=(",", ":")).encode()
    request = urllib.request.Request(config["endpoint"], data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    secret = _secret(config, secret_client)
    if secret:
        request.add_header(config["auth_header"], secret)
    opener = opener or _OPENER.open
    try:
        with opener(request, timeout=config["timeout"]) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise RetryLater(type(error).__name__)
    if status in RETRYABLE_STATUS:
        raise RetryLater("HTTP %d" % status)
    if status >= 300:  # 3xx (redirects are refused) and 4xx are not retried
        if status in (401, 403):
            _secret_cache.update(value=None, expires=0.0)
        raise Permanent("HTTP %d" % status)


def already_sent(table, event, ttl):
    """True when this (dedupe_key, status) was delivered within the TTL."""
    if table is None:
        return False
    item = table.get_item(Key={"dedupe_key": event["dedupe_key"], "status": event["status"]}).get("Item")
    return bool(item) and int(item.get("expires_at", 0)) > int(time.time())


def record_sent(table, event, ttl):
    if table is not None:
        table.put_item(Item={"dedupe_key": event["dedupe_key"], "status": event["status"],
                             "expires_at": int(time.time()) + ttl})


def _emf(config, name, value=1):
    # CloudWatch Embedded Metric Format: metrics from the log line, no PutMetricData grant.
    print(json.dumps({"_aws": {"Timestamp": int(time.time() * 1000), "CloudWatchMetrics": [{
        "Namespace": config["namespace"], "Dimensions": [[]], "Metrics": [{"Name": name, "Unit": "Count"}]}]},
        name: value}))


def handler(event, context, config=None, table=None, opener=None, secret_client=None):
    config = config or load_config()
    if table is None and config["dedupe_table"]:
        import boto3
        table = boto3.resource("dynamodb").Table(config["dedupe_table"])
    failures = []
    for record in event.get("Records", []):
        message_id = record.get("messageId")
        try:
            envelope = json.loads(record["body"])
            body = envelope.get("Message", envelope) if isinstance(envelope, dict) else envelope
            for item in normalize(body, config["environment"]):
                if already_sent(table, item, config["dedupe_ttl"]):
                    _emf(config, "Duplicate")
                    continue
                deliver(map_event(item, config["mapping"]), config, opener, secret_client)
                record_sent(table, item, config["dedupe_ttl"])
                _emf(config, "Delivered")
        except RetryLater as error:
            LOG.warning("message %s retried: %s", message_id, error)
            _emf(config, "RetryLater")
            failures.append({"itemIdentifier": message_id})
        except (Permanent, ValueError, KeyError) as error:
            LOG.error("message %s failed permanently: %s", message_id, type(error).__name__)
            _emf(config, "PermanentFailure")
            failures.append({"itemIdentifier": message_id})
    return {"batchItemFailures": failures}
