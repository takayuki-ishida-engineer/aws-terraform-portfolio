variable "name_prefix" {
  description = "Required <project>-<env> prefix of groups, permissions, OIDC providers and identity mappings."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg or prod). Builds and mirrors write only in their own environment; publishing (a new build) is DEV only."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
  validation {
    condition     = endswith(var.name_prefix, "-${var.environment}")
    error_message = "name_prefix must end with the selected environment token."
  }
}

variable "github_repository" {
  description = "Required <owner>/<repository> whose workflows may exchange GitHub OIDC tokens. The owner is the JFrog GitHub OIDC organization."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}$", var.github_repository))
    error_message = "github_repository must be <owner>/<repository>."
  }
}

variable "repository_keys" {
  description = "Required Artifactory repository keys of this environment (artifactory_repositories output repository_keys): local (application images), mirror (mirrored upstream images)."
  type = object({
    local  = string
    mirror = string
  })
  nullable = false
  validation {
    condition     = alltrue([for k in [var.repository_keys.local, var.repository_keys.mirror] : can(regex("^[a-z][a-z0-9-]{1,62}$", k))])
    error_message = "repository keys must be lowercase Artifactory repository keys."
  }
  validation {
    condition = (
      var.repository_keys.local == "${var.name_prefix}-docker-local" &&
      var.repository_keys.mirror == "${var.name_prefix}-docker-mirror-local"
    )
    error_message = "repository_keys must match the environment-specific local and mirror repository names."
  }
}

variable "cluster_oidc" {
  description = "Optional Kubernetes OIDC issuer. The eks provider_suffix default preserves legacy naming only. It grants no trust and selects no cloud. Future callers must supply their own non-secret suffix."
  type = object({
    provider_suffix = optional(string, "eks")
    issuer_url      = string
    audience        = string
    subject         = string
  })
  default = null
  validation {
    condition = var.cluster_oidc == null ? true : try(
      can(regex("^https://[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+(/[A-Za-z0-9._~-]+)*/?$", var.cluster_oidc.issuer_url)) &&
      !can(regex("^https://[0-9]+(\\.[0-9]+){3}(/|$)", var.cluster_oidc.issuer_url)) &&
      !can(regex("/[.]+(/|$)", var.cluster_oidc.issuer_url)) &&
      can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.cluster_oidc.provider_suffix)) &&
      can(regex("^[a-z0-9][a-z0-9.-]{2,62}$", var.cluster_oidc.audience)) &&
      can(regex("^system:serviceaccount:[a-z0-9-]{1,63}:[a-z0-9-]{1,63}$", var.cluster_oidc.subject)),
      false
    )
    error_message = "cluster_oidc needs an exact HTTPS DNS issuer, a valid provider suffix, a DNS-like audience and an exact system:serviceaccount subject."
  }
}

variable "token_lifetimes" {
  description = "Access-token lifetimes in seconds per identity. Publish and mirror jobs (build, scan, push, sign) must finish within one token; the read identities refresh."
  type = object({
    publish = optional(number, 3600)
    mirror  = optional(number, 3600)
    promote = optional(number, 1800)
    read    = optional(number, 900)
    cluster = optional(number, 3600)
  })
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for v in values(var.token_lifetimes) : v >= 300 && v <= 3600 && floor(v) == v])
    error_message = "token lifetimes must be whole seconds from 300 to 3600 (no long-lived tokens)."
  }
}
