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
