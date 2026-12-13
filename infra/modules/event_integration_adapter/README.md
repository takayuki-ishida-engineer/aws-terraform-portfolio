# event_integration_adapter (pre-implementation, unverified)

Each adapter delivers monitoring events to one HTTPS destination.
Written in pass 7 for the OPTIONAL Technology Selection `bmc_helix`; never planned,
tested or applied. Lambda source: [`ops/lambdas/event_forwarder`](../../../ops/lambdas/event_forwarder/README.md).

```
CloudWatch alarms -> shared SNS topic ─┐
Alertmanager (SNS receiver) -> topic ──┴─> SQS (DLQ) -> forwarder Lambda (VPC) -> HTTPS endpoint
                                                         └─ DynamoDB dedupe (TTL)
```

## Delivery modes

The root can override `destination.delivery_mode` for each purpose. The purpose
name does not select a mode. All modes reuse the same SQS, Lambda, IAM and
network configuration.

- `generic` forwards the normalised event or applies `mapping_json`. An optional
  SecretString supplies the complete value of `auth_header_name`.
- `bmc_helix_v2` posts one event in an array to the
  [Helix Operations Management 26.2 registration API](https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/).
  Lambda adds the `apiKey` prefix to the raw tenant API key in Authorization.
- `pagerduty_v2` posts trigger or resolve to the fixed US
  [Events API v2 endpoint](https://docs.pagerduty.com/developer/send-alert-event).
  Lambda places the integration key in the request body as `routing_key`.

Both vendor modes require `mapping_json = "{}"` and the default
`auth_header_name = "Authorization"`. Terraform state holds only the credential
ARN. Lambda reads SecretString at runtime. Use `secret_kms_key_arn` for a
customer-managed encryption key when required.

These inactive examples show only the destination for `helix` or `pagerduty`.
Keep them out of actual tfvars. All other required root inputs still apply.
The Helix host and both secret ARNs are DUMMY / EXTERNAL INPUT placeholders.
The PagerDuty endpoint is a fixed DESIGN VALUE.

```hcl
# Example only; NOT AUTHORIZED FOR ACTIVATION.
destination = {
  delivery_mode = "bmc_helix_v2"
  endpoint_url  = "https://helix.example.invalid/events-service/api/v2.0/events"
  allowed_hosts = ["helix.example.invalid"]
  secret_arn    = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:example/helix-AbCdEf"
}
# Alternative example, same destination field:
# delivery_mode = "pagerduty_v2"
# endpoint_url  = "https://events.pagerduty.com/v2/enqueue"
# allowed_hosts = ["events.pagerduty.com"]
# secret_arn    = "arn:aws:secretsmanager:ca-central-1:000000000000:secret:example/pagerduty-AbCdEf"
```

## Effective configuration

| Setting | Value | Source and reason |
| --- | --- | --- |
| `destination.delivery_mode` | `generic` | Module Default, Root Override per destination |
| Queue visibility / retention | 180 s / 4 days | Module Fixed: 6x the 30 s Lambda timeout (AWS guidance); 4 days covers a weekend vendor outage |
| DLQ retention | 14 days | Module Fixed: SQS maximum, for investigation and redrive (byQueue allow policy) |
| `max_receive_count` | 5 | Module Default: about 15 minutes of retries before the DLQ |
| Batch / window / concurrency | 10 / 5 s / 2 | Module Fixed: partial batch failures (`ReportBatchItemFailures`), bounded fan-out towards a rate-limited API |
| Lambda | python3.13, arm64, 256 MB, 30 s | Module Fixed: TLS and JSON only; Graviton price |
| `http_timeout_seconds` | 5 | Module Default |
| `dedupe_ttl_seconds` | 3600 | Module Default: generic uses (dedupe_key, status), vendor modes track each SQS message element |
| Dedupe table | on-demand, PITR on, TTL `expires_at`, deletion protection outside DEV | Module Fixed |
| Encryption | SQS-managed SSE or `queue_kms_key_arn`; AWS owned or `table_kms_key_arn`; log CMK optional | Module Default / Root Override (CMK in STG/PROD) |
| Transport | queue policies deny non-TLS; endpoint must be `https` and its host in `allowed_hosts` | Module Fixed |
| Network | private subnets, security group with HTTPS egress only; the destination domain belongs in the Network Firewall `allowed_domains` (`egress_requirements` output) | Module Fixed |
| IAM | queue consume, dedupe Get/Put, ENI creation limited to the given subnets and security group, secret read for the one secret (lambda_workload) | Module Fixed |
| Alarms | DLQ > 0, oldest message > 15 min, errors > 0, PermanentFailure > 0, to `alarm_topic_arn` (must differ from the sources) | Module Fixed |
| Log retention | 30 days | Module Default; 90 STG, 365 PROD by root override |

## Environment candidates

| | DEV | STG | PROD |
| --- | --- | --- | --- |
| Activation | null | Owner selection `bmc_helix = true` | Owner selection |
| Keys | AWS managed / SQS-managed | CMK | CMK |
| Log retention | 30 | 90 | 365 |
| Sources | shared alarm topic | + Alertmanager topic | + Alertmanager topic |

## Activation conditions

Owner selection of `bmc_helix` (or another ITSM target) with a vendor contract; the
vendor endpoint, credential type and payload schema from vendor documentation; the
secret registered outside Terraform; the endpoint domain added to the firewall
allowlist; the forwarder artifact built and reviewed; then the normal verification
(mock plan, unit tests) and an authorized change.

A real tenant or service integration, firewall permission, a reviewed artifact
version and separate Owner authorization are prerequisites. Selection and
handoff must address duplicate PagerDuty notifications from Alertmanager.
The direct Alertmanager route is unchanged.
