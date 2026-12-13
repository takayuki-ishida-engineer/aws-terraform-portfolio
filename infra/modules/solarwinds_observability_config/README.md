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

## Alert inputs

Supply nonblank metric names and at least one nonblank entity type from the
tenant catalog. Existing tenant notification IDs use `id:type`. The ID contains
letters, digits or hyphens. Documented types are `email`, `amazonsns`, `msteams`,
`newrelic`, `opsgenie`, `pagerduty`, `pushover`, `servicenow`, `slack`, `webhook`,
`zapier` and `swsd`.

The module requires a comparison operator (`=`, `!=`, `>`, `<`, `>=`, `<=`) followed
by a nonnegative integer or decimal. COUNT rejects equality to zero, including
`=0.0`, with `not_reporting = false`. Durations must be positive whole minutes
or hours such as `5m` or `1h`. These numeric and duration formats are portfolio
constraints. Trigger delays must be whole minutes from 60 to 86400 seconds.

The root requires `endpoints.solarwinds_base_url` for a non-null candidate.
Supply the Full Access token only through `SWO_API_TOKEN` in the operator
environment. M2a keeps the root candidate null. See the v0.2.18
[provider](https://github.com/solarwinds/terraform-provider-swo/blob/v0.2.18/docs/index.md)
and [alert](https://github.com/solarwinds/terraform-provider-swo/blob/v0.2.18/docs/resources/alert.md)
contracts. Tenant compatibility, licensing and runtime remain NOT_VERIFIED.

AWS cloud account onboarding is outside this module. AWS role design and
tenant registration remain OPEN pending the official tenant IAM policy.
The security-baseline root owns AWS Config continuous recording. Do not
duplicate it here.
