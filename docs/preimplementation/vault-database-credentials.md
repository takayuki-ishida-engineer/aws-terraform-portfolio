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
| Database mount, roles, creds policies (`vault_platform_config.database_secrets`) | Terraform (`vault-config` root) | No |
| Dedicated database user for Vault | Database owner (SQL, outside Terraform) | Bootstrap password, short-lived |
| Connection configuration | Operator (Vault CLI) | Bootstrap password, replaced at once |
| Root credential rotation | Operator (`rotate-root`) | No (Vault-generated, never shown) |
| Application credentials | Vault leases via VSO `VaultDynamicSecret` | Lease only, in the cluster |

## Order

1. Apply the `vault-config` root with `database_secrets = null` (KV, Kubernetes auth).
2. The database owner creates a dedicated PostgreSQL login for Vault (not the RDS
   master user) with only the privilege to create and drop the application login
   roles and grant the reviewed group roles. The master secret stays with RDS
   (`manage_master_user_password`) and is never given to Vault or an application.
3. From an approved operator workstation, the operator writes the connection: plugin
   `postgresql-database-plugin`, a connection URL using `{{username}}`/`{{password}}`
   templating with `sslmode=verify-full` and the RDS CA, `allowed_roles` limited to the
   reviewed role names, and the bootstrap credentials entered interactively.
4. The operator immediately runs `vault write -force database/rotate-root/<connection>`;
   afterwards only Vault knows the Vault user's password. The bootstrap value is
   discarded.
5. Apply the `vault-config` root with `database_secrets` naming that connection.
6. Applications read `database/creds/<role>` through Vault Secrets Operator.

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
