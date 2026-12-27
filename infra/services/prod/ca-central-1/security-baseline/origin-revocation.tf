# The control plane stays unavailable in this portfolio.
variable "origin_revocation" {
  type = object({
    target            = string
    boundary_arn      = string
    sender_key        = string
    sender_table_arn  = string
    bucket            = string
    object_key        = string
    object_version    = string
    code_hash         = string
    administrator_arn = string
  })
  default = null
  validation {
    condition     = var.origin_revocation == null
    error_message = "Origin revocation must remain null until the separate runtime and security decisions."
  }
  validation {
    condition = var.origin_revocation == null ? true : try(
      var.certificate_design.enabled == false &&
      contains(keys(var.certificate_design.authorities), "origin-client") &&
      can(regex("^[a-z0-9-]+(\\.[a-z0-9-]+)+$", var.origin_revocation.target)) &&
      length(var.origin_revocation.target) <= 253 &&
      can(regex("^arn:aws:iam::[0-9]{12}:policy/[^*?]+$", var.origin_revocation.boundary_arn)) &&
      can(regex("^arn:aws:iam::[0-9]{12}:role/[^*?]+$", var.origin_revocation.administrator_arn)) &&
      can(regex("^arn:aws:kms:ca-central-1:[0-9]{12}:key/[0-9a-f-]{36}$", var.origin_revocation.sender_key)) &&
      can(regex("^arn:aws:dynamodb:ca-central-1:[0-9]{12}:table/[A-Za-z0-9_.-]+$", var.origin_revocation.sender_table_arn)) &&
      can(regex("^[A-Za-z0-9+/]{43}=$", var.origin_revocation.code_hash)) &&
      length(var.origin_revocation.object_version) > 0 && var.origin_revocation.object_version != "null", false)
    error_message = "Pin one production control bundle, external sender and permissions boundary. Keep rotation off."
  }
}

output "origin_revocation_candidate" {
  value = var.origin_revocation == null ? null : module.certificate_rotation["this"].origin_review
}
