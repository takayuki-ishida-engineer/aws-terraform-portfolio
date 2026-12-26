# Pre-implementation (local branch asset, pass 11): Technology Selection
# artifact_registry = jfrog_artifactory. Short-lived, least-privilege access to the
# Artifactory Docker repositories of one environment, without a stored token:
#
# - GitHub Actions: one OIDC integration (provider_type GitHub, organization = the
#   repository owner, enable_permissive_configuration = false) and one identity mapping
#   per job. Each mapping matches the exact sub (repo:<owner>/<repo>:environment:<GitHub
#   environment>) and workflow_ref (<owner>/<repo>/.github/workflows/<file>@refs/heads/main)
#   of exactly one workflow candidate job, and issues an Artifactory-only token
#   (audience jfrt@*) for one group.
# - EKS: an optional generic OIDC integration for the cluster issuer and one mapping for
#   the pull-secret refresher ServiceAccount (read-only).
# - Groups and permissions: publish (DEV builds: read/write/annotate on the local
#   repository), promote (STG/PROD: read on the lower environment's local repository,
#   write on its own), mirror (write on the mirror repository), read (release-lock
#   verification) and cluster (pulls and signature reads). No DELETE, no MANAGE, no
#   admin: digests are immutable once pushed and nothing here can remove a release.
#
# Evidence: registry.terraform.io jfrog/platform 2.2.11 docs (platform_oidc_configuration,
# platform_oidc_identity_mapping, platform_group, platform_permission), read 2026-12-12.
# NOT_VERIFIED: no plan or apply ran; the token-exchange response fields used by the
# workflow helper (cicd/github-actions/scripts/oidc.sh) are not verified against a live
# instance.

locals {
  owner = split("/", var.github_repository)[0]
  # Audience the workflows request for their GitHub OIDC token (oidc.sh jfrog ...).
  github_audience = "jfrog-${var.name_prefix}"
  workflow_prefix = "${var.github_repository}/.github/workflows"

  # One entry per GitHub job identity. publish exists only in DEV (images are built
  # once); promote only in STG/PROD (it copies from the lower environment).
  github_identities_all = merge(
    var.environment == "dev" ? {
      publish = {
        github_environment = "image-publish"
        workflow           = "image-supply-chain.yml"
        group              = "${var.name_prefix}-ci-publish"
        lifetime           = var.token_lifetimes.publish
      }
    } : {},
    var.environment == "dev" ? {} : {
      promote = {
        github_environment = "promote-${var.environment}"
        workflow           = "image-supply-chain.yml"
        group              = "${var.name_prefix}-ci-promote"
        lifetime           = var.token_lifetimes.promote
      }
    },
    {
      mirror = {
        github_environment = "image-mirror-${var.environment}"
        workflow           = "image-mirror.yml"
        group              = "${var.name_prefix}-ci-mirror"
        lifetime           = var.token_lifetimes.mirror
      }
      read = {
        github_environment = "release-${var.environment}"
        workflow           = "release-lock.yml"
        group              = "${var.name_prefix}-ci-read"
        lifetime           = var.token_lifetimes.read
      }
    }
  )

  lower_environment = { stg = "dev", prod = "stg" }
  # The lower environment's local repository follows the same naming
  # (<project>-<env>-docker-local); promote reads it and writes its own.
  lower_local_key = var.environment == "dev" ? null : "${trimsuffix(var.name_prefix, "-${var.environment}")}-${local.lower_environment[var.environment]}-docker-local"

  permissions_all = merge(
    var.environment == "dev" ? {
      publish = {
        group   = "${var.name_prefix}-ci-publish"
        targets = { (var.repository_keys.local) = ["READ", "WRITE", "ANNOTATE"] }
      }
    } : {},
    var.environment == "dev" ? {} : {
      promote = {
        group = "${var.name_prefix}-ci-promote"
        targets = {
          (var.repository_keys.local) = ["READ", "WRITE", "ANNOTATE"]
        }
      }
    },
    {
      mirror = {
        group   = "${var.name_prefix}-ci-mirror"
        targets = { (var.repository_keys.mirror) = ["READ", "WRITE", "ANNOTATE"] }
      }
      read = {
        group   = "${var.name_prefix}-ci-read"
        targets = { (var.repository_keys.local) = ["READ"] }
      }
    },
    var.cluster_oidc == null ? {} : {
      cluster = {
        group = "${var.name_prefix}-cluster-pull"
        targets = merge(
          { (var.repository_keys.local) = ["READ"] },
          var.environment == "prod" ? {} : { (var.repository_keys.mirror) = ["READ"] }
        )
      }
    }
  )
  github_identities = { for k, v in local.github_identities_all : k => v if var.environment != "prod" || k != "mirror" }
  permissions       = { for k, v in local.permissions_all : k => v if var.environment != "prod" || k != "mirror" }
}

resource "platform_oidc_configuration" "github" {
  name          = "${var.name_prefix}-github"
  description   = "GitHub Actions of ${var.github_repository} (${var.environment})"
  issuer_url    = "https://token.actions.githubusercontent.com"
  provider_type = "GitHub"
  organization  = local.owner
  audience      = local.github_audience
  # Restrictive mode (GitHub only): a token must match an identity mapping's claims.
  enable_permissive_configuration = false
}

resource "platform_oidc_configuration" "cluster" {
  count = var.cluster_oidc == null ? 0 : 1

  name          = "${var.name_prefix}-${var.cluster_oidc.provider_suffix}"
  description   = "Kubernetes service account tokens of ${var.name_prefix}"
  issuer_url    = var.cluster_oidc.issuer_url
  token_issuer  = var.cluster_oidc.issuer_url
  provider_type = "generic"
  audience      = var.cluster_oidc.audience
}

resource "platform_group" "this" {
  for_each = local.permissions

  name        = each.value.group
  description = "OIDC-only ${each.key} identity of ${var.name_prefix}; no members, no admin."
  # Never auto-join new users; membership comes only from the OIDC token scope.
  auto_join        = false
  admin_privileges = false
}

resource "platform_permission" "this" {
  for_each = local.permissions

  name = "${var.name_prefix}-${each.key}"
  artifact = {
    actions = {
      groups = [{ name = platform_group.this[each.key].name, permissions = toset(flatten(values(each.value.targets))) }]
    }
    targets = [for key, _ in each.value.targets : { name = key, include_patterns = ["**"] }]
  }
}

resource "platform_permission" "promote_source" {
  count = var.environment == "dev" ? 0 : 1

  name = "${var.name_prefix}-promote-source"
  artifact = {
    actions = {
      groups = [{
        name        = platform_group.this["promote"].name
        permissions = ["READ"]
      }]
    }
    targets = [{
      name             = local.lower_local_key
      include_patterns = ["**"]
    }]
  }
}

resource "platform_oidc_identity_mapping" "github" {
  for_each = local.github_identities

  name          = "${var.name_prefix}-${each.key}"
  description   = "${each.value.workflow} job in GitHub environment ${each.value.github_environment}, main only"
  provider_name = platform_oidc_configuration.github.name
  priority      = 1
  claims_json = jsonencode({
    sub          = "repo:${var.github_repository}:environment:${each.value.github_environment}"
    workflow_ref = "${local.workflow_prefix}/${each.value.workflow}@refs/heads/main"
  })
  token_spec = {
    scope      = "applied-permissions/groups:\"${platform_group.this[each.key].name}\""
    audience   = "jfrt@*"
    expires_in = each.value.lifetime
  }
}

resource "platform_oidc_identity_mapping" "cluster" {
  count = var.cluster_oidc == null ? 0 : 1

  name          = "${var.name_prefix}-cluster-pull"
  description   = "Pull-secret refresher ${var.cluster_oidc.subject}"
  provider_name = platform_oidc_configuration.cluster[0].name
  priority      = 1
  claims_json = jsonencode({
    sub = var.cluster_oidc.subject
    aud = var.cluster_oidc.audience
  })
  token_spec = {
    scope      = "applied-permissions/groups:\"${platform_group.this["cluster"].name}\""
    audience   = "jfrt@*"
    expires_in = var.token_lifetimes.cluster
  }
}
