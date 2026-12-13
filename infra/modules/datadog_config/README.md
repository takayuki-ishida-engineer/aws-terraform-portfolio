# datadog_config

Manage the environment logs index, four APM and Kubernetes monitors and
caller-defined log detections. An external ingestion pipeline must supply
environment-tagged logs, trace hits, errors and latency, Kubernetes job
failures and container restarts. The caller owns cloud-specific filtering,
identity fields and detection content.

| Input | Type and module default | Constraints |
| --- | --- | --- |
| `apm_enabled`, `logs_index_enabled` | Non-null booleans, both true | Independent switches. Both can be false |
| `logs` | Object, `{}` | Numeric `retention_days` 15 (3–90), `daily_limit` 10000000 (≥1), `warning_threshold` 80 (50–99), `exclusion_debug_hit` 0.9 (0–1) |
| `service` | Object, null. Required for APM | String `name` matching `^[a-z][a-z0-9-]{1,62}$`, optional string `span` defaulting to `servlet.request` |
| `notify` | List of strings, `[]` | Handles match `^@[A-Za-z0-9._@-]{2,120}$` |
| `security_rules` | Map of objects, `{}` | Empty creates no rules. Keys match `^[a-z][a-z0-9_]{1,62}$` |

Service numeric defaults are 0.02/0.05 for `error_ratio_warn` and
`error_ratio_crit`, and 0.5/1 seconds for `p95_latency_warn_s` and
`p95_latency_crit_s`. Each warning must be below its critical threshold.
The index filters by environment and samples out debug logs. APM uses
10-minute windows and 60-minute re-notification. Job failures above zero
over 15 minutes and restart changes above three use fixed thresholds.

Each rule requires nonblank strings `name`, `query`, `message`, a `status`
of `high` or `critical`, and string lists `group_by_fields` and `tags`.
Entries must be nonblank and at least one group field is required.
Enabled log detections count events above zero with 300 s evaluation,
3600 s keep-alive and 86400 s maximum signal duration.

Outputs are `logs_index_name` (null when disabled), `monitor_ids` and
`siem_rule_ids` (empty maps when absent). A fully empty configuration is
valid for a CSPM-only wrapper. Tenant site authentication, metrics, field
mapping, OCSF, routing and deduplication remain unverified.

## Independent use

Terraform `>= 1.17.0, < 2.0.0` inherits the root's default
`DataDog/datadog` provider (`>= 4.33.0, < 5.0.0`). Configure the provider
and backend in the root. No AWS provider, IAM role, region or AWS account
is required. Keep credentials outside inputs, outputs, plans, logs and
state. Use non-secret configuration only.

Required strings are `project` matching `^[a-z][a-z0-9-]{0,14}[a-z0-9]$`
and `environment` in `dev`, `stg`, `prod`. Neither has a default.
This structural example assumes a caller beside the module directory.
It grants no activation authority.

```hcl
module "config" {
  source      = "../datadog_config"
  project     = "project"
  environment = "dev"
  service     = { name = "project-sample-api" }
}
```

The calling root's gates apply. Use one writer per object and disjoint
tenant, project, environment and telemetry scopes. Separate state files
cannot isolate duplicate names or overlapping filters in one tenant.
Do not activate parallel cloud deployments until naming, metric identity
and shared ownership are resolved. Cross-cloud operation is NOT_VERIFIED.
