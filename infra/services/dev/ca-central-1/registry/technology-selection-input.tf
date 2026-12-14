variable "technology_selection_reference" {
  type = object({
    cloud_provider = string
    scope = object({project=string,environment=string,partition=string,account_id=string,region=string})
    selection = object({interface_version=number,environment=string,or=map(string),and=map(bool),optional=map(bool),sha256=string})
  })
  default = null
}

module "selection_binding" {
  source              = "../../../../modules/technology_selection_binding"
  expected_scope      = {project=var.project, environment=local.environment, partition="aws", region=local.region, account_id=var.aws_account_id}
  selection_reference = var.technology_selection_reference
}

locals {
  selection_functions = module.selection_binding.functions
  selection_legacy    = module.selection_binding.legacy
  selection_bound     = var.technology_selection_reference != null
  selection_v1        = try(module.selection_binding.reference.selection, null)
}

locals {
  app_purposes = toset(["synthetic-app","dbt"])
}
output "effective_selection_candidate" {
  value = {
    schema_version = 1
    status = "BLOCKED"
    activation_permitted = false
    reference = module.selection_binding.reference
    functions = local.selection_functions
    legacy = local.selection_legacy
    input_status = {
      delivery = !local.selection_bound ? "SELECTION_REQUIRED" : (!(true) ? "NOT_SELECTED" : (var.delivery != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      app_registry = !local.selection_bound ? "SELECTION_REQUIRED" : (!(true) ? "NOT_SELECTED" : (var.delivery != null ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      repositories = !local.selection_bound ? "SELECTION_REQUIRED" : (!(local.selection_functions.registry_ecr_app) ? "NOT_SELECTED" : (length(setintersection(var.new_purposes,local.app_purposes)) > 0 ? "BOUND_OFFLINE" : "INPUT_REQUIRED"))
      mirrors = "INDEPENDENT_CONTEXT"
      service_artifacts = "INDEPENDENT_CONTEXT"
    }
    blockers = sort(distinct(compact([
      "B10_TRUSTED_SELECTION_PENDING",
      "Q3_ACTIVATION_PENDING",
      "CODEBUILD_STARTBUILD_OVERRIDE_BOUNDARY_PENDING",
      try(local.selection_functions.registry_ecr_app, false) ? "A6_REPOSITORY_REGISTRATION_PENDING" : null,
      "O23_FIREWALL_READBACK_PENDING",
    ])))
  }
  precondition {
    condition = length(setintersection(var.new_purposes,local.app_purposes)) == 0 ? true : try(local.selection_bound && local.selection_functions.registry_ecr_app,false)
    error_message = "Require compatible scoped settings for new_purposes."
  }
  precondition {
    condition = var.reviewed_image_manifest == null ? true : try(length(setintersection(toset(keys(jsondecode(var.reviewed_image_manifest.manifest_json).images)),local.app_purposes)) == 0 ? true : local.selection_bound && local.selection_functions.registry_ecr_app,false)
    error_message = "Require compatible scoped settings for reviewed_image_manifest."
  }
  precondition {
    condition = var.delivery == null ? true : try(local.selection_bound && (length(var.delivery.app_release_purposes) > 0 && length(setsubtract(var.delivery.app_release_purposes,local.app_purposes)) == 0 &&
      var.delivery.eks.mode == "gitops" && !var.delivery.network.allow_internet_https && var.delivery.promotion == null &&
      (local.selection_functions.registry_ecr_app ? (
        var.delivery.artifactory == null && length(setsubtract(var.delivery.app_release_purposes,var.new_purposes)) == 0 &&
        toset(var.delivery.ecr_repository_arns) == toset([for p in var.delivery.app_release_purposes : "arn:aws:ecr:${local.region}:${var.aws_account_id}:repository/${local.name_prefix}-ecr-${p}"])
      ) : (
        local.selection_functions.registry_artifactory_app && length(var.delivery.ecr_repository_arns) == 0 &&
        var.delivery.release_verify_subjects == null && var.delivery.artifactory.repository_prefix == "${local.name_prefix}-docker-local/" &&
        length(var.delivery.artifactory.host) > 0 && length(var.delivery.artifactory.read_token_secret_arn) > 0
      ))), false)
    error_message = "Require compatible scoped settings for delivery."
  }
}
