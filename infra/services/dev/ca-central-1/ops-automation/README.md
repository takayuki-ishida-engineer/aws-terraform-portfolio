# DEV ops-automation draft

This root composes `dynamodb_table`, `ops_automation`, `ssm_operations`, `eventing`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

Pass 9 (pre-implementation, unverified): `preimpl-ssm-runbooks.tf` adds custom SSM
Automation runbooks through
[`ssm_automation_runbooks`](../../../../modules/ssm_automation_runbooks/README.md):
- an ASG rolling instance refresh with auto rollback;
- a pre-change RDS or Aurora snapshot;
- an `aws:approve` gate in STG and PROD;
- optional AUTOMATION tasks in the `ssm_operations` maintenance window.

`ssm_runbooks` must stay null (validation), so this root's Closed Draft activation is
unchanged.
