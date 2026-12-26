output "registry" {
  description = "For the operator's mirror copy (B3): the private registry host and, per locked purpose, the repository name, ARN and URL. No credentials or tokens."
  value = {
    host         = "${var.aws_account_id}.dkr.ecr.${local.region}.amazonaws.com"
    repositories = { for p, r in module.repositories.repositories : p => r if contains(local.purposes, p) }
  }

  precondition {
    # The frozen DEV lock is the upstream inventory format, not a PROD output. Each
    # purpose must appear once, so no repository is silently merged or invented.
    condition = (
      local.image_lock.lock_version == 1 &&
      local.image_lock.registry == {
        region     = local.region
        host       = "$${account_id}.dkr.ecr.ca-central-1.amazonaws.com"
        repository = "$${project}-dev-ecr-$${purpose}"
        reference  = "digest"
      } &&
      contains(local.purposes, "istio-proxy") &&
      length(distinct(local.purposes)) == length(local.purposes) &&
      toset(keys(module.repositories.repositories)) == setunion(toset(local.purposes), var.new_purposes) &&
      alltrue([for purpose, repository in module.repositories.repositories : repository.name == "${local.name_prefix}-ecr-${purpose}"])
    )
    error_message = "kubernetes/images.lock.json must use registry contract version 1 (ca-central-1, <project>-dev-ecr-<purpose>, digest references) with each purpose once, and every repository must carry its purpose's name."
  }
}

output "artifact_reference_candidate" {
  value = {
    schema_version = 1
    status         = "BLOCKED"
    scope          = module.context.scope
    locked_repositories = {
      for p, r in module.repositories.repositories : p => {
        repository_arn = r.arn
        repository_url = r.repository_url
      } if contains(local.purposes, p)
    }
    application_repositories = {
      for p, r in module.repositories.repositories : p => {
        repository_arn = r.arn
        repository_url = r.repository_url
      } if contains(var.new_purposes, p)
    }
  }
}
