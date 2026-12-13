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

## Stage 6 delivery contract (B07B-4, inactive)

The six stages above and the M2a gate still apply. O-29 remains unapproved.
There are no default creation or revocation grants. A keyword guard cannot
approve arbitrary SQL. Require external review of role SQL, the dedicated
Vault database user, exact `allowed_roles`, connection readiness, TLS
`verify-full` and the approved CA before delivery.

### Selection and projection

B09/B10 must require explicit database selection, database readiness,
`secrets_management = hashicorp_vault` and `vault_dynamic_credentials = true`.
Resolve `vault_database_credential_path` from exactly one trusted same-scope
`database_roles` output with mount `database`, application `${project}-app`
and relative path `creds/<approved-role>`. Reject missing, duplicate, foreign
or conflicting bindings. Use the existing namespace's VaultAuth `app` and
application role `${project}-app-app` bound to `${project}-application`
with audience `vault`. Require the exact credential-read policy.

The candidate `kubernetes/gitops/vault/app-database-sync.template.yaml`
projects only username and password to the same-namespace Opaque Secret
`app-db-credentials`. Require exclusive ownership, encryption at rest,
restricted RBAC and admission, verified VSO TLS and short-lived authentication.
Confirm actual key completeness and reconciliation. B07B-5/B11 must establish
fixed VSO 2.0.0 CRD and behavior compatibility before adoption. The
[current API](https://developer.hashicorp.com/vault/docs/deploy/kubernetes/vso/api-reference)
and [transformation guide](https://developer.hashicorp.com/vault/docs/deploy/kubernetes/vso/secret-transformation)
cannot establish pinned compatibility.

The database auth projection remains blocked. Select exactly one of
`database-vault` and `database-iam` for this consumer. Exclude IAM user
configuration and any `rds-db:connect` grant for the dynamic consumer.
No overlay enables this component here. Require the complete read-only
Secret volume at `/mnt/db-credentials` without subPath, mode 0440 and
fsGroup 65532. Confirm coherent AtomicWriter projection and actual readability
as UID/GID 65532. Existing Vault app-config mode 0400 readability remains a
separate blocker requiring a scoped correction.

### Session and lease safety

With `DB_AUTH_MODE=vault_dynamic`, each database readiness call reads both
fields from one generation before consulting the 15-second cache. A generation
swap permits one new snapshot attempt. Invalid input closes the session and
fails readiness. A changed pair, clock reversal or expired session forces
reconnection. Unchanged sessions are checked again after cache expiry.
JDBC and Java strings cannot guarantee erasure.

Ten minutes is only a connection age ceiling. Existing role TTLs can be
as short as 300 seconds. Block activation until B10/B11 enforce independently
verified VSO health, current lease freshness, maximum staleness and a shorter
approved connection lifetime where necessary. File timestamps and successful
queries cannot prove lease validity. Renewal at 67% need not rotate credentials.
PostgreSQL sessions may survive expiry or revocation. Require coordinated
rotation, revocation, projection delay and reconnect testing before activation.
Neither immediate revocation nor uninterrupted service is guaranteed.

### Controlled retirement

`revoke: false` avoids automatic revocation on accidental resource deletion.
Normal [lease expiry](https://developer.hashicorp.com/vault/docs/concepts/lease)
still applies. Under separate authority, stop consumers, have the operator
explicitly revoke the lease through the approved procedure, confirm revocation
and removal of sessions and generated roles, then remove the VaultDynamicSecret
and destination. Preserve the mount under the existing lifecycle contract.
Never include lease IDs, credentials, tokens or fingerprints in evidence.
