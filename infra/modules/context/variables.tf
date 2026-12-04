variable "scope" {
  description = "Exact five-field scope; unapproved regions and unknown fields are rejected."
  type        = any
  nullable    = false

  validation {
    condition = try(alltrue([
      toset(keys(var.scope)) == toset(["project", "environment", "partition", "account_id", "region"]),
      alltrue([for key in keys(var.scope) : substr(jsonencode(var.scope[key]), 0, 1) == "\""]),
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)),
      length(regexall("aws|amazon|cognito", var.scope.project)) == 0,
      contains(["dev", "stg", "prod"], var.scope.environment),
      var.scope.partition == "aws",
      can(regex("^[0-9]{12}$", var.scope.account_id)),
      contains(["ca-central-1", "us-east-1", "us-east-2"], var.scope.region),
    ]), false)
    error_message = "Scope requires exactly project, environment, partition, account_id and an approved region, with valid string values."
  }
}
