variable "project" {
  description = "Project token for resource names and the project tag. Lowercase, starts with a letter, at most 10 characters, no aws, amazon or cognito."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.project)) && !can(regex("(aws|amazon|cognito)", var.project))
    error_message = "project must be 1-10 lowercase letters, digits or hyphens, start with a letter, not end with a hyphen and not contain aws, amazon or cognito."
  }
}

variable "aws_account_id" {
  description = "Required expected dedicated non-management workload account; verify approval externally. No credentials."
  type        = string
  nullable    = false
  validation {
    condition = (
      can(regex("^[0-9]{12}$", var.aws_account_id)) &&
      var.aws_account_id != "000000000000"
    )
    error_message = "Supply the reviewed dedicated workload account identifier."
  }
}

variable "tags" {
  description = "Optional extra caller tags. project, env and managed come from provider default_tags and Name and service from the module, so those keys are rejected here."
  type        = map(string)
  default     = {}
  nullable    = false

  validation {
    condition     = length(setintersection(toset(keys(var.tags)), toset(["project", "env", "service", "managed", "Name"]))) == 0
    error_message = "tags must not set project, env, service, managed or Name; those are owned by default_tags and the module."
  }

  # S3's 50-tag quota includes the three provider defaults and two module tags.
  validation {
    condition     = length(var.tags) <= 45
    error_message = "tags may supply at most 45 caller keys; five keys belong to the root and module."
  }
}
