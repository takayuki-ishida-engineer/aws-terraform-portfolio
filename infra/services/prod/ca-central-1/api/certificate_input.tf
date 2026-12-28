variable "certificate_parameter_name" {
  description = "Exact existing SSM metadata path; a separate gate binds the value and enables the Stage consumer."
  type        = string
  default     = null

  validation {
    condition = var.certificate_parameter_name == null ? true : var.certificate_parameter_name == format(
      "/%s/%s/ca-central-1/pki/backend-client-certificate-arn", var.project, local.environment
    )
    error_message = "The certificate reference must be the exact scoped P0-03 SSM parameter path."
  }
}

# What a consumer may use: a certificate whose switch was approved and recorded. The
# rotation prints this object (chain.reference in ops/lambdas/certificate_rotation).
variable "certificate_ref" {
  description = "Reference of the backend-client certificate: receipt of the approved switch with the exact version of the reference parameter. Null blocks the consumer."
  type = object({
    status            = string
    section           = string
    certificate_arn   = string
    parameter_name    = string
    parameter_version = number
    receipt_sha256    = string
    not_after         = string
  })
  default = null

  validation {
    condition = var.certificate_ref == null ? true : try(
      var.certificate_ref.status == "READY" && var.certificate_ref.section == "backend-client" &&
      can(regex("^arn:aws:acm:ca-central-1:${var.aws_account_id}:certificate/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.certificate_ref.certificate_arn)) &&
      !endswith(var.certificate_ref.certificate_arn, "/00000000-0000-0000-0000-000000000000") &&
      var.certificate_ref.parameter_name == "/${var.project}/prod/ca-central-1/pki/backend-client-certificate-arn" &&
      var.certificate_ref.parameter_version >= 2 && floor(var.certificate_ref.parameter_version) == var.certificate_ref.parameter_version &&
      can(regex("^[0-9a-f]{64}$", var.certificate_ref.receipt_sha256)) && can(timeadd(var.certificate_ref.not_after, "0s")), false
    )
    error_message = "The reference must be READY, name this section, account and Region, a real certificate, the exact parameter with version 2 or later and the receipt digest."
  }
}
