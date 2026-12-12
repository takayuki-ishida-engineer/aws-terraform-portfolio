# =============================================================================
# TECHNOLOGY SELECTION — DEV / ca-central-1
# Source: Architecture 01 / 02 and the Technology Selection Matrix (Option C).
#
# OR       = one primary implementation per capability (string, validated).
#            null (or omitted) = environment default shown on each line.
# AND      = independent component (bool).
# OPTIONAL = extension adopted only when its condition exists (bool).
# CONTEXT  = design context only, no selector: Cosign / Checkov policy (S8),
#            GitHub Actions OIDC / private CodeBuild (deployment authentication).
#
# A selection is design intent. It creates nothing, enables nothing and leaves
# every Closed Draft gate, Owner decision and m2a-selection status unchanged.
# Implementation status per value: module output or_implementation (implementation_catalog)
# and root_bindings. "reference only" values have no repository implementation and none
# is invented.
# =============================================================================

# ----------------------------------------------------------------------------- OR

# Cloud & AI Observability — primary APM backend. DEV default: cloudwatch_application_signals
#   cloudwatch_application_signals : CloudWatch Application Signals via the
#                                    amazon-cloudwatch-observability add-on (AWS-native)
#   datadog                        : existing Datadog representative profile (STG/PROD default)
#   dynatrace                      : Dynatrace (ALT)
#   new_relic                      : New Relic (ALT / NEW)
#   splunk_observability_cloud     : Splunk Observability Cloud (ALT / NEW)
#   splunk_appdynamics             : Splunk AppDynamics (ALT / NEW, reference only; overlaps /
#                                    integrates with Splunk Observability Cloud)
apm = null

# Log analytics backend (CloudWatch Logs is always retained). DEV default: unselected
#   unselected        : no log analytics backend chosen yet
#   amazon_opensearch : OpenSearch Serverless TIMESERIES collection (observability
#                       root), separate from the A4 data-search domain
#   elastic_stack     : Elastic Stack
#   splunk            : Splunk
log_analytics = null

# GitOps reconciler (no dual ownership). DEV default: eks_argocd_capability
#   eks_argocd_capability : EKS Capability for Argo CD [BASE] (existing Closed Draft)
#   flux_cd               : Flux CD [ALT]
gitops = null

# Application image registry. DEV default: amazon_ecr
#   amazon_ecr        : Amazon ECR [BASE]
#   jfrog_artifactory : JFrog Artifactory [ALT] (ECR stays for
#                       locked platform images)
artifact_registry = null

# Event streaming, when streaming is in scope. DEV default: amazon_msk
#   amazon_msk         : Amazon MSK (existing Closed Draft A1)
#   self_managed_kafka : self-managed Apache Kafka (ALT)
event_streaming = null

# Primary Prometheus metrics backend. DEV default: self_managed_prometheus
#   amazon_managed_prometheus : Amazon Managed Service for Prometheus (PROD design default)
#   self_managed_prometheus   : in-cluster Prometheus (existing design)
metrics_storage = null

# Primary metrics dashboard. DEV default: self_managed_grafana
#   self_managed_grafana   : in-cluster Grafana [BASE]
#   amazon_managed_grafana : Amazon Managed Grafana [ALT] (pre-implementation module)
visualization = null

# Application secret backend. DEV default: aws_secrets_manager
#   aws_secrets_manager : AWS Secrets Manager [BASE] (metadata only, approach A)
#   hashicorp_vault     : HashiCorp Vault [ALT]
secrets_management = null

# Relational database engine. DEV default: rds_postgresql (STG/PROD: aurora_postgresql)
#   rds_postgresql    : RDS for PostgreSQL (single-AZ DEV design)
#   aurora_postgresql : Aurora PostgreSQL Provisioned writer / reader across AZs
relational_database = null

# AI Search & Data Platform — vector / hybrid search for RAG only. DEV default: unselected
#   unselected                : not chosen
#   amazon_opensearch_service : OpenSearch Serverless VECTORSEARCH collection
#                               (data-warehouse root), separate from A4 and logs
#   elasticsearch             : Elasticsearch
ai_search = null

# AI-powered Security & SIEM — complements AWS security services. DEV default: unselected
#   unselected                 : no primary SIEM
#   splunk_enterprise_security : Splunk Enterprise Security
#   elastic_security           : Elastic Security
#   sumo_logic_cloud_siem      : Sumo Logic Cloud SIEM
#   datadog_cloud_siem         : Datadog Cloud SIEM
siem = null

# ---------------------------------------------------------------------------- AND

opentelemetry_adot   = true  # OpenTelemetry / ADOT collector (existing reference component)
prometheus_collector = true  # Prometheus scrape; remote_write when AMP is selected
kustomize            = false # Kustomize overlays for GitOps rendering (not selected)
sonarqube            = false # SonarQube CI quality gate (not selected; not hosted in EKS)
trivy                = true  # Trivy CI scan (existing S8 design; activation stays blocked)
pagerduty            = false # PagerDuty escalation from Alertmanager (not selected)

# ----------------------------------------------------------------------- OPTIONAL

vault_dynamic_credentials = false # needs secrets_management = "hashicorp_vault"
solarwinds_observability  = false # only with hybrid / network / data-center scope
bmc_helix                 = false # only with enterprise AIOps / ITSM / CMDB requirements
