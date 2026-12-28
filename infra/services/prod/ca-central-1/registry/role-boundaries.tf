# Ceilings of the roles that this root creates (access root, permission_ceilings_candidate).
variable "role_boundaries" {
  description = "Permissions boundary ARN per class. Null leaves the roles of this root without a ceiling, and the threat response cannot contain them; it is set before the first activation."
  type        = object({ workload = string, controller = string, service = string })
  default     = null
  validation {
    condition = var.role_boundaries == null ? true : alltrue([
      for class, arn in var.role_boundaries : can(regex("^arn:aws:iam::[0-9]{12}:policy/[a-z][a-z0-9-]*-prod-policy-boundary-${class}$", arn))
    ])
    error_message = "Each class needs the PROD boundary with its own name."
  }
}
