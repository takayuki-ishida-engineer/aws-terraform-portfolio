locals {
  # Environment defaults, taken from the "Baseline / default in drawing" column of
  # the Technology Selection Matrix and docs/architecture-v2.md (environment table).
  #   apm                 : DEV AWS-native, STG/PROD existing Datadog profile.
  #   relational_database : DEV single-AZ RDS, STG/PROD Provisioned Aurora HA target.
  #   metrics_storage     : PROD observability.amp=true design default; DEV/STG keep
  #                         the existing self-managed Prometheus design (candidate).
  #   log_analytics, ai_search, siem : no confirmed default, so "unselected".
  environment_defaults = {
    dev = {
      apm                 = "cloudwatch_application_signals"
      log_analytics       = "unselected"
      gitops              = "eks_argocd_capability"
      artifact_registry   = "amazon_ecr"
      event_streaming     = "amazon_msk"
      metrics_storage     = "self_managed_prometheus"
      visualization       = "self_managed_grafana"
      secrets_management  = "aws_secrets_manager"
      relational_database = "rds_postgresql"
      ai_search           = "unselected"
      siem                = "unselected"
    }
    stg = {
      apm                 = "datadog"
      log_analytics       = "unselected"
      gitops              = "eks_argocd_capability"
      artifact_registry   = "amazon_ecr"
      event_streaming     = "amazon_msk"
      metrics_storage     = "self_managed_prometheus"
      visualization       = "self_managed_grafana"
      secrets_management  = "aws_secrets_manager"
      relational_database = "aurora_postgresql"
      ai_search           = "unselected"
      siem                = "unselected"
    }
    prod = {
      apm                 = "datadog"
      log_analytics       = "unselected"
      gitops              = "eks_argocd_capability"
      artifact_registry   = "amazon_ecr"
      event_streaming     = "amazon_msk"
      metrics_storage     = "amazon_managed_prometheus"
      visualization       = "self_managed_grafana"
      secrets_management  = "aws_secrets_manager"
      relational_database = "aurora_postgresql"
      ai_search           = "unselected"
      siem                = "unselected"
    }
  }

  requested_or = {
    apm                 = var.apm
    log_analytics       = var.log_analytics
    gitops              = var.gitops
    artifact_registry   = var.artifact_registry
    event_streaming     = var.event_streaming
    metrics_storage     = var.metrics_storage
    visualization       = var.visualization
    secrets_management  = var.secrets_management
    relational_database = var.relational_database
    ai_search           = var.ai_search
    siem                = var.siem
  }

  or_selection = { for capability, value in local.requested_or : capability => coalesce(value, local.environment_defaults[var.environment][capability]) }

  and_selection = {
    opentelemetry_adot   = var.opentelemetry_adot
    prometheus_collector = var.prometheus_collector
    kustomize            = var.kustomize
    sonarqube            = var.sonarqube
    trivy                = var.trivy
    pagerduty            = var.pagerduty
  }

  optional_selection = {
    vault_dynamic_credentials = var.vault_dynamic_credentials
    solarwinds_observability  = var.solarwinds_observability
    bmc_helix                 = var.bmc_helix
  }

  effective_functions = tomap({
    apm_cloudwatch               = local.or_selection.apm == "cloudwatch_application_signals"
    apm_datadog                  = local.or_selection.apm == "datadog"
    apm_dynatrace                = local.or_selection.apm == "dynatrace"
    apm_newrelic                 = local.or_selection.apm == "new_relic"
    apm_splunk_observability     = local.or_selection.apm == "splunk_observability_cloud"
    apm_appdynamics              = local.or_selection.apm == "splunk_appdynamics"
    logs_aoss                    = local.or_selection.log_analytics == "amazon_opensearch"
    logs_elastic                 = local.or_selection.log_analytics == "elastic_stack"
    logs_splunk                  = local.or_selection.log_analytics == "splunk"
    gitops_argocd                = local.or_selection.gitops == "eks_argocd_capability"
    gitops_flux                  = local.or_selection.gitops == "flux_cd"
    registry_ecr_app             = local.or_selection.artifact_registry == "amazon_ecr"
    registry_artifactory_app     = local.or_selection.artifact_registry == "jfrog_artifactory"
    stream_msk                   = local.or_selection.event_streaming == "amazon_msk"
    stream_strimzi               = local.or_selection.event_streaming == "self_managed_kafka"
    metrics_amp                  = local.or_selection.metrics_storage == "amazon_managed_prometheus"
    metrics_prometheus           = local.or_selection.metrics_storage == "self_managed_prometheus"
    grafana_self_managed         = local.or_selection.visualization == "self_managed_grafana"
    grafana_managed              = local.or_selection.visualization == "amazon_managed_grafana"
    app_secrets_aws              = local.or_selection.secrets_management == "aws_secrets_manager"
    app_secrets_vault            = local.or_selection.secrets_management == "hashicorp_vault"
    database_rds                 = local.or_selection.relational_database == "rds_postgresql"
    database_aurora              = local.or_selection.relational_database == "aurora_postgresql"
    ai_aoss                      = local.or_selection.ai_search == "amazon_opensearch_service"
    ai_elastic                   = local.or_selection.ai_search == "elasticsearch"
    siem_splunk                  = local.or_selection.siem == "splunk_enterprise_security"
    siem_elastic                 = local.or_selection.siem == "elastic_security"
    siem_sumo                    = local.or_selection.siem == "sumo_logic_cloud_siem"
    siem_datadog                 = local.or_selection.siem == "datadog_cloud_siem"
    adot                         = local.and_selection.opentelemetry_adot
    prometheus_collector         = local.and_selection.prometheus_collector
    kustomize                    = local.and_selection.kustomize
    sonarqube                    = local.and_selection.sonarqube
    trivy                        = local.and_selection.trivy
    pagerduty                    = local.and_selection.pagerduty
    vault_dynamic_credentials    = local.optional_selection.vault_dynamic_credentials
    solarwinds                   = local.optional_selection.solarwinds_observability
    bmc_helix                    = local.optional_selection.bmc_helix
  })

  modes = merge(
    { for k in keys(local.or_selection) : k => "OR" },
    { for k in keys(local.and_selection) : k => "AND" },
    { for k in keys(local.optional_selection) : k => "OPTIONAL" },
  )

  deviations_from_environment_default = {
    for capability, value in local.or_selection : capability => {
      default  = local.environment_defaults[var.environment][capability]
      selected = value
    } if value != local.environment_defaults[var.environment][capability]
  }

  # Where the repository already holds design or Closed Draft source for a value.
  # "reference_only" means no repository implementation exists and none is
  # invented here: an integration contract and evidence are required first.
  # "preimplementation_module" / "preimplementation_manifest" point at local-branch
  # candidates (not activated); "preimplementation_blocked" records a candidate whose
  # chart version is known but whose values could not be confirmed from a primary source.
  # "preimplementation_external_input" (pass 7): the repository side is implemented and
  # wired from documented vendor contracts, but it cannot run without vendor-supplied
  # inputs (endpoint, account, credentials or a vendor-hosted component).
  implementation_catalog = {
    cloudwatch_application_signals = { status = "repository_closed_draft", source = "kubernetes/addons/cloudwatch-observability" }
    datadog                        = { status = "repository_closed_draft", source = "kubernetes/addons/datadog" }
    dynatrace                      = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/apm/dynakube.template.yaml" }
    new_relic                      = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml" }
    splunk_observability_cloud     = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml" }
    # Pass 7: both documented routes are implemented (OTLP/HTTP with x-api-key and the
    # documented controller attributes; OTLP/gRPC to the customer-hosted OTIG gateway).
    # The region endpoint, account, key and the OTIG package are vendor inputs.
    splunk_appdynamics             = { status = "preimplementation_external_input", source = "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json" }
    unselected                     = { status = "not_selected", source = null }
    amazon_opensearch              = { status = "preimplementation_module", source = "infra/modules/opensearch_serverless_collection" }
    elastic_stack                  = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/eck/elastic.template.yaml" }
    splunk                         = { status = "preimplementation_module", source = "infra/modules/log_stream_forwarder" }
    eks_argocd_capability          = { status = "repository_closed_draft", source = "infra/modules/argocd_capability" }
    flux_cd                        = { status = "preimplementation_manifest", source = "kubernetes/gitops/flux" }
    amazon_ecr                     = { status = "repository_module", source = "infra/modules/ecr_repository" }
    jfrog_artifactory              = { status = "preimplementation_module", source = "infra/modules/artifactory_repositories" }
    amazon_msk                     = { status = "repository_closed_draft", source = "infra/modules/msk_cluster" }
    self_managed_kafka             = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/strimzi/kafka.template.yaml" }
    amazon_managed_prometheus      = { status = "repository_closed_draft", source = "infra/modules/amp_workspace" }
    self_managed_prometheus        = { status = "repository_closed_draft", source = "kubernetes/addons/prometheus" }
    self_managed_grafana           = { status = "repository_closed_draft", source = "kubernetes/addons/grafana" }
    amazon_managed_grafana         = { status = "preimplementation_module", source = "infra/modules/managed_grafana" }
    aws_secrets_manager            = { status = "repository_module", source = "infra/modules/secrets_manager" }
    hashicorp_vault                = { status = "preimplementation_module", source = "infra/modules/vault_aws_dependencies" }
    rds_postgresql                 = { status = "repository_closed_draft", source = "infra/modules/rds_postgres" }
    aurora_postgresql              = { status = "repository_closed_draft", source = "infra/modules/rds_postgres" }
    amazon_opensearch_service      = { status = "preimplementation_module", source = "infra/modules/opensearch_serverless_collection" }
    elasticsearch                  = { status = "preimplementation_manifest", source = "kubernetes/gitops/alternatives/eck/elastic.template.yaml" }
    splunk_enterprise_security     = { status = "preimplementation_external_input", source = "external-services.splunk_platform (Security Lake subscriber and external ES content required)" }
    elastic_security               = { status = "preimplementation_external_input", source = "infra/modules/elastic_security_lake_fleet" }
    sumo_logic_cloud_siem          = { status = "preimplementation_external_input", source = "infra/modules/sumologic_config" }
    datadog_cloud_siem             = { status = "preimplementation_external_input", source = "infra/modules/datadog_integration" }
  }

  or_implementation = { for capability, value in local.or_selection : capability => merge({ value = value }, local.implementation_catalog[value]) }

  # Where each selected value is wired (pre-implementation, local branch). Root inputs
  # are M2a null-only variables; Kubernetes paths are candidates that install nothing.
  # Pass 11: "external-services.<block>" is the vendor-side IaC (integrations, monitors,
  # retention, roles) in infra/services/dev/ca-central-1/external-services.
  root_binding_catalog = {
    cloudwatch_application_signals = ["observability.cloudwatch_observability_addon"]
    datadog                        = ["kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml", "external-services.datadog"]
    dynatrace                      = ["kubernetes/gitops/alternatives/apm/dynakube.template.yaml", "external-services.dynatrace"]
    new_relic                      = ["kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml", "external-services.newrelic"]
    splunk_observability_cloud     = ["kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml", "external-services.splunk_observability"]
    splunk_appdynamics             = ["kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics-otis-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json", "kubernetes/addons/adot"]
    unselected                     = []
    amazon_opensearch              = ["observability.log_analytics_collection", "observability.log_stream_forwarder (destination opensearchserverless)"]
    elastic_stack                  = ["kubernetes/gitops/alternatives/eck/elastic.template.yaml", "external-services.elastic"]
    splunk                         = ["observability.log_stream_forwarder", "external-services.splunk_platform"]
    eks_argocd_capability          = ["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"]
    flux_cd                        = ["kubernetes/gitops/flux"]
    amazon_ecr                     = ["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"]
    jfrog_artifactory              = ["artifactory.artifactory_repositories", "artifactory.artifactory_oidc (jfrog_platform_oidc)"]
    amazon_msk                     = ["data-streaming.streaming_design"]
    self_managed_kafka             = ["kubernetes/gitops/alternatives/strimzi/kafka.template.yaml"]
    amazon_managed_prometheus      = ["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"]
    self_managed_prometheus        = ["kubernetes/addons/prometheus"]
    self_managed_grafana           = ["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"]
    amazon_managed_grafana         = ["observability.managed_grafana", "external-services.grafana (amp)"]
    aws_secrets_manager            = ["platform-addons.workload_identity", "kubernetes/addons/secrets-store-csi", "kubernetes/apps/sample-api/components/secrets-aws"]
    hashicorp_vault                = ["platform-addons.vault_aws_dependencies", "vault-config.vault_platform_config", "vault-config.vault_platform_config.raft_snapshot", "kubernetes/gitops/vault", "kubernetes/apps/sample-api/components/secrets-vault"]
    rds_postgresql                 = ["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"]
    aurora_postgresql              = ["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"]
    amazon_opensearch_service      = ["data-warehouse.ai_search_collection"]
    elasticsearch                  = ["kubernetes/gitops/alternatives/eck/elastic.template.yaml", "external-services.elastic"]
    splunk_enterprise_security     = ["external-services.splunk_platform (security_index_enabled)","security-baseline (Security Lake subscriber)"]
    elastic_security               = ["external-services.elastic (security_detections)","external-services.module.elastic_security_lake_fleet"]
    sumo_logic_cloud_siem          = ["kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml","external-services.sumologic","external-services.module.sumologic_native","security-baseline (Security Lake subscriber)"]
    datadog_cloud_siem             = ["external-services.datadog (cloud_siem)","security-baseline (Security Lake subscriber)"]
  }

  root_bindings = merge(
    { for capability, value in local.or_selection : capability => local.root_binding_catalog[value] },
    {
      prometheus_collector = var.prometheus_collector ? ["kubernetes/addons/prometheus", "kubernetes/apps/sample-api/components/metrics"] : []
      opentelemetry_adot   = var.opentelemetry_adot ? ["kubernetes/addons/adot"] : []
      pagerduty            = var.pagerduty ? ["kubernetes/gitops/alternatives/pagerduty/alertmanagerconfig.template.yaml", "external-services.pagerduty"] : []
      # The sample application candidate is laid out as a Kustomize base, components
      # and overlays; adopting it as written needs kustomize = true.
      kustomize                 = var.kustomize ? ["kubernetes/apps/sample-api"] : []
      vault_dynamic_credentials = var.vault_dynamic_credentials ? ["vault-config.vault_platform_config.database_secrets"] : []
      # Pipeline tools are wired in the CI/CD candidates (cicd/, not Terraform roots).
      sonarqube                = var.sonarqube ? ["cicd/sonarqube/sonar-project.properties", "cicd/sonarqube/configure_project.py", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"] : []
      trivy                    = var.trivy ? ["cicd/trivy/trivy.yaml", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"] : []
      solarwinds_observability = var.solarwinds_observability ? ["kubernetes/gitops/alternatives/apm/swo-k8s-collector-values.template.yaml", "external-services.solarwinds"] : []
      # BMC Helix (pass 7): vendor-neutral event integration adapter (SNS -> SQS ->
      # forwarder Lambda -> HTTPS endpoint with a Secrets Manager credential). The BMC
      # event API, its authentication and payload schema could not be confirmed from a
      # public source, so the BMC-specific mapping and endpoint stay external inputs.
      bmc_helix = var.bmc_helix ? ["observability.event_integration_adapter", "ops/lambdas/event_forwarder"] : []
    }
  )

  # Kubernetes add-on candidates implied by the selection. Each candidate keeps its
  # own m2a-selection.json status (BLOCKED, install=false); this list never installs.
  addon_candidates = sort(distinct(compact(concat(
    [local.or_selection.apm == "cloudwatch_application_signals" ? "cloudwatch-observability" : ""],
    [local.or_selection.apm == "datadog" ? "datadog" : ""],
    [local.or_selection.metrics_storage == "self_managed_prometheus" || var.prometheus_collector ? "prometheus" : ""],
    [local.or_selection.visualization == "self_managed_grafana" ? "grafana" : ""],
    [var.opentelemetry_adot || local.or_selection.apm == "splunk_appdynamics" ? "adot" : ""],
  ))))

  # Cross-capability rules. Each entry is true when the rule holds.
  rules = {
    vault_dynamic_credentials_requires_vault = !var.vault_dynamic_credentials || local.or_selection.secrets_management == "hashicorp_vault"
    amp_requires_a_collector                 = local.or_selection.metrics_storage != "amazon_managed_prometheus" || var.prometheus_collector || var.opentelemetry_adot
    self_managed_prometheus_requires_scrape  = local.or_selection.metrics_storage != "self_managed_prometheus" || var.prometheus_collector
    appdynamics_requires_otel_collector      = local.or_selection.apm != "splunk_appdynamics" || var.opentelemetry_adot
  }

  selection_document = {
    interface_version = 1
    environment       = var.environment
    or                = local.or_selection
    and               = local.and_selection
    optional          = local.optional_selection
  }
}
