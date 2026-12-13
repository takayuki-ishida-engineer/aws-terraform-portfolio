# Pass 11: Vault side of the daily Raft snapshot job (backup-recovery.md, Vault row).
# Least privilege: the policy can only read the snapshot endpoint, the role binds one
# ServiceAccount in one namespace, and its token lives 10 minutes (the job's projected
# token lifetime), enough for one snapshot. Restore uses a separate break-glass policy
# that is not managed here.

resource "vault_policy" "raft_snapshot" {
  count  = var.raft_snapshot == null ? 0 : 1
  name   = var.raft_snapshot.role_name
  policy = <<-EOT
    path "sys/storage/raft/snapshot" {
      capabilities = ["read"]
    }
  EOT
}

resource "vault_kubernetes_auth_backend_role" "raft_snapshot" {
  count                            = var.raft_snapshot == null ? 0 : 1
  backend                          = vault_auth_backend.kubernetes.path
  role_name                        = var.raft_snapshot.role_name
  bound_service_account_names      = [var.raft_snapshot.service_account]
  bound_service_account_namespaces = [var.raft_snapshot.namespace]
  audience                         = "vault"
  token_policies                   = [vault_policy.raft_snapshot[0].name]
  token_ttl                        = 600
  token_max_ttl                    = 600
  depends_on                       = [vault_kubernetes_auth_backend_config.this]
}
