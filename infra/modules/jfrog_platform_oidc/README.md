# jfrog_platform_oidc (pre-implementation, pass 11)

Technology Selection `artifact_registry = jfrog_artifactory`. Short-lived,
least-privilege access to the Artifactory Docker repositories of one environment
through OIDC: no stored Artifactory token in GitHub or in the cluster. Provider
`jfrog/platform` (registry docs 2.2.11, read 2026-12-12). Nothing was planned, applied
or contacted.

| Setting | Value | Source |
| --- | --- | --- |
| GitHub OIDC integration | `<prefix>-github`, `provider_type = GitHub`, `organization` = repository owner, `enable_permissive_configuration = false`, audience `jfrog-<prefix>` | Module Fixed |
| Identity mappings | DEV: `publish`, `mirror`, `read`; STG/PROD: `promote`, `mirror`, `read`; claims `sub = repo:<owner>/<repo>:environment:<GitHub environment>` and `workflow_ref = <owner>/<repo>/.github/workflows/<file>@refs/heads/main` | Module Fixed |
| GitHub environments | `image-publish`, `promote-<env>`, `image-mirror-<env>`, `release-<env>` (the workflow candidates in `cicd/github-actions`) | Module Fixed |
| Token scope / audience | `applied-permissions/groups:"<group>"` / `jfrt@*` (Artifactory only) | Module Fixed |
| Token lifetimes | publish 3600 s, mirror 3600 s, promote 1800 s, read 900 s, cluster 3600 s (300-3600) | Module Default |
| Groups | `<prefix>-ci-publish`, `-ci-promote`, `-ci-mirror`, `-ci-read`, `-cluster-pull`; no members, `auto_join = false`, no admin | Module Fixed |
| Permissions | publish: READ/WRITE/ANNOTATE on the local repository; promote: READ on the lower environment's local repository, READ/WRITE/ANNOTATE on its own; mirror: READ/WRITE/ANNOTATE on the mirror repository; read: READ on the local repository; cluster: READ on local and mirror. Never DELETE or MANAGE | Module Fixed |
| `cluster_oidc` | `null` (no cluster identity) | Module Default |

Why: a digest-pinned release must never be deleted or overwritten by CI, so no identity
gets DELETE. Publishing exists only in DEV (images are built once and promoted by
digest). The GitHub mapping matches both the environment and the workflow file on
`main`, the same identity the admission policy requires for signatures, so a branch,
fork or other workflow gets no token.

Inputs: `name_prefix`, `environment`, `github_repository`, `repository_keys` (`local`,
`mirror` from `artifactory_repositories`), optional `cluster_oidc` (exact HTTPS issuer URL, audience, exact `system:serviceaccount:` subject of the refresher in
`kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml`),
optional `token_lifetimes`.

Outputs: `github_oidc` (`provider_name`, `audience`: repository variables
`JFROG_OIDC_PROVIDER`, `JFROG_OIDC_AUDIENCE`), `cluster_oidc_provider`,
`identity_mappings`, `groups`.

Tests (not run): `tests/jfrog_platform_oidc_mock.tftest.hcl`, 3 positive and 2
negative runs.

External dependencies: an Artifactory instance with the OIDC feature, an admin access
token in the operator environment (`JFROG_ACCESS_TOKEN`), the GitHub environments of the
workflow candidates, and the approved cluster issuer URL. The token-exchange endpoint and
response used by `cicd/github-actions/scripts/oidc.sh` and the refresher are
NOT_VERIFIED against a live instance. The provider lock entry for `jfrog/platform` is a
protected-file candidate.

## Promotion permissions

The prefix must end in the selected environment token (`-dev`, `-stg` or
`-prod`). Repository keys must equal `<prefix>-docker-local` and
`<prefix>-docker-mirror-local` respectively.

STG and PROD use two permissions for the same promotion group.
`platform_permission.promote_source[0]` grants only READ on the existing
lower environment's local repository (DEV for STG, STG for PROD).
`platform_permission.this["promote"]` grants READ, WRITE and ANNOTATE on
the destination local repository alone. DEV has no promotion permissions.
The lower repository must already exist. No adoption or migration is authorized.
Other tenant roles and groups can affect access. Effective token and tenant
permissions remain NOT_VERIFIED.

## Cluster trust

The generic issuer must use HTTPS and a dotted DNS name with optional
unreserved path segments. Keep the issuer path and trailing slash exact.
The optional `provider_suffix` defaults to `eks` solely to preserve legacy
names. Future cloud callers must set a distinct non-secret suffix. The
calling root must authorize the issuer and verify discovery, JWKS, audience
and exact service account claims. Syntax alone grants no trust. No future
issuer is assumed and no live exchange is authorized or verified.
