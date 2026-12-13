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

## AWS wrapper and delegated configuration

This wrapper retains tagged AWS monitoring, role trust and the credential
bootstrap sequence. The child owns Kubernetes namespace and service selectors
and their alert profile. AWS entity inclusion, same-name namespace isolation
across clusters, supporting-service IAM and credential/role bootstrap remain
unverified.

The public inputs and defaults remain unchanged. A single
[`dynatrace_config`](../dynatrace_config/README.md) instance inherits the root's
default vendor provider. The wrapper passes through `management_zone_id`, `alerting_profile_id`.
AWS resource addresses and the root's M2a gate stay unchanged.

| Previous address | Address under `module.config` |
| --- | --- |
| `dynatrace_management_zone_v2.this` | `module.config.dynatrace_management_zone_v2.this` |
| `dynatrace_alerting.this` | `module.config.dynatrace_alerting.this` |

The `moved` blocks describe all instance keys within the same root and state.
No state operation has run here. Compatibility and replacement behavior
remain NOT_VERIFIED. Batch 12 must retain AWS and output assertions in
wrapper tests and move vendor resource assertions into child tests.
Catalog, impact mapping and lock alignment remain pending separate approval.
