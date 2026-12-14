# Pre-implementation DEV root for Vault-side configuration (local branch asset),
# selected only with secrets_management = hashicorp_vault. vault_platform_config = null
# (committed default, M2a rule) creates nothing. The Vault token comes only from the
# operator environment (VAULT_TOKEN) on an approved workstation, never from tfvars,
# and the address and CA bundle are non-secret local values. TLS verification stays on.
# Separate state per environment, region and service (local backend for DEV).

variable "project" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "vault_address" {
  description = "Non-secret HTTPS Vault API base address (hostname or IPv4, optional port and trailing slash; no userinfo, path, query or fragment)."
  type        = string
  default     = "https://vault.invalid:8200"
  nullable    = false
  validation {
    condition     = can(regex("^https://[A-Za-z0-9.-]+(:[0-9]+)?/?$", var.vault_address))
    error_message = "vault_address must be a non-secret HTTPS base address (hostname or IPv4, optional port, no credentials, path, query or fragment)."
  }
}

variable "vault_ca_cert_file" {
  description = "Local path of the CA bundle that signed the Vault listener certificate (kubernetes/gitops/vault/certificate.template.yaml)."
  type        = string
  default     = null
}

variable "vault_platform_config" {
  description = "Vault configuration candidate: application namespaces, token TTL and optional database secrets engine."
  type = object({
    applications      = map(object({ service_account = string }))
    vendor_credentials = optional(map(object({
      namespace       = string
      service_account = string
    })), {})
    token_ttl_seconds = optional(number, 3600)
    database_mount_enabled = optional(bool, false)
    database_secrets = optional(object({
      connection_name = string
      roles = map(object({
        application           = string
        creation_statements   = list(string)
        revocation_statements = optional(list(string), [])
        default_ttl           = optional(number, 3600)
        max_ttl               = optional(number, 14400)
      }))
    }))
    # Pass 11: Vault side of the Raft snapshot CronJob; role <project>-raft-snapshot.
    raft_snapshot = optional(bool, true)
  })
  default = null
  validation {
    condition     = var.vault_platform_config == null
    error_message = "M2a draft only. vault_platform_config must remain null pending authorization."
  }
  validation {
    condition = var.vault_platform_config == null ? true : try(
      alltrue([
        for purpose, binding in var.vault_platform_config.vendor_credentials :
        binding.namespace == {
          datadog-agent        = "datadog"
          datadog-relay        = "${var.project}-observability"
          dynatrace            = "dynatrace"
          newrelic             = "${var.project}-observability"
          splunk-observability = "${var.project}-observability"
          appdynamics-otis     = "${var.project}-observability"
          pagerduty            = "monitoring"
        }[purpose] &&
        binding.service_account == "${var.project}-${purpose}-secret-sync" &&
        can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", binding.service_account))
      ]) &&
      length(distinct([
        for binding in var.vault_platform_config.vendor_credentials : jsonencode([binding.namespace, binding.service_account])
      ])) == length(var.vault_platform_config.vendor_credentials), false
    )
    error_message = "Each vendor requires its approved DEV namespace and a unique project-purpose-secret-sync ServiceAccount binding."
  }
  validation {
    condition = var.vault_platform_config == null ? true : try(local.selection_bound && (local.selection_functions.app_secrets_vault && (!var.vault_platform_config.database_mount_enabled || local.selection_functions.vault_dynamic_credentials) && (var.vault_platform_config.database_secrets == null || (var.vault_platform_config.database_mount_enabled && local.selection_functions.vault_dynamic_credentials)) && local.credential_catalog.schema_version == 2 && alltrue([for purpose, entry in var.vault_platform_config.vendor_credentials : local.credential_routes[purpose] && local.credential_catalog.entries[purpose].identity_purpose == purpose && length(local.credential_catalog.entries[purpose].keys) > 0 && local.credential_catalog.entries[purpose].namespace != null && entry.namespace == replace(local.credential_catalog.entries[purpose].namespace, "$${project}", var.project)])), false)
    error_message = "Require compatible scoped settings for vault_platform_config."
  }
}

provider "vault" {
  address         = var.vault_address
  ca_cert_file    = var.vault_ca_cert_file
  skip_tls_verify = false
}

module "vault_platform_config" {
  source   = "../../../../modules/vault_platform_config"
  for_each = var.vault_platform_config == null ? {} : { candidate = var.vault_platform_config }

  name_prefix       = "${var.project}-${local.environment}"
  applications      = each.value.applications
  vendor_credentials = each.value.vendor_credentials
  token_ttl_seconds = each.value.token_ttl_seconds
  database_mount_enabled = each.value.database_mount_enabled
  database_secrets  = each.value.database_secrets
  raft_snapshot     = each.value.raft_snapshot ? { role_name = "${var.project}-raft-snapshot" } : null
}

output "vault_platform_config_candidate" {
  value = { for k, m in module.vault_platform_config : k => { kubernetes_auth_path = m.kubernetes_auth_path, kv_mount_path = m.kv_mount_path, application_roles = m.application_roles, database_roles = m.database_roles, database_mount_path = m.database_mount_path, vendor_credential_bindings = m.vendor_credential_bindings } }
}

# The environment token of this root directory; materialized STG/PROD copies set
# their own (docs/preimplementation/environments/).
locals {
  environment = "dev"
}

output "hashicorp_vault_reference_candidate" {
  value = (
    local.selection_bound && local.selection_functions.app_secrets_vault &&
    var.selection_account_id != null && contains(keys(module.vault_platform_config), "candidate")
  ) ? {
    schema_version       = 1
    status               = "BLOCKED"
    activation_permitted = false
    scope = {
      project     = var.project
      environment = local.environment
      partition   = "aws"
      account_id  = var.selection_account_id
      region      = "ca-central-1"
    }
    selection_sha256     = local.selection_v1.sha256
    vault_address        = var.vault_address
    kubernetes_auth_path = module.vault_platform_config["candidate"].kubernetes_auth_path
    kv_mount_path        = module.vault_platform_config["candidate"].kv_mount_path
    application_roles    = module.vault_platform_config["candidate"].application_roles
    database_mount_path  = module.vault_platform_config["candidate"].database_mount_path
    database_roles       = module.vault_platform_config["candidate"].database_roles
  } : null
}
