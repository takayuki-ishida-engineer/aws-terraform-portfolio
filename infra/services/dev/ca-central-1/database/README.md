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

`database-access.tf` and `preimpl-database-network.tf` add M2a Closed Draft inputs
beside the main-owned contract. Each defaults to `null`, and validation refuses any other
value.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `database_tier` | `vpc_database_tier` | Null; when set: dedicated DB subnets in two or more AZs inside the network VPC CIDR, one route table with the local route only | Root fixed for the draft |
| `database_access` | `database_access` | Null; when set: DB subnet group, database security group for approved sources only, TLS-enforcing parameter group | Root fixed for the draft |
| `dynamodb_gateway_endpoint` | `dynamodb_gateway_endpoint` | Null; when set: gateway endpoint on explicit private route tables, role- and table-scoped policy | Root fixed for the draft |

Hand-off: `database_tier_candidate` outputs feed `database_access.database_subnet_ids`
and `database_subnet_azs`. The Core network root and its `vpc` module are unchanged.
Output `database_iam_auth_resource_id_candidate` stays null while `configuration` is null.
