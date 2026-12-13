# Vault dynamic database credentials: operator runbook candidate (local branch)

Applies only when the Owner selects `secrets_management = hashicorp_vault` and
`vault_dynamic_credentials = true`. It is a design candidate: nothing here has been
run, and no step is authorized by this document.

## Why the connection is outside Terraform

The Secrets Manager approach A rule forbids secret values in Terraform configuration,
plan and state, and write-only arguments are not used. Vault's database connection
needs a password for the database user Vault manages. The split below keeps that
password out of Terraform entirely:

| Step | Owner | Holds a secret value |
| --- | --- | --- |
| Database mount (`vault_platform_config.database_mount_enabled`) | Terraform (`vault-config` root) | No |
| Dedicated database user for Vault | Database owner (SQL, outside Terraform) | Bootstrap password, short-lived |
| Connection configuration | Operator (Vault CLI) | Bootstrap password, replaced at once |
| Root credential rotation | Operator (`rotate-root`) | No (Vault-generated, never shown) |
| Database roles and credential-read policies (`vault_platform_config.database_secrets`) | Terraform (`vault-config` root) | No |
| Application credentials | Vault leases via VSO `VaultDynamicSecret` | Lease only, in the cluster |

## Order

1. After separate Owner authorization, prepare the `vault-config` root with `vault_platform_config.database_mount_enabled = true` and `vault_platform_config.database_secrets = null`. Keep all other approved settings. Terraform owns the database mount at `database/`; the stage has no database roles or credential-read policies. A successful authorized mount operation and its non-secret `database_mount_path` output are prerequisites for the next stage; this document authorizes no operation.
2. The database owner prepares a dedicated PostgreSQL login (not the RDS master login), granting only the privileges necessary for the reviewed application login roles and reviewed group roles. Bootstrap credential remains outside Terraform.
3. Only after the mount is present, the operator registers the connection using `postgresql-database-plugin`, approved URL with `{{username}}` / `{{password}}` placeholders, `sslmode=verify-full`, approved RDS CA, exact `allowed_roles` and external bootstrap credential. The connection must be reachable and configured under the managed mount. Do not use a Terraform data source to read the connection secret.
4. The operator rotates the bootstrap credential through Vault's documented `rotate-root` operation and discards the bootstrap value. Establish authorized connection readiness before the next stage; the mount output alone is not readiness evidence.
5. Keep `database_mount_enabled = true` and supply the approved non-null `database_secrets` object with matching connection name and reviewed role statements. Terraform manages roles and scoped policies under the same mount. Never create a second mount or switch state ownership. No role or policy operation is authorized by this document.
6. After separate verification and activation approval, applications obtain leases through the existing Vault Secrets Operator contract. Lease delivery, runtime rotation and revocation are not verified by this change.

The RDS master secret stays with RDS (`manage_master_user_password`) and
must never be given to Vault or an application.

## Recovery and limits

- If the Vault user's password must be reset, repeat steps 3-4; Terraform is not
  involved.
- Lease revocation statements should drop the generated login; leases expire at the
  role's `max_ttl` (at most 24 h by validation).
- The connection name, role names and statements are reviewed inputs; the SQL for the
  Vault user is a database owner deliverable and is not in this repository.
- IAM database authentication (`infra/modules/workload_identity`) remains the default
  path with `secrets_management = aws_secrets_manager`; this runbook is the Vault
  alternative, not an addition.
- Keep `database_mount_enabled = true` even when temporarily removing all
  roles. Never disable both inputs just to change roles. Removing the mount
  can revoke leases and delete connection configuration. Decommissioning
  needs separate approval and recovery planning. M2a remains in force and
  all steps are future candidates only.
