# event_forwarder (pre-implementation, unverified)

Lambda source for [`infra/modules/event_integration_adapter`](../../../infra/modules/event_integration_adapter/README.md).
Written in pass 7; `test_forwarder.py` was written but not run.

## Event model

Every input becomes a normalised event:

| Field | Meaning |
| --- | --- |
| `source` | `cloudwatch`, `alertmanager` or the publisher's own value |
| `title`, `description` | Alarm or alert name and reason, truncated to 1024 characters |
| `severity` | `critical`, `major`, `minor`, `warning`, `info`, `ok` |
| `status` | `open` or `closed` (a resolved alert or an OK alarm closes the event) |
| `resource`, `environment`, `occurred_at`, `labels` | Context |
| `dedupe_key` | Alarm ARN or Alertmanager fingerprint; the same key with a new status is a new delivery |

Alertmanager publishes to SNS with its `sns_configs` receiver; its message template
must render the webhook JSON shape (`{"alerts": [...]}`), for example
`message: '{{ template "webhook.json" . }}'` with a template that marshals the alerts.

## Generic mapping

`MAPPING_JSON` maps the normalised event to the destination payload:

```json
{
  "fields": {"<destination field>": "<normalised field>"},
  "severity_map": {"critical": "<vendor value>"},
  "status_map": {"closed": "<vendor value>"},
  "static": {"<destination field>": "<constant>"}
}
```

An empty mapping posts the normalised event itself (generic webhook).

`DELIVERY_MODE` defaults to `generic`. The optional SecretString supplies
the complete header value for `AUTH_HEADER_NAME`. Vendor modes require an
empty mapping object, the default Authorization setting and a secret ARN.
All requests use HTTPS POST with certificate verification, an allowlisted
host and no redirects. Credentials stay out of Terraform and environment
variables. Lambda caches SecretString for 300 seconds and clears the cache
on 401 or 403, on PagerDuty 400 and on malformed vendor credentials. Rotate
keys in Secrets Manager under separate authorization. Vendor secrets must
contain only printable ASCII without whitespace. Keep secrets, request and
response bodies and raw exception messages out of logs and metrics.

## BMC Helix Operations Management 26.2 (`bmc_helix_v2`)

Use the tenant HTTPS host on port 443 at `/events-service/api/v2.0/events`.
Store the raw tenant API key as three nonempty parts separated by `::`
(tenant ID, access key, secret key). Lambda prefixes it with `apiKey ` in
the Authorization header. Each request contains a one-element array of
class `EVENT`. Severity and status are uppercase. The resource or fallback
title becomes `object`, the title becomes `msg`, the description becomes
`details` and the correlation key becomes `source_identifier`.

Acceptance requires HTTP 200, JSON `statusCode` 200 (number or string) and
exactly one result at position 1 with `SUCCESS` and a nonblank string ID.
HTTP 207 or an individual `FAILURE` is permanent. Other unexpected 2xx,
invalid or incomplete responses and bodies over the local 64 KiB limit
are retryable. Lambda discards the ID. `CLOSED` describes the submitted
event. Updating or closing an existing event, JWT exchange and ITSM ticket
creation are outside this implementation.

## PagerDuty Events API v2 (`pagerduty_v2`)

The only endpoint is `https://events.pagerduty.com/v2/enqueue`. Store the
service's raw 32-character Events integration key separately from the REST
token `PAGERDUTY_TOKEN`. The key goes only in the JSON body as `routing_key`.
Open events trigger with the title as summary, resource or source plus
correlation key as source, environment as group and description in custom
details. PagerDuty assigns the timestamp.

| Normalised severity | PagerDuty severity |
| --- | --- |
| critical | critical |
| major | error |
| minor, warning | warning |
| info, ok | info |

Closed events resolve using the same routing key and `dedup_key` without
a payload. Only HTTP 202 indicates acceptance. Other 2xx responses are
retryable. Acceptance establishes neither final incident state nor
notification delivery.

## Correlation and retries

Both vendors correlate events by SHA-256 of the compact JSON array of
environment, source and normalised dedupe key. Stable input identity is
essential. Generic delivery retains its TTL per dedupe key and status.
Vendor delivery uses a separate `delivery:` hash of mode, SQS message ID,
zero-based event index, correlation key and status. A retry can skip
successful elements within the TTL while a new message can reopen an alert.

Timeouts, transport failures, 408, 429 and all vendor 5xx responses are
retryable. Both retryable and permanent failures return the SQS message
as a partial batch failure. SQS handles retries and DLQ redrive. DynamoDB
lookup, delivery and recording are separate operations. Concurrent attempts,
a failed write after acceptance, new message IDs and redrive can duplicate
events. Standard SQS can reorder triggers and resolves. Neither exactly-once
delivery nor Helix deduplication is guaranteed.

Runtime behavior remains NOT_VERIFIED. Selection, CloudWatch and Alertmanager
source topic ARN handoff, egress enforcement and artifact build remain
incomplete. Multi-alert processing time and rate limits still need evaluation.
