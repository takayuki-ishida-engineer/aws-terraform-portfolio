variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "administrator_role_arns" {
  description = "Exact roles that manage the keys: the deployment role and at least one separate recovery role. A key whose only administrator is lost can be recovered by AWS Support only."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.administrator_role_arns) >= 2 && length(var.administrator_role_arns) <= 4 && alltrue([for a in var.administrator_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]{3,}$", a))])
    error_message = "Name two to four exact roles of this account, without a wildcard and without the root user."
  }
}

variable "direct_use_role_arns" {
  description = "Per domain the exact roles that call KMS without a documented service name: EventBridge Scheduler, Pipes and Step Functions execution roles (ops) and the EKS cluster role (eks-secrets)."
  type        = map(set(string))
  default     = {}
  nullable    = false
  validation {
    condition = length(setsubtract(keys(var.direct_use_role_arns), ["ops", "eks-secrets"])) == 0 && alltrue(flatten([
      for arns in values(var.direct_use_role_arns) : [for a in arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/[A-Za-z0-9+=,.@_/-]{3,}$", a)) && !contains(var.administrator_role_arns, a)]
    ]))
    error_message = "Only ops and eks-secrets accept named roles. They are exact roles of this account and never key administrators."
  }
}

variable "volume_service_role_arns" {
  description = "Service-linked roles that launch instances with encrypted volumes (Auto Scaling). They must exist first, because KMS refuses an unknown principal. Empty adds no statement."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for a in var.volume_service_role_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/aws-service-role/autoscaling\\.amazonaws\\.com/AWSServiceRoleForAutoScaling(_[A-Za-z0-9-]+)?$", a))])
    error_message = "Only the Auto Scaling service-linked role of this account may launch with the data key."
  }
}

variable "workflow_environment_names" {
  description = "MWAA environments that use the data key. CloudWatch Logs may then use the key for their log groups (airflow-<name>-*). Empty adds no statement."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for name in var.workflow_environment_names : startswith(name, "${var.scope.project}-${var.scope.environment}-") && can(regex("^[A-Za-z0-9_-]{1,80}$", name))])
    error_message = "Name only MWAA environments of the same project and environment."
  }
}
