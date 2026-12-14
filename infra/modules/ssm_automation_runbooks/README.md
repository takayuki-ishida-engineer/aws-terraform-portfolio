# ssm_automation_runbooks (pre-implementation, pass 9)

Custom SSM Automation runbooks for design page 1, Operations & Recovery ("SSM Automation /
Maintenance Windows (CD)", "IAM / approval gated. Actual execution blocked"). The
maintenance window itself stays in `ssm_operations`. Nothing here has been planned,
applied, executed or verified against AWS.

| Runbook | Document | Change | Guard |
| --- | --- | --- | --- |
| `asg-refresh` | `<prefix>-ssm-asg-refresh` | `StartInstanceRefresh` (Rolling, conditional AutoRollback), then waits for `Successful` | Group restricted by `allowedValues` and by role resource ARNs; minimum healthy 50-100 % (default 90) |
| `db-snapshot` | `<prefix>-ssm-db-snapshot` | `CreateDBSnapshot` or `CreateDBClusterSnapshot` `<id>-pre-change-<execution>`, then waits for `available` | Database restricted by `allowedValues` and by role resource ARNs |

## Effective configuration

| Setting | Value | Source |
| --- | --- | --- |
| Document type / format / schema | Automation / JSON / 0.3 | Module Fixed |
| Approval step | `aws:approve`, 900 seconds prepared, 1 hour legacy, abort on rejection | Root Override (`approval`); off when null |
| Minimum approvals | 1 | Module Default |
| Refresh minimum healthy / warm-up | 90 % / 300 s | Module Default |
| Wait timeouts | 7200 s | Module Fixed |
| Role | `<prefix>-role-ssm-automation`, trust `ssm.amazonaws.com` with `aws:SourceAccount` and `aws:SourceArn` `automation-execution/*`, 1 hour sessions | Module Fixed |
| Role permissions | Only the named groups and databases. Describe APIs use `*` because they have no resource-level permissions. `sns:Publish` only on the approval topic | Module Fixed |
| Maintenance window tasks | none | Module Default |

## Inputs

- `expected_scope` and `name_prefix`. The prefix cannot start with aws, amazon or amzn,
  because SSM reserves those document names.
- `asg_refresh`: `asg_names`, `min_healthy_percentage` and `instance_warmup`.
- `db_snapshot`: `kind` (`instance` or `cluster`) and `identifiers`.
- `approval`: `approver_arns`, `topic_arn` (same account and Region) and
  `minimum_approvals`.
- `maintenance_window_tasks`: map of `{runbook, window_id, priority, target}`.

## Outputs

`document_names`, `automation_role_arn`, `maintenance_window_task_ids`.

## Boundaries

- Scheduled recovery points belong to AWS Backup (`backup_protection`).
- The runbooks do not scale EKS node groups: Karpenter and the managed node group keep
  separate scaling ownership.
- Executing a runbook is an operator action that needs its own approval.

## Prepared source restrictions

The root and module gates independently block adoption. Direct maintenance tasks remain legacy fixture inputs only. Prepared refresh uses a single exact ASG and immutable numeric versions of the same launch template. Without desired configuration AutoRollback is false. Verify current readback, Packer AMI admission, compatibility and rollback eligibility independently. Exclude mixed policies, parameter AMIs and implicit versions. Success changes Terraform-owned ASG configuration and requires a separate O-13 writer decision.

Database snapshots require a matching native source, environment kind and space for the execution suffix. Retention and deletion remain external. STG and PROD add one native approval with abort on failure. DEV omits only that step. All environments require independent durable O4 consumption and first-effect checks after any human approval. No trusted dispatcher or execution authority is supplied.
