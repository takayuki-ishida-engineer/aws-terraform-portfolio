# Pre-implementation native test candidate (not run). Mock provider only; no
# Artifactory instance, URL or token is used.
mock_provider "artifactory" {}

variables {
  name_prefix = "test-dev"
}

run "local_only" {
  command = plan

  assert {
    condition     = artifactory_local_docker_v2_repository.images.key == "test-dev-docker-local" && length(artifactory_remote_docker_repository.upstream) == 0
    error_message = "Without an upstream URL only the local repository is created."
  }
  assert {
    condition     = tolist(artifactory_virtual_docker_repository.resolve.repositories) == tolist(["test-dev-docker-local", "test-dev-docker-mirror-local"]) && artifactory_virtual_docker_repository.resolve.default_deployment_repo == "test-dev-docker-local"
    error_message = "The virtual repository resolves the local and mirror repositories and deploys to the local repository."
  }
  assert {
    condition     = artifactory_local_docker_v2_repository.mirror.key == "test-dev-docker-mirror-local" && output.repository_keys.mirror == "test-dev-docker-mirror-local"
    error_message = "Pass 11: mirrored upstream images have their own local repository."
  }
  assert {
    condition     = output.repository_keys.remote == null && output.repository_keys.virtual == "test-dev-docker"
    error_message = "Repository keys follow <prefix>-docker[-purpose]."
  }
}

run "with_upstream_cache" {
  command = plan
  variables {
    upstream_registry_url = "https://registry.example.com"
  }

  assert {
    condition     = artifactory_remote_docker_repository.upstream[0].key == "test-dev-docker-remote" && artifactory_remote_docker_repository.upstream[0].url == "https://registry.example.com"
    error_message = "The remote repository caches the upstream registry."
  }
  assert {
    condition     = tolist(artifactory_virtual_docker_repository.resolve.repositories) == tolist(["test-dev-docker-local", "test-dev-docker-mirror-local", "test-dev-docker-remote"])
    error_message = "Local first, then the mirror, then the upstream cache."
  }
}

run "rejects_plain_http_upstream" {
  command = plan
  variables {
    upstream_registry_url = "http://registry.example.com"
  }
  expect_failures = [var.upstream_registry_url]
}

run "rejects_credentials_in_url" {
  command = plan
  variables {
    upstream_registry_url = "https://user:token@registry.example.com"
  }
  expect_failures = [var.upstream_registry_url]
}

run "rejects_zero_retention" {
  command = plan
  variables {
    tag_retention = 0
  }
  expect_failures = [var.tag_retention]
}
