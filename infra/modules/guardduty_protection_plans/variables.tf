variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "detector_id" {
  description = "Detector of the home Region (threat_detection module, or the existing detector of a shared account)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9a-f]{32}$", var.detector_id))
    error_message = "detector_id must be a 32-character detector ID."
  }
}

variable "ai_services_in_use" {
  description = "True only after a design decision uses Amazon Bedrock or SageMaker AI. Then invocation logging, a budget and the organization policy change together."
  type        = bool
  default     = false
  nullable    = false
}

variable "automatic_agents" {
  description = "Resources on which GuardDuty installs and updates its own agent. Switching a value off stops the updates and leaves the agent behind (managed-agents.json, after_disable)."
  type        = object({ eks = optional(bool, true), ec2 = optional(bool, true) })
  default     = {}
  nullable    = false
  validation {
    condition     = var.scope.environment == "dev" || (var.automatic_agents.eks && var.automatic_agents.ec2)
    error_message = "STG and PROD keep the automatic agent management on nodes and hosts."
  }
}

variable "other_regions" {
  description = "Further approved Regions with resources of the project. A Region that is not listed here must be denied by the organization policy."
  type        = set(string)
  default     = ["us-east-1"]
  nullable    = false
  validation {
    condition     = !contains(var.other_regions, var.scope.region) && length(var.other_regions) <= 2 && alltrue([for r in var.other_regions : can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", r))])
    error_message = "other_regions names at most two Regions besides the home Region."
  }
}

variable "organization_administrator" {
  description = "This State runs in the delegated GuardDuty administrator account."
  type        = bool
  default     = false
  nullable    = false
}
