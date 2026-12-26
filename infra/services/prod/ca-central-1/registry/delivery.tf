# Optional delivery path (pre-implementation, unverified): GitHub Actions OIDC publish
# role, private CodeBuild verify/deploy project and build notifications
# (infra/modules/delivery_pipeline). The registry root owns ECR, so it owns the role
# that pushes to it. null creates nothing; the committed registry inputs are unchanged.
#
# ecr_repository_arns: application repositories only (for example the purpose
# candidates synthetic-app / dbt once activated), never the mirror
# repositories of kubernetes/images.lock.json, which only the operator mirror writes.
# Pass 10: optional mirror_subjects (image-mirror workflow candidate): a separate role
# that may push only to exactly those mirror repositories. Adopting it is an Owner
# decision; the publish role still never gets them.

variable "delivery" {
  description = "Delivery path inputs (see infra/modules/delivery_pipeline/variables.tf). null creates nothing."
  type = object({
    github_oidc = object({
      existing_provider_arn = optional(string)
      subjects              = list(string)
    })
    ecr_repository_arns  = list(string)
    app_release_purposes = optional(set(string), [])
    network = object({
      vpc_id                       = string
      vpc_cidr                     = string
      subnet_ids                   = list(string)
      https_egress_prefix_list_ids = optional(list(string), [])
      allow_internet_https         = optional(bool, false)
    })
    eks = object({
      cluster_name = string
      cluster_arn  = string
      mode         = optional(string, "gitops")
      namespaces   = list(string)
    })
    signature_identity = object({
      certificate_identity = string
      oidc_issuer          = optional(string, "https://token.actions.githubusercontent.com")
    })
    notification_topic_arn = string
    codebuild = optional(object({
      image                  = optional(string, "aws/codebuild/amazonlinux-x86_64-standard:5.0")
      compute_type           = optional(string, "BUILD_GENERAL1_SMALL")
      build_timeout_minutes  = optional(number, 20)
      queued_timeout_minutes = optional(number, 60)
      log_retention_in_days  = optional(number, 30)
      log_kms_key_arn        = optional(string)
      artifact_kms_key_arn   = optional(string)
    }), {})
    # Pass 7: promotion of signed lower-environment images (null until selected) and
    # the Artifactory registry option (token in Secrets Manager, approach A).
    promotion = optional(object({
      source_repository_arns = list(string)
      subjects               = list(string)
    }))
    artifactory = optional(object({
      host                  = string
      repository_prefix     = string
      username              = string
      read_token_secret_arn = string
      secret_kms_key_arn    = optional(string)
    }))
    # Pass 10: image mirror workflow role (exact image-mirror-<env> subjects).
    mirror_subjects = optional(list(string))
    # Pass 10: read-only verify role of the release-lock workflow (release-<env>).
    release_verify_subjects = optional(list(string))
  })
  default = null
  validation {
    condition     = var.delivery == null
    error_message = "M2a blocks application delivery."
  }
  validation {
    condition = var.delivery == null ? true : try(
      (length(var.delivery.ecr_repository_arns) > 0 || local.selection_functions.registry_artifactory_app) &&
      length(distinct(var.delivery.ecr_repository_arns)) == length(var.delivery.ecr_repository_arns) &&
      alltrue([for arn in var.delivery.ecr_repository_arns :
        contains([for p in var.new_purposes : "arn:aws:ecr:${local.region}:${var.aws_account_id}:repository/${local.name_prefix}-ecr-${p}" if !contains(local.purposes, p)], arn)
    ]), false)
    error_message = "Request only distinct registered application repository ARNs in this account and Region."
  }

  validation {
    # Mirror repositories (images.lock.json purposes) are written by the operator
    # mirror only; the publish role never gets push access to them.
    condition = var.delivery == null || alltrue([
      for arn in try(var.delivery.ecr_repository_arns, []) :
      !contains([for p in local.purposes : "${local.name_prefix}-ecr-${p}"], element(split("/", arn), length(split("/", arn)) - 1))
    ])
    error_message = "delivery.ecr_repository_arns must not include the mirror repositories of kubernetes/images.lock.json."
  }
  validation {
    condition = var.delivery == null ? true : try(local.selection_bound && (length(var.delivery.app_release_purposes) > 0 && length(setsubtract(var.delivery.app_release_purposes, local.app_purposes)) == 0 &&
      var.delivery.eks.mode == "gitops" && !var.delivery.network.allow_internet_https && var.delivery.promotion == null &&
      (local.selection_functions.registry_ecr_app ? (
        var.delivery.artifactory == null && length(setsubtract(var.delivery.app_release_purposes, var.new_purposes)) == 0 &&
        toset(var.delivery.ecr_repository_arns) == toset([for p in var.delivery.app_release_purposes : "arn:aws:ecr:${local.region}:${var.aws_account_id}:repository/${local.name_prefix}-ecr-${p}"])
        ) : (
        local.selection_functions.registry_artifactory_app && length(var.delivery.ecr_repository_arns) == 0 &&
        var.delivery.release_verify_subjects == null && var.delivery.artifactory.repository_prefix == "${local.name_prefix}-docker-local/" &&
        length(var.delivery.artifactory.host) > 0 && length(var.delivery.artifactory.read_token_secret_arn) > 0
    ))), false)
    error_message = "Require compatible scoped settings for delivery."
  }
}

locals {
  # Mirror repositories of this environment: the image lock and the approved add-on images. Never an application image.
  mirror_repository_arns = sort([for p, r in local.repositories : r.arn if !contains(var.new_purposes, p)])
}

module "delivery" {
  source                   = "../../../../modules/delivery_pipeline"
  for_each                 = var.delivery == null ? {} : { this = var.delivery }
  permissions_boundary_arn = try(var.role_boundaries.service, null)

  expected_scope       = { environment = local.environment, partition = "aws", region = local.region, account_id = var.aws_account_id }
  name_prefix          = local.name_prefix
  github_oidc          = each.value.github_oidc
  application_registry = local.selection_v1.or["artifact_registry"]
  app_release_purposes = each.value.app_release_purposes
  ecr_repository_arns = local.selection_functions.registry_ecr_app ? sort([
    for p in each.value.app_release_purposes : local.repositories[p].arn
  ]) : []
  network                 = each.value.network
  eks                     = each.value.eks
  signature_identity      = each.value.signature_identity
  notification_topic_arn  = each.value.notification_topic_arn
  codebuild               = each.value.codebuild
  promotion               = each.value.promotion
  artifactory             = each.value.artifactory
  mirror                  = each.value.mirror_subjects == null ? null : { subjects = each.value.mirror_subjects, repository_arns = local.mirror_repository_arns }
  release_verify_subjects = each.value.release_verify_subjects
  tags                    = var.tags
}

output "delivery" {
  description = "GitHub workflow variables (ECR_PUBLISH_ROLE_ARN), deploy project and EKS access scope. null while delivery is null."
  value = try({
    github_codebuild_readback_role_arn = module.delivery["this"].github_codebuild_readback_role_arn
    app_release_purposes               = sort(tolist(var.delivery.app_release_purposes))
    github_oidc_provider_arn           = module.delivery["this"].oidc_provider_arn
    github_publish_role_arn            = module.delivery["this"].github_publish_role_arn
    deploy_project_name                = module.delivery["this"].deploy_project_name
    deploy_role_arn                    = module.delivery["this"].deploy_role_arn
    eks_access                         = module.delivery["this"].eks_access
    security_group_id                  = module.delivery["this"].security_group_id
    github_promote_role_arn            = module.delivery["this"].github_promote_role_arn
    promotion_source                   = module.delivery["this"].promotion_source_environment
    egress_requirements                = module.delivery["this"].egress_requirements
    github_mirror_role_arn             = module.delivery["this"].github_mirror_role_arn
    github_release_role_arn            = module.delivery["this"].github_release_verify_role_arn
  }, null)
}
