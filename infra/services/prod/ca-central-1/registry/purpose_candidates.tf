# PROD registry successor candidate; DEV source and approved history stay intact.
# Consumes the registered C3 selection and E023 KMS projection; neither enables activation.
# The A6 empty-set and M2a null gates are intentionally retained.
variable "new_purposes" {
  description = "Reserved separately reviewed ECR purposes. The three locked legacy repositories retain their identities."
  type        = set(string)
  default     = []
  nullable    = false

  validation {
    condition = (
      length(setsubtract(var.new_purposes, local.image_purposes)) == 0 &&
      length(setintersection(var.new_purposes, toset(local.purposes))) == 0
    )
    error_message = "Application purposes must be reserved and disjoint from the mirror lock."
  }

  validation {
    condition     = length(var.new_purposes) == 0
    error_message = "New repository purposes require the A6 registration and artifact qualification."
  }
  validation {
    condition     = length(setintersection(var.new_purposes, local.app_purposes)) == 0 ? true : try(local.selection_bound && local.selection_functions.registry_ecr_app, false)
    error_message = "Require compatible scoped settings for new_purposes."
  }
}

variable "reviewed_image_manifest" {
  description = "Independently reviewed image identity and provenance for the reserved purposes."
  type        = object({ manifest_json = string, manifest_sha256 = string })
  default     = null
  validation {
    condition     = var.reviewed_image_manifest == null ? true : try(length(setintersection(toset(keys(jsondecode(var.reviewed_image_manifest.manifest_json).images)), local.app_purposes)) == 0 ? true : local.selection_bound && local.selection_functions.registry_ecr_app, false)
    error_message = "Require compatible scoped settings for reviewed_image_manifest."
  }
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
    repository_bindings = {
      for purpose in(try(keys(local.reviewed_images.images), null) == null ? [] : keys(local.reviewed_images.images)) : purpose => {
        repository_arn = module.repositories.repositories[purpose].arn
        repository_url = module.repositories.repositories[purpose].repository_url
      } if contains(var.new_purposes, purpose)
    }
    repository_binding_status = (
      var.reviewed_image_manifest != null && local.reviewed_image_manifest_valid &&
      try(length(setsubtract(toset(keys(local.reviewed_images.images)), var.new_purposes)) == 0, false)
    ) ? "CANDIDATE" : "INPUT_REQUIRED"
    status = var.reviewed_image_manifest == null ? "INPUT_REQUIRED" : "BOUND_OFFLINE"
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

variable "registry_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.registry_key_ref == null ? true : try(
      toset(keys(var.registry_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.registry_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.registry_key_ref.keys :
        k.alias_name == "alias/${var.project}-${local.environment}-kms-${domain}" &&
        can(regex("^arn:aws:kms:${local.region}:${var.aws_account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn))
    ]), false)
    error_message = "Supply exactly six distinct in-scope KMS keys with canonical domain aliases."
  }

  validation {
    condition     = var.registry_key_ref == null
    error_message = "CMK selection remains closed pending independent approval."
  }
}
