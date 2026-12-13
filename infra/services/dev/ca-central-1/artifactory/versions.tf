terraform {
  required_version = "~> 1.17.0"

  required_providers {
    artifactory = {
      source  = "jfrog/artifactory"
      version = "~> 12.11.14"
    }
    # Pass 11: OIDC integrations, identity mappings, groups and permissions
    # (registry.terraform.io jfrog/platform, latest 2.2.11 on 2026-12-12). The
    # .terraform.lock.hcl entry is a protected-file candidate (patch 0006 regeneration).
    platform = {
      source  = "jfrog/platform"
      version = "~> 2.2.11"
    }
  }
}
