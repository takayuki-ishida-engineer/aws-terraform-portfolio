# splunk_platform_config (pre-implementation, pass 11)

This module holds the Splunk Enterprise or Splunk Cloud Platform configuration for
`log_analytics = splunk` and `siem = splunk_enterprise_security`. Transport is the
Firehose forwarder (`infra/modules/log_stream_forwarder`, destination Splunk HEC).

| Resource | Purpose |
| --- | --- |
| `splunk_indexes` × 2 | `<project>_<env>_logs` (90 days) and `<project>_<env>_security` (365 days). Both are capped by size |
| `splunk_authorization_roles` | `<project>_<env>_analyst`: searches only these indexes, with job, disk and time-window quotas |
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

Enterprise Security correlation searches are content of the ES app and stay outside
this module.
