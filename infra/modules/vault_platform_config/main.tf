# Pre-implementation (local branch asset): Vault-side configuration for
# secrets_management = "hashicorp_vault", through the HashiCorp Vault provider.
#   - file audit device on the chart's audit volume
#   - Kubernetes auth method (Vault runs in-cluster: local service account JWT and CA)
#   - KV v2 mount "kv" and one read-only policy plus auth role per application namespace
# No secret value is read, written or output here: KV data is written by operators
# outside Terraform (Secrets Manager approach A applied to Vault).
# Evidence (registry.terraform.io/providers/hashicorp/vault 5.14.0 docs, read
# 2026-12-11): vault_audit, vault_auth_backend, vault_kubernetes_auth_backend_config,
# vault_kubernetes_auth_backend_role, vault_mount, vault_policy.

resource "vault_audit" "file" {
  type = "file"
  path = "file"
  options = {
    file_path = "/vault/audit/vault_audit.log"
  }
}

resource "vault_auth_backend" "kubernetes" {
  type        = "kubernetes"
  path        = "kubernetes"
  description = "EKS service account authentication (${var.name_prefix})"
}

resource "vault_kubernetes_auth_backend_config" "this" {
  backend              = vault_auth_backend.kubernetes.path
  kubernetes_host      = "https://kubernetes.default.svc"
  disable_local_ca_jwt = false
}

resource "vault_mount" "kv" {
  path        = "kv"
  type        = "kv"
  options     = { version = "2" }
  description = "Application configuration (KV v2)"
}

resource "vault_policy" "app_read" {
  for_each = var.applications
  name     = "${each.key}-app-read"
  policy   = <<-EOT
    path "${vault_mount.kv.path}/data/apps/${each.key}/*" {
      capabilities = ["read"]
    }
    path "${vault_mount.kv.path}/metadata/apps/${each.key}/*" {
      capabilities = ["read", "list"]
    }
  EOT
}

resource "vault_kubernetes_auth_backend_role" "app" {
  for_each                         = var.applications
  backend                          = vault_auth_backend.kubernetes.path
  role_name                        = "${each.key}-app"
  bound_service_account_names      = [each.value.service_account]
  bound_service_account_namespaces = [each.key]
  audience                         = "vault"
  token_policies                   = compact([vault_policy.app_read[each.key].name, try(vault_policy.app_database[each.key].name, "")])
  token_ttl                        = var.token_ttl_seconds
  token_max_ttl                    = var.token_ttl_seconds * 4
  depends_on                       = [vault_kubernetes_auth_backend_config.this]
}
