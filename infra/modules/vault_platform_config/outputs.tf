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
