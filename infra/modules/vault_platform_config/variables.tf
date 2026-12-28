variable "name_prefix" {
  description = "Required <project>-<env> naming prefix (descriptions only)."
  type        = string
  nullable    = false
}

variable "applications" {
  description = "Application namespaces (key) and the service account allowed to read apps/<namespace>/* from KV v2."
  type = map(object({
    service_account = string
  }))
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for k, v in var.applications : can(regex("^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", k)) && can(regex("^[a-z0-9]([-.a-z0-9]*[a-z0-9])?$", v.service_account))])
    error_message = "applications keys and service accounts must be DNS-1123 names."
  }
}

variable "token_ttl_seconds" {
  description = "Vault token TTL issued to application roles (max TTL is four times this)."
  type        = number
  default     = 3600
  nullable    = false
  validation {
    condition     = var.token_ttl_seconds >= 300 && var.token_ttl_seconds <= 86400
    error_message = "token_ttl_seconds must be 300-86400."
  }
}

variable "database_mount_enabled" {
  description = "Prepare the database secrets engine mount before the operator registers its connection. Keep true through the separately authorized mount and role stages. A non-null database_secrets also requires the mount."
  type        = bool
  default     = false
  nullable    = false
}

variable "database_secrets" {
  description = "Optional database secrets engine: the operator-configured connection name and roles (key = Vault role name). null creates no roles or credential-read policies; the mount can be prepared independently with database_mount_enabled."
  type = object({
    connection_name = string
    roles = map(object({
      application           = string
      creation_statements   = list(string)
      revocation_statements = optional(list(string), [])
      default_ttl           = optional(number, 3600)
      max_ttl               = optional(number, 14400)
    }))
  })
  default = null
  validation {
    condition     = var.database_secrets == null || (can(regex("^[a-z][a-z0-9-]{1,62}$", var.database_secrets.connection_name)) && length(var.database_secrets.roles) > 0)
    error_message = "database_secrets needs a lowercase connection name and at least one role."
  }
  validation {
    condition     = var.database_secrets == null || alltrue([for k, r in var.database_secrets.roles : can(regex("^[a-z][a-z0-9-]{1,62}$", k)) && length(r.creation_statements) > 0 && r.default_ttl >= 300 && r.max_ttl >= r.default_ttl && r.max_ttl <= 86400])
    error_message = "Each role needs a lowercase name, creation statements, default_ttl >= 300 and default_ttl <= max_ttl <= 86400."
  }
  validation {
    condition     = var.database_secrets == null || alltrue([for r in values(var.database_secrets.roles) : !anytrue([for s in r.creation_statements : can(regex("(?i)(superuser|createrole|createdb|rds_superuser)", s))])])
    error_message = "Dynamic database roles must not grant SUPERUSER, CREATEROLE, CREATEDB or rds_superuser."
  }
}

variable "raft_snapshot" {
  description = "Optional Vault side of the Raft snapshot CronJob (kubernetes/gitops/vault/raft-snapshot.template.yaml, pass 11): role_name must equal the job's VAULT_ROLE (<project>-raft-snapshot). The role binds only the job's ServiceAccount in the vault namespace and its policy can only read sys/storage/raft/snapshot. null creates nothing."
  type = object({
    role_name       = string
    service_account = optional(string, "vault-raft-snapshot")
    namespace       = optional(string, "vault")
  })
  default = null
  validation {
    condition     = var.raft_snapshot == null || (can(regex("^[a-z][a-z0-9-]{1,62}-raft-snapshot$", try(var.raft_snapshot.role_name, ""))) && can(regex("^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", try(var.raft_snapshot.service_account, ""))) && can(regex("^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", try(var.raft_snapshot.namespace, ""))))
    error_message = "raft_snapshot.role_name must be <project>-raft-snapshot and the service account and namespace DNS-1123 names."
  }
}

variable "vendor_credentials" {
  description = "Projected Kubernetes identities for dedicated vendor KV v2 reads. No credential values."
  type = map(object({
    namespace       = string
    service_account = string
  }))
  default  = {}
  nullable = false

  validation {
    condition = alltrue([
      for purpose in keys(var.vendor_credentials) :
      contains([
        "datadog-agent", "datadog-operator", "datadog-relay", "dynatrace", "newrelic", "splunk-observability",
        "appdynamics-otis", "sumologic", "solarwinds", "pagerduty"
      ], purpose) && !contains(["sumologic", "solarwinds"], purpose)
    ])
    error_message = "Each vendor purpose must be known and have approved placement. Sumo Logic and SolarWinds remain blocked."
  }
  validation {
    condition = alltrue([
      for binding in var.vendor_credentials : try(
        can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", binding.namespace)) &&
        can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", binding.service_account)) &&
        binding.service_account != "default" &&
        !contains(local.vendor_reserved_namespaces, binding.namespace), false
      )
    ])
    error_message = "Vendor namespace and ServiceAccount must be DNS labels up to 63 characters. Reserved namespaces and default ServiceAccounts are forbidden."
  }
  validation {
    condition = try(alltrue([
      for vendor_pairs in [[for binding in var.vendor_credentials : try(jsonencode([binding.namespace, binding.service_account]), null)]] : alltrue([
        for vendor_pairs_unique in [length(distinct(vendor_pairs)) == length(vendor_pairs) && length(setintersection(toset(vendor_pairs), toset(local.other_pairs))) == 0] : (length(var.vendor_credentials) == 0 ? true : vendor_pairs_unique)
      ])
    ]), false)
    error_message = "Vendor namespace and ServiceAccount pairs must be unique and disjoint from applications and Raft snapshots."
  }
}
