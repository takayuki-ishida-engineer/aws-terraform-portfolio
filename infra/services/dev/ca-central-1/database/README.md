# DEV database draft

This root composes `rds_postgres`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`database-access.tf` adds an M2a Closed Draft input beside the main-owned contract. It
defaults to `null`, and validation refuses any other value.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `database_access` | `database_access` | Null; when set: DB subnet group, database security group for approved sources only, TLS-enforcing parameter group | Root fixed for the draft |

## Relational database handoff

The network root's `network_subnet_capacity_candidate` supplies
`database_network_reference`. Only database-tier records populate the subnet ID
and AZ maps. They must span at least two AZ names and IDs on one isolated route
table even for single-AZ DEV. Platform's `compute_reference_candidate` supplies
`database_compute_reference` and the sole approved source, the same-VPC EKS
node SG. Submitted duplicates only assert equality. Network retains routes and
the DynamoDB gateway endpoint. Operations tables remain with ops-automation.

The root passes the generated subnet group, database SG and matching major-version
parameter group directly to `rds_postgres`. Both root inputs remain null-only.
Q3 admission still accepts only the exact synthetic RDS fixture with fixed CMKs.
No real version, class or placement is approved. DEV targets RDS with AWS-managed
defaults. STG/PROD target Aurora with explicit per-instance AZs spanning at least
two zones. Cluster storage placement remains provider-managed.

The six-domain `database_key_ref` maps data to storage and security to the
service-managed master secret. Absence proves no encryption selection. B09 must
require keys for CMK mode and key policies and grants remain pending. The master
secret ARN is metadata only. Applications require separate credentials or IAM
authentication. `database_iam_auth_resource_id_candidate` supplies the actual DB
or cluster resource ID for `rds-db:connect` and remains null without a database.
Named users, grants, token signing and tenant authorization require separate review.

RDS retains seven days of native backups. Aurora requires 1–35 whole days.
Continuous ownership remains blocked pending B08G and Owner reconciliation.
Backup metadata cannot establish coverage or authorize concurrent owners.

`database_boundary_reference_candidate` is absent without a boundary.
`database_connection_candidate` remains BLOCKED and incomplete legacy references
are null. PRODUCER_WIRED only indicates wiring. B10 must independently establish
scope, selection, lineage and receipts across platform base → database boundary →
platform database-egress. Base creation never depends on that last phase.
B09/B10 still need namespace and mesh egress restrictions, regional RDS CA and
writer hostname verification with `sslmode=verify-full` on TCP 5432. Shared node
SG membership alone cannot isolate applications or tenants.

## Scoped selection candidate (B09B)

The optional legacy_database_engine assertion accepts rds for rds_postgresql or aurora for aurora_postgresql only with a matching reference. Access uses the full enum and the selected resource identity. Neither spelling authorizes an engine migration. Placement, encryption, native controls and backup mode remain independent.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
