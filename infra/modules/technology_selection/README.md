# technology_selection (pre-implementation asset)

Validation-only module for the Architecture Option C Technology Selection Matrix.
It has no provider and no resources. It resolves each capability selection
against environment defaults, applies cross-capability rules and publishes a
typed `technology_selection_reference` for consuming roots.

**Status:** pre-implementation asset on a local branch. Not reviewed, not run in
CI, not adopted. It changes no Closed Draft gate, Owner decision or activation.

## Modes and variables

| Capability | Mode | Variable | Values | Module Default (null → env default) |
| --- | --- | --- | --- | --- |
| Cloud & AI Observability (APM) | OR | `apm` | `cloudwatch_application_signals`, `datadog`, `dynatrace`, `new_relic`, `splunk_observability_cloud`, `splunk_appdynamics` | DEV `cloudwatch_application_signals`; STG/PROD `datadog` |
| Log analytics | OR | `log_analytics` | `unselected`, `amazon_opensearch`, `elastic_stack`, `splunk` | `unselected` |
| GitOps | OR | `gitops` | `eks_argocd_capability`, `flux_cd` | `eks_argocd_capability` |
| Artifact registry | OR | `artifact_registry` | `amazon_ecr`, `jfrog_artifactory` | `amazon_ecr` |
| Event streaming | OR | `event_streaming` | `amazon_msk`, `self_managed_kafka` | `amazon_msk` |
| Metrics storage | OR | `metrics_storage` | `amazon_managed_prometheus`, `self_managed_prometheus` | DEV/STG `self_managed_prometheus`; PROD `amazon_managed_prometheus` |
| Visualization | OR | `visualization` | `self_managed_grafana`, `amazon_managed_grafana` | `self_managed_grafana` |
| Secrets management | OR | `secrets_management` | `aws_secrets_manager`, `hashicorp_vault` | `aws_secrets_manager` |
| Relational database | OR | `relational_database` | `rds_postgresql`, `aurora_postgresql` | DEV `rds_postgresql`; STG/PROD `aurora_postgresql` |
| AI Search & Data Platform | OR | `ai_search` | `unselected`, `amazon_opensearch_service`, `elasticsearch` | `unselected` |
| AI-powered Security & SIEM | OR | `siem` | `unselected`, `splunk_enterprise_security`, `elastic_security`, `sumo_logic_cloud_siem`, `datadog_cloud_siem` | `unselected` |
| OpenTelemetry / ADOT | AND | `opentelemetry_adot` | bool | `true` |
| Prometheus collector | AND | `prometheus_collector` | bool | `true` |
| Kustomize | AND | `kustomize` | bool | `false` |
| SonarQube | AND | `sonarqube` | bool | `false` |
| Trivy | AND | `trivy` | bool | `true` (S8 design; activation blocked) |
| PagerDuty | AND | `pagerduty` | bool | `false` |
| Vault dynamic credentials | OPTIONAL | `vault_dynamic_credentials` | bool | `false` |
| SolarWinds Observability | OPTIONAL | `solarwinds_observability` | bool | `false` |
| BMC Helix | OPTIONAL | `bmc_helix` | bool | `false` |

Cosign / Checkov and GitHub Actions OIDC / private CodeBuild are CONTEXT rows
in the Matrix and intentionally have no selector. Their implementations are the
supply-chain workflow candidate under `cicd/` and, since pass 6, the
`delivery_pipeline` module (registry root input `delivery`).

## Rules (output preconditions)

- `vault_dynamic_credentials` requires `secrets_management = "hashicorp_vault"`.
- `amazon_managed_prometheus` requires `prometheus_collector` or `opentelemetry_adot`.
- `self_managed_prometheus` requires `prometheus_collector`.

RDS in PROD is allowed (OR) and reported in `deviations_from_environment_default`.

## Outputs

`technology_selection_reference` (interface_version 1 + sha256), `modes`,
`or_implementation` (status per value: `repository_module`,
`repository_closed_draft`, `repository_module_new_use`,
`preimplementation_module`, `preimplementation_manifest`,
`preimplementation_blocked`, `reference_only`, `not_selected`),
`reference_only_selections`, `deviations_from_environment_default`,
`addon_candidates` and the constant `activation` (`activation_permitted = false`).

`reference_only` values have no repository implementation. None is invented;
each needs an integration contract, edition / hosting decision and evidence.
No `reference_only` value remains after pass 7. `splunk_appdynamics` is
`preimplementation_external_input` (status IMPLEMENTED_EXTERNAL_INPUT_REQUIRED): the
repository holds both official OTLP routes and their parameters, and the account
values are external inputs. `root_bindings.apm` lists
`kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml` (OTIG gateway,
default for STG/PROD), `appdynamics-otis-export.template.yaml` (direct OTLP/HTTP with the
`x-api-key` header, DEV only; OTIS ends in 2027), `appdynamics.parameters.json`
(environment values, external inputs, activation conditions, OTIG preparation steps)
and `kubernetes/addons/adot`. The rule `appdynamics_requires_otel_collector` refuses
`apm = splunk_appdynamics` with `opentelemetry_adot = false`. Output
`external_input_required_selections` lists such capabilities.
`new_relic`, `splunk_observability_cloud` and `sumo_logic_cloud_siem` are now
`preimplementation_manifest`: their values were checked against the published chart
values and reference credentials only through named Kubernetes Secrets (Sumo Logic uses
in-cluster collection, so the Firehose URL-token path stays excluded).

Output `root_bindings` maps each selected capability to the root inputs (M2a,
null-only) and Kubernetes candidate paths that implement it. Pass 11 adds the
vendor-side IaC: `external-services.<block>` entries point at the DEV
`external-services` root (Datadog, New Relic, Splunk Observability Cloud, Dynatrace,
Sumo Logic, Splunk Platform, Elastic, PagerDuty, Grafana, SolarWinds Observability),
`artifactory.artifactory_oidc` at the JFrog OIDC module, `cicd/sonarqube/configure_project.py`
at the SonarQube Web API configuration and `vault_platform_config.raft_snapshot` at the
Vault snapshot role. The AND and OPTIONAL
tools map too: `sonarqube` and `trivy` to the CI/CD candidates under `cicd/`,
`solarwinds_observability` to the swo-k8s-collector values template (token read from
the existing Secret `solarwinds-api-token`), and `bmc_helix` to `observability.event_integration_adapter`
and `ops/lambdas/event_forwarder` (pass 7: a vendor-neutral SNS/SQS/Lambda HTTPS
adapter; the BMC endpoint, authentication and mapping are external inputs because the
vendor documentation refused automated access with HTTP 403). `amazon_ecr` also binds
`registry.delivery` (GitHub OIDC publish role and private CodeBuild deploy). OpenSearch is split by purpose: `amazon_opensearch` (log analytics) and
`amazon_opensearch_service` (vector search) use `opensearch_serverless_collection`
in the observability and data-warehouse roots, while the A4 data search keeps the
managed domain module `opensearch`.
The sample application candidate (`kubernetes/apps/sample-api`) is a Kustomize base
with components and overlays, so adopting it as written needs `kustomize = true`; the
committed DEV selection keeps `kustomize = false` and `root_bindings.kustomize` empty.
Mock tests (not run): `tests/technology_selection.tftest.hcl`.

Examples for STG and PROD are in `examples/`.

## Scoped projection (09A)

The scoped AWS reference carries the five scope fields and the unchanged v1 document. The resource-free binding passes all 11 OR, six AND and three OPTIONAL inputs explicitly back to the original resolver and compares the complete result. Terraform object conversion can discard extra fields and coerce scalars. B10 must validate raw JSON, duplicate and unknown fields, canonical envelope digest, independently expected source and lineage. The Terraform checksum detects compatibility errors. It provides no signature or receipt. Do not compare it with Python canonical bytes.

The flat boolean output `effective_functions` contains the following keys in matrix order.

- `apm_cloudwatch`, `apm_datadog`, `apm_dynatrace`, `apm_newrelic`, `apm_splunk_observability`, `apm_appdynamics`, `logs_aoss`, `logs_elastic`, `logs_splunk`, `gitops_argocd`
- `gitops_flux`, `registry_ecr_app`, `registry_artifactory_app`, `stream_msk`, `stream_strimzi`, `metrics_amp`, `metrics_prometheus`, `grafana_self_managed`, `grafana_managed`, `app_secrets_aws`
- `app_secrets_vault`, `database_rds`, `database_aurora`, `ai_aoss`, `ai_elastic`, `siem_splunk`, `siem_elastic`, `siem_sumo`, `siem_datadog`
- `adot`, `prometheus_collector`, `kustomize`, `sonarqube`, `trivy`, `pagerduty`, `vault_dynamic_credentials`, `solarwinds`, `bmc_helix`

The legacy projection supports only CloudWatch → aws_native and Datadog → datadog. Other APM choices have a null profile. AMP and database engine derive from their own rows. A4, AI search, log analytics and Security Lake SIEM retain separate purposes. Catalog paths describe candidate owners. Add-on names never install anything.

| Input scenario | Offline result |
|---|---|
| DEV defaults | CloudWatch, RDS, self-managed Prometheus and Grafana |
| STG defaults | Datadog, Aurora, self-managed Prometheus and Grafana |
| PROD defaults | Datadog, Aurora, AMP and self-managed Grafana |
| No scope or reference and no capability requests | Legacy v1 remains available, scoped requests remain absent |
| Foreign scope, wrong checksum, missing or extra map key, invalid enum or null boolean | Reject the binding |
| Independent controls | No change to firewall, NP-2B, KMS, identity, backup, signing, scanning or deployment authority |
| Populated state | No automatic transition, adoption or migration |
