# Environment guide · staging and development

Use [the PROD guide](production.md) to trace the shared components. This guide describes two proposed profiles for the [fixed source](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351). Neither has been provisioned or validated here. The checked-in DEV inventory has a different scope. It does not establish parity with the 26 PROD roots.

**Configuration boundary.** Paths in the tables are relative to [the PROD roots](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1). For example, `network/main.tf` sets the environment locally and `database/main.tf.json` explicitly validates `scope.environment` as `prod`. A different variable file cannot safely retarget these roots. The tables identify source controls and proposed settings for a future environment-specific design. Do not point the PROD configuration at a different account or bypass its checks.

## Shared prerequisites

- Reserve a distinct account, identity boundary, state namespace, encryption keys and secret references for each environment. Keep the reference region `ca-central-1` for comparability. Account identifiers, approved CIDRs, key references, service quotas, external tenants and retention policy must come from the environment owner.
- Inspect `tfstate/main.tf` and each root's backend declaration. Keep bootstrap state separate. Only eligible roots could use a reviewed remote backend with a unique key per environment and root. Never copy state, grants, plans, secrets or production records into another environment.
- Follow the [dependency catalog](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/catalog/dependencies.json). Require a matching producer scope and readiness evidence before accepting each consumer input. Preserve private access, least privilege, encryption, audit logging and network policies at every size.

## STG · rehearse production behavior

Use the same boundaries and operating modes as the release under review. Reduce the amount of synthetic traffic before reducing topology.

| Source controls | Recommended STG difference and reason |
|---|---|
| `tfstate/variables.tf` · `aws_account_id`, `project` | Reserve STG-only naming, state and credentials. Check that all downstream `scope.account_id` values agree with the approved account. |
| `network/variables.tf` · `vpc_cidr`, `private_subnets`, `public_subnets`, `nat`, `active_workload_az` | Allocate non-overlapping ranges. Preserve at least two AZs and same-AZ NAT for each worker zone so routing and failover assumptions remain visible. |
| `platform/variables.tf` · `cluster_subnet_keys`, `node_group`, `service_ipv4_cidr` | Retain the release's Kubernetes and add-on versions. Size the node group for the selected workloads and loss of one zone. Check pod requests and placement rules before choosing capacity. Reserve a distinct service range. |
| [Sample API autoscaler](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/kubernetes/apps/sample-api/base/hpa.yaml) | Preserve the base range of 2–6 replicas and 70% CPU target for scaling exercises. Confirm the metrics source and available node capacity separately. |
| `database/main.tf.json` · `configuration.rds_postgres` | Match the selected engine, recovery mode and availability pattern. Reduce dataset size with synthetic records. Preserve the event and warehouse interfaces needed by the scenario. |
| `observability/main.tf.json` · `configuration.observability_alarms.action_arns` and `technology-selection/main.tf` · `apm`, `pagerduty` | Use a test destination and separate vendor tenant. Preserve the routing and suppression logic without notifying production responders. |
| `backup/main.tf.json` · `configuration.backup_plan.approved_periodic_retention_days`, `restore_test` | Match the approved recovery window for rehearsal. Restrict recovery points, restore roles and destinations to STG. |

**Build and review order.** Establish the STG identity and state boundary, then trace VPC, inspection and protected routes into EKS. Resolve keys, data services and artifact provenance before workload reconciliation. Check admission restrictions and select one GitOps owner. Finally compare alarm destinations, retention and restore scope to the test scenario. Missing external evidence leaves that scenario unverified.

## DEV · minimize the test footprint

Start with an offline fixture for one feature. Add a dependency to the design only when the feature needs it. Real service activation and spending remain outside this guide.

| Source controls | Recommended DEV difference and reason |
|---|---|
| `tfstate/variables.tf` · `aws_account_id`, `project` | Use dedicated DEV identities and isolated disposable fixture inputs. Do not reuse STG credentials or state for convenience. |
| `network/variables.tf` · `vpc_cidr`, `private_subnets`, `public_subnets`, `subnet_capacity_plan` | Use the smallest non-overlapping allocation that fits node, pod and endpoint demand with growth room. For an EKS design, retain two AZs and required egress boundaries. Use offline fixtures if that topology exceeds the budget. |
| `platform/variables.tf` · `node_group.min_size`, `desired_size`, `max_size` | Model a smaller bounded pool after checking resource requests. Keep minimum ≤ desired ≤ maximum. A single application replica can model a local functional check only. The shared autoscaler still requires at least two replicas. |
| `database/main.tf.json` · `configuration.rds_postgres.instance_class`, `allocated_storage` | Prefer synthetic fixtures. If a relational integration is essential, model a small supported RDS PostgreSQL configuration. Exclude unrelated streaming and warehouse services. Record any lost Aurora or failover coverage. |
| `technology-selection/main.tf` · `apm`, `event_streaming`, `log_analytics` and `observability/main.tf.json` · `configuration.observability_alarms` | Limit telemetry to the feature under review. Use a test sink with no production escalation. Leave unnecessary paid integrations inactive. A mock cannot establish vendor delivery. |
| `backup/main.tf.json` · `configuration.backup_plan.periodic_source_arns`, `approved_periodic_retention_days` | Scope backups to persistent DEV data. Choose the shortest approved retention that covers the recovery exercise. Preserve audit and lock requirements. |

**Build and review order.** Define the feature and its synthetic inputs first. Check identity, state and network separation next. Trace only the necessary data, application and telemetry dependencies. Check resource limits and cleanup ownership before considering any future live work. Do not infer availability, scale or disaster recovery from a reduced scenario.

See [known limitations](known-limitations.md) for the corrections made since this source and for the open items. No profile in this guide grants permission to deploy or change state.
