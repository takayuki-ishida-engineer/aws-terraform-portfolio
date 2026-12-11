output "repository_keys" {
  description = "Local, remote (null when absent) and virtual Docker repository keys."
  value = {
    local   = artifactory_local_docker_v2_repository.images.key
    remote  = try(artifactory_remote_docker_repository.upstream[0].key, null)
    virtual = artifactory_virtual_docker_repository.resolve.key
  }
}
