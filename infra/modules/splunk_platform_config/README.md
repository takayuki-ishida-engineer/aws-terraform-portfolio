# splunk_platform_config (pre-implementation, pass 11)

This module holds the Splunk Enterprise or Splunk Cloud Platform configuration for
`log_analytics = splunk` and `siem = splunk_enterprise_security`. General log transport uses the
Firehose forwarder (`infra/modules/log_stream_forwarder`, destination Splunk HEC).

| Resource | Purpose |
| --- | --- |
| `splunk_indexes` × 1 or 2 | `<project>_<env>_logs` (90 days) and `<project>_<env>_security` (365 days). Both are capped by size |
| `splunk_authorization_roles` | `<project>_<env>_analyst`: declares only `search`, imports no roles and allows only selected indexes (logs first, otherwise security). Limits are 3 jobs, 500 MB and a 30-day window |
| `splunk_saved_searches` (optional) | CloudTrail alerts every 5 min over 15 min, suppressed for 1 h |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Retention, logs / security | 90 / 365 days | Module Default | Incident look-back and cost / yearly audit |
| Max index size | 500000 MB | Module Default | Splunk default. The oldest data freezes first |
| Analyst quotas | 3 jobs, 500 MB, 30-day window | Module Fixed | Least privilege and search cost |
| Alert schedule | `*/5`, earliest `-15m`, suppression 1 h | Module Fixed | Overlapping windows without repeat pages |
| Email TLS | on | Module Fixed | Transport security |
| Provider `insecure_skip_verify` | false (set in the root) | Root Override | The provider default is true. Certificate verification stays on |

External inputs:
- the management URL and an authentication token (`SPLUNK_URL`, `SPLUNK_AUTH_TOKEN`) in
  the operator environment;
- the HEC token, created in Splunk and registered in Secrets Manager.

## Least privilege

Review each user's role assignments and combined permissions separately.
Other roles can grant additional capabilities or index access. Whether the
provider clears existing inheritance with an empty list is NOT_VERIFIED.
This candidate does not authorize changes to live roles.

The three optional alerts are ordinary saved searches. Native Enterprise
Security correlation searches and notable, finding and risk actions remain
unimplemented.

## Scoped index ownership

Direct callers retain both enabled defaults. The scoped root derives logs_enabled and security_index_enabled from logs_splunk and siem_splunk. Logs only, security only and both preserve their respective index keys. Neither requires an absent module request. The child rejects both flags false and rejects raw searches without security storage.

Raw CloudTrail searches require independent disjoint transport and stay disabled in the scoped path. Security Lake transport, CIM and native ES correlation remain pending. B12 should cover the index combinations and analyst defaults. Any change to populated indexes requires separate lifecycle approval before transition. No deletion, migration or credential operation is authorized.
