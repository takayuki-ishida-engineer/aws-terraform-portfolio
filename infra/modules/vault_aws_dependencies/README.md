# vault_aws_dependencies and vault_platform_config (pre-implementation, local branch)

Technology Selection `secrets_management = hashicorp_vault` (ALT; AWS Secrets Manager
stays the default). Self-managed Vault on EKS with the `hashicorp/vault` Helm chart
(HA Raft, 3 replicas, TLS, awskms auto-unseal) and Vault Secrets Operator. See
`kubernetes/gitops/vault/` for chart candidates and values.

## vault_aws_dependencies (AWS provider)

| Setting | Value | Source |
| --- | --- | --- |
| KMS key / alias | `<prefix>-kms-vault-unseal`, rotation on, `prevent_destroy` | Module Fixed |
| Role | `<prefix>-role-vault-server`, Pod Identity trust | Module Fixed |
| Permission | `kms:Encrypt`, `kms:Decrypt`, `kms:DescribeKey` on the unseal key only | Module Fixed |
| `vault_namespace` / `vault_service_account` | `vault` / `vault` | Module Default |
| `key_deletion_window_days` | 30 | Module Default |

Outputs: `unseal_key_arn`, `server_role_arn`, `helm_seal_inputs`.

## vault_platform_config (Vault provider 5.14.0)

| Setting | Value | Source |
| --- | --- | --- |
| Audit device | `file` at `/vault/audit/vault_audit.log` | Module Fixed |
| Auth method | `kubernetes` at path `kubernetes`, in-cluster CA and JWT | Module Fixed |
| Secrets engine | KV v2 at `kv` | Module Fixed |
| Per-application policy | read `kv/data/apps/<ns>/*`, read/list metadata | Module Fixed |
| Role audience | `vault` (matches VaultAuth `audiences`) | Module Fixed |
| `applications` | `{}` | Module Default |
| `token_ttl_seconds` | 3600 (max TTL x4) | Module Default |

## Blockers and dependencies

- License: Vault 1.15 and later is BUSL-1.1. Adoption needs Owner license acceptance.
- `vault operator init` creates recovery keys and an initial root token outside
  Terraform; their custody is undefined. The Vault provider needs a token supplied
  outside the repository (for example `VAULT_TOKEN` on an operator workstation).
- `vault_dynamic_credentials` (OPTIONAL) is not implemented: the database secrets
  engine needs the database root password in Terraform configuration, which the
  Secrets Manager approach A rule forbids, and write-only arguments are prohibited.
- Pod Identity credentials with the Vault awskms seal rely on the AWS SDK default
  chain and are NOT_TESTED.

Evidence (read 2026-12-11): Vault docs "awskms seal", "Integrated storage", Vault Helm
configuration; Vault provider 5.14.0 resource docs; Vault Secrets Operator API
reference (`secrets.hashicorp.com/v1beta1`).
