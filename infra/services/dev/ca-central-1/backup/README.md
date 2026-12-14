# DEV backup draft

This root composes `backup_plan`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |
| Backup protection (pre-implementation, pass 8) | Null; `preimpl-backup-protection.tf` composes `backup_protection` with the DEV/STG/PROD matrix (daily 7/14/35 days, PROD monthly 365 days, State bucket continuous backup 14/35 days in STG/PROD, recovery point deletion deny in STG/PROD) | Root input `backup_protection` (must stay null); matrix Root Fixed in the file; module defaults in [backup_protection](../../../../modules/backup_protection/README.md) |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

Backup targets, retention, RPO/RTO design targets (unverified) and runbooks:
[backup-recovery.md](../../../../../docs/preimplementation/backup-recovery.md).

## Batch 08G-1 offline protection boundary

Both activation gates remain closed. References default to null and never enroll sources. B10 must authenticate each scope, ARN and producer independently. The standard plan uses explicitly selected native database targets, warehouse namespaces, app-data or data-raw buckets and reviewed DynamoDB, EBS or EC2 inventory. Dynamic EBS requires the account and Region volume pattern plus project, env and backup=standard. It excludes explicit EBS selection. Legacy child tag fixtures remain separate. Local State needs no backend reference. Only STG/PROD may select the exact remote State bucket for continuous protection.

The backup and ops CMKs serve the vault and alert topic respectively. Source and recovery keys require separate evidence. No AWS-managed fallback, retention override, Vault Lock or air gap is enabled. The candidate exposes selection metadata without publishing vault-ref or backup-coverage. B09/B10 must reconcile the no-lock case and verify actual protection.

Restore testing requires STG/PROD approval, explicit static sources and typed isolated profiles. No arbitrary overrides or live targets are authorized. Config recording, dedicated A4 repository ownership, FGAC and encryption require independent review. Backup and Copy events use detail.state, Restore uses detail.status. FailedInvocations requires a distinct operations topic. EventBridge and encrypted SNS policy compatibility, subscriptions and delivery remain BLOCKED.
