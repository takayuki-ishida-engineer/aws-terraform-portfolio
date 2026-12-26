variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "root_ca_arn" {
  description = "Workload root CA of the private_ca module, active with an installed certificate."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:acm-pca:${var.scope.region}:${var.scope.account_id}:certificate-authority/[0-9a-f-]{36}$", var.root_ca_arn))
    error_message = "root_ca_arn must be a CA of the same account and Region."
  }
}

variable "authorities" {
  description = "Issuing CA per TLS section: origin-client and backend-client."
  type        = map(object({ organization = string, common_name = string, validity_days = number }))
  nullable    = false
  validation {
    condition     = length(var.authorities) >= 1 && length(setsubtract(keys(var.authorities), ["origin-client", "backend-client"])) == 0 && length(distinct([for a in values(var.authorities) : lower(a.common_name)])) == length(var.authorities)
    error_message = "authorities accepts origin-client and backend-client, each with its own common name."
  }
  validation {
    condition     = alltrue([for a in values(var.authorities) : can(regex("^[ -~]{1,64}$", a.organization)) && can(regex("^[A-Za-z0-9][A-Za-z0-9 .-]{0,63}$", a.common_name)) && a.validity_days >= 365 && a.validity_days <= 1825 && floor(a.validity_days) == a.validity_days])
    error_message = "Each CA needs a printable organization, a plain common name and a lifetime of 365 to 1825 days."
  }
}

variable "truststore" {
  description = "Truststore bucket of the storage root. previous_ca_pem keeps the old CA during a change of the CA; removing an entry revokes that CA with the next version. Null publishes nothing."
  type = object({
    bucket_name     = string
    kms_key_arn     = string
    previous_ca_pem = optional(list(string), [])
  })
  default = null
  validation {
    condition = var.truststore == null ? true : (
      var.truststore.bucket_name == "${var.scope.project}-${var.scope.environment}-s3-mtls-truststore" && length(var.truststore.previous_ca_pem) <= 1 &&
      can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.truststore.kms_key_arn)) &&
      alltrue([for pem in var.truststore.previous_ca_pem : length(regexall("-----BEGIN CERTIFICATE-----", pem)) == 1 && !strcontains(pem, "PRIVATE KEY")])
    )
    error_message = "truststore needs the truststore bucket and key of this scope and at most one previous CA certificate, never a private key."
  }
  validation {
    condition     = var.truststore == null || contains(keys(var.authorities), "origin-client")
    error_message = "The truststore belongs to the origin-client CA."
  }
}
