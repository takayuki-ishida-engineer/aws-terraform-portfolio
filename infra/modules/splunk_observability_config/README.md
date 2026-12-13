# splunk_observability_config

Manage four SignalFlow detectors using existing APM and Kubernetes
telemetry. The collector must provide service.request.count with sf_service,
sf_environment and sf_error, service.request.duration.ns.p90, and
k8s.container.restarts and k8s.job.failed_pods by k8s.namespace.name.
Realm, session credentials, dimensions and cluster isolation remain unverified.

Required `service` is a non-null object with a string `name` matching
`^[a-z][a-z0-9-]{1,62}$`. Numeric `error_pct_warn` / `error_pct_crit`
default to 2 / 5 percent and `p90_latency_warn_s` / `p90_latency_crit_s`
to 0.5 / 1 second. Warnings must be below critical values. Optional
`notifications` is a non-null list of provider target strings, default
`[]`. The module does not validate tenant target existence.

The fixed programs use five-minute request totals, ten-minute APM
violations and nanosecond latency thresholds. Restart deltas over ten
minutes warn above one and become critical above three. Failed pods above
zero warn immediately and become critical after 15 minutes. Maximum delay
is 60 seconds. Both severity rules use the supplied destinations.
`detector_ids` maps error_pct, p90_latency, restarts and dbt_failed to IDs.

## Independent use

Terraform `>= 1.17.0, < 2.0.0` inherits the root's default
`splunk-terraform/signalfx` provider (`>= 9.37.0, < 10.0.0`). Configure the provider
and backend in the root. No AWS provider, IAM role, region or AWS account
is required. Keep credentials outside inputs, outputs, plans, logs and
state. Use non-secret configuration only.

Required strings are `project` matching `^[a-z][a-z0-9-]{0,14}[a-z0-9]$`
and `environment` in `dev`, `stg`, `prod`. Neither has a default.
This structural example assumes a caller beside the module directory.
It grants no activation authority.

```hcl
module "config" {
  source      = "../splunk_observability_config"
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
