output "github_oidc" {
  description = "Values for the workflow candidates (repository variables JFROG_OIDC_PROVIDER and JFROG_OIDC_AUDIENCE)."
  value = {
    provider_name = platform_oidc_configuration.github.name
    audience      = local.github_audience
  }
}

output "cluster_oidc_provider" {
  description = "OIDC provider name for the pull-secret refresher (jfrog_cluster_oidc_provider), or null."
  value       = try(platform_oidc_configuration.cluster[0].name, null)
}

output "identity_mappings" {
  description = "Identity mapping name per job identity."
  value       = merge({ for k, m in platform_oidc_identity_mapping.github : k => m.name }, length(platform_oidc_identity_mapping.cluster) == 0 ? {} : { cluster = platform_oidc_identity_mapping.cluster[0].name })
}

output "groups" {
  description = "Artifactory group per identity (no members; tokens carry the group scope)."
  value       = { for k, g in platform_group.this : k => g.name }
}
