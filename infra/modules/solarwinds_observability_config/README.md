# solarwinds_observability_config (pre-implementation, pass 11)

This module holds SolarWinds Observability's side of the OPTIONAL selection
`solarwinds_observability`, which applies only with hybrid, network or data-center
scope.

| Resource | Purpose |
| --- | --- |
| `swo_alert` (per `alerts` entry) | Metric alerts with reset notifications and hourly re-send to existing notification configurations |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| Alerts | none | Module Default | No hybrid or network scope exists yet. Metric names come from the tenant catalog |
| Trigger delay | 300 s | Module Default | Avoids false positives (the provider allows 60-86400 s) |
| Reset notifications | on | Module Fixed | Responders see recovery |
| Re-send interval | 3600 s | Module Fixed | Bounded repeat notifications |

External inputs:
- the API token (operator environment);
- notification configuration IDs;
- the tenant metric names, once hybrid scope exists (EXTERNAL_SPECIFICATION_REQUIRED).
