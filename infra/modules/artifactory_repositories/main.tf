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
    mirror  = "${var.name_prefix}-docker-mirror-local"
    remote  = "${var.name_prefix}-docker-remote"
    virtual = "${var.name_prefix}-docker"
  }
}

# Pass 11: mirrored third-party images (image-mirror workflow candidate; written only by
# the JFrog mirror identity of infra/modules/jfrog_platform_oidc). Kept apart from the
# application repository so the admission policy globs never overlap
# (kubernetes/platform-bootstrap/security/clusterimagepolicy-artifactory.template.yaml)
# and application publishers cannot overwrite a mirrored image. Retention mirrors the
# lock: each lock-pinned tag is one entry, so a small tag count per image is enough.
resource "artifactory_local_docker_v2_repository" "mirror" {
  key             = local.keys.mirror
  description     = "Mirrored upstream images copied by digest (${var.name_prefix})"
  tag_retention   = var.tag_retention
  max_unique_tags = var.max_unique_tags
  xray_index      = var.xray_index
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
  repositories            = compact([artifactory_local_docker_v2_repository.images.key, artifactory_local_docker_v2_repository.mirror.key, try(artifactory_remote_docker_repository.upstream[0].key, "")])
  default_deployment_repo = artifactory_local_docker_v2_repository.images.key
}
