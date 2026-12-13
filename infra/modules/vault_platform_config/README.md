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
| `database_mount_enabled` | `false`. Set true for mount-only preparation. Roles require the operator-configured connection | Module Default |
| `database_secrets` | `null` (no database roles or credential-read policies) | Module Default |
| `raft_snapshot` (pass 11) | `null`. When set: a policy that can only `read` `sys/storage/raft/snapshot`, and Kubernetes role `<project>-raft-snapshot` bound to `vault/vault-raft-snapshot`, token TTL 600 s | Module Default / Module Fixed |
| Database mount / role TTL | `database`; 3600 s default, 14400 s max (≤ 86400) | Module Fixed / Module Default |

For a future authorized `vault_dynamic_credentials` deployment:

1. Set `database_mount_enabled = true` with `database_secrets = null` to
   prepare `vault_mount.database[0]` at `database/`. Applications receive
   no database credential policy at this stage.
2. The operator registers the connection and rotates the bootstrap credential
   outside Terraform. Establish connection readiness before configuring roles.
3. Keep the flag true and supply reviewed `database_secrets` for one role
   per entry and scoped `<namespace>-app-database` policies on application
   auth roles. The SQL guard rejects selected privilege keywords. It cannot
   establish least privilege. Review all statements separately.

For compatibility, a non-null role configuration also requests the mount
when the flag is false. The connection prerequisite still applies. Keep
the flag true after preparation even when temporarily removing all roles.
Disabling both inputs would propose mount removal, risking lease revocation
and loss of connection configuration. Decommissioning requires separate
explicit lifecycle approval and recovery planning. See
`docs/preimplementation/vault-database-credentials.md`.

Outputs: `kubernetes_auth_path`, `kv_mount_path`, `application_roles`,
`database_roles`, `database_mount_path` (path or null, no readiness guarantee).

Limits: provider authentication needs a Vault token supplied outside the repository
(blocker); Vault 1.15+ is BUSL-1.1 (Owner license decision); runtime behaviour is
NOT_VERIFIED here.

## Static vendor credentials (inactive candidate)

`vendor_credentials` defaults to `{}`. Dummy shape only, without selecting a vendor:

```hcl
vendor_credentials = {
  "datadog-agent" = { namespace = "datadog", service_account = "project-datadog-agent-secret-sync" }
}
```

Each purpose binds one namespace and ServiceAccount at the Kubernetes auth
mount `kubernetes` with audience `vault`. Role `vendor-<purpose>` receives
`vendor-<purpose>-read` for read access to `kv/data/vendors/<purpose>/credential`
only. Review Vault's standard default policy for token self-operations and
exclude broader inherited entity, group or custom grants before use.
`vendor_credential_bindings` exposes metadata only. It cannot establish selection,
environment scope, or readiness.

External custodians must maintain a dedicated KV v2 path per purpose and verify
the exact catalog string keys without disclosing values. Require a separate VSO
operator identity, reviewed private CA and TLS verification, scoped RBAC for
short-lived ServiceAccount token requests and admission controls over references
and writers. Refuse competing CSI or manual ownership. The pinned VSO chart,
CRD and reconciliation behavior remain unverified.
