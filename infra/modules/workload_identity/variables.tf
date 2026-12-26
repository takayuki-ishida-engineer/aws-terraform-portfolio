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

variable "application" {
  description = "Application purpose token used in the role, policy and association names."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}[a-z0-9]$", var.application))
    error_message = "application must be 3-32 lowercase letters, digits or hyphens."
  }
}

variable "cluster_name" {
  description = "EKS cluster name (eks_platform cluster_name)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9A-Za-z][A-Za-z0-9_-]{0,99}$", var.cluster_name))
    error_message = "cluster_name must be a valid EKS cluster name."
  }
}

variable "namespace" {
  description = "Kubernetes namespace of the workload (platform: <project>-app)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", var.namespace)) && !contains(["kube-system", "kube-public", "default"], var.namespace)
    error_message = "namespace must be a DNS label and not a system namespace."
  }
}

variable "service_account" {
  description = "Kubernetes ServiceAccount of the workload (platform: <project>-application)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9]([-a-z0-9.]{0,251}[a-z0-9])?$", var.service_account)) && var.service_account != "default"
    error_message = "service_account must be a valid name other than default."
  }
}

variable "identity_kind" {
  type     = string
  default  = "application"
  nullable = false
  validation {
    condition     = contains(["application", "vendor_secret_sync"], var.identity_kind)
    error_message = "Unsupported workload identity kind."
  }
}

variable "secret_arns" {
  description = "Same-account Secrets Manager secret ARNs the workload may read (application or dedicated vendor secrets, never the database master secret)."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for a in var.secret_arns : can(regex("^arn:aws:secretsmanager:${var.expected_scope.region}:${var.expected_scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+$", a))])
    error_message = "secret_arns must be full same-account, same-Region secret ARNs (no wildcards)."
  }
  validation {
    condition     = alltrue([for a in var.secret_arns : !can(regex(":secret:rds!", a))])
    error_message = "RDS-managed master user secrets (rds!...) must not be granted to an application."
  }
  validation {
    condition = var.identity_kind != "vendor_secret_sync" ? true : alltrue([
      for arn in var.secret_arns : can(regex(":secret:[A-Za-z0-9/_+=.@-]+-[A-Za-z0-9]{6}$", arn))
    ])
    error_message = "Vendor sync requires a complete secret ARN including its generated suffix."
  }
}

variable "secret_kms_key_arns" {
  description = "Customer managed KMS keys of the listed secrets; Decrypt is allowed only through Secrets Manager."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for a in var.secret_kms_key_arns : can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", a))])
    error_message = "secret_kms_key_arns must be same-account, same-Region KMS key ARNs."
  }
}

variable "secret_kms_bindings" {
  description = "Explicit secret ARN to customer-managed KMS key ARN map. Metadata only."
  type        = map(string)
  default     = {}
  nullable    = false
  validation {
    condition = try(alltrue([
      for secret, key in var.secret_kms_bindings :
      contains(var.secret_arns, secret) &&
      can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", key))
    ]), false)
    error_message = "Bind only permitted secret ARNs to full KMS key UUID ARNs in the same account and Region."
  }
}

variable "database_iam_auth" {
  description = "Optional IAM database authentication: the DB instance or cluster resource ID (db-... or cluster-...) and the application's database users."
  type = object({
    resource_id = string
    db_users    = set(string)
  })
  default = null
  validation {
    condition     = var.database_iam_auth == null ? true : try(can(regex("^(db|cluster)-[A-Z0-9]{10,40}$", var.database_iam_auth.resource_id)) && length(var.database_iam_auth.db_users) > 0 && alltrue([for u in var.database_iam_auth.db_users : can(regex("^[a-z_][a-z0-9_]{0,62}$", u)) && !contains(["postgres", "rdsadmin", "rds_superuser"], u)]), false)
    error_message = "database_iam_auth needs a db-/cluster- resource ID and at least one non-administrative lowercase database user."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the Pod role (class workload of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
