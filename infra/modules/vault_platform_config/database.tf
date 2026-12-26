# Pre-implementation (local branch asset): Vault database secrets engine for
# vault_dynamic_credentials = true (requires secrets_management = hashicorp_vault).
#
# Prepare the managed mount first. The operator must register and rotate the
# connection before Terraform provisions roles and credential-read policies.
#
# Resolves the earlier blocker "database dynamic credentials need the database root
# password in Terraform": Terraform manages only the mount, the roles and the read
# policies. The connection (plugin postgresql-database-plugin, connection URL,
# allowed_roles, the dedicated Vault database user) is written by an operator outside
# Terraform and the bootstrap password is immediately replaced with
# "vault write -force <mount>/rotate-root/<connection>", so no password ever reaches
# Terraform configuration, plan or state, and no write-only argument is used.
# The operator steps belong to the PROD operations documentation.
#
# Evidence (read 2026-12-11): Terraform Registry hashicorp/vault 5.14.0
# vault_database_secret_backend_role (name, backend, db_name = connection name,
# creation_statements, revocation_statements, default_ttl, max_ttl); Vault
# documentation "Database secrets engine" and "PostgreSQL database secrets engine"
# (rotate-root, a dedicated Vault user rather than the master user).

locals {
  database_roles = var.database_secrets == null ? {} : var.database_secrets.roles
}

resource "vault_mount" "database" {
  count       = var.database_mount_enabled || var.database_secrets != null ? 1 : 0
  path        = "database"
  type        = "database"
  description = "Dynamic database credentials (${var.name_prefix})"
}

resource "vault_database_secret_backend_role" "app" {
  for_each              = local.database_roles
  backend               = vault_mount.database[0].path
  name                  = each.key
  db_name               = var.database_secrets.connection_name
  creation_statements   = each.value.creation_statements
  revocation_statements = each.value.revocation_statements
  default_ttl           = each.value.default_ttl
  max_ttl               = each.value.max_ttl

  lifecycle {
    precondition {
      condition     = contains(keys(var.applications), each.value.application)
      error_message = "Each database role must belong to an application namespace in var.applications."
    }
  }
}

resource "vault_policy" "app_database" {
  for_each = { for app in distinct([for r in values(local.database_roles) : r.application]) : app => [for name, r in local.database_roles : name if r.application == app] }
  name     = "${each.key}-app-database"
  policy = join("\n", [for role in sort(each.value) : <<-EOT
    path "${vault_mount.database[0].path}/creds/${role}" {
      capabilities = ["read"]
    }
  EOT
  ])
}
