# DEV artifactory root (pre-implementation asset)

Docker repositories through `infra/modules/artifactory_repositories` when
`artifact_registry = jfrog_artifactory`. Committed `artifactory_repositories = null`
creates nothing (M2a). Provider `jfrog/artifactory ~> 12.11.14`; `artifactory_url`
(https only, **Root Override** local value); the access token is read from
`JFROG_ACCESS_TOKEN` in the operator environment only. Local backend (DEV rule). Not run.

Blockers: an Artifactory instance and licence (external contract); the EKS image pull
credential or pull-through design.
