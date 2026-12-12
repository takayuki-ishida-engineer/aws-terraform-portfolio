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

## Mapping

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

## BMC Helix: what is still needed

Researched without result (pass 6 and 7): docs.bmc.com and community.bmc.com (HTTP 403
to automated clients), `github.com/bmc-software` (no public repositories),
`github.com/bmcsoftware` (no Helix event integration), bmc.com product pages (no Helix
integration listed). Required from the vendor or an authenticated documentation export:

1. The event ingestion endpoint path and method for the tenant.
2. The authentication flow: a static API key header, or a token exchange (for example
   access key and secret key for a short-lived token). A token exchange needs a small
   extension of `deliver()` that fetches and caches the token; it is not written
   until the flow is documented.
3. The required payload fields, the severity and status vocabularies and the field
   that identifies duplicates.
4. Rate limits (to tune `maximum_concurrency`, batch size and retries).

Until then the adapter is configured with the endpoint, header name, secret and a
mapping supplied by the operator.
