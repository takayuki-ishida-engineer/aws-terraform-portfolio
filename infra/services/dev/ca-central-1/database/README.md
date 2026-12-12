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

Hand-off: the network root output `network_data_tier` (inputs `database_tier` and
`dynamodb_gateway_endpoint` of the network root, `network/data-tier.tf`) feeds
`database_access.vpc_id`, `database_subnet_ids` and `database_subnet_azs`. The network
root owns every route table, so the database subnets and the DynamoDB gateway endpoint
are no longer created here.
Output `database_iam_auth_resource_id_candidate` stays null while `configuration` is null.
