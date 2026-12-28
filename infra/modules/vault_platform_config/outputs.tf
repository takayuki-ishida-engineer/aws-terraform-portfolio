output "kubernetes_auth_path" {
  description = "Mount path of the Kubernetes auth method (VaultAuth spec.mount)."
  value       = vault_auth_backend.kubernetes.path
}

output "kv_mount_path" {
  description = "KV v2 mount path (VaultStaticSecret spec.mount)."
  value       = vault_mount.kv.path
}

output "application_roles" {
  description = "Kubernetes auth role per application namespace."
  value       = { for k, r in vault_kubernetes_auth_backend_role.app : k => r.role_name }
}

output "database_roles" {
  description = "Dynamic database credential paths per Vault role (VaultDynamicSecret spec.mount/path), or empty."
  value       = { for k, r in vault_database_secret_backend_role.app : k => { mount = r.backend, path = "creds/${k}", application = local.database_roles[k].application } }
}

output "database_mount_path" {
  description = "Configured database secrets engine mount path, or null when absent. Does not establish connection readiness."
  value       = length(vault_mount.database) == 0 ? null : vault_mount.database[0].path
}

output "vendor_credential_bindings" {
  description = "Vendor role and KV metadata for later trusted binding. No readiness assertion."
  value = {
    for purpose, role in vault_kubernetes_auth_backend_role.vendor : purpose => {
      namespace       = var.vendor_credentials[purpose].namespace
      service_account = var.vendor_credentials[purpose].service_account
      role_name       = role.role_name
      policy_name     = vault_policy.vendor_read[purpose].name
      auth_mount      = role.backend
      kv_mount        = vault_mount.kv.path
      kv_path         = "vendors/${purpose}/credential"
      audience        = role.audience
    }
  }
}
