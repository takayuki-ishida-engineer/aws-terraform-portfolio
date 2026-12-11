# Pre-implementation (local branch asset): Technology Selection artifact_registry =
# "jfrog_artifactory" (ALT; Amazon ECR stays the default). Docker repositories on an
# existing JFrog Artifactory instance through the jfrog/artifactory provider:
# a local repository for built images, a remote cache for one upstream registry, and
# a virtual repository that resolves local first.
# Evidence: registry.terraform.io/providers/jfrog/artifactory 12.11.14 docs
# (artifactory_local_docker_v2_repository, artifactory_remote_docker_repository,
# artifactory_virtual_docker_repository), read 2026-12-11. Schema to be re-checked
# by terraform validate in CI before adoption.

locals {
  keys = {
    local   = "${var.name_prefix}-docker-local"
    remote  = "${var.name_prefix}-docker-remote"
    virtual = "${var.name_prefix}-docker"
  }
}

resource "artifactory_local_docker_v2_repository" "images" {
  key             = local.keys.local
  description     = "Built application images (${var.name_prefix})"
  tag_retention   = var.tag_retention
  max_unique_tags = var.max_unique_tags
  xray_index      = var.xray_index
}

resource "artifactory_remote_docker_repository" "upstream" {
  count       = var.upstream_registry_url == null ? 0 : 1
  key         = local.keys.remote
  description = "Read-through cache of ${var.upstream_registry_url}"
  url         = var.upstream_registry_url
  xray_index  = var.xray_index
}

resource "artifactory_virtual_docker_repository" "resolve" {
  key                     = local.keys.virtual
  description             = "Local first, then the upstream cache"
  repositories            = compact([artifactory_local_docker_v2_repository.images.key, try(artifactory_remote_docker_repository.upstream[0].key, "")])
  default_deployment_repo = artifactory_local_docker_v2_repository.images.key
}
