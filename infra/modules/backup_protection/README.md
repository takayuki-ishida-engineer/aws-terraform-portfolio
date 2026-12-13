# backup_protection (pre-implementation, pass 8)

Environment backup protection with AWS Backup. Local branch asset: not formally adopted,
not activated, never applied. The targets, retention matrix, RPO/RTO design targets and
runbooks are in [backup-recovery.md](../../../docs/preimplementation/backup-recovery.md).
The existing Closed Draft module [`backup_plan`](../backup_plan) (the Q2R synthetic
fixture) is unchanged.

## Resources

| Resource | Purpose |
| --- | --- |
| `aws_backup_vault.this` | `<prefix>-backup-vault`, customer managed key, `force_destroy = false`, `prevent_destroy` |
| `aws_backup_vault_policy.this` | Denies `DeleteRecoveryPoint`, `UpdateRecoveryPointLifecycle` and `DisassociateRecoveryPoint` to everyone except the break-glass roles (`protect_recovery_points`) |
| `aws_backup_vault_lock_configuration.this` | Optional Vault Lock: governance mode, or compliance mode with `changeable_for_days` (Owner decision) |
| `aws_backup_plan.this` | One plan per tier (`<prefix>-backup-plan-<tier>`) with cron rules, retention, optional continuous backup |
| `aws_backup_selection.this` | `backup=<tier>` and `env=<env>` tag conditions, plus explicit ARNs |
| `aws_iam_role.backup` | AWS Backup service role (trust limited by `aws:SourceAccount`), with the backup, restore, S3 backup and S3 restore managed policies |
| `aws_sns_topic.alerts` | `<prefix>-sns-backup`, encrypted with `topic_kms_key_arn` |
| `aws_cloudwatch_event_rule.failures` | Backup, copy and restore jobs in FAILED, ABORTED, EXPIRED or PARTIAL state |
| `aws_backup_vault_notifications.this` | Copy failures, restore completions, recovery point changes and S3 object failures |
| `aws_cloudwatch_metric_alarm.delivery` | `FailedInvocations` of the failure rule (the alert path itself is broken) |
| `aws_backup_restore_testing_plan/selection` | Optional scheduled restore tests by resource type and tier |
| `aws_backup_framework.this` | Optional Audit Manager controls (needs AWS Config) |
| `aws_iam_role.search_snapshot` | Optional OpenSearch Service manual snapshot role |

## Inputs and effective values

| Input | Default | Category | Notes |
| --- | --- | --- | --- |
| `expected_scope`, `name_prefix` | required | Root Override | Same contract as the other pre-implementation modules |
| `vault_kms_key_arn`, `topic_kms_key_arn` | required | Root Override (external input) | Same-account, same-Region key ARNs; never invented |
| `plans` | required | Root Override | The backup root computes the per-environment matrix |
| `protect_recovery_points` | `true` | Module Default | Backup root sets `false` in DEV only |
| `break_glass_principal_arns` | `[]` | Module Default | External input |
| `vault_lock` | `null` | Module Default | Adoption approval required |
| `restore_testing` | `null` | Module Default | Cost; STG recommendation in backup-recovery.md. Validation refuses the `Redshift` type (pass 11): Redshift Serverless coverage is not stated, so runbook R13 restores and rehearses it manually |
| `audit_framework` | `null` | Module Default | Needs AWS Config recording |
| `search_snapshot_repository` | `null` | Module Default | OpenSearch domain only |
| `alarm_topic_arn` | `null` (own topic) | Module Default | |
| Continuous backup retention | at most 35 days | Module Fixed (validation) | AWS limit for point-in-time recovery |
| Start / completion window | 60 / 480 minutes | Module Default per rule | |
| Copy actions | none | Module Fixed | Cross-Region DR is out of scope |
| Restore testing selection window, start window, validation window | 7 days, 4 hours, 4 hours | Module Default | |

## Outputs

`vault_name`, `vault_arn`, `backup_role_arn`, `plan_ids`, `selection_contract`,
`alert_topic_arn`, `topic_key_policy_requirements`, `alarm_names`, `vault_lock_mode`,
`restore_testing_plan_name`, `audit_framework_arn`, `search_snapshot`.

## Dependencies

- KMS (kms root): key policies on the vault key and on every protected resource's key
  must allow `backup_role_arn`; the topic key must allow `events.amazonaws.com` and
  `backup.amazonaws.com`.
- Resource owners tag protected resources `backup=<tier>`; provider `default_tags`
  already supply `env`.
- RDS keeps its native automated backups as the point-in-time recovery owner, so the
  `pitr` tier must not select RDS (see backup-recovery.md, "Ownership").

Tests: [tests/backup_protection_mock.tftest.hcl](tests/backup_protection_mock.tftest.hcl)
(written, not run).
