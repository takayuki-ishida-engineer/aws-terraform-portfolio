variable "aws_account_id" {
  description = "Expected AWS account ID for the provider account restriction; supply only in an authorized execution environment outside Codex Cloud."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be exactly 12 decimal digits."
  }
}

variable "project" {
  description = "Required project name used in every resource name (<project>-dev-<type>[-<purpose>]) and the project tag. The tracked placeholder is project; replace it before a real deployment."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.project)) && !can(regex("(aws|amazon|cognito)", var.project))
    error_message = "project must be 1-10 lowercase letters, digits or hyphens, start with a letter, end with a letter or digit and not contain aws, amazon or cognito."
  }
}

variable "artifact_key" {
  description = "Exact non-secret ZIP object key recorded by the approved external artifact publication process; no upload or discovery occurs here."
  type        = string
  nullable    = false
}

variable "artifact_object_version" {
  description = "Exact immutable non-null S3 ZIP object version recorded after external publication; no fabricated or automatically discovered default."
  type        = string
  nullable    = false
}

variable "lambda_runtime" {
  description = "Explicit approved ZIP runtime: nodejs22.x, python3.13 or java21; the existing Lambda module validates this contract."
  type        = string
  nullable    = false
}

variable "lambda_handler" {
  description = "Actual handler selected for the approved ZIP artifact and runtime; syntax validation does not prove artifact compatibility."
  type        = string
  nullable    = false
}

variable "enable_secret_read" {
  description = "Allow runtime reads of only the actual secret metadata ARN and supply SECRET_ARN to Lambda; authorization-sensitive changes require plan review."
  type        = bool
  default     = false
  nullable    = false
}

variable "log_deletion_protection" {
  description = "Deletion protection for the Lambda and HTTP API log groups. Keep true; set false and apply only as the first teardown step, because a protected log group blocks terraform destroy."
  type        = bool
  default     = true
  nullable    = false
}

variable "artifact_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.artifact_key_ref == null ? true : try(
      toset(keys(var.artifact_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.artifact_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.artifact_key_ref.keys :
        k.alias_name == "alias/${var.project}-${local.environment}-kms-${domain}" &&
        can(regex("^arn:aws:kms:${local.region}:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))
    ]), false)
    error_message = "Supply exactly six distinct in-scope KMS keys with canonical domain aliases."
  }

  validation {
    condition     = var.artifact_key_ref == null
    error_message = "CMK selection remains closed pending independent approval."
  }
}

variable "environment" {
  type     = string
  default  = "dev"
  nullable = false
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "Only the existing dev caller and the separately authorized prod root are supported."
  }
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the function role (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
