# event_integration_adapter (pre-implementation, unverified)

Vendor-neutral delivery of monitoring events to an external ITSM / AIOps HTTPS API.
Written in pass 7 for the OPTIONAL Technology Selection `bmc_helix`; never planned,
tested or applied. Lambda source: [`ops/lambdas/event_forwarder`](../../../ops/lambdas/event_forwarder/README.md).

```
CloudWatch alarms -> shared SNS topic ─┐
Alertmanager (SNS receiver) -> topic ──┴─> SQS (DLQ) -> forwarder Lambda (VPC) -> HTTPS endpoint
                                                         └─ DynamoDB dedupe (TTL)
```

## Why vendor-neutral

The BMC Helix event ingestion endpoint, its authentication flow and its payload
schema could not be confirmed from a public source in pass 6 or pass 7: docs.bmc.com
and community.bmc.com refuse automated access (HTTP 403), the official GitHub
organisations (`bmc-software`, `bmcsoftware`) hold no Helix event integration, and the
bmc.com product pages list none. Nothing BMC-specific is invented. The adapter takes
the endpoint, the header name, the credential (Secrets Manager reference) and the
payload mapping as inputs; a BMC-specific mapping is written once the vendor contract
is available (see `ops/lambdas/event_forwarder/README.md`).

## Effective configuration

| Setting | Value | Source and reason |
| --- | --- | --- |
| Queue visibility / retention | 180 s / 4 days | Module Fixed: 6x the 30 s Lambda timeout (AWS guidance); 4 days covers a weekend vendor outage |
| DLQ retention | 14 days | Module Fixed: SQS maximum, for investigation and redrive (byQueue allow policy) |
| `max_receive_count` | 5 | Module Default: about 15 minutes of retries before the DLQ |
| Batch / window / concurrency | 10 / 5 s / 2 | Module Fixed: partial batch failures (`ReportBatchItemFailures`), bounded fan-out towards a rate-limited API |
| Lambda | python3.13, arm64, 256 MB, 30 s | Module Fixed: TLS and JSON only; Graviton price |
| `http_timeout_seconds` | 5 | Module Default |
| `dedupe_ttl_seconds` | 3600 | Module Default: suppresses flapping repeats per (dedupe_key, status) |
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
