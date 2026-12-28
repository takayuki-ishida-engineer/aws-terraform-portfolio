# Pre-implementation native test candidate (pass 11, not run). Mock provider only; no
# JFrog instance, URL or token is used.
mock_provider "platform" {}

variables {
  name_prefix       = "test-dev"
  environment       = "dev"
  github_repository = "example-owner/example-repo"
  repository_keys = {
    local  = "test-dev-docker-local"
    mirror = "test-dev-docker-mirror-local"
  }
}

run "dev_publish_mirror_read" {
  command = plan

  assert {
    condition     = platform_oidc_configuration.github.provider_type == "GitHub" && platform_oidc_configuration.github.organization == "example-owner" && platform_oidc_configuration.github.enable_permissive_configuration == false
    error_message = "GitHub OIDC is restricted to the repository owner and non-permissive."
  }
  assert {
    condition     = sort(keys(platform_oidc_identity_mapping.github)) == tolist(["mirror", "publish", "read"])
    error_message = "DEV has publish, mirror and read identities and no promote identity."
  }
  assert {
    condition     = jsondecode(platform_oidc_identity_mapping.github["publish"].claims_json).sub == "repo:example-owner/example-repo:environment:image-publish" && jsondecode(platform_oidc_identity_mapping.github["publish"].claims_json).workflow_ref == "example-owner/example-repo/.github/workflows/image-supply-chain.yml@refs/heads/main"
    error_message = "The publish mapping matches exactly one workflow job on main."
  }
  assert {
    condition     = alltrue([for m in platform_oidc_identity_mapping.github : m.token_spec.audience == "jfrt@*" && m.token_spec.expires_in <= 3600])
    error_message = "Tokens are Artifactory-only and short-lived."
  }
  assert {
    condition     = alltrue([for p in platform_permission.this : !contains(flatten([for g in p.artifact.actions.groups : tolist(g.permissions)]), "DELETE") && !contains(flatten([for g in p.artifact.actions.groups : tolist(g.permissions)]), "MANAGE")])
    error_message = "No identity can delete or manage."
  }
  assert {
    condition     = length(platform_oidc_configuration.cluster) == 0 && length(platform_oidc_identity_mapping.cluster) == 0
    error_message = "No cluster identity without cluster_oidc."
  }
}

run "stg_promote_reads_dev" {
  command = plan
  variables {
    name_prefix = "test-stg"
    environment = "stg"
    repository_keys = {
      local  = "test-stg-docker-local"
      mirror = "test-stg-docker-mirror-local"
    }
  }

  assert {
    condition     = sort(keys(platform_oidc_identity_mapping.github)) == tolist(["mirror", "promote", "read"])
    error_message = "STG has promote instead of publish."
  }
  assert {
    condition = toset([for t in platform_permission.this["promote"].artifact.targets : t.name]) == toset(["test-stg-docker-local"]) && (
      toset([for t in platform_permission.promote_source[0].artifact.targets : t.name]) == toset(["test-dev-docker-local"])
    ) && alltrue([for g in platform_permission.promote_source[0].artifact.actions.groups : toset(g.permissions) == toset(["READ"])])
    error_message = "Promote reads the DEV repository and writes its own."
  }
}

run "cluster_pull_identity" {
  command = plan
  variables {
    cluster_oidc = {
      issuer_url = "https://oidc.eks.ca-central-1.amazonaws.com/id/0123456789ABCDEF0123456789ABCDEF"
      audience   = "jfrog-test-dev"
      subject    = "system:serviceaccount:test-registry-auth:registry-pull-refresher"
    }
  }

  assert {
    condition     = platform_oidc_configuration.cluster[0].provider_type == "generic" && jsondecode(platform_oidc_identity_mapping.cluster[0].claims_json).sub == "system:serviceaccount:test-registry-auth:registry-pull-refresher"
    error_message = "The cluster mapping matches exactly the refresher ServiceAccount."
  }
}

run "rejects_long_lived_tokens" {
  command = plan
  variables {
    token_lifetimes = { publish = 86400 }
  }
  expect_failures = [var.token_lifetimes]
}

run "rejects_foreign_issuer" {
  command = plan
  variables {
    cluster_oidc = {
      issuer_url = "https://issuer.example.com"
      audience   = "jfrog-test-dev"
      subject    = "system:serviceaccount:test-registry-auth:registry-pull-refresher"
    }
  }
  expect_failures = [var.cluster_oidc]
}

run "prod_application_only" {
  command = plan
  variables {
    name_prefix = "test-prod"
    environment = "prod"
    repository_keys = {
      local  = "test-prod-docker-local"
      mirror = "test-prod-docker-mirror-local"
    }
    cluster_oidc = {
      issuer_url = "https://issuer.example.invalid"
      audience   = "jfrog-test-prod"
      subject    = "system:serviceaccount:test-registry-auth:registry-pull-refresher"
    }
  }

  assert {
    condition = sort(keys(platform_oidc_identity_mapping.github)) == tolist(["promote", "read"]) && (
      toset(keys(local.permissions)) == toset(["cluster", "promote", "read"])
    ) && toset(keys(local.permissions.cluster.targets)) == toset(["test-prod-docker-local"])
    error_message = "PROD must have no JFrog platform mirror writer, publisher, or cluster mirror read."
  }
  assert {
    condition = toset([for t in platform_permission.promote_source[0].artifact.targets : t.name]) == toset(["test-stg-docker-local"]) && (
      alltrue([for g in platform_permission.promote_source[0].artifact.actions.groups : toset(g.permissions) == toset(["READ"])])
    ) && local.github_identities.promote.lifetime == 1800 && local.github_identities.read.lifetime == 900
    error_message = "The lower-environment grant must be READ only and role lifetimes must stay scoped."
  }
}
