# DEV vault-config root (pre-implementation asset)

Vault-side configuration through `infra/modules/vault_platform_config` when
`secrets_management = hashicorp_vault`. Committed `vault_platform_config = null`
creates nothing (M2a). Provider `hashicorp/vault ~> 5.14.0`; `vault_address`
(https only, **Root Override** local value), `vault_ca_cert_file` (local path) and
`skip_tls_verify = false` (**Module Fixed** in the root). The token is read from
`VAULT_TOKEN` in the operator environment only. Database dynamic credentials follow
`docs/preimplementation/vault-database-credentials.md`. Local backend (DEV rule). Not run.

Blockers: an initialized Vault (recovery key and root token custody procedure), a
token issuance procedure for the operator, the Vault BUSL-1.1 licence decision.
