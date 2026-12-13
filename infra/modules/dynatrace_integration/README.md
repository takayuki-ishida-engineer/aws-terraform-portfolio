# dynatrace_integration (pre-implementation, pass 11)

This module holds Dynatrace's side of `apm = dynatrace`. The in-cluster DynaKube is
`kubernetes/gitops/alternatives/apm/dynakube.template.yaml`.

| Resource | Purpose |
| --- | --- |
| `dynatrace_aws_credentials` | Role-based AWS connection. It monitors only resources tagged `project=<project>`, and returns the Dynatrace external ID |
| `module.role` | `<project>-<env>-role-dynatrace`, trusted by the Dynatrace principal with that external ID |
| `dynatrace_management_zone_v2` | Scope: the app and data namespaces, and the services running in them |
| `dynatrace_alerting` | Alerting profile for the zone. Availability and error problems notify at once, performance after 10 min, resource contention after 30 min |

## Effective configuration

| Setting | Value | Source | Reason |
| --- | --- | --- | --- |
| `tagged_only` | true (`project` tag) | Module Default | Keeps monitoring and AWS API calls to this portfolio's resources |
| Supporting services | Dynatrace defaults | Module Fixed (`remove_defaults = false`) | The Dynatrace-maintained set. A curated list can follow once services are confirmed |
| Alerting delays | 0 / 0 / 10 / 30 min | Module Default | Outages page immediately; slowdowns and saturation must persist |

External inputs:
- the Dynatrace AWS principal for the deployment;
- `DYNATRACE_ENV_URL`, plus an API token or OAuth / workload identity, in the operator
  environment;
- notification integrations, configured in Dynatrace.

NOT_VERIFIED:
- the entity selector syntax for Kubernetes namespaces against the tenant (Dynatrace
  entity selector documentation);
- the Dynatrace principal for this tenant.
