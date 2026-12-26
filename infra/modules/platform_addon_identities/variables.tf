variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix. Roles are <name_prefix>-role-<addon>."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "cluster_name" {
  description = "EKS cluster that holds the Pod Identity associations (<project>-<env>-eks)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,95}$", var.cluster_name))
    error_message = "cluster_name must be a lowercase EKS cluster name."
  }
}

variable "privateca_issuer" {
  description = "aws-privateca-issuer controller identity. ca_arn: the private CA (private_ca module output) that the AWSPCAClusterIssuer names. Issuance is limited to the end-entity template."
  type = object({
    namespace       = optional(string, "cert-manager")
    service_account = optional(string, "aws-privateca-issuer")
    ca_arn          = string
  })
  default = null
  validation {
    condition     = var.privateca_issuer == null || can(regex("^arn:aws:acm-pca:${var.expected_scope.region}:${var.expected_scope.account_id}:certificate-authority/[0-9a-f-]{36}$", try(var.privateca_issuer.ca_arn, "")))
    error_message = "privateca_issuer.ca_arn must be a same-account, same-Region private CA ARN."
  }
}

variable "policy_controller" {
  description = "Sigstore policy-controller webhook identity: read-only ECR access to fetch signatures and attestations of the private repositories. repository_names are the repositories its ClusterImagePolicy covers."
  type = object({
    namespace        = optional(string, "cosign-system")
    service_account  = optional(string, "policy-controller-webhook")
    repository_names = set(string)
  })
  default = null
  validation {
    condition     = var.policy_controller == null || (length(try(var.policy_controller.repository_names, [])) > 0 && alltrue([for r in try(var.policy_controller.repository_names, []) : can(regex("^[a-z0-9][a-z0-9._/-]{1,255}$", r))]))
    error_message = "policy_controller.repository_names must list at least one ECR repository name (no wildcard)."
  }
}

variable "dbt" {
  description = "dbt Job/CronJob identity (data workloads frame): temporary Redshift Serverless credentials through IAM (no stored database password)."
  type = object({
    namespace       = string
    service_account = string
    workgroup_arn   = string
  })
  default = null
  validation {
    condition     = var.dbt == null || can(regex("^arn:aws:redshift-serverless:${var.expected_scope.region}:${var.expected_scope.account_id}:workgroup/[0-9a-f-]{36}$", try(var.dbt.workgroup_arn, "")))
    error_message = "dbt.workgroup_arn must be a same-account, same-Region Redshift Serverless workgroup ARN."
  }
}

variable "tags" {
  description = "Extra tags (the root supplies project, env and managed through default_tags)."
  type        = map(string)
  default     = {}
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the add-on roles (class controller of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
