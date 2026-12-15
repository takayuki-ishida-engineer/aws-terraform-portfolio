# Pre-implementation DEV root for JFrog Artifactory repositories (local branch asset),
# selected only with artifact_registry = jfrog_artifactory (ECR stays the default).
# artifactory_repositories = null (committed default, M2a rule) creates nothing. The
# access token comes only from the operator environment (JFROG_ACCESS_TOKEN), never
# from tfvars; the instance URL is a non-secret local value.

variable "project" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "artifactory_url" {
  description = "Base URL of the existing Artifactory instance (https only)."
  type        = string
  # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars; no live instance is configured
  default     = "https://artifactory.invalid"
  nullable    = false
  validation {
    condition     = can(regex("^https://[a-z0-9.-]+(/artifactory)?/?$", var.artifactory_url))
    error_message = "artifactory_url must be an https base URL without credentials."
  }
}

variable "artifactory_repositories" {
  description = "Docker repository candidate: optional upstream registry, retention and Xray indexing."
  type = object({
    upstream_registry_url = optional(string)
    tag_retention         = optional(number, 10)
    max_unique_tags       = optional(number, 50)
    xray_index            = optional(bool, false)
  })
  default = null
  validation {
    condition     = var.artifactory_repositories == null
    error_message = "M2a draft only. artifactory_repositories must remain null pending authorization."
  }
  validation {
    condition = var.artifactory_repositories == null ? true : try(local.selection_bound && (local.selection_functions.registry_artifactory_app), false)
    error_message = "Require compatible scoped settings for artifactory_repositories."
  }
}

variable "artifactory_oidc" {
  description = "Pass 11: short-lived OIDC access for the workflow candidates and the in-cluster pull-secret refresher (infra/modules/jfrog_platform_oidc). Requires artifactory_repositories."
  type = object({
    github_repository = string
    cluster_oidc = optional(object({
      issuer_url = string
      audience   = string
      subject    = string
    }))
  })
  default = null
  validation {
    condition     = var.artifactory_oidc == null
    error_message = "M2a draft only. artifactory_oidc must remain null pending authorization."
  }
  validation {
    condition     = var.artifactory_oidc == null || var.artifactory_repositories != null
    error_message = "artifactory_oidc requires artifactory_repositories."
  }
  validation {
    condition = var.artifactory_oidc == null ? true : (
      var.artifactory_oidc.cluster_oidc == null ? true : can(regex("^https://oidc\\.eks\\.ca-central-1\\.amazonaws\\.com/id/[A-F0-9]{32}$", var.artifactory_oidc.cluster_oidc.issuer_url))
    )
    error_message = "The cluster issuer must be an exact ca-central-1 EKS OIDC issuer."
  }
  validation {
    condition = var.artifactory_oidc == null ? true : try(local.selection_bound && (local.selection_functions.registry_artifactory_app && var.artifactory_repositories != null), false)
    error_message = "Require compatible scoped settings for artifactory_oidc."
  }
}

provider "artifactory" {
  url = var.artifactory_url
}

# jfrog/platform (pass 11) manages OIDC integrations, identity mappings, groups and
# permissions on the same instance. Like the artifactory provider it reads the access
# token only from the operator environment (JFROG_ACCESS_TOKEN), never from tfvars.
provider "platform" {
  url = var.artifactory_url
}

module "artifactory_repositories" {
  source   = "../../../../modules/artifactory_repositories"
  for_each = var.artifactory_repositories == null ? {} : { candidate = var.artifactory_repositories }

  name_prefix           = "${var.project}-${local.environment}"
  upstream_registry_url = each.value.upstream_registry_url
  tag_retention         = each.value.tag_retention
  max_unique_tags       = each.value.max_unique_tags
  xray_index            = each.value.xray_index
}

module "jfrog_platform_oidc" {
  source   = "../../../../modules/jfrog_platform_oidc"
  for_each = var.artifactory_oidc == null || var.artifactory_repositories == null ? {} : { candidate = var.artifactory_oidc }

  name_prefix       = "${var.project}-${local.environment}"
  environment       = local.environment
  github_repository = each.value.github_repository
  repository_keys = {
    local  = module.artifactory_repositories["candidate"].repository_keys.local
    mirror = module.artifactory_repositories["candidate"].repository_keys.mirror
  }
  cluster_oidc = each.value.cluster_oidc == null ? null : merge(each.value.cluster_oidc, { provider_suffix = "eks" })
}

output "artifactory_repositories_candidate" {
  value = { for k, m in module.artifactory_repositories : k => m.repository_keys }
}

output "artifactory_oidc_candidate" {
  description = "Repository variables for the workflow candidates (JFROG_OIDC_PROVIDER, JFROG_OIDC_AUDIENCE) and the refresher provider name."
  value       = { for k, m in module.jfrog_platform_oidc : k => { github = m.github_oidc, cluster_provider = m.cluster_oidc_provider, groups = m.groups, identity_mappings = m.identity_mappings } }
}

# The environment token of this root directory; materialized STG/PROD copies set
# their own (docs/preimplementation/environments/).
locals {
  environment = "dev"
}
