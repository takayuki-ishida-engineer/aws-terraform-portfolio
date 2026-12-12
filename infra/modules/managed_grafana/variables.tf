variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "grafana_version" {
  description = "Explicit reviewed Grafana major.minor supported by Amazon Managed Grafana (verify externally)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9]{1,2}\\.[0-9]{1,2}$", var.grafana_version))
    error_message = "grafana_version must be major.minor, for example 10.4."
  }
}

variable "authentication_providers" {
  description = "User authentication: AWS_SSO (IAM Identity Center, external prerequisite) and/or SAML."
  type        = set(string)
  default     = ["AWS_SSO"]
  nullable    = false
  validation {
    condition     = length(var.authentication_providers) > 0 && length(setsubtract(var.authentication_providers, ["AWS_SSO", "SAML"])) == 0
    error_message = "authentication_providers must be a non-empty subset of AWS_SSO and SAML."
  }
}

variable "amp_workspace_arns" {
  description = "Amazon Managed Service for Prometheus workspaces the role may query (amp_workspace output). Empty disables the Prometheus data source."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for arn in var.amp_workspace_arns : can(regex("^arn:aws:aps:${var.expected_scope.region}:${var.expected_scope.account_id}:workspace/ws-[0-9a-f-]+$", arn))])
    error_message = "AMP workspace ARNs must be in the expected account and Region."
  }
}

variable "cloudwatch_read" {
  description = "Grant Region-bounded CloudWatch metrics / Logs Insights read and enable the CloudWatch data source."
  type        = bool
  default     = false
  nullable    = false
}

variable "vpc_configuration" {
  description = "Private VPC connectivity of the workspace to data sources: 2-6 private subnets in two or more AZs and 1-5 security groups."
  type = object({
    subnet_ids         = set(string)
    security_group_ids = set(string)
  })
  nullable = false
  validation {
    condition = (
      length(var.vpc_configuration.subnet_ids) >= 2 && length(var.vpc_configuration.subnet_ids) <= 6 &&
      length(var.vpc_configuration.security_group_ids) >= 1 && length(var.vpc_configuration.security_group_ids) <= 5 &&
      alltrue([for id in var.vpc_configuration.subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      alltrue([for id in var.vpc_configuration.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    )
    error_message = "vpc_configuration needs 2-6 subnet IDs and 1-5 security group IDs."
  }
}

variable "network_access_vpce_ids" {
  description = "Interface VPC endpoints (grafana-workspace service) allowed to reach the workspace. Required: the workspace never accepts public access."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.network_access_vpce_ids) > 0 && length(var.network_access_vpce_ids) <= 5 && alltrue([for id in var.network_access_vpce_ids : can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "Supply 1-5 interface VPC endpoint IDs."
  }
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}
