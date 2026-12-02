variable "new_purposes" {
  description = "Reserved separately reviewed ECR purposes. The three locked legacy repositories retain their identities."
  type        = set(string)
  default     = []
  nullable    = false

  validation {
    condition     = length(var.new_purposes) == 0
    error_message = "New repository purposes require the A6 registration and artifact qualification."
  }
}
