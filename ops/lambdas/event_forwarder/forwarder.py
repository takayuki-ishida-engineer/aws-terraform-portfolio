"""Event forwarder (pre-implementation, unverified: never run).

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
- Request bodies use a generic mapping or a fixed vendor schema; free text is truncated.

Reliability:
- Retryable failures (timeouts, 408, 429, 5xx) return the message in
  batchItemFailures, so SQS retries it and moves it to the DLQ after maxReceiveCount.
- Non-retryable responses (other 4xx) are also returned, counted as
  PermanentFailure and land in the DLQ for investigation; nothing is dropped silently.
- Separate DynamoDB reads before delivery and writes after success provide
  best-effort suppression within DEDUPE_TTL_SECONDS. Generic keys track event
  status. Vendor delivery keys distinguish SQS messages and alert positions.
"""
import hashlib
import json
import logging
import os
import re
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
    mode = env.get("DELIVERY_MODE", "generic")
    if mode not in ("generic", "bmc_helix_v2", "pagerduty_v2"):
        raise ValueError("unsupported delivery mode")
    if mode != "generic":
        if not env.get("SECRET_ARN") or env.get("AUTH_HEADER_NAME", "Authorization") != "Authorization" or mapping != {}:
            raise ValueError("vendor mode requires secret ARN, default header and empty mapping")
        if mode == "bmc_helix_v2" and not re.fullmatch(
            r"https://[a-z0-9.-]+(?::443)?/events-service/api/v2[.]0/events", endpoint
        ):
            raise ValueError("invalid Helix event endpoint")
        if mode == "pagerduty_v2" and endpoint != "https://events.pagerduty.com/v2/enqueue":
            raise ValueError("invalid PagerDuty event endpoint")
    return {
        "delivery_mode": mode,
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


def _vendor_key(event):
    return hashlib.sha256(json.dumps(
        [event["environment"], event["source"], event["dedupe_key"]],
        ensure_ascii=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def _vendor_secret(config, secret_client):
    try:
        value = _secret(config, secret_client)
    except KeyError:
        _secret_cache.update(value=None, expires=0.0)
        raise Permanent("missing or invalid vendor credential") from None
    if not isinstance(value, str) or not value or not value.isascii() or any(
        not (33 <= ord(c) <= 126) for c in value
    ):
        _secret_cache.update(value=None, expires=0.0)
        raise Permanent("missing or invalid vendor credential")
    return value


def _bmc_payload(event):
    return [{
        "class": "EVENT",
        "severity": event["severity"].upper(),
        "object": event["resource"] or event["title"],
        "msg": event["title"],
        "source_identifier": _vendor_key(event),
        "status": event["status"].upper(),
        "details": event["description"],
    }]


def _check_bmc_response(response):
    if response.status == 207:
        raise Permanent("Helix event ingestion rejected")
    if response.status != 200:
        raise RetryLater("unexpected Helix success response")
    raw = response.read(65537)
    if len(raw) > 65536:
        raise RetryLater("Helix response exceeds local limit")
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeError):
        raise RetryLater("invalid Helix response") from None
    if not isinstance(doc, dict):
        raise RetryLater("invalid Helix response")
    results = doc.get("results")
    if isinstance(results, list) and any(
        isinstance(r, dict) and r.get("status") == "FAILURE" for r in results
    ):
        raise Permanent("Helix event ingestion rejected")
    if not (str(doc.get("statusCode")) == "200" and
            isinstance(results, list) and len(results) == 1 and
            isinstance(results[0], dict) and results[0].get("position") == 1 and
            results[0].get("status") == "SUCCESS" and
            isinstance(results[0].get("id"), str) and results[0]["id"].strip()):
        raise RetryLater("unconfirmed Helix event ingestion")


def _pagerduty_payload(event, routing_key):
    key = _vendor_key(event)
    result = {
        "routing_key": routing_key,
        "event_action": "resolve" if event["status"] == "closed" else "trigger",
        "dedup_key": key,
    }
    if result["event_action"] == "trigger":
        severity = {
            "critical": "critical", "major": "error", "minor": "warning",
            "warning": "warning", "info": "info", "ok": "info",
        }[event["severity"]]
        result["payload"] = {
            "summary": event["title"],
            "source": event["resource"] or (event["source"] + ":" + key),
            "severity": severity,
            "group": event["environment"],
            "custom_details": {"description": event["description"]},
        }
    return result


def deliver(payload, config, opener=None, secret_client=None):
    mode = config.get("delivery_mode", "generic")
    headers = {"Content-Type": "application/json"}
    if mode == "generic":
        outgoing = payload
        secret = _secret(config, secret_client)
        if secret:
            headers[config["auth_header"]] = secret
    elif mode == "bmc_helix_v2":
        secret = _vendor_secret(config, secret_client)
        parts = secret.split("::")
        if len(parts) != 3 or not all(parts):
            _secret_cache.update(value=None, expires=0.0)
            raise Permanent("invalid Helix API key format")
        headers["Authorization"] = "apiKey " + secret
        outgoing = _bmc_payload(payload)
    elif mode == "pagerduty_v2":
        secret = _vendor_secret(config, secret_client)
        if len(secret) != 32:
            _secret_cache.update(value=None, expires=0.0)
            raise Permanent("invalid PagerDuty routing key format")
        outgoing = _pagerduty_payload(payload, secret)
    else:
        raise Permanent("unsupported delivery mode")

    body = json.dumps(outgoing, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(config["endpoint"], data=body, method="POST", headers=headers)
    opener = opener or _OPENER.open
    try:
        with opener(request, timeout=config["timeout"]) as response:
            status = response.status
            if 200 <= status < 300:
                if mode == "bmc_helix_v2":
                    _check_bmc_response(response)
                elif mode == "pagerduty_v2" and status != 202:
                    raise RetryLater("unexpected PagerDuty success response")
                return
    except urllib.error.HTTPError as error:
        status = error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise RetryLater(type(error).__name__) from None
    if status in RETRYABLE_STATUS or (mode != "generic" and 500 <= status <= 599):
        raise RetryLater("HTTP %d" % status)
    if status in (401, 403) or (mode == "pagerduty_v2" and status == 400):
        _secret_cache.update(value=None, expires=0.0)
    if status >= 300 or mode != "generic":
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
            mode = config.get("delivery_mode", "generic")
            for index, item in enumerate(normalize(body, config["environment"])):
                delivery_item = item
                if mode != "generic":
                    if not isinstance(message_id, str) or not message_id:
                        raise Permanent("missing SQS message identifier")
                    delivery_key = hashlib.sha256(json.dumps(
                        [mode, message_id, index, _vendor_key(item), item["status"]],
                        ensure_ascii=True, separators=(",", ":")
                    ).encode("utf-8")).hexdigest()
                    delivery_item = {**item, "dedupe_key": "delivery:" + delivery_key}
                if already_sent(table, delivery_item, config["dedupe_ttl"]):
                    _emf(config, "Duplicate")
                    continue
                outgoing = map_event(item, config["mapping"]) if mode == "generic" else item
                deliver(outgoing, config, opener, secret_client)
                record_sent(table, delivery_item, config["dedupe_ttl"])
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
