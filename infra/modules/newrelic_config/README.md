# newrelic_config

Manage a per-environment alert policy and four NRQL conditions independently
of infrastructure collection. The root selects the New Relic account.
Telemetry must supply Transaction errors and duration by appName, plus
K8sJobSample failedPods and K8sContainerSample restartCountDelta in the
project data and app namespaces. Account binding and ingestion scope remain
unverified.

Required `service` is a non-null object. Its string `app_name` must match
`^[A-Za-z0-9][A-Za-z0-9 ._-]{1,62}$`. Optional numeric fields
`error_pct_warn` and `error_pct_crit` default to 2 and 5 percent.
`p95_latency_warn_s` and `p95_latency_crit_s` default to 0.5 and 1 second.
Warnings must be below critical values. Optional string `runbook_url`
defaults to null and must begin with `https://` when supplied.

Fixed settings use one incident per condition, 60 s event-flow windows,
120 s delay, no fill, all points above threshold for 600 s and a 24 h
violation limit. Failed pods above zero and restarts above three have
critical thresholds only. Outputs are `alert_policy_id` and the
`alert_condition_ids` map keyed by error_pct, p95_latency, dbt_failed
and restarts. Notification destinations remain external.

## Independent use

Terraform `>= 1.17.0, < 2.0.0` inherits the root's default
`newrelic/newrelic` provider (`>= 3.102.4, < 4.0.0`). Configure the provider
and backend in the root. No AWS provider, IAM role, region or AWS account
is required. Keep credentials outside inputs, outputs, plans, logs and
state. Use non-secret configuration only.

Required strings are `project` matching `^[a-z][a-z0-9-]{0,14}[a-z0-9]$`
and `environment` in `dev`, `stg`, `prod`. Neither has a default.
This structural example assumes a caller beside the module directory.
It grants no activation authority.

```hcl
module "config" {
  source      = "../newrelic_config"
  project     = "project"
  environment = "dev"
  service     = { app_name = "project-sample-api" }
}
```

The calling root's gates apply. Use one writer per object and disjoint
tenant, project, environment and telemetry scopes. Separate state files
cannot isolate duplicate names or overlapping filters in one tenant.
Do not activate parallel cloud deployments until naming, metric identity
and shared ownership are resolved. Cross-cloud operation is NOT_VERIFIED.
