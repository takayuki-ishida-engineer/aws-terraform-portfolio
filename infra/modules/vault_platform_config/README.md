# vault_platform_config (pre-implementation, local branch)

Vault-side configuration for `secrets_management = hashicorp_vault`, through the
HashiCorp Vault provider (5.14.0). Used by the `vault-config` root after the Vault
server (`kubernetes/gitops/vault/`) is initialized. No secret value is read, written
or output.

| Setting | Value | Source |
| --- | --- | --- |
| Audit device | file, `/vault/audit/vault_audit.log` | Module Fixed |
| Auth method | Kubernetes at `kubernetes`, in-cluster host and local CA/JWT | Module Fixed |
| KV v2 mount | `kv`; read policy `apps/<namespace>/*` per application | Module Fixed |
| Application auth role | `<namespace>-app`, audience `vault` | Module Fixed |
| `applications` | `{}` | Module Default / Root Override |
| `token_ttl_seconds` | 3600 (max TTL ×4) | Module Default |
| `database_secrets` | `null` (no database mount) | Module Default |
| `raft_snapshot` (pass 11) | `null`. When set: a policy that can only `read` `sys/storage/raft/snapshot`, and Kubernetes role `<project>-raft-snapshot` bound to `vault/vault-raft-snapshot`, token TTL 600 s | Module Default / Module Fixed |
| Database mount / role TTL | `database`; 3600 s default, 14400 s max (≤ 86400) | Module Fixed / Module Default |

`database_secrets` (for `vault_dynamic_credentials = true`) creates the database
mount, one role per entry referencing the operator-configured connection, and a
`<namespace>-app-database` policy attached to that application's auth role. Roles
granting SUPERUSER, CREATEROLE, CREATEDB or `rds_superuser` are refused. The connection
and its bootstrap password never pass through Terraform; see
`docs/preimplementation/vault-database-credentials.md`.

Outputs: `kubernetes_auth_path`, `kv_mount_path`, `application_roles`,
`database_roles`.

Limits: provider authentication needs a Vault token supplied outside the repository
(blocker); Vault 1.15+ is BUSL-1.1 (Owner license decision); runtime behaviour is
NOT_VERIFIED here.
