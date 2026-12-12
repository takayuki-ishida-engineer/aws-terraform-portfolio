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
