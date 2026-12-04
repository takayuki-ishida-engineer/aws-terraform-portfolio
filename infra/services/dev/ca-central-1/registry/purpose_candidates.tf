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

variable "reviewed_image_manifest" {
  description = "Independently reviewed image identity and provenance for the reserved purposes."
  type        = object({ manifest_json = string, manifest_sha256 = string })
  default     = null
}

locals {
  reviewed_images = try(jsondecode(var.reviewed_image_manifest.manifest_json), null)
  image_registry  = format("%s.dkr.ecr.%s.amazonaws.com", module.context.scope.account_id, module.context.scope.region)
  image_purposes  = toset(["dbt", "flink", "spark", "synthetic-app", "operations-lambda"])
  reviewed_image_manifest_valid = var.reviewed_image_manifest == null ? true : try(
    length(var.reviewed_image_manifest.manifest_json) <= 16384 &&
    sha256(var.reviewed_image_manifest.manifest_json) == var.reviewed_image_manifest.manifest_sha256 &&
    local.reviewed_images.schema == "ecr-image-provenance-v1" &&
    jsonencode(local.reviewed_images.scope) == jsonencode(module.context.scope) &&
    length(keys(local.reviewed_images.images)) > 0 &&
    length(setsubtract(toset(keys(local.reviewed_images.images)), local.image_purposes)) == 0 &&
    length(distinct([for image in values(local.reviewed_images.images) : image.repository])) == length(keys(local.reviewed_images.images)) &&
    alltrue([for purpose, image in local.reviewed_images.images :
      image.repository == format("%s-ecr-%s", local.name_prefix, purpose) &&
      !contains(local.purposes, purpose) &&
      image.platform == "linux/amd64" &&
      can(regex("^sha256:[0-9a-f]{64}$", image.digest)) &&
      can(regex("^[0-9a-f]{64}$", image.provenance_sha256)) &&
      can(regex("^[0-9a-f]{40}$", image.source_commit))
    ]),
    false
  )
}

output "candidate_image_identity" {
  description = "Offline artifact identity for each independently reviewed new ECR purpose."
  value = {
    activation = "BLOCKED"
    status     = var.reviewed_image_manifest == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE"
    images = try({
      for purpose, image in local.reviewed_images.images : purpose => {
        reference         = format("%s/%s@%s", local.image_registry, image.repository, image.digest)
        platform          = image.platform
        provenance_sha256 = image.provenance_sha256
        source_commit     = image.source_commit
      }
    }, {})
  }
  precondition {
    condition     = local.reviewed_image_manifest_valid
    error_message = "Image identity must match the pinned, scoped manifest and a reserved digest-pinned linux/amd64 purpose."
  }
}
