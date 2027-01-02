"""Event forwarder (pre-implementation, unverified: never run).

SQS (subscribed to SNS topics) -> normalise -> map -> deduplicate -> HTTPS POST.

Inputs it understands, each arriving as an SNS notification in the SQS body:
- CloudWatch alarm state changes (AlarmName, NewStateValue, ...).
- Alertmanager notifications sent with the SNS receiver whose message template renders
  the webhook JSON shape ({"alerts": [...]}).
- Already normalised events ({"normalized": {...}}) published by other automation. Their source is the
  topic or queue that delivered them, never a text field (infra/catalog/event-routes.json).
An event without a time of occurrence is refused. Plain text takes the time of its SNS notification.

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
- One run delivers at most MAX_NEW events of a message, and it starts no delivery that the time limit of
  the function could cut off. The rest waits for the next receive, where the delivered ones are known as
  duplicates.
- Conditional claims prevent automatic resend of ambiguous deliveries. Generic keys track event
  status. Vendor delivery keys distinguish SQS messages and alert positions.
"""
import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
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
MAX_NEW = 100
RESERVE_SECONDS = 4  # for the table writes around one call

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
        "helix_raw": env.get("HELIX_ROUTE_JSON"),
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


def normalize(message, environment, transport=None, sent_at=None):
    """Return every event of one SNS message body (dict or str). `transport` is the ARN of its topic or queue."""
    if isinstance(message, str):
        try:
            message = json.loads(message)
        except ValueError:
            message = {"normalized": {"title": message, "severity": "warning", "status": "open", "occurred_at": sent_at}}
    if not isinstance(message, dict):
        raise Permanent("message is not an object")
    if "normalized" in message:
        # Publishers from before version 1 send no version, and their event is read as version 1. Every other value is
        # refused instead of guessed: the message goes to the dead letter queue.
        version = message["normalized"].get("schema_version", 1) if isinstance(message["normalized"], dict) else None
        if type(version) is not int or version != 1:
            raise Permanent("unsupported event version")
        if not transport:
            raise Permanent("unknown transport")
        items = [{**message["normalized"], "source": transport}]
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
        for alert in message["alerts"]:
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
        if not item.get("occurred_at"):
            raise Permanent("event without a time")
        title = _text(item.get("title")) or "untitled"
        key = item.get("dedupe_key") or hashlib.sha256(title.encode()).hexdigest()
        events.append({
            "schema_version": 1,
            "source": _text(item["source"]),
            "title": title,
            "description": _text(item.get("description")),
            "severity": severity,
            "status": status,
            "resource": _text(item.get("resource")),
            "environment": environment,
            "occurred_at": _text(item["occurred_at"]),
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
    if _secret_cache.get("identity") == (config.get("delivery_mode"),config["secret_arn"]) and _secret_cache["value"] is not None and now < _secret_cache["expires"]:
        return _secret_cache["value"]
    if client is None:
        import boto3
        client = boto3.client("secretsmanager")
    value = client.get_secret_value(SecretId=config["secret_arn"])["SecretString"]
    _secret_cache.update(identity=(config.get("delivery_mode"),config["secret_arn"]), value=value, expires=now + config["secret_cache_seconds"])
    return value


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: urllib would re-send the request, with the auth header,
    to the Location host, which may be outside ALLOWED_HOSTS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())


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
        doc = _strict_json(raw,65536)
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
    return _event_id(results[0]["id"])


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
        raise Permanent("native lifecycle required")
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
                if mode != "bmc_helix_v2" and len(response.read(65537)) > 65536:
                    raise Permanent("response too large")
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



def _need(ok):
    if not ok:
        raise Permanent("unconfirmed delivery identity")


def _strict_json(raw, limit):
    def unique(pairs):
        obj = dict(pairs)
        _need(len(obj) == len(pairs) <= 256)
        return obj

    def reject(_):
        raise Permanent("invalid number")

    _need(type(raw) is bytes and len(raw) <= limit)
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject, parse_float=Decimal)
    pending = [(doc, 0)]
    while pending:
        item, depth = pending.pop()
        _need(depth <= 24)
        if type(item) in (dict, list):
            _need(len(item) <= 256)
            pending.extend((child, depth+1) for child in (item.values() if type(item) is dict else item))
        elif type(item) is str:
            _need(len(item.encode()) <= 65536)
    return doc


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _utc(value):
    _need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", value))
    return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _helix_route(config):
    route = _strict_json(config["helix_raw"].encode(), 4096)
    _need(set(route) == set("schema_version scope route_id queue_arn dispatch_rule_arn alarm_arns origin readback baseline_receipt_sha256".split())
          and type(route["schema_version"]) is int and route["schema_version"] == 1 and route["route_id"] == "helix")
    scope, reader = route["scope"], route["readback"]
    account, project = scope["account_id"], scope["project"]
    _need(scope == dict(account_id=account, project=project, region="ca-central-1", environment="dev", partition="aws")
          and re.fullmatch("[0-9]{12}", account) and account != "000000000000"
          and re.fullmatch("[a-z][a-z0-9-]{0,9}", project) and config["environment"] == "dev")
    suffix = f"ca-central-1:{account}:"
    prefix = project + "-dev"
    _need(route["queue_arn"] == "arn:aws:sqs:" + suffix + prefix + "-sqs-helix"
          and config["dedupe_table"] == prefix + "-dynamodb-helix"
          and route["dispatch_rule_arn"] == f"arn:aws:events:{suffix}rule/{prefix}-eventbus-ops/{prefix}-rule-helix-dispatch"
          and len(route["alarm_arns"]) == 1 and re.fullmatch(
              f"arn:aws:cloudwatch:{suffix}alarm:{prefix}-[A-Za-z0-9_-]+-composite", route["alarm_arns"][0])
          and re.fullmatch(r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", route["origin"])
          and config["endpoint"] == route["origin"] + "/events-service/api/v2.0/events")
    _need(set(reader) == set("secret_arn secret_kms_key_arn tenant_id user_id principal_id api_version owner_receipt_sha256 visibility_receipt_sha256".split())
          and reader["api_version"] == "v2.0/v1.0" and reader["secret_arn"] != config["secret_arn"]
          and all(re.fullmatch("arn:aws:secretsmanager:" + suffix + "secret:[A-Za-z0-9/_+=.@-]{1,512}-[A-Za-z0-9]{6}", a)
                  for a in (reader["secret_arn"], config["secret_arn"]))
          and all(re.fullmatch("[A-Za-z0-9_.:@-]{1,128}", reader[k]) for k in ("user_id","tenant_id","principal_id"))
          and all(re.fullmatch("[0-9a-f]{64}", h) for h in (route["baseline_receipt_sha256"],
                  reader["owner_receipt_sha256"], reader["visibility_receipt_sha256"])))
    return route


_STATES = ("ALARM", "OK", "INSUFFICIENT_DATA")


def _normalize_helix_record(record, route):
    scope = route["scope"]
    _need(record["eventSource"] == "aws:sqs" and record["eventSourceARN"] == route["queue_arn"]
          and record["awsRegion"] == scope["region"] and re.fullmatch("[!-~]{1,256}", record["messageId"]))
    body = _strict_json(record["body"].encode(), 262144)
    _need(set(body) == set("version id source detail-type account region resources detail time".split())
          and body["version"] == "0" and str(uuid.UUID(body["id"])) == body["id"]
          and body["account"] == scope["account_id"] and body["region"] == scope["region"]
          and body["source"] == "aws.cloudwatch" and body["detail-type"] == "CloudWatch Alarm State Change"
          and body["resources"] == route["alarm_arns"])
    detail, arn = body["detail"], body["resources"][0]
    _need(set(detail) <= {"alarmName","state","previousState","configuration","muteDetail"}
          and detail["alarmName"] == arn.split(":alarm:")[1])
    for part in (detail["state"], detail["previousState"]):
        _need(set(part) <= {"value","timestamp","reason","reasonData","actionsSuppressedBy","actionsSuppressedReason","muteDetail"}
              and part["value"] in _STATES)
    current, previous = detail["state"], detail["previousState"]
    stamp, prior = _utc(current["timestamp"]), _utc(previous["timestamp"])
    _need(prior < stamp <= _utc(body["time"]) <= _utc((datetime.now(timezone.utc)+timedelta(seconds=60)).isoformat()))
    return dict(arn=arn, title=detail["alarmName"], state=current["value"], prior=previous["value"],
                stamp=stamp, previous=prior, event_id=body["id"])


def _budget(context):
    milliseconds = context.get_remaining_time_in_millis()
    _need(type(milliseconds) is int and milliseconds >= 5000)
    remaining = milliseconds / 1000 - 4
    _need(remaining >= 1)
    return remaining


def _event_id(value):
    _need(re.fullmatch("[A-Za-z0-9_.:@-]{1,256}", value) and value not in (".",".."))
    return value


def _get_vendor_secret(client, purpose, arn, version):
    doc = client.get_secret_value(SecretId=arn, VersionStage="AWSCURRENT")
    _need(doc["ARN"] == arn and version and doc["VersionId"] == version
          and "AWSCURRENT" in doc["VersionStages"] and "SecretBinary" not in doc)
    raw = doc["SecretString"]
    if purpose == "read":
        keys = _strict_json(raw.encode(), 65536)
        _need(set(keys) == {"access_key","access_secret_key"} and all(re.fullmatch("[!-~]{1,4096}", v) for v in keys.values()))
        return keys
    _need(purpose == "mutate" and re.fullmatch("[!-~]{1,4096}", raw) and len(raw.split("::")) == 3 and all(raw.split("::")))
    return raw


def _helix_request(transport, action, data, context, ident=None, bearer=None):
    route, config, client, authority = transport
    path = {"LOGIN": "/ims/api/v1/access_keys/login", "SEARCH": "/events-service/api/v1.0/events/msearch",
            "CREATE": "/events-service/api/v2.0/events", "CLOSE": "/events-service/api/v1.0/events/"}[action]
    headers = {"Content-Type":"application/json"}
    if action == "CLOSE":
        path += urllib.parse.quote(_event_id(ident), safe="")
    authority.require_current(route, action)
    if action == "SEARCH":
        _need(re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", bearer))
        headers["Authorization"] = "Bearer " + bearer
    elif action == "LOGIN":
        _budget(context)
        data = _get_vendor_secret(client, "read", route["readback"]["secret_arn"], authority.reader_version)
    else:
        _budget(context)
        headers["Authorization"] = "apiKey " + _get_vendor_secret(client, "mutate", config["secret_arn"], authority.writer_version)
    request = urllib.request.Request(route["origin"] + path, headers=headers,
        data=json.dumps(data, separators=(",", ":")).encode(), method="PATCH" if action == "CLOSE" else "POST")
    authority.require_current(route, action)
    with _OPENER.open(request, timeout=min(config["timeout"], _budget(context))) as response:
        _need(type(response.status) is int and response.status == 200)
        if action == "CREATE":
            raw = response.read(65537)
            if len(raw) > 65536:
                raise RetryLater("Helix response exceeds local limit")
            try:
                doc = _strict_json(raw, 65536)
            except (ValueError, UnicodeError):
                raise RetryLater("invalid Helix response") from None
            if type(doc) is not dict:
                raise RetryLater("invalid Helix response")
            results = doc.get("results")
            if type(results) is list and any(
                type(item) is dict and item.get("status") == "FAILURE" for item in results
            ):
                raise Permanent("Helix event ingestion rejected")
            if not (set(doc) == {"responseTimeStamp", "statusCode", "statusMsg", "results"}
                    and type(doc["responseTimeStamp"]) is int and doc["responseTimeStamp"] > 0
                    and doc["statusCode"] == "200" and doc["statusMsg"] == "OK"
                    and type(results) is list and len(results) == 1):
                raise RetryLater("unconfirmed Helix event ingestion")
            item = results[0]
            if not (type(item) is dict and set(item) == {"position", "id", "status"}
                    and type(item["position"]) is int and item["position"] == 1
                    and item["status"] == "SUCCESS" and type(item["id"]) is str
                    and item["id"].strip()):
                raise RetryLater("unconfirmed Helix event ingestion")
            return _event_id(item["id"])
        limit = 262144 if action == "SEARCH" else 65536
        return _strict_json(response.read(limit+1), limit)


def _helix_readback(transport, context, generation, ident, closed):
    reader = transport[0]["readback"]
    login = _helix_request(transport, "LOGIN", None, context)
    _need(set(login) <= {"tenant_id","user_id","principal_id","tenant_name","token","json_web_token"}
          and all(login[k] == reader[k] for k in ("tenant_id","user_id","principal_id")))
    query = {"size":2, "query":{"bool":{"filter":[{"query_string":{"analyze_wildcard":True,
             "query":"source_identifier.keyword:" + generation}}]}},
             "sort":{"creation_time":{"order":"desc","unmapped_type":"boolean"}}, "script_fields":{}}
    result = _helix_request(transport, "SEARCH", query, context, bearer=login["json_web_token"])
    _need(type(result) is dict and type(result["status"]) is int and result["status"] == 200
          and type(result["responses"]) is list and len(result["responses"]) == 1
          and ("timed_out" not in result or result["timed_out"] is False))
    row, = result["responses"]
    for part in (result, row):
        _need(type(part) is dict and not any(k in part for k in ("error", "errors", "failures"))
              and all(part.get(k, False) is False for k in ("partial", "is_partial", "truncated", "terminated_early")))
    shards, hits = row["_shards"], row["hits"]
    _need(type(row["status"]) is int and type(hits["hits"]) is list
          and type(shards.get("skipped", 0)) is int and 0 <= shards.get("skipped", 0) <= shards["successful"]
          and shards.get("failures", []) == [])
    _need(row["status"] == 200 and row["timed_out"] is False and all(type(shards[k]) is int for k in ("total","successful","failed"))
          and shards["failed"] == 0 and shards["successful"] == shards["total"] > 0
          and hits["total"]["relation"] == "eq" and type(hits["total"]["value"]) is int and hits["total"]["value"] == 1)
    hit, = hits["hits"]
    src = hit["_source"]
    _need(src["source_identifier"] == generation and src["_tenant_id"] == reader["tenant_id"]
          and _event_id(src["_identifier"]) == ident and src["class"] == "EVENT"
          and src["status"] == ("CLOSED" if closed else "OPEN"))
    return _hash([generation, ident, reader["tenant_id"], src["status"]])


def _get_lifecycle(table, key):
    row = table.get_item(Key=key, ConsistentRead=True).get("Item")
    if row is not None:
        _need(set(row) == set("dedupe_key status revision generation generation_sha256 last_event_id last_transition_state last_transition_utc open_transition_utc disposition claim_id accepted_event_id reconciled_event_id reconciliation_sha256".split())
              and all(row[k] == v for k,v in key.items()))
        for name in ("revision","generation"):
            n = row[name]
            _need(type(n) in (Decimal,int) and 0 < n == int(n) < 2**63)
            row[name] = int(n)
        _need(row["last_transition_state"] in _STATES and _utc(row["last_transition_utc"]) == row["last_transition_utc"]
              and _utc(row["open_transition_utc"]) == row["open_transition_utc"] <= row["last_transition_utc"]
              and str(uuid.UUID(row["last_event_id"])) == row["last_event_id"])
        disposition = row["disposition"]
        if disposition in ("OPEN_CLAIMED", "CLOSE_CLAIMED"):
            _need(row["revision"] <= 2**63 - 3)
        if disposition in ("OPEN_ACCEPTED", "CLOSE_ACCEPTED"):
            _need(row["revision"] <= 2**63 - 2)
        _need(disposition in ("OPEN_CLAIMED","OPEN_ACCEPTED","OPEN_RECONCILED","CLOSE_CLAIMED","CLOSE_ACCEPTED","CLOSED"))
        terminal = disposition in ("OPEN_RECONCILED","CLOSED")
        if terminal:
            _need(row["claim_id"] is None and row["last_transition_state"] in (
                "INSUFFICIENT_DATA", "OK" if disposition == "CLOSED" else "ALARM"))
        else:
            _need(str(uuid.UUID(row["claim_id"])) == row["claim_id"] and
                  row["last_transition_state"] == ("ALARM" if disposition.startswith("OPEN") else "OK"))
        if disposition == "OPEN_CLAIMED":
            _need(row["accepted_event_id"] is None)
        else:
            _event_id(row["accepted_event_id"])
        if disposition in ("OPEN_ACCEPTED","OPEN_CLAIMED"):
            _need(row["reconciled_event_id"] is row["reconciliation_sha256"] is None)
        else:
            _need(row["reconciled_event_id"] == row["accepted_event_id"] and re.fullmatch("[0-9a-f]{64}", row["reconciliation_sha256"]))
    return row


def _put_lifecycle(table, old, new):
    _need(new["revision"] == (old["revision"] if old else 0)+1 < 2**63 and new["generation"] < 2**63)
    if old is None:
        table.put_item(Item=new, ConditionExpression="attribute_not_exists(dedupe_key) AND attribute_not_exists(#sk)",
                       ExpressionAttributeNames={"#sk":"status"})
    else:
        names = dict(rev="revision", gen="generation", gh="generation_sha256", disp="disposition", claim="claim_id",
                     state="last_transition_state", stamp="last_transition_utc")
        table.put_item(Item=new, ConditionExpression=" AND ".join(f"#{k} = :{k}" for k in names),
                       ExpressionAttributeNames={"#"+k:v for k,v in names.items()},
                       ExpressionAttributeValues={":"+k:old[v] for k,v in names.items()})
    _need(_get_lifecycle(table, {k:new[k] for k in ("dedupe_key","status")}) == new)
    return new


def _helix_transition(event, route, table, transport, context):
    scope = route["scope"]
    incident = _hash(["helix-incident-v1", *(scope[k] for k in ("project","environment","partition","account_id","region")),
                      event["arn"], route["readback"]["tenant_id"]])
    key = dict(dedupe_key="helix-lifecycle-v1:"+incident, status="lifecycle-v1")
    _budget(context)
    old = _get_lifecycle(table, key)
    authority = transport[3]
    authority.require_current(route, "TRANSITION")
    state, stamp = event["state"], event["stamp"]
    if old:
        _need(old["generation_sha256"] == _hash(["helix-generation-v1", incident, old["open_transition_utc"]]))
        if old["disposition"] not in ("OPEN_CLAIMED", "OPEN_ACCEPTED"):
            expected = "CLOSED" if old["disposition"] == "CLOSED" else "OPEN"
            _need(old["reconciliation_sha256"] == _hash([old["generation_sha256"], old["accepted_event_id"],
                                                        route["readback"]["tenant_id"], expected]))
        if stamp == old["last_transition_utc"]:
            _need(state == old["last_transition_state"] and event["prior"] != state)
            if old["disposition"] in ("OPEN_RECONCILED","CLOSED"):
                return
            _need(old["last_event_id"] == event["event_id"])
            _need(old["disposition"] in ("OPEN_ACCEPTED","CLOSE_ACCEPTED"))
            return _reconcile(table, old, transport, context)
        _need(stamp > old["last_transition_utc"])
        _need(old["disposition"] in ("OPEN_RECONCILED","CLOSED")
              and (event["prior"], event["previous"]) == (old["last_transition_state"],old["last_transition_utc"]))
    else:
        _need(state == "ALARM")
        authority.require_incident_free(route, event["prior"], event["previous"])
    _need(event["prior"] != state)
    row = dict(old or key, last_transition_state=state, last_transition_utc=stamp,
               last_event_id=event["event_id"], revision=old["revision"]+1 if old else 1)
    opening = state == "ALARM"
    if old and (state == "INSUFFICIENT_DATA" or (opening == (old["disposition"] == "OPEN_RECONCILED"))):
        return _put_lifecycle(table, old, row)
    _need(row["revision"] <= 2**63 - 3)
    if opening and old:
        _need(old["generation"] < 2**63 - 1)
    if opening:
        if old:
            authority.require_incident_free(route, event["prior"], event["previous"])
        row.update(generation=old["generation"]+1 if old else 1, generation_sha256=_hash(["helix-generation-v1",incident,stamp]),
                   open_transition_utc=stamp, accepted_event_id=None, reconciled_event_id=None, reconciliation_sha256=None)
    else:
        _helix_readback(transport, context, row["generation_sha256"], row["reconciled_event_id"], False)
    row.update(claim_id=str(uuid.uuid4()), disposition="OPEN_CLAIMED" if opening else "CLOSE_CLAIMED")
    _budget(context)
    _put_lifecycle(table, old, row)
    if opening:
        accepted = _helix_request(transport, "CREATE", [{"class":"EVENT","severity":"MAJOR","status":"OPEN",
            "object":event["arn"],"msg":event["title"],"source_identifier":row["generation_sha256"]}], context)
    else:
        accepted = row["reconciled_event_id"]
        _helix_readback(transport, context, row["generation_sha256"], accepted, False)
        _budget(context)
        _need(_get_lifecycle(table, key) == row)
        result = _helix_request(transport,"CLOSE",{"status":"CLOSED"},context,ident=accepted)
        _need(type(result) is dict and set(result) == {
            "responseTimeStamp", "statusCode", "statusMsg", "successfullEventIds"}
            and type(result["responseTimeStamp"]) is int and result["responseTimeStamp"] > 0
            and result["statusCode"] == "200" and result["statusMsg"] == "OK"
            and result["successfullEventIds"] == [accepted])
    _need(_get_lifecycle(table,key) == row)
    pending = _put_lifecycle(table,row,dict(row,revision=row["revision"]+1, accepted_event_id=accepted,
        disposition="OPEN_ACCEPTED" if opening else "CLOSE_ACCEPTED"))
    return _reconcile(table,pending,transport,context)


def _reconcile(table, row, transport, context):
    closed = row["disposition"] == "CLOSE_ACCEPTED"
    proof = _helix_readback(transport, context, row["generation_sha256"], row["accepted_event_id"], closed)
    return _put_lifecycle(table,row,dict(row,revision=row["revision"]+1,claim_id=None,
        disposition="CLOSED" if closed else "OPEN_RECONCILED", reconciled_event_id=row["accepted_event_id"],
        reconciliation_sha256=proof))


def _claim_delivery(table, event):
    _need(table is not None)
    key = dict(dedupe_key=event["dedupe_key"],status=event["status"])
    _need(not key["dedupe_key"].startswith("helix-lifecycle-v1:"))
    old = table.get_item(Key=key,ConsistentRead=True).get("Item")
    now = int(time.time())
    if old:
        _need(old.get("disposition","SENT") == "SENT" and "expires_at" in old)
        if old["expires_at"] > now:
            return None
    item = dict(key,disposition="IN_FLIGHT",claim_id=str(uuid.uuid4()))
    table.put_item(Item=item, ConditionExpression="attribute_not_exists(dedupe_key) OR "
                   "(expires_at <= :now AND (attribute_not_exists(disposition) OR disposition = :sent))",
                   ExpressionAttributeValues={":now":now,":sent":"SENT"})
    _need(table.get_item(Key=key,ConsistentRead=True).get("Item") == item)
    return item


def _finish_delivery(table, claim, ttl):
    item = dict(claim, disposition="UNKNOWN" if ttl is None else "SENT")
    if ttl is not None:
        item["expires_at"] = int(time.time()) + ttl
    table.put_item(Item=item, ConditionExpression="claim_id = :id AND disposition = :pending",
                   ExpressionAttributeValues={":id":claim["claim_id"],":pending":"IN_FLIGHT"})


def _emf(config, name, value=1):
    # CloudWatch Embedded Metric Format: metrics from the log line, no PutMetricData grant.
    print(json.dumps({"_aws": {"Timestamp": int(time.time() * 1000), "CloudWatchMetrics": [{
        "Namespace": config["namespace"], "Dimensions": [[]], "Metrics": [{"Name": name, "Unit": "Count"}]}]},
        name: value}))


def _prod_delivery_keys(proof, status):
    """Pure canonical key derivation; a proof-shaped dict is never authorization."""
    fields = ("scope_sha256", "tenant_sha256", "resource_sha256", "generation_sha256")
    _need(type(proof) is dict and all(type(proof.get(k)) is str and
          re.fullmatch(r"[0-9a-f]{64}", proof[k]) for k in fields))
    _need(status in ("open", "closed") and proof.get("status") == status)
    incident = _hash(["pagerduty_v2"] + [proof[k] for k in fields])
    return incident, "delivery:" + _hash([incident, status])


def handler(event, context, config=None, table=None, opener=None, secret_client=None):
    config = config or load_config()
    if (config.get("environment") == "prod"
            and config.get("delivery_mode") in ("bmc_helix_v2", "pagerduty_v2")):
        # W6 stops before all clients/claims. Stage Q3 supplies no implicit authority.
        raise Permanent("prod notification activation is prohibited")
    if table is None and config["dedupe_table"]:
        import boto3
        table = boto3.resource("dynamodb").Table(config["dedupe_table"])
    helix = config.get("delivery_mode") == "bmc_helix_v2"
    records = event.get("Records", [])
    helix_ids = []
    if helix:
        _need(type(records) is list)
        for record in records:
            _need(type(record) is dict)
            ident = record.get("messageId")
            _need(type(ident) is str and re.fullmatch("[!-~]{1,256}", ident))
            helix_ids.append(ident)
    failures = []
    succeeded, failed, unstarted = set(), set(), set()
    for index_in_batch, record in enumerate(records):
        if helix:
            try:
                _budget(context)
            except Exception:
                unstarted.update(helix_ids[index_in_batch:])
                break
        message_id = record.get("messageId")
        try:
            if helix:
                route = _helix_route(config)
                native = _normalize_helix_record(record, route)
                # Q3 provisions the independent authority in the isolated host.
                # Lambda environment values and event fields cannot grant access.
                authority = getattr(context, "helix_route_authority", None)
                _need(authority is not None)
                authority.require_current(route, "INGRESS")
                if secret_client is None:
                    import boto3
                    secret_client = boto3.client("secretsmanager")
                _helix_transition(native,route,table,(route,config,secret_client,authority),context)
                _emf(config,"Delivered")
                succeeded.add(message_id)
                continue
            envelope = _strict_json(record["body"].encode(),262144)
            notice = envelope if isinstance(envelope, dict) and "Message" in envelope else {}
            transport = notice.get("TopicArn") if notice else record.get("eventSourceARN")
            mode, delivered = config.get("delivery_mode", "generic"), 0
            for index, item in enumerate(normalize(notice.get("Message", envelope), config["environment"], transport, notice.get("Timestamp"))):
                # Before the claim, so that the next receive finds the rest untouched.
                if delivered == MAX_NEW or (context is not None and
                                            context.get_remaining_time_in_millis() < 1000 * (config["timeout"] + RESERVE_SECONDS)):
                    raise RetryLater("more events than one run delivers")
                delivery_item = item
                if mode != "generic":
                    if not isinstance(message_id, str) or not message_id:
                        raise Permanent("missing SQS message identifier")
                    delivery_key = hashlib.sha256(json.dumps(
                        [mode, message_id, index, _vendor_key(item), item["status"]],
                        ensure_ascii=True, separators=(",", ":")
                    ).encode("utf-8")).hexdigest()
                    delivery_item = {**item, "dedupe_key": "delivery:" + delivery_key}
                outgoing = map_event(item, config["mapping"]) if mode == "generic" else item
                claim = _claim_delivery(table, delivery_item)
                if claim is None:
                    _emf(config, "Duplicate")
                    continue
                try:
                    deliver(outgoing, config, opener, secret_client)
                except Exception:
                    _finish_delivery(table,claim,None)
                    raise
                _finish_delivery(table,claim,config["dedupe_ttl"])
                delivered += 1
                _emf(config, "Delivered")
        except RetryLater as error:
            LOG.warning("delivery unresolved")
            _emf(config, "RetryLater")
            if helix:
                failed.add(message_id)
            else:
                failures.append({"itemIdentifier": message_id})
        except Exception as error:
            LOG.error("delivery refused or reconciliation required")
            _emf(config, "PermanentFailure")
            if helix:
                failed.add(message_id)
            else:
                failures.append({"itemIdentifier": message_id})
    if helix:
        incomplete = failed | unstarted
        _need(not succeeded & incomplete)
        failures = [{"itemIdentifier": ident} for ident in dict.fromkeys(helix_ids) if ident in incomplete]
    return {"batchItemFailures": failures}
