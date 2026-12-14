# DEV artifactory root (pre-implementation asset)

Docker repositories through `infra/modules/artifactory_repositories` when
`artifact_registry = jfrog_artifactory`. Committed `artifactory_repositories = null`
creates nothing (M2a). Provider `jfrog/artifactory ~> 12.11.14`; `artifactory_url`
(HTTPS only, local override after approval); the access token is read from
`JFROG_ACCESS_TOKEN` in the operator environment only. Local backend (DEV rule). Not run.

Blockers: an Artifactory instance and licence (external contract); the EKS image pull
credential or pull-through design.


## Root inputs

[local.auto.tfvars.example](local.auto.tfvars.example) is a template. Terraform
does not load it automatically. Only after separate Owner authorization,
place approved non-secret overrides in this directory's untracked
`local.auto.tfvars`. Never commit real environment values or secrets.

| Input | Effective value or default | Source | Replacement or constraint |
| --- | --- | --- | --- |
| `project` | `project` | Root Override | DUMMY / EXTERNAL INPUT. Replace with the approved project name |
| `artifactory_url` | `https://artifactory.invalid` | Root default | DUMMY / EXTERNAL INPUT. Approved HTTPS instance URL |
| `artifactory_repositories` | `null` | Root Override | M2a candidate |
| `artifactory_repositories.upstream_registry_url` | `null` | Root default | Optional external upstream |
| `artifactory_repositories.tag_retention` | `10` | Root default | Optional |
| `artifactory_repositories.max_unique_tags` | `50` | Root default | Optional |
| `artifactory_repositories.xray_index` | `false` | Root default | Optional |
| `artifactory_oidc` | `null` | Root Override | M2a candidate requiring repositories |
| `artifactory_oidc.github_repository` | Required with OIDC | EXTERNAL INPUT | Approved owner and repository |
| `artifactory_oidc.cluster_oidc` | `null` | Root default | Optional. Supply `issuer_url`, `audience` and `subject` from the approved cluster contract |

OIDC requires the repository configuration. Both inputs must remain `null`
until separately authorized. Nested defaults apply only within supplied objects.
See the [repository module](../../../../modules/artifactory_repositories/README.md)
and [OIDC module](../../../../modules/jfrog_platform_oidc/README.md).

The AWS root accepts only the exact ca-central-1 EKS issuer format with a
32-character uppercase hexadecimal ID. It passes the legacy `eks` suffix
explicitly. Confirm the authorized cluster, issuer discovery, JWKS and
exact claims before activation. The generic module's URL validation cannot
authorize an arbitrary issuer here.

## Scoped selection candidate (B09B)

Supply selection_account_id independently (12 digits) alongside project, environment, aws and ca-central-1. No provider lookup supplies the expected account. Only jfrog_artifactory permits application repository settings. OIDC also requires those settings. Platform mirrors stay on ECR. No credentials, repository provisioning or migration are authorized.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
