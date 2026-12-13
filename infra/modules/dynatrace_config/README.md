# dynatrace_config

Manage one management zone and an alerting profile bound to its legacy ID.
The two fixed selectors require discovered Kubernetes namespace entities
named `<project>-app` and `<project>-data` and services with matching
runsOn relationships. They do not establish cluster isolation or cloud
resource membership. Supply telemetry and notification integrations separately.

Optional `alerting` is a non-null object defaulting to `{}`. Numeric
`availability_delay`, `error_delay`, `performance_delay` and `resource_delay`
default to 0, 0, 10 and 30 minutes respectively. Each must be between
0 and 10080 minutes. All four rules fix `include_mode` to `NONE`.
Outputs are `management_zone_id` and `alerting_profile_id`.
Tenant selector behavior remains unverified.

## Independent use

Terraform `>= 1.17.0, < 2.0.0` inherits the root's default
`dynatrace-oss/dynatrace` provider (`>= 1.109.0, < 2.0.0`). Configure the provider
and backend in the root. No AWS provider, IAM role, region or AWS account
is required. Keep credentials outside inputs, outputs, plans, logs and
state. Use non-secret configuration only.

Required strings are `project` matching `^[a-z][a-z0-9-]{0,14}[a-z0-9]$`
and `environment` in `dev`, `stg`, `prod`. Neither has a default.
This structural example assumes a caller beside the module directory.
It grants no activation authority.

```hcl
module "config" {
  source      = "../dynatrace_config"
  project     = "project"
  environment = "dev"
  alerting    = {}
}
```

The calling root's gates apply. Use one writer per object and disjoint
tenant, project, environment and telemetry scopes. Separate state files
cannot isolate duplicate names or overlapping filters in one tenant.
Do not activate parallel cloud deployments until naming, metric identity
and shared ownership are resolved. Cross-cloud operation is NOT_VERIFIED.
