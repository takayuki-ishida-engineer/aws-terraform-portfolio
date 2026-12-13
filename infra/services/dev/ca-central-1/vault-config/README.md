# DEV vault-config root (pre-implementation asset)

Vault-side configuration through `infra/modules/vault_platform_config` when
`secrets_management = hashicorp_vault`. Committed `vault_platform_config = null`
creates nothing (M2a). Provider `hashicorp/vault ~> 5.14.0`; `vault_address`
(non-secret HTTPS base address (hostname or IPv4, optional port and trailing slash),
no userinfo, path, query or fragment, Root Override local value), `vault_ca_cert_file` (local path) and
`skip_tls_verify = false` (fixed by the root provider configuration). The token is read from
`VAULT_TOKEN` in the operator environment only. Database dynamic credentials follow
`docs/preimplementation/vault-database-credentials.md`. Local backend (DEV rule). Not run.

Blockers: an initialized Vault (recovery key and root token custody procedure), a
token issuance procedure for the operator, the Vault BUSL-1.1 licence decision.


## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template. Terraform
does not load it automatically. Only after separate Owner authorization,
place approved non-secret overrides in this directory's untracked
`local.auto.tfvars`. Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `project` | `project` | Root Override | DUMMY / EXTERNAL INPUT. Replace with the approved project name |
| `vault_address` | `https://vault.invalid:8200` | Root default | DUMMY / EXTERNAL INPUT. Place the approved non-secret base address only in untracked `local.auto.tfvars` |
| `vault_ca_cert_file` | `null` | Root default | EXTERNAL INPUT. Approved local CA bundle path |
| `vault_platform_config` | `null` | Root Override | M2a candidate |
| `applications` | Required map | EXTERNAL INPUT | Each application requires `service_account` |
| `token_ttl_seconds` | `3600` | Root default | Optional token lifetime in seconds |
| `raft_snapshot` | `true` | Root default | Optional within the candidate. Snapshot activation remains blocked |
| `database_mount_enabled` | `false` | Root default | Set true only after separate approval and retain through role changes |
| `database_secrets` | `null` | Root default | No database roles or credential-read policies. A supplied object also requests the mount and requires an approved connection |
| `database_secrets.connection_name` | Required with database secrets | EXTERNAL INPUT | Approved connection |
| `database_secrets.roles` | Required with database secrets | EXTERNAL INPUT | Map keyed by role name |
| `roles[name].application` | Required | EXTERNAL INPUT | Application reference |
| `roles[name].creation_statements` | Required | EXTERNAL INPUT | Approved statement list |
| `roles[name].revocation_statements` | `[]` | Root default | Optional statement list |
| `roles[name].default_ttl` | `3600` | Root default | Optional lifetime in seconds |
| `roles[name].max_ttl` | `14400` | Root default | Optional maximum lifetime in seconds |

Fields from `applications` onward belong to `vault_platform_config`. Nested
defaults apply only when the enclosing object is supplied. Vault initialization,
secret engine setup, database credentials, snapshot activation and licensing
remain unapproved. TLS verification stays enabled. See the
[Vault module](../../../../modules/vault_platform_config/README.md).

M2a keeps `vault_platform_config` null. The nested flag cannot bypass it.
Future staging starts with the managed mount alone, followed by external
connection registration and rotation, then managed roles and policies.
Keep the flag true even while roles are absent to avoid mount removal.
The candidate output `database_mount_path` provides metadata only. Establish
connection readiness separately as described in the
[database runbook](../../../../../docs/preimplementation/vault-database-credentials.md).
