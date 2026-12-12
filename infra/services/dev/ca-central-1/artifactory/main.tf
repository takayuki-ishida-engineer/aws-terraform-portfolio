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
}

provider "artifactory" {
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

output "artifactory_repositories_candidate" {
  value = { for k, m in module.artifactory_repositories : k => m.repository_keys }
}

# The environment token of this root directory; materialized STG/PROD copies set
# their own (docs/preimplementation/environments/).
locals {
  environment = "dev"
}
