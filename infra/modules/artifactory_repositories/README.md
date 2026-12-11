# artifactory_repositories (pre-implementation, local branch)

Technology Selection `artifact_registry = jfrog_artifactory` (ALT; Amazon ECR is the
default). Docker repositories on an existing Artifactory instance.

| Setting | Value | Source |
| --- | --- | --- |
| Keys | `<prefix>-docker-local`, `<prefix>-docker-remote`, `<prefix>-docker` | Module Fixed |
| Virtual default deployment | the local repository | Module Fixed |
| `upstream_registry_url` | `null` (no remote) | Module Default |
| `tag_retention` / `max_unique_tags` | 10 / 50 | Module Default |
| `xray_index` | `false` | Module Default |

Output: `repository_keys`.

Dependencies and blockers: an Artifactory instance and licence; the provider needs
`url` and an access token configured in the root from the operator environment
(`JFROG_ACCESS_TOKEN`), never in tfvars; EKS image pulls need a registry credential
or pull-through design, which is not part of this module; the provider was not
initialised or validated here (provider 12.11.14, read 2026-12-11).
