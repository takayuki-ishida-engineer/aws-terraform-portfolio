# artifactory_repositories (pre-implementation, local branch)

Technology Selection `artifact_registry = jfrog_artifactory` (ALT; Amazon ECR is the
default). Docker repositories on an existing Artifactory instance.

| Setting | Value | Source |
| --- | --- | --- |
| Keys | `<prefix>-docker-local`, `<prefix>-docker-remote`, `<prefix>-docker` | Module Fixed |
| Virtual default deployment | the local repository | Module Fixed |
| `upstream_registry_url` | `null` (no remote) | Module Default |
| `tag_retention` / `max_unique_tags` | 10 / 50 (whole numbers, 1-1000 / 0-10000; 0 = unlimited) | Module Default |
| `xray_index` | `false` | Module Default |

Output: `repository_keys`.

Validation: `upstream_registry_url` is an https registry root with no credentials or
path. Mock tests (not run): `tests/artifactory_repositories_mock.tftest.hcl`, 2
positive and 3 negative runs; they need a reviewed `jfrog/artifactory` provider lock
before CI can run them.

Dependencies and blockers: an Artifactory instance and licence; the provider needs
`url` and an access token configured in the root from the operator environment
(`JFROG_ACCESS_TOKEN`), never in tfvars; EKS image pulls need a registry credential
or pull-through design, which is not part of this module; the provider was not
initialised or validated here (provider 12.11.14, read 2026-12-11).
