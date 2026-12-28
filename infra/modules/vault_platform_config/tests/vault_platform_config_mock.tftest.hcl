# Pre-implementation native test candidate (not run). Mock Vault provider only; no
# Vault server or token is contacted.
mock_provider "vault" {}

variables {
  name_prefix  = "test-dev"
  applications = { "test-app" = { service_account = "test-application" } }
}

run "kv_and_kubernetes_auth_only_by_default" {
  command = plan
  assert {
    condition     = length(vault_mount.database) == 0 && length(vault_database_secret_backend_role.app) == 0 && length(vault_policy.app_database) == 0
    error_message = "No database secrets engine may exist without database_secrets."
  }
  assert {
    condition     = vault_kubernetes_auth_backend_role.app["test-app"].role_name == "test-app-app" && vault_kubernetes_auth_backend_role.app["test-app"].audience == "vault"
    error_message = "The application auth role must be <namespace>-app with audience vault."
  }
  assert {
    condition     = vault_kubernetes_auth_backend_role.app["test-app"].token_policies == toset(["test-app-app-read"])
    error_message = "Only the KV read policy is attached without database roles."
  }
}

run "database_roles_add_creds_policy" {
  command = plan
  variables {
    database_secrets = {
      connection_name = "app-postgres"
      roles = {
        "sample-api-rw" = {
          application         = "test-app"
          creation_statements = ["CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}' INHERIT;", "GRANT app_rw TO \"{{name}}\";"]
        }
      }
    }
  }
  assert {
    condition     = vault_mount.database[0].type == "database" && vault_database_secret_backend_role.app["sample-api-rw"].db_name == "app-postgres"
    error_message = "Roles must reference the operator-configured connection."
  }
  assert {
    condition     = vault_database_secret_backend_role.app["sample-api-rw"].default_ttl == 3600 && vault_database_secret_backend_role.app["sample-api-rw"].max_ttl == 14400
    error_message = "Default lease TTLs are 1 h / 4 h."
  }
  assert {
    condition     = contains(vault_kubernetes_auth_backend_role.app["test-app"].token_policies, "test-app-app-database")
    error_message = "The application role must receive its database creds policy."
  }
}

run "rejects_superuser_grant" {
  command = plan
  variables {
    database_secrets = {
      connection_name = "app-postgres"
      roles = {
        "bad" = {
          application         = "test-app"
          creation_statements = ["CREATE ROLE \"{{name}}\" WITH LOGIN SUPERUSER PASSWORD '{{password}}';"]
        }
      }
    }
  }
  expect_failures = [var.database_secrets]
}

run "rejects_unbounded_ttl" {
  command = plan
  variables {
    database_secrets = {
      connection_name = "app-postgres"
      roles = {
        "long" = {
          application         = "test-app"
          creation_statements = ["CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}';"]
          max_ttl             = 604800
        }
      }
    }
  }
  expect_failures = [var.database_secrets]
}

run "rejects_role_for_unknown_application" {
  command = plan
  variables {
    database_secrets = {
      connection_name = "app-postgres"
      roles = {
        "orphan" = {
          application         = "other-app"
          creation_statements = ["CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}';"]
        }
      }
    }
  }
  expect_failures = [vault_database_secret_backend_role.app]
}
