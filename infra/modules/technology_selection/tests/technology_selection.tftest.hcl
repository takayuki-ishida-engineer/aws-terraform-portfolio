# Pre-implementation native test candidate (not run). The module has no provider and
# creates no resource; these runs check the resolved selection document only.
#
# Batch 12A (A06, SA04 section 2; TF-SEL / TF-X ids, distinct from the Python PY-SEL / PY-X
# ids in cicd/promotion/test_selection_contract.py). Every expected value below is a literal
# held in this file; no production local or output is read back as an expectation. Tests:
# NOT EXECUTED. A pass would show the plan-time selection document only: no resource is
# created, nothing is activated and no scanner, signature or cloud authentication is proven.
variables {
  environment = "dev"
}

# TF-SEL baseline (MR) | null selections resolve to the DEV environment defaults
run "dev_defaults" {
  command = plan

  assert {
    condition     = output.or_implementation.apm.value == "cloudwatch_application_signals" && output.or_implementation.relational_database.value == "rds_postgresql" && output.or_implementation.metrics_storage.value == "self_managed_prometheus"
    error_message = "DEV defaults must follow the Technology Selection Matrix."
  }

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference)) == jsonencode(["and", "environment", "interface_version", "optional", "or", "sha256"])
    error_message = "The reference holds exactly the five hashed fields plus sha256."
  }

  assert {
    condition     = output.technology_selection_reference.interface_version == 1 && output.technology_selection_reference.environment == "dev"
    error_message = "The reference keeps interface version 1 and the requested environment."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "DEV defaults: the complete OR map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false })
    error_message = "DEV defaults: the complete AND map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "DEV defaults: the complete OPTIONAL map must equal the fixed literal."
  }

  assert {
    condition     = output.technology_selection_reference.sha256 == sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }))
    error_message = "DEV defaults: the hash covers only the five fields of an independent literal record (no recursive sha256)."
  }

  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "Defaults are not deviations."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = output.modes.apm == "OR" && output.modes.trivy == "AND" && output.modes.vault_dynamic_credentials == "OPTIONAL"
    error_message = "Each capability keeps its selection mode."
  }

  assert {
    condition     = contains(output.root_bindings.secrets_management, "platform-addons.workload_identity")
    error_message = "Secrets Manager is wired through the workload identity binding."
  }

  assert {
    condition     = jsonencode(output.modes) == jsonencode({ apm = "OR", log_analytics = "OR", gitops = "OR", artifact_registry = "OR", event_streaming = "OR", metrics_storage = "OR", visualization = "OR", secrets_management = "OR", relational_database = "OR", ai_search = "OR", siem = "OR", opentelemetry_adot = "AND", prometheus_collector = "AND", kustomize = "AND", sonarqube = "AND", trivy = "AND", pagerduty = "AND", vault_dynamic_credentials = "OPTIONAL", solarwinds_observability = "OPTIONAL", bmc_helix = "OPTIONAL" })
    error_message = "The mode map holds exactly the 20 selectors."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "DEV defaults: every effective function must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.root_bindings) == jsonencode({ apm = ["observability.cloudwatch_observability_addon"], log_analytics = [], gitops = ["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"], artifact_registry = ["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"], event_streaming = ["data-streaming.streaming_design"], metrics_storage = ["kubernetes/addons/prometheus"], visualization = ["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"], secrets_management = ["platform-addons.workload_identity", "kubernetes/addons/secrets-store-csi", "kubernetes/apps/sample-api/components/secrets-aws"], relational_database = ["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"], ai_search = [], siem = [], opentelemetry_adot = ["kubernetes/addons/adot"], prometheus_collector = ["kubernetes/addons/prometheus", "kubernetes/apps/sample-api/components/metrics"], kustomize = [], sonarqube = [], trivy = ["cicd/trivy/trivy.yaml", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"], pagerduty = [], vault_dynamic_credentials = [], solarwinds_observability = [], bmc_helix = [] })
    error_message = "DEV defaults: root bindings must equal the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.or_implementation) == jsonencode({ apm = { value = "cloudwatch_application_signals", status = "repository_closed_draft", source = "kubernetes/addons/cloudwatch-observability" }, log_analytics = { value = "unselected", status = "not_selected", source = null }, gitops = { value = "eks_argocd_capability", status = "repository_closed_draft", source = "infra/modules/argocd_capability" }, artifact_registry = { value = "amazon_ecr", status = "repository_module", source = "infra/modules/ecr_repository" }, event_streaming = { value = "amazon_msk", status = "repository_closed_draft", source = "infra/modules/msk_cluster" }, metrics_storage = { value = "self_managed_prometheus", status = "repository_closed_draft", source = "kubernetes/addons/prometheus" }, visualization = { value = "self_managed_grafana", status = "repository_closed_draft", source = "kubernetes/addons/grafana" }, secrets_management = { value = "aws_secrets_manager", status = "repository_module", source = "infra/modules/secrets_manager" }, relational_database = { value = "rds_postgresql", status = "repository_closed_draft", source = "infra/modules/rds_postgres" }, ai_search = { value = "unselected", status = "not_selected", source = null }, siem = { value = "unselected", status = "not_selected", source = null } })
    error_message = "DEV defaults: implementation status and source per OR capability."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "cloudwatch-observability", "grafana", "prometheus"])
    error_message = "Add-on candidates are the sorted unique set implied by the selection."
  }

  assert {
    condition     = length(output.reference_only_selections) == 0 && length(output.external_input_required_selections) == 0
    error_message = "Environment defaults need no reference-only or external-input selection."
  }

  assert {
    condition     = jsonencode(output.legacy_selection_projection) == jsonencode({ observability_profile = "aws_native", observability_profile_supported = true, observability_amp = false, database_engine = "rds" })
    error_message = "DEV defaults: the legacy projection."
  }
}

# TF-SEL baseline (MR) | null selections resolve to the PROD environment defaults
run "prod_defaults" {
  command = plan
  variables {
    environment = "prod"
  }

  assert {
    condition     = output.or_implementation.apm.value == "datadog" && output.or_implementation.relational_database.value == "aurora_postgresql" && output.or_implementation.metrics_storage.value == "amazon_managed_prometheus"
    error_message = "PROD defaults must follow the Technology Selection Matrix."
  }

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference)) == jsonencode(["and", "environment", "interface_version", "optional", "or", "sha256"])
    error_message = "The reference holds exactly the five hashed fields plus sha256."
  }

  assert {
    condition     = output.technology_selection_reference.interface_version == 1 && output.technology_selection_reference.environment == "prod"
    error_message = "The reference keeps interface version 1 and the requested environment."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "PROD defaults: the complete OR map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false })
    error_message = "PROD defaults: the complete AND map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "PROD defaults: the complete OPTIONAL map must equal the fixed literal."
  }

  assert {
    condition     = output.technology_selection_reference.sha256 == sha256(jsonencode({ interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }))
    error_message = "PROD defaults: the hash covers only the five fields of an independent literal record (no recursive sha256)."
  }

  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "Defaults are not deviations."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.modes) == jsonencode({ apm = "OR", log_analytics = "OR", gitops = "OR", artifact_registry = "OR", event_streaming = "OR", metrics_storage = "OR", visualization = "OR", secrets_management = "OR", relational_database = "OR", ai_search = "OR", siem = "OR", opentelemetry_adot = "AND", prometheus_collector = "AND", kustomize = "AND", sonarqube = "AND", trivy = "AND", pagerduty = "AND", vault_dynamic_credentials = "OPTIONAL", solarwinds_observability = "OPTIONAL", bmc_helix = "OPTIONAL" })
    error_message = "The mode map holds exactly the 20 selectors."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = true, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = true, metrics_prometheus = false, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = false, database_aurora = true, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "PROD defaults: every effective function must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.root_bindings) == jsonencode({ apm = ["kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml", "external-services.datadog"], log_analytics = [], gitops = ["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"], artifact_registry = ["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"], event_streaming = ["data-streaming.streaming_design"], metrics_storage = ["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"], visualization = ["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"], secrets_management = ["platform-addons.workload_identity", "kubernetes/addons/secrets-store-csi", "kubernetes/apps/sample-api/components/secrets-aws"], relational_database = ["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"], ai_search = [], siem = [], opentelemetry_adot = ["kubernetes/addons/adot"], prometheus_collector = ["kubernetes/addons/prometheus", "kubernetes/apps/sample-api/components/metrics"], kustomize = [], sonarqube = [], trivy = ["cicd/trivy/trivy.yaml", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"], pagerduty = [], vault_dynamic_credentials = [], solarwinds_observability = [], bmc_helix = [] })
    error_message = "PROD defaults: root bindings must equal the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.or_implementation) == jsonencode({ apm = { value = "datadog", status = "repository_closed_draft", source = "kubernetes/addons/datadog" }, log_analytics = { value = "unselected", status = "not_selected", source = null }, gitops = { value = "eks_argocd_capability", status = "repository_closed_draft", source = "infra/modules/argocd_capability" }, artifact_registry = { value = "amazon_ecr", status = "repository_module", source = "infra/modules/ecr_repository" }, event_streaming = { value = "amazon_msk", status = "repository_closed_draft", source = "infra/modules/msk_cluster" }, metrics_storage = { value = "amazon_managed_prometheus", status = "repository_closed_draft", source = "infra/modules/amp_workspace" }, visualization = { value = "self_managed_grafana", status = "repository_closed_draft", source = "kubernetes/addons/grafana" }, secrets_management = { value = "aws_secrets_manager", status = "repository_module", source = "infra/modules/secrets_manager" }, relational_database = { value = "aurora_postgresql", status = "repository_closed_draft", source = "infra/modules/rds_postgres" }, ai_search = { value = "unselected", status = "not_selected", source = null }, siem = { value = "unselected", status = "not_selected", source = null } })
    error_message = "PROD defaults: implementation status and source per OR capability."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "datadog", "grafana", "prometheus"])
    error_message = "Add-on candidates are the sorted unique set implied by the selection."
  }

  assert {
    condition     = length(output.reference_only_selections) == 0 && length(output.external_input_required_selections) == 0
    error_message = "Environment defaults need no reference-only or external-input selection."
  }

  assert {
    condition     = jsonencode(output.legacy_selection_projection) == jsonencode({ observability_profile = "datadog", observability_profile_supported = true, observability_amp = true, database_engine = "aurora" })
    error_message = "PROD defaults: the legacy projection."
  }
}

# TF-SEL baseline (ADD) | null selections resolve to the STG environment defaults
run "stg_defaults" {
  command = plan
  variables {
    environment = "stg"
  }

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference)) == jsonencode(["and", "environment", "interface_version", "optional", "or", "sha256"])
    error_message = "The reference holds exactly the five hashed fields plus sha256."
  }

  assert {
    condition     = output.technology_selection_reference.interface_version == 1 && output.technology_selection_reference.environment == "stg"
    error_message = "The reference keeps interface version 1 and the requested environment."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "STG defaults: the complete OR map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false })
    error_message = "STG defaults: the complete AND map must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "STG defaults: the complete OPTIONAL map must equal the fixed literal."
  }

  assert {
    condition     = output.technology_selection_reference.sha256 == sha256(jsonencode({ interface_version = 1, environment = "stg", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }))
    error_message = "STG defaults: the hash covers only the five fields of an independent literal record (no recursive sha256)."
  }

  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "Defaults are not deviations."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.modes) == jsonencode({ apm = "OR", log_analytics = "OR", gitops = "OR", artifact_registry = "OR", event_streaming = "OR", metrics_storage = "OR", visualization = "OR", secrets_management = "OR", relational_database = "OR", ai_search = "OR", siem = "OR", opentelemetry_adot = "AND", prometheus_collector = "AND", kustomize = "AND", sonarqube = "AND", trivy = "AND", pagerduty = "AND", vault_dynamic_credentials = "OPTIONAL", solarwinds_observability = "OPTIONAL", bmc_helix = "OPTIONAL" })
    error_message = "The mode map holds exactly the 20 selectors."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = true, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = false, database_aurora = true, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "STG defaults: every effective function must equal the fixed literal."
  }

  assert {
    condition     = jsonencode(output.root_bindings) == jsonencode({ apm = ["kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml", "external-services.datadog"], log_analytics = [], gitops = ["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"], artifact_registry = ["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"], event_streaming = ["data-streaming.streaming_design"], metrics_storage = ["kubernetes/addons/prometheus"], visualization = ["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"], secrets_management = ["platform-addons.workload_identity", "kubernetes/addons/secrets-store-csi", "kubernetes/apps/sample-api/components/secrets-aws"], relational_database = ["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"], ai_search = [], siem = [], opentelemetry_adot = ["kubernetes/addons/adot"], prometheus_collector = ["kubernetes/addons/prometheus", "kubernetes/apps/sample-api/components/metrics"], kustomize = [], sonarqube = [], trivy = ["cicd/trivy/trivy.yaml", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"], pagerduty = [], vault_dynamic_credentials = [], solarwinds_observability = [], bmc_helix = [] })
    error_message = "STG defaults: root bindings must equal the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.or_implementation) == jsonencode({ apm = { value = "datadog", status = "repository_closed_draft", source = "kubernetes/addons/datadog" }, log_analytics = { value = "unselected", status = "not_selected", source = null }, gitops = { value = "eks_argocd_capability", status = "repository_closed_draft", source = "infra/modules/argocd_capability" }, artifact_registry = { value = "amazon_ecr", status = "repository_module", source = "infra/modules/ecr_repository" }, event_streaming = { value = "amazon_msk", status = "repository_closed_draft", source = "infra/modules/msk_cluster" }, metrics_storage = { value = "self_managed_prometheus", status = "repository_closed_draft", source = "kubernetes/addons/prometheus" }, visualization = { value = "self_managed_grafana", status = "repository_closed_draft", source = "kubernetes/addons/grafana" }, secrets_management = { value = "aws_secrets_manager", status = "repository_module", source = "infra/modules/secrets_manager" }, relational_database = { value = "aurora_postgresql", status = "repository_closed_draft", source = "infra/modules/rds_postgres" }, ai_search = { value = "unselected", status = "not_selected", source = null }, siem = { value = "unselected", status = "not_selected", source = null } })
    error_message = "STG defaults: implementation status and source per OR capability."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "datadog", "grafana", "prometheus"])
    error_message = "Add-on candidates are the sorted unique set implied by the selection."
  }

  assert {
    condition     = length(output.reference_only_selections) == 0 && length(output.external_input_required_selections) == 0
    error_message = "Environment defaults need no reference-only or external-input selection."
  }

  assert {
    condition     = jsonencode(output.legacy_selection_projection) == jsonencode({ observability_profile = "datadog", observability_profile_supported = true, observability_amp = false, database_engine = "aurora" })
    error_message = "STG defaults: the legacy projection."
  }
}

# TF-SEL baseline (ADD) | an explicit value equal to the environment default is not a deviation
run "stg_explicit_default_is_not_a_deviation" {
  command = plan
  variables {
    environment         = "stg"
    apm                 = "datadog"
    relational_database = "aurora_postgresql"
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "An explicit default is not a deviation."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "STG explicit defaults keep the STG OR map."
  }
}

# TF-SEL-01 | apm = cloudwatch_application_signals
run "s01_cloudwatch_application_signals" {
  command = plan
  variables {
    apm = "cloudwatch_application_signals"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([true, false, false, false, false, false])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "cloudwatch_application_signals" && output.or_implementation.apm.status == "repository_closed_draft" && output.or_implementation.apm.source == "kubernetes/addons/cloudwatch-observability"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["observability.cloudwatch_observability_addon"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "cloudwatch-observability", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | apm = datadog
run "s01_datadog" {
  command = plan
  variables {
    apm = "datadog"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([false, true, false, false, false, false])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = true, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "datadog" && output.or_implementation.apm.status == "repository_closed_draft" && output.or_implementation.apm.source == "kubernetes/addons/datadog"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ apm = { default = "cloudwatch_application_signals", selected = "datadog" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/datadog-agent.template.yaml", "external-services.datadog"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "datadog", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | apm = dynatrace
run "s01_dynatrace" {
  command = plan
  variables {
    apm = "dynatrace"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "dynatrace", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([false, false, true, false, false, false])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = false, apm_dynatrace = true, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "dynatrace" && output.or_implementation.apm.status == "preimplementation_manifest" && output.or_implementation.apm.source == "kubernetes/gitops/alternatives/apm/dynakube.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ apm = { default = "cloudwatch_application_signals", selected = "dynatrace" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/dynakube.template.yaml", "external-services.dynatrace"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | apm = new_relic
run "s01_new_relic" {
  command = plan
  variables {
    apm = "new_relic"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "new_relic", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([false, false, false, true, false, false])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = false, apm_dynatrace = false, apm_newrelic = true, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "new_relic" && output.or_implementation.apm.status == "preimplementation_manifest" && output.or_implementation.apm.source == "kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ apm = { default = "cloudwatch_application_signals", selected = "new_relic" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/newrelic-values.template.yaml", "external-services.newrelic"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | apm = splunk_observability_cloud
run "s01_splunk_observability_cloud" {
  command = plan
  variables {
    apm = "splunk_observability_cloud"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "splunk_observability_cloud", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([false, false, false, false, true, false])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = true, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "splunk_observability_cloud" && output.or_implementation.apm.status == "preimplementation_manifest" && output.or_implementation.apm.source == "kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ apm = { default = "cloudwatch_application_signals", selected = "splunk_observability_cloud" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/splunk-otel-values.template.yaml", "external-services.splunk_observability"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | apm = splunk_appdynamics
run "s01_splunk_appdynamics" {
  command = plan
  variables {
    apm = "splunk_appdynamics"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "splunk_appdynamics", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only apm changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_cloudwatch, output.effective_functions.apm_datadog, output.effective_functions.apm_dynatrace, output.effective_functions.apm_newrelic, output.effective_functions.apm_splunk_observability, output.effective_functions.apm_appdynamics]) == jsonencode([false, false, false, false, false, true])
    error_message = "Exactly the selected function of the apm group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = false, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = true, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the apm group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.apm.value == "splunk_appdynamics" && output.or_implementation.apm.status == "preimplementation_external_input" && output.or_implementation.apm.source == "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.apm == "OR"
    error_message = "apm stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ apm = { default = "cloudwatch_application_signals", selected = "splunk_appdynamics" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics-otis-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json", "kubernetes/addons/adot"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "grafana", "prometheus"])
    error_message = "Add-on candidates follow the APM selection (candidates are not installs)."
  }
}

# TF-SEL-01 | an unknown apm value is refused by the input validation only
run "s01_invalid" {
  command = plan
  variables {
    apm = "invalid_option"
  }
  expect_failures = [var.apm]
}

# TF-SEL-02 | log_analytics = unselected
run "s02_unselected" {
  command = plan
  variables {
    log_analytics = "unselected"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only log_analytics changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_aoss, output.effective_functions.logs_elastic, output.effective_functions.logs_splunk]) == jsonencode([false, false, false])
    error_message = "Exactly the selected function of the log_analytics group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the log_analytics group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.log_analytics.value == "unselected" && output.or_implementation.log_analytics.status == "not_selected" && output.or_implementation.log_analytics.source == null
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.log_analytics == "OR"
    error_message = "log_analytics stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.log_analytics) == jsonencode([])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-02 | log_analytics = amazon_opensearch
run "s02_amazon_opensearch" {
  command = plan
  variables {
    log_analytics = "amazon_opensearch"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "amazon_opensearch", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only log_analytics changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_aoss, output.effective_functions.logs_elastic, output.effective_functions.logs_splunk]) == jsonencode([true, false, false])
    error_message = "Exactly the selected function of the log_analytics group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = true, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the log_analytics group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.log_analytics.value == "amazon_opensearch" && output.or_implementation.log_analytics.status == "preimplementation_module" && output.or_implementation.log_analytics.source == "infra/modules/opensearch_serverless_collection"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.log_analytics == "OR"
    error_message = "log_analytics stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ log_analytics = { default = "unselected", selected = "amazon_opensearch" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.log_analytics) == jsonencode(["observability.log_analytics_collection", "observability.log_stream_forwarder (destination opensearchserverless)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-02 | log_analytics = elastic_stack
run "s02_elastic_stack" {
  command = plan
  variables {
    log_analytics = "elastic_stack"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "elastic_stack", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only log_analytics changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_aoss, output.effective_functions.logs_elastic, output.effective_functions.logs_splunk]) == jsonencode([false, true, false])
    error_message = "Exactly the selected function of the log_analytics group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = true, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the log_analytics group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.log_analytics.value == "elastic_stack" && output.or_implementation.log_analytics.status == "preimplementation_manifest" && output.or_implementation.log_analytics.source == "kubernetes/gitops/alternatives/eck/elastic.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.log_analytics == "OR"
    error_message = "log_analytics stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ log_analytics = { default = "unselected", selected = "elastic_stack" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.log_analytics) == jsonencode(["kubernetes/gitops/alternatives/eck/elastic.template.yaml", "external-services.elastic"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-02 | log_analytics = splunk
run "s02_splunk" {
  command = plan
  variables {
    log_analytics = "splunk"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "splunk", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only log_analytics changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_aoss, output.effective_functions.logs_elastic, output.effective_functions.logs_splunk]) == jsonencode([false, false, true])
    error_message = "Exactly the selected function of the log_analytics group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = true, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the log_analytics group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.log_analytics.value == "splunk" && output.or_implementation.log_analytics.status == "preimplementation_module" && output.or_implementation.log_analytics.source == "infra/modules/log_stream_forwarder"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.log_analytics == "OR"
    error_message = "log_analytics stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ log_analytics = { default = "unselected", selected = "splunk" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.log_analytics) == jsonencode(["observability.log_stream_forwarder", "external-services.splunk_platform"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-02 | an unknown log_analytics value is refused by the input validation only
run "s02_invalid" {
  command = plan
  variables {
    log_analytics = "invalid_option"
  }
  expect_failures = [var.log_analytics]
}

# TF-SEL-03 | gitops = eks_argocd_capability
run "s03_eks_argocd_capability" {
  command = plan
  variables {
    gitops = "eks_argocd_capability"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only gitops changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the gitops group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the gitops group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.gitops.value == "eks_argocd_capability" && output.or_implementation.gitops.status == "repository_closed_draft" && output.or_implementation.gitops.source == "infra/modules/argocd_capability"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.gitops == "OR"
    error_message = "gitops stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-03 | gitops = flux_cd
run "s03_flux_cd" {
  command = plan
  variables {
    gitops = "flux_cd"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "flux_cd", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only gitops changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the gitops group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = false, gitops_flux = true, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the gitops group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.gitops.value == "flux_cd" && output.or_implementation.gitops.status == "preimplementation_manifest" && output.or_implementation.gitops.source == "kubernetes/gitops/flux"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.gitops == "OR"
    error_message = "gitops stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ gitops = { default = "eks_argocd_capability", selected = "flux_cd" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["kubernetes/gitops/flux"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-03 | an unknown gitops value is refused by the input validation only
run "s03_invalid" {
  command = plan
  variables {
    gitops = "invalid_option"
  }
  expect_failures = [var.gitops]
}

# TF-SEL-04 | artifact_registry = amazon_ecr
run "s04_amazon_ecr" {
  command = plan
  variables {
    artifact_registry = "amazon_ecr"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only artifact_registry changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.registry_ecr_app, output.effective_functions.registry_artifactory_app]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the artifact_registry group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the artifact_registry group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.artifact_registry.value == "amazon_ecr" && output.or_implementation.artifact_registry.status == "repository_module" && output.or_implementation.artifact_registry.source == "infra/modules/ecr_repository"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.artifact_registry == "OR"
    error_message = "artifact_registry stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.artifact_registry) == jsonencode(["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-04 | artifact_registry = jfrog_artifactory
run "s04_jfrog_artifactory" {
  command = plan
  variables {
    artifact_registry = "jfrog_artifactory"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "jfrog_artifactory", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only artifact_registry changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.registry_ecr_app, output.effective_functions.registry_artifactory_app]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the artifact_registry group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = false, registry_artifactory_app = true, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the artifact_registry group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.artifact_registry.value == "jfrog_artifactory" && output.or_implementation.artifact_registry.status == "preimplementation_module" && output.or_implementation.artifact_registry.source == "infra/modules/artifactory_repositories"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.artifact_registry == "OR"
    error_message = "artifact_registry stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ artifact_registry = { default = "amazon_ecr", selected = "jfrog_artifactory" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.artifact_registry) == jsonencode(["artifactory.artifactory_repositories", "artifactory.artifactory_oidc (jfrog_platform_oidc)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-04 | an unknown artifact_registry value is refused by the input validation only
run "s04_invalid" {
  command = plan
  variables {
    artifact_registry = "invalid_option"
  }
  expect_failures = [var.artifact_registry]
}

# TF-SEL-05 | event_streaming = amazon_msk
run "s05_amazon_msk" {
  command = plan
  variables {
    event_streaming = "amazon_msk"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only event_streaming changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.stream_msk, output.effective_functions.stream_strimzi]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the event_streaming group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the event_streaming group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.event_streaming.value == "amazon_msk" && output.or_implementation.event_streaming.status == "repository_closed_draft" && output.or_implementation.event_streaming.source == "infra/modules/msk_cluster"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.event_streaming == "OR"
    error_message = "event_streaming stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.event_streaming) == jsonencode(["data-streaming.streaming_design"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-05 | event_streaming = self_managed_kafka
run "s05_self_managed_kafka" {
  command = plan
  variables {
    event_streaming = "self_managed_kafka"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "self_managed_kafka", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only event_streaming changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.stream_msk, output.effective_functions.stream_strimzi]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the event_streaming group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = false, stream_strimzi = true, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the event_streaming group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.event_streaming.value == "self_managed_kafka" && output.or_implementation.event_streaming.status == "preimplementation_manifest" && output.or_implementation.event_streaming.source == "kubernetes/gitops/alternatives/strimzi/kafka.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.event_streaming == "OR"
    error_message = "event_streaming stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ event_streaming = { default = "amazon_msk", selected = "self_managed_kafka" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.event_streaming) == jsonencode(["kubernetes/gitops/alternatives/strimzi/kafka.template.yaml"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-05 | an unknown event_streaming value is refused by the input validation only
run "s05_invalid" {
  command = plan
  variables {
    event_streaming = "invalid_option"
  }
  expect_failures = [var.event_streaming]
}

# TF-SEL-06 | metrics_storage = amazon_managed_prometheus
run "s06_amazon_managed_prometheus" {
  command = plan
  variables {
    metrics_storage = "amazon_managed_prometheus"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only metrics_storage changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the metrics_storage group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = true, metrics_prometheus = false, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the metrics_storage group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.metrics_storage.value == "amazon_managed_prometheus" && output.or_implementation.metrics_storage.status == "repository_closed_draft" && output.or_implementation.metrics_storage.source == "infra/modules/amp_workspace"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.metrics_storage == "OR"
    error_message = "metrics_storage stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ metrics_storage = { default = "self_managed_prometheus", selected = "amazon_managed_prometheus" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-06 | metrics_storage = self_managed_prometheus
run "s06_self_managed_prometheus" {
  command = plan
  variables {
    metrics_storage = "self_managed_prometheus"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only metrics_storage changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the metrics_storage group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the metrics_storage group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.metrics_storage.value == "self_managed_prometheus" && output.or_implementation.metrics_storage.status == "repository_closed_draft" && output.or_implementation.metrics_storage.source == "kubernetes/addons/prometheus"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.metrics_storage == "OR"
    error_message = "metrics_storage stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["kubernetes/addons/prometheus"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-06 | an unknown metrics_storage value is refused by the input validation only
run "s06_invalid" {
  command = plan
  variables {
    metrics_storage = "invalid_option"
  }
  expect_failures = [var.metrics_storage]
}

# TF-SEL-07 | visualization = self_managed_grafana
run "s07_self_managed_grafana" {
  command = plan
  variables {
    visualization = "self_managed_grafana"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only visualization changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the visualization group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the visualization group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.visualization.value == "self_managed_grafana" && output.or_implementation.visualization.status == "repository_closed_draft" && output.or_implementation.visualization.source == "kubernetes/addons/grafana"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.visualization == "OR"
    error_message = "visualization stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.visualization) == jsonencode(["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-07 | visualization = amazon_managed_grafana
run "s07_amazon_managed_grafana" {
  command = plan
  variables {
    visualization = "amazon_managed_grafana"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only visualization changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the visualization group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = false, grafana_managed = true, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the visualization group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.visualization.value == "amazon_managed_grafana" && output.or_implementation.visualization.status == "preimplementation_module" && output.or_implementation.visualization.source == "infra/modules/managed_grafana"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.visualization == "OR"
    error_message = "visualization stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ visualization = { default = "self_managed_grafana", selected = "amazon_managed_grafana" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.visualization) == jsonencode(["observability.managed_grafana", "external-services.grafana (amp)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-07 | an unknown visualization value is refused by the input validation only
run "s07_invalid" {
  command = plan
  variables {
    visualization = "invalid_option"
  }
  expect_failures = [var.visualization]
}

# TF-SEL-08 | secrets_management = aws_secrets_manager
run "s08_aws_secrets_manager" {
  command = plan
  variables {
    secrets_management = "aws_secrets_manager"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only secrets_management changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the secrets_management group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the secrets_management group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.secrets_management.value == "aws_secrets_manager" && output.or_implementation.secrets_management.status == "repository_module" && output.or_implementation.secrets_management.source == "infra/modules/secrets_manager"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.secrets_management == "OR"
    error_message = "secrets_management stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.secrets_management) == jsonencode(["platform-addons.workload_identity", "kubernetes/addons/secrets-store-csi", "kubernetes/apps/sample-api/components/secrets-aws"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-08 | secrets_management = hashicorp_vault
run "s08_hashicorp_vault" {
  command = plan
  variables {
    secrets_management = "hashicorp_vault"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "hashicorp_vault", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only secrets_management changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the secrets_management group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = false, app_secrets_vault = true, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the secrets_management group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.secrets_management.value == "hashicorp_vault" && output.or_implementation.secrets_management.status == "preimplementation_module" && output.or_implementation.secrets_management.source == "infra/modules/vault_aws_dependencies"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.secrets_management == "OR"
    error_message = "secrets_management stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ secrets_management = { default = "aws_secrets_manager", selected = "hashicorp_vault" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.secrets_management) == jsonencode(["platform-addons.vault_aws_dependencies", "vault-config.vault_platform_config", "vault-config.vault_platform_config.raft_snapshot", "kubernetes/gitops/vault", "kubernetes/apps/sample-api/components/secrets-vault"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-08 | an unknown secrets_management value is refused by the input validation only
run "s08_invalid" {
  command = plan
  variables {
    secrets_management = "invalid_option"
  }
  expect_failures = [var.secrets_management]
}

# TF-SEL-09 | relational_database = rds_postgresql
run "s09_rds_postgresql" {
  command = plan
  variables {
    relational_database = "rds_postgresql"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only relational_database changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the relational_database group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the relational_database group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.relational_database.value == "rds_postgresql" && output.or_implementation.relational_database.status == "repository_closed_draft" && output.or_implementation.relational_database.source == "infra/modules/rds_postgres"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.relational_database == "OR"
    error_message = "relational_database stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.relational_database) == jsonencode(["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-09 | relational_database = aurora_postgresql
run "s09_aurora_postgresql" {
  command = plan
  variables {
    relational_database = "aurora_postgresql"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only relational_database changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the relational_database group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = false, database_aurora = true, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the relational_database group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.relational_database.value == "aurora_postgresql" && output.or_implementation.relational_database.status == "repository_closed_draft" && output.or_implementation.relational_database.source == "infra/modules/rds_postgres"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.relational_database == "OR"
    error_message = "relational_database stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ relational_database = { default = "rds_postgresql", selected = "aurora_postgresql" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.relational_database) == jsonencode(["database.configuration.rds_postgres", "database.database_access", "platform-addons.workload_identity (IAM DB auth)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-09 | an unknown relational_database value is refused by the input validation only
run "s09_invalid" {
  command = plan
  variables {
    relational_database = "invalid_option"
  }
  expect_failures = [var.relational_database]
}

# TF-SEL-10 | ai_search = unselected
run "s10_unselected" {
  command = plan
  variables {
    ai_search = "unselected"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only ai_search changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.ai_aoss, output.effective_functions.ai_elastic]) == jsonencode([false, false])
    error_message = "Exactly the selected function of the ai_search group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the ai_search group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.ai_search.value == "unselected" && output.or_implementation.ai_search.status == "not_selected" && output.or_implementation.ai_search.source == null
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.ai_search == "OR"
    error_message = "ai_search stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.ai_search) == jsonencode([])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-10 | ai_search = amazon_opensearch_service
run "s10_amazon_opensearch_service" {
  command = plan
  variables {
    ai_search = "amazon_opensearch_service"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "amazon_opensearch_service", siem = "unselected" })
    error_message = "Only ai_search changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.ai_aoss, output.effective_functions.ai_elastic]) == jsonencode([true, false])
    error_message = "Exactly the selected function of the ai_search group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = true, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the ai_search group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.ai_search.value == "amazon_opensearch_service" && output.or_implementation.ai_search.status == "preimplementation_module" && output.or_implementation.ai_search.source == "infra/modules/opensearch_serverless_collection"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.ai_search == "OR"
    error_message = "ai_search stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ ai_search = { default = "unselected", selected = "amazon_opensearch_service" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.ai_search) == jsonencode(["data-warehouse.ai_search_collection"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-10 | ai_search = elasticsearch
run "s10_elasticsearch" {
  command = plan
  variables {
    ai_search = "elasticsearch"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "elasticsearch", siem = "unselected" })
    error_message = "Only ai_search changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.ai_aoss, output.effective_functions.ai_elastic]) == jsonencode([false, true])
    error_message = "Exactly the selected function of the ai_search group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = true, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the ai_search group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.ai_search.value == "elasticsearch" && output.or_implementation.ai_search.status == "preimplementation_manifest" && output.or_implementation.ai_search.source == "kubernetes/gitops/alternatives/eck/elastic.template.yaml"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.ai_search == "OR"
    error_message = "ai_search stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ ai_search = { default = "unselected", selected = "elasticsearch" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.ai_search) == jsonencode(["kubernetes/gitops/alternatives/eck/elastic.template.yaml", "external-services.elastic"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-10 | an unknown ai_search value is refused by the input validation only
run "s10_invalid" {
  command = plan
  variables {
    ai_search = "invalid_option"
  }
  expect_failures = [var.ai_search]
}

# TF-SEL-11 | siem = unselected
run "s11_unselected" {
  command = plan
  variables {
    siem = "unselected"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Only siem changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_splunk, output.effective_functions.siem_elastic, output.effective_functions.siem_sumo, output.effective_functions.siem_datadog]) == jsonencode([false, false, false, false])
    error_message = "Exactly the selected function of the siem group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the siem group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.siem.value == "unselected" && output.or_implementation.siem.status == "not_selected" && output.or_implementation.siem.source == null
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.siem == "OR"
    error_message = "siem stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.siem) == jsonencode([])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode([])
    error_message = "A selected SIEM is listed as external input required; unselected is not."
  }
}

# TF-SEL-11 | siem = splunk_enterprise_security
run "s11_splunk_enterprise_security" {
  command = plan
  variables {
    siem = "splunk_enterprise_security"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "splunk_enterprise_security" })
    error_message = "Only siem changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_splunk, output.effective_functions.siem_elastic, output.effective_functions.siem_sumo, output.effective_functions.siem_datadog]) == jsonencode([true, false, false, false])
    error_message = "Exactly the selected function of the siem group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = true, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the siem group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.siem.value == "splunk_enterprise_security" && output.or_implementation.siem.status == "preimplementation_external_input" && output.or_implementation.siem.source == "external-services.splunk_platform (Security Lake subscriber and external ES content required)"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.siem == "OR"
    error_message = "siem stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ siem = { default = "unselected", selected = "splunk_enterprise_security" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.siem) == jsonencode(["external-services.splunk_platform (security_index_enabled)", "security-baseline (Security Lake subscriber)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "A selected SIEM is listed as external input required; unselected is not."
  }
}

# TF-SEL-11 | siem = elastic_security
run "s11_elastic_security" {
  command = plan
  variables {
    siem = "elastic_security"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "elastic_security" })
    error_message = "Only siem changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_splunk, output.effective_functions.siem_elastic, output.effective_functions.siem_sumo, output.effective_functions.siem_datadog]) == jsonencode([false, true, false, false])
    error_message = "Exactly the selected function of the siem group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = true, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the siem group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.siem.value == "elastic_security" && output.or_implementation.siem.status == "preimplementation_external_input" && output.or_implementation.siem.source == "infra/modules/elastic_security_lake_fleet"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.siem == "OR"
    error_message = "siem stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ siem = { default = "unselected", selected = "elastic_security" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.siem) == jsonencode(["external-services.elastic (security_detections)", "external-services.module.elastic_security_lake_fleet"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "A selected SIEM is listed as external input required; unselected is not."
  }
}

# TF-SEL-11 | siem = sumo_logic_cloud_siem
run "s11_sumo_logic_cloud_siem" {
  command = plan
  variables {
    siem = "sumo_logic_cloud_siem"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "sumo_logic_cloud_siem" })
    error_message = "Only siem changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_splunk, output.effective_functions.siem_elastic, output.effective_functions.siem_sumo, output.effective_functions.siem_datadog]) == jsonencode([false, false, true, false])
    error_message = "Exactly the selected function of the siem group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = true, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the siem group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.siem.value == "sumo_logic_cloud_siem" && output.or_implementation.siem.status == "preimplementation_external_input" && output.or_implementation.siem.source == "infra/modules/sumologic_config"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.siem == "OR"
    error_message = "siem stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ siem = { default = "unselected", selected = "sumo_logic_cloud_siem" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.siem) == jsonencode(["kubernetes/gitops/alternatives/siem/sumologic-values.template.yaml", "external-services.sumologic", "external-services.module.sumologic_native", "security-baseline (Security Lake subscriber)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "A selected SIEM is listed as external input required; unselected is not."
  }
}

# TF-SEL-11 | siem = datadog_cloud_siem
run "s11_datadog_cloud_siem" {
  command = plan
  variables {
    siem = "datadog_cloud_siem"
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "datadog_cloud_siem" })
    error_message = "Only siem changes; every other OR selection keeps its DEV default."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "An OR selection never changes an AND or OPTIONAL selection."
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_splunk, output.effective_functions.siem_elastic, output.effective_functions.siem_sumo, output.effective_functions.siem_datadog]) == jsonencode([false, false, false, true])
    error_message = "Exactly the selected function of the siem group is true (none for unselected)."
  }

  assert {
    condition     = jsonencode(output.effective_functions) == jsonencode({ apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = true, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false })
    error_message = "Every function outside the siem group keeps its DEV value."
  }

  assert {
    condition     = output.or_implementation.siem.value == "datadog_cloud_siem" && output.or_implementation.siem.status == "preimplementation_external_input" && output.or_implementation.siem.source == "infra/modules/datadog_integration"
    error_message = "The implementation entry names the selected value."
  }

  assert {
    condition     = output.modes.siem == "OR"
    error_message = "siem stays an OR selector."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ siem = { default = "unselected", selected = "datadog_cloud_siem" } })
    error_message = "The deviation map holds exactly the non-default selection, if any."
  }

  assert {
    condition     = jsonencode(output.root_bindings.siem) == jsonencode(["external-services.datadog (cloud_siem)", "security-baseline (Security Lake subscriber)"])
    error_message = "The root bindings follow the fixed literal table."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "A selected SIEM is listed as external input required; unselected is not."
  }
}

# TF-SEL-11 | an unknown siem value is refused by the input validation only
run "s11_invalid" {
  command = plan
  variables {
    siem = "invalid_option"
  }
  expect_failures = [var.siem]
}

# TF-SEL-12 | opentelemetry_adot = false
run "s12_off" {
  command = plan
  variables {
    opentelemetry_adot = false
  }

  assert {
    condition     = output.technology_selection_reference.and.opentelemetry_adot == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.adot == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.opentelemetry_adot) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = false, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["cloudwatch-observability", "grafana", "prometheus"])
    error_message = "The collector bools drive the add-on candidates (candidates are not installs)."
  }
}

# TF-SEL-12 | opentelemetry_adot = true
run "s12_on" {
  command = plan
  variables {
    opentelemetry_adot = true
  }

  assert {
    condition     = output.technology_selection_reference.and.opentelemetry_adot == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.adot == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.opentelemetry_adot) == jsonencode(["kubernetes/addons/adot"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "cloudwatch-observability", "grafana", "prometheus"])
    error_message = "The collector bools drive the add-on candidates (candidates are not installs)."
  }
}

# TF-SEL-13 | prometheus_collector = false
run "s13_off" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    opentelemetry_adot   = true
    prometheus_collector = false
  }

  assert {
    condition     = output.technology_selection_reference.and.prometheus_collector == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.prometheus_collector == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.prometheus_collector) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ metrics_storage = { default = "self_managed_prometheus", selected = "amazon_managed_prometheus" } })
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "cloudwatch-observability", "grafana"])
    error_message = "The collector bools drive the add-on candidates (candidates are not installs)."
  }
}

# TF-SEL-13 | prometheus_collector = true
run "s13_on" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    opentelemetry_adot   = true
    prometheus_collector = true
  }

  assert {
    condition     = output.technology_selection_reference.and.prometheus_collector == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.prometheus_collector == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.prometheus_collector) == jsonencode(["kubernetes/addons/prometheus", "kubernetes/apps/sample-api/components/metrics"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ metrics_storage = { default = "self_managed_prometheus", selected = "amazon_managed_prometheus" } })
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }

  assert {
    condition     = jsonencode(output.addon_candidates) == jsonencode(["adot", "cloudwatch-observability", "grafana", "prometheus"])
    error_message = "The collector bools drive the add-on candidates (candidates are not installs)."
  }
}

# TF-SEL-14 | kustomize = false
run "s14_off" {
  command = plan
  variables {
    kustomize = false
  }

  assert {
    condition     = output.technology_selection_reference.and.kustomize == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.kustomize == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-14 | kustomize = true
run "s14_on" {
  command = plan
  variables {
    kustomize = true
  }

  assert {
    condition     = output.technology_selection_reference.and.kustomize == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.kustomize == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode(["kubernetes/apps/sample-api"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = true, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-15 | sonarqube = false
run "s15_off" {
  command = plan
  variables {
    sonarqube = false
  }

  assert {
    condition     = output.technology_selection_reference.and.sonarqube == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.sonarqube == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.sonarqube) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-15 | sonarqube = true
run "s15_on" {
  command = plan
  variables {
    sonarqube = true
  }

  assert {
    condition     = output.technology_selection_reference.and.sonarqube == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.sonarqube == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.sonarqube) == jsonencode(["cicd/sonarqube/sonar-project.properties", "cicd/sonarqube/configure_project.py", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = true, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-16 | trivy = false
run "s16_off" {
  command = plan
  variables {
    trivy = false
  }

  assert {
    condition     = output.technology_selection_reference.and.trivy == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.trivy == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.trivy) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = false, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-16 | trivy = true
run "s16_on" {
  command = plan
  variables {
    trivy = true
  }

  assert {
    condition     = output.technology_selection_reference.and.trivy == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.trivy == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.trivy) == jsonencode(["cicd/trivy/trivy.yaml", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-17 | pagerduty = false
run "s17_off" {
  command = plan
  variables {
    pagerduty = false
  }

  assert {
    condition     = output.technology_selection_reference.and.pagerduty == false
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.pagerduty == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.pagerduty) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-17 | pagerduty = true
run "s17_on" {
  command = plan
  variables {
    pagerduty = true
  }

  assert {
    condition     = output.technology_selection_reference.and.pagerduty == true
    error_message = "The AND selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.pagerduty == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.pagerduty) == jsonencode(["kubernetes/gitops/alternatives/pagerduty/alertmanagerconfig.template.yaml", "external-services.pagerduty"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = true }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-18 | vault_dynamic_credentials = false
run "s18_off" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = false
  }

  assert {
    condition     = output.technology_selection_reference.optional.vault_dynamic_credentials == false
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.vault_dynamic_credentials == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "hashicorp_vault", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ secrets_management = { default = "aws_secrets_manager", selected = "hashicorp_vault" } })
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-18 | vault_dynamic_credentials = true
run "s18_on" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = true
  }

  assert {
    condition     = output.technology_selection_reference.optional.vault_dynamic_credentials == true
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.vault_dynamic_credentials == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode(["vault-config.vault_platform_config.database_secrets"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "hashicorp_vault", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = true, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ secrets_management = { default = "aws_secrets_manager", selected = "hashicorp_vault" } })
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-19 | solarwinds_observability = false
run "s19_off" {
  command = plan
  variables {
    solarwinds_observability = false
  }

  assert {
    condition     = output.technology_selection_reference.optional.solarwinds_observability == false
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.solarwinds == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.solarwinds_observability) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-19 | solarwinds_observability = true
run "s19_on" {
  command = plan
  variables {
    solarwinds_observability = true
  }

  assert {
    condition     = output.technology_selection_reference.optional.solarwinds_observability == true
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.solarwinds == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.solarwinds_observability) == jsonencode(["kubernetes/gitops/alternatives/apm/swo-k8s-collector-values.template.yaml", "external-services.solarwinds"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = true, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-20 | bmc_helix = false
run "s20_off" {
  command = plan
  variables {
    bmc_helix = false
  }

  assert {
    condition     = output.technology_selection_reference.optional.bmc_helix == false
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.bmc_helix == false
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.bmc_helix) == jsonencode([])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-20 | bmc_helix = true
run "s20_on" {
  command = plan
  variables {
    bmc_helix = true
  }

  assert {
    condition     = output.technology_selection_reference.optional.bmc_helix == true
    error_message = "The OPTIONAL selection carries the native bool."
  }

  assert {
    condition     = output.effective_functions.bmc_helix == true
    error_message = "The matching function follows the bool."
  }

  assert {
    condition     = jsonencode(output.root_bindings.bmc_helix) == jsonencode(["observability.event_integration_adapter", "ops/lambdas/event_forwarder"])
    error_message = "The bool binds the fixed literal paths when true and nothing when false."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "A bool never changes an OR selection."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.and) == jsonencode({ opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }) && jsonencode(output.technology_selection_reference.optional) == jsonencode({ vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = true })
    error_message = "Every other AND and OPTIONAL selection is unchanged."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({})
    error_message = "A bool is never an OR deviation."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-21, TF-SEL-22 | Cosign, Checkov, OIDC, CodeBuild and cloud_provider are context, never selectors
run "s21_s22_context_not_selectors" {
  command = plan

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference.or)) == jsonencode(["ai_search", "apm", "artifact_registry", "event_streaming", "gitops", "log_analytics", "metrics_storage", "relational_database", "secrets_management", "siem", "visualization"])
    error_message = "The OR section holds exactly the 11 selectors."
  }

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference.and)) == jsonencode(["kustomize", "opentelemetry_adot", "pagerduty", "prometheus_collector", "sonarqube", "trivy"])
    error_message = "The AND section holds exactly the 6 selectors."
  }

  assert {
    condition     = jsonencode(keys(output.technology_selection_reference.optional)) == jsonencode(["bmc_helix", "solarwinds_observability", "vault_dynamic_credentials"])
    error_message = "The OPTIONAL section holds exactly the 3 selectors."
  }

  assert {
    condition     = jsonencode(keys(output.modes)) == jsonencode(["ai_search", "apm", "artifact_registry", "bmc_helix", "event_streaming", "gitops", "kustomize", "log_analytics", "metrics_storage", "opentelemetry_adot", "pagerduty", "prometheus_collector", "relational_database", "secrets_management", "siem", "solarwinds_observability", "sonarqube", "trivy", "vault_dynamic_credentials", "visualization"])
    error_message = "The mode map holds exactly the 20 selectors and no context entry."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL baseline | only environment changes; an environment outside dev/stg/prod is refused by its validation. If a separate environment-table diagnostic also appears, record it and stop (spec SA04 section 2)
run "s_env_invalid" {
  command = plan
  variables {
    environment = "qa"
  }
  expect_failures = [var.environment]
}

# TF-SEL-08, TF-SEL-18 (MR) | the deviation pair is reported in full
run "deviation_is_reported" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = true
  }

  assert {
    condition     = contains(keys(output.deviations_from_environment_default), "secrets_management")
    error_message = "A non-default OR selection must be reported."
  }

  assert {
    condition     = contains(output.root_bindings.vault_dynamic_credentials, "vault-config.vault_platform_config.database_secrets")
    error_message = "Dynamic credentials bind to the Vault configuration root."
  }

  assert {
    condition     = jsonencode(output.deviations_from_environment_default) == jsonencode({ secrets_management = { default = "aws_secrets_manager", selected = "hashicorp_vault" } })
    error_message = "The deviation is exactly the secrets_management default/selected pair."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode(["vault-config.vault_platform_config.database_secrets"])
    error_message = "Dynamic credentials bind exactly the database secrets engine path."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# Pass 7: AppDynamics moved from reference_only to preimplementation_external_input
# (documented routes implemented; vendor inputs outstanding). The reference_only list
# is still asserted, now empty for that selection, and the new list is asserted.
# TF-SEL-01 (MR)
run "reference_only_is_listed" {
  command = plan
  variables {
    apm = "splunk_appdynamics"
  }

  assert {
    condition     = length(output.reference_only_selections) == 0
    error_message = "AppDynamics is no longer reference only."
  }

  assert {
    condition     = tolist(output.external_input_required_selections) == tolist(["apm"])
    error_message = "AppDynamics needs vendor inputs and must be listed as external input required."
  }
}

# TF-X03 (KEEP)
run "rejects_dynamic_credentials_without_vault" {
  command = plan
  variables {
    vault_dynamic_credentials = true
  }
  expect_failures = [output.technology_selection_reference]
}

# TF-X01 (KEEP)
run "rejects_amp_without_collector" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    prometheus_collector = false
    opentelemetry_adot   = false
  }
  expect_failures = [output.technology_selection_reference]
}

# TF-X01 (ADD) | self-managed Prometheus with the collector off is refused even with ADOT on
run "rejects_local_prometheus_without_scrape" {
  command = plan
  variables {
    metrics_storage      = "self_managed_prometheus"
    prometheus_collector = false
    opentelemetry_adot   = true
  }
  expect_failures = [output.technology_selection_reference]
}

# TF-SEL-03 (KEEP)
run "rejects_unknown_value" {
  command = plan
  variables {
    gitops = "jenkins"
  }
  expect_failures = [var.gitops]
}

# TF-SEL-15, 16, 19, 20 (MR)
run "tool_and_optional_bindings" {
  command = plan
  variables {
    sonarqube                = true
    trivy                    = true
    solarwinds_observability = true
    bmc_helix                = true
  }

  assert {
    condition     = contains(output.root_bindings.sonarqube, "cicd/sonarqube/sonar-project.properties") && contains(output.root_bindings.trivy, "cicd/trivy/trivy.yaml")
    error_message = "SonarQube and Trivy must map to their CI/CD candidates."
  }

  assert {
    condition     = tolist(output.root_bindings.solarwinds_observability) == tolist(["kubernetes/gitops/alternatives/apm/swo-k8s-collector-values.template.yaml", "external-services.solarwinds"]) && tolist(output.root_bindings.bmc_helix) == tolist(["observability.event_integration_adapter", "ops/lambdas/event_forwarder"])
    error_message = "SolarWinds maps to its values template; BMC Helix maps to the vendor-neutral event adapter (pass 7)."
  }

  assert {
    condition     = jsonencode(output.root_bindings.sonarqube) == jsonencode(["cicd/sonarqube/sonar-project.properties", "cicd/sonarqube/configure_project.py", "cicd/github-actions/image-supply-chain.workflow-candidate.yml"])
    error_message = "SonarQube binds exactly its three candidate paths."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference.or) == jsonencode({ apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" })
    error_message = "Tool and optional bools never change an OR selection."
  }

  assert {
    condition     = length(output.root_bindings.pagerduty) == 0 && length(output.root_bindings.kustomize) == 0 && length(output.root_bindings.vault_dynamic_credentials) == 0
    error_message = "Unselected bools keep empty bindings."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X10 (MR)
run "opensearch_purpose_split" {
  command = plan
  variables {
    log_analytics = "amazon_opensearch"
    ai_search     = "amazon_opensearch_service"
  }

  assert {
    condition     = contains(output.root_bindings.log_analytics, "observability.log_analytics_collection") && output.root_bindings.ai_search == ["data-warehouse.ai_search_collection"] && output.or_implementation.ai_search.source == "infra/modules/opensearch_serverless_collection"
    error_message = "Log analytics and AI search must bind to their separate serverless collections."
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_aoss, output.effective_functions.logs_elastic, output.effective_functions.logs_splunk, output.effective_functions.ai_aoss, output.effective_functions.ai_elastic]) == jsonencode([true, false, false, true, false])
    error_message = "Each purpose selects its own function; no other log or AI search function is true."
  }

  assert {
    condition     = jsonencode(output.root_bindings.log_analytics) == jsonencode(["observability.log_analytics_collection", "observability.log_stream_forwarder (destination opensearchserverless)"])
    error_message = "Log analytics binds exactly the observability collection and forwarder."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X10 (ADD)
run "x10_logs_only" {
  command = plan
  variables {
    log_analytics = "amazon_opensearch"
  }

  assert {
    condition     = output.effective_functions.logs_aoss == true && output.effective_functions.ai_aoss == false && length(output.root_bindings.ai_search) == 0
    error_message = "Selecting OpenSearch for logs does not select AI search."
  }
}

# TF-X10 (ADD)
run "x10_ai_only" {
  command = plan
  variables {
    ai_search = "amazon_opensearch_service"
  }

  assert {
    condition     = output.effective_functions.ai_aoss == true && output.effective_functions.logs_aoss == false && length(output.root_bindings.log_analytics) == 0
    error_message = "Selecting OpenSearch for AI search does not select log analytics."
  }

  assert {
    condition     = output.or_implementation.ai_search.source == "infra/modules/opensearch_serverless_collection"
    error_message = "AI search points at the serverless collection module, not a managed domain."
  }
}

# Pass 6 (unverified): the AppDynamics interface needs the OTLP export collector.
# TF-X11 (KEEP)
run "rejects_appdynamics_without_otel_collector" {
  command = plan
  variables {
    apm                = "splunk_appdynamics"
    opentelemetry_adot = false
  }
  expect_failures = [output.technology_selection_reference]
}

# TF-X11 (KEEP, MR)
run "appdynamics_binds_the_export_interface" {
  command = plan
  variables {
    apm = "splunk_appdynamics"
  }

  assert {
    condition     = contains(output.root_bindings.apm, "kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml")
    error_message = "AppDynamics binds the in-cluster OTLP export interface."
  }

  assert {
    condition     = jsonencode(output.root_bindings.apm) == jsonencode(["kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics-otis-export.template.yaml", "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json", "kubernetes/addons/adot"])
    error_message = "Both export templates are candidates; that is not proof both routes connect."
  }

  assert {
    condition     = output.effective_functions.apm_appdynamics == true && output.effective_functions.apm_datadog == false
    error_message = "Only the AppDynamics APM function is true."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-SEL-20, TF-X12 (MR)
run "bmc_helix_binds_the_event_adapter" {
  command = plan
  variables {
    bmc_helix = true
  }

  assert {
    condition     = contains(output.root_bindings.bmc_helix, "observability.event_integration_adapter")
    error_message = "BMC Helix binds the vendor-neutral event integration adapter."
  }

  assert {
    condition     = length(output.root_bindings.pagerduty) == 0 && output.effective_functions.pagerduty == false
    error_message = "BMC Helix does not switch PagerDuty on."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X01
run "x01_amp_prom" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    prometheus_collector = true
    opentelemetry_adot   = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.prometheus_collector, output.effective_functions.adot]) == jsonencode([true, false, true, false])
    error_message = "AMP with the Prometheus collector as its only ingestion path."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"])
    error_message = "AMP binds the workspace, ingest and query identities as separate entries."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X01
run "x01_amp_adot_only" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    prometheus_collector = false
    opentelemetry_adot   = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.prometheus_collector, output.effective_functions.adot]) == jsonencode([true, false, false, true])
    error_message = "AMP with ADOT as its only ingestion path."
  }

  assert {
    condition     = length(output.root_bindings.prometheus_collector) == 0
    error_message = "The collector binding stays empty when the collector is off."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X02
run "x02_amp_self" {
  command = plan
  variables {
    metrics_storage = "amazon_managed_prometheus"
    visualization   = "self_managed_grafana"
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([true, false, true, false])
    error_message = "Each group keeps exactly one selection."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"]) && jsonencode(output.root_bindings.visualization) == jsonencode(["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"])
    error_message = "Metrics and visualization bind their own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X02
run "x02_amp_managed" {
  command = plan
  variables {
    metrics_storage = "amazon_managed_prometheus"
    visualization   = "amazon_managed_grafana"
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([true, false, false, true])
    error_message = "Each group keeps exactly one selection."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["observability.configuration.amp_workspace", "observability.amp_ingest_identity", "observability.amp_query_identity"]) && jsonencode(output.root_bindings.visualization) == jsonencode(["observability.managed_grafana", "external-services.grafana (amp)"])
    error_message = "Metrics and visualization bind their own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X02
run "x02_prom_self" {
  command = plan
  variables {
    metrics_storage = "self_managed_prometheus"
    visualization   = "self_managed_grafana"
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([false, true, true, false])
    error_message = "Each group keeps exactly one selection."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["kubernetes/addons/prometheus"]) && jsonencode(output.root_bindings.visualization) == jsonencode(["kubernetes/addons/grafana", "external-services.grafana (in_cluster)"])
    error_message = "Metrics and visualization bind their own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X02
run "x02_prom_managed" {
  command = plan
  variables {
    metrics_storage = "self_managed_prometheus"
    visualization   = "amazon_managed_grafana"
  }

  assert {
    condition     = jsonencode([output.effective_functions.metrics_amp, output.effective_functions.metrics_prometheus, output.effective_functions.grafana_self_managed, output.effective_functions.grafana_managed]) == jsonencode([false, true, false, true])
    error_message = "Each group keeps exactly one selection."
  }

  assert {
    condition     = jsonencode(output.root_bindings.metrics_storage) == jsonencode(["kubernetes/addons/prometheus"]) && jsonencode(output.root_bindings.visualization) == jsonencode(["observability.managed_grafana", "external-services.grafana (amp)"])
    error_message = "Metrics and visualization bind their own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X03
run "x03_aws_rds" {
  command = plan
  variables {
    secrets_management        = "aws_secrets_manager"
    vault_dynamic_credentials = false
    relational_database       = "rds_postgresql"
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault, output.effective_functions.vault_dynamic_credentials, output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([true, false, false, true, false])
    error_message = "Secrets backend, dynamic credentials and database engine are independent exact values."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode([])
    error_message = "Dynamic credentials bind only when selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X03
run "x03_vault_static_rds" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = false
    relational_database       = "rds_postgresql"
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault, output.effective_functions.vault_dynamic_credentials, output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([false, true, false, true, false])
    error_message = "Secrets backend, dynamic credentials and database engine are independent exact values."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode([])
    error_message = "Dynamic credentials bind only when selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X03
run "x03_vault_dynamic_rds" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = true
    relational_database       = "rds_postgresql"
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault, output.effective_functions.vault_dynamic_credentials, output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([false, true, true, true, false])
    error_message = "Secrets backend, dynamic credentials and database engine are independent exact values."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode(["vault-config.vault_platform_config.database_secrets"])
    error_message = "Dynamic credentials bind only when selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X03
run "x03_vault_dynamic_aurora" {
  command = plan
  variables {
    secrets_management        = "hashicorp_vault"
    vault_dynamic_credentials = true
    relational_database       = "aurora_postgresql"
  }

  assert {
    condition     = jsonencode([output.effective_functions.app_secrets_aws, output.effective_functions.app_secrets_vault, output.effective_functions.vault_dynamic_credentials, output.effective_functions.database_rds, output.effective_functions.database_aurora]) == jsonencode([false, true, true, false, true])
    error_message = "Secrets backend, dynamic credentials and database engine are independent exact values."
  }

  assert {
    condition     = jsonencode(output.root_bindings.vault_dynamic_credentials) == jsonencode(["vault-config.vault_platform_config.database_secrets"])
    error_message = "Dynamic credentials bind only when selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X04
run "x04_ecr" {
  command = plan
  variables {
    artifact_registry = "amazon_ecr"
  }

  assert {
    condition     = jsonencode([output.effective_functions.registry_ecr_app, output.effective_functions.registry_artifactory_app]) == jsonencode([true, false])
    error_message = "The application registry is exclusive."
  }

  assert {
    condition     = jsonencode(output.root_bindings.artifact_registry) == jsonencode(["registry.module.repositories", "registry.delivery (GitHub OIDC publish, private CodeBuild deploy)"])
    error_message = "The registry binds its own literal paths only."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X04
run "x04_jfrog" {
  command = plan
  variables {
    artifact_registry = "jfrog_artifactory"
  }

  assert {
    condition     = jsonencode([output.effective_functions.registry_ecr_app, output.effective_functions.registry_artifactory_app]) == jsonencode([false, true])
    error_message = "The application registry is exclusive."
  }

  assert {
    condition     = jsonencode(output.root_bindings.artifact_registry) == jsonencode(["artifactory.artifactory_repositories", "artifactory.artifactory_oidc (jfrog_platform_oidc)"])
    error_message = "The registry binds its own literal paths only."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X05
run "x05_argo_off" {
  command = plan
  variables {
    gitops    = "eks_argocd_capability"
    kustomize = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux, output.effective_functions.kustomize]) == jsonencode([true, false, false])
    error_message = "Exactly one reconciler; Kustomize is independent."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode([])
    error_message = "The sample path is bound only when Kustomize is true."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"])
    error_message = "The reconciler binds its own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X05
run "x05_argo_on" {
  command = plan
  variables {
    gitops    = "eks_argocd_capability"
    kustomize = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux, output.effective_functions.kustomize]) == jsonencode([true, false, true])
    error_message = "Exactly one reconciler; Kustomize is independent."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode(["kubernetes/apps/sample-api"])
    error_message = "The sample path is bound only when Kustomize is true."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["platform-addons.configuration.argocd_capability", "kubernetes/gitops/argocd"])
    error_message = "The reconciler binds its own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X05
run "x05_flux_off" {
  command = plan
  variables {
    gitops    = "flux_cd"
    kustomize = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux, output.effective_functions.kustomize]) == jsonencode([false, true, false])
    error_message = "Exactly one reconciler; Kustomize is independent."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode([])
    error_message = "The sample path is bound only when Kustomize is true."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["kubernetes/gitops/flux"])
    error_message = "The reconciler binds its own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X05
run "x05_flux_on" {
  command = plan
  variables {
    gitops    = "flux_cd"
    kustomize = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.gitops_argocd, output.effective_functions.gitops_flux, output.effective_functions.kustomize]) == jsonencode([false, true, true])
    error_message = "Exactly one reconciler; Kustomize is independent."
  }

  assert {
    condition     = jsonencode(output.root_bindings.kustomize) == jsonencode(["kubernetes/apps/sample-api"])
    error_message = "The sample path is bound only when Kustomize is true."
  }

  assert {
    condition     = jsonencode(output.root_bindings.gitops) == jsonencode(["kubernetes/gitops/flux"])
    error_message = "The reconciler binds its own literal paths."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X06
run "x06_datadog_apm" {
  command = plan
  variables {
    apm = "datadog"
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_datadog, output.effective_functions.siem_datadog, output.effective_functions.apm_cloudwatch]) == jsonencode([true, false, false])
    error_message = "Datadog APM and Datadog SIEM are selected independently."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode([])
    error_message = "Only the SIEM selection needs external input."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X06
run "x06_datadog_siem" {
  command = plan
  variables {
    siem = "datadog_cloud_siem"
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_datadog, output.effective_functions.siem_datadog, output.effective_functions.apm_cloudwatch]) == jsonencode([false, true, true])
    error_message = "Datadog APM and Datadog SIEM are selected independently."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "Only the SIEM selection needs external input."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X06
run "x06_datadog_both" {
  command = plan
  variables {
    apm  = "datadog"
    siem = "datadog_cloud_siem"
  }

  assert {
    condition     = jsonencode([output.effective_functions.apm_datadog, output.effective_functions.siem_datadog, output.effective_functions.apm_cloudwatch]) == jsonencode([true, true, false])
    error_message = "Datadog APM and Datadog SIEM are selected independently."
  }

  assert {
    condition     = jsonencode(output.external_input_required_selections) == jsonencode(["siem"])
    error_message = "Only the SIEM selection needs external input."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_logs" {
  command = plan
  variables {
    log_analytics = "elastic_stack"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([true, false, false, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_ai" {
  command = plan
  variables {
    ai_search = "elasticsearch"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([false, true, false, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_siem" {
  command = plan
  variables {
    siem = "elastic_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([false, false, true, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_logs_ai" {
  command = plan
  variables {
    log_analytics = "elastic_stack"
    ai_search     = "elasticsearch"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([true, true, false, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_logs_siem" {
  command = plan
  variables {
    log_analytics = "elastic_stack"
    siem          = "elastic_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([true, false, true, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_ai_siem" {
  command = plan
  variables {
    ai_search = "elasticsearch"
    siem      = "elastic_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([false, true, true, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X07
run "x07_elastic_all" {
  command = plan
  variables {
    log_analytics = "elastic_stack"
    ai_search     = "elasticsearch"
    siem          = "elastic_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_elastic, output.effective_functions.ai_elastic, output.effective_functions.siem_elastic, output.effective_functions.logs_aoss, output.effective_functions.ai_aoss, output.effective_functions.siem_splunk]) == jsonencode([true, true, true, false, false, false])
    error_message = "Each Elastic purpose is an independent exact bit."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X08
run "x08_splunk_logs" {
  command = plan
  variables {
    log_analytics = "splunk"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_splunk, output.effective_functions.siem_splunk, output.effective_functions.apm_splunk_observability]) == jsonencode([true, false, false])
    error_message = "Splunk functions are exact per purpose, not exclusive."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X08
run "x08_splunk_es" {
  command = plan
  variables {
    siem = "splunk_enterprise_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_splunk, output.effective_functions.siem_splunk, output.effective_functions.apm_splunk_observability]) == jsonencode([false, true, false])
    error_message = "Splunk functions are exact per purpose, not exclusive."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X08
run "x08_splunk_both" {
  command = plan
  variables {
    log_analytics = "splunk"
    siem          = "splunk_enterprise_security"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_splunk, output.effective_functions.siem_splunk, output.effective_functions.apm_splunk_observability]) == jsonencode([true, true, false])
    error_message = "Splunk functions are exact per purpose, not exclusive."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X08
run "x08_splunk_apm" {
  command = plan
  variables {
    apm = "splunk_observability_cloud"
  }

  assert {
    condition     = jsonencode([output.effective_functions.logs_splunk, output.effective_functions.siem_splunk, output.effective_functions.apm_splunk_observability]) == jsonencode([false, false, true])
    error_message = "Splunk functions are exact per purpose, not exclusive."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X09
run "x09_msk" {
  command = plan
  variables {
    event_streaming = "amazon_msk"
  }

  assert {
    condition     = jsonencode([output.effective_functions.stream_msk, output.effective_functions.stream_strimzi]) == jsonencode([true, false])
    error_message = "MSK selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X09
run "x09_kafka" {
  command = plan
  variables {
    event_streaming = "self_managed_kafka"
  }

  assert {
    condition     = jsonencode([output.effective_functions.stream_msk, output.effective_functions.stream_strimzi]) == jsonencode([false, true])
    error_message = "Self-managed Kafka selected."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X09 | "unselected" is outside the event_streaming enum; null resolves to MSK
run "x09_unselected_invalid" {
  command = plan
  variables {
    event_streaming = "unselected"
  }
  expect_failures = [var.event_streaming]
}

# TF-X12
run "x12_event_off" {
  command = plan
  variables {
    pagerduty = false
    bmc_helix = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.pagerduty, output.effective_functions.bmc_helix]) == jsonencode([false, false])
    error_message = "Independent bools."
  }

  assert {
    condition     = jsonencode([output.root_bindings.pagerduty, output.root_bindings.bmc_helix]) == jsonencode([[], []])
    error_message = "Each binding follows its own bool; both off leaves both empty."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X12
run "x12_pd" {
  command = plan
  variables {
    pagerduty = true
    bmc_helix = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.pagerduty, output.effective_functions.bmc_helix]) == jsonencode([true, false])
    error_message = "Independent bools."
  }

  assert {
    condition     = jsonencode([output.root_bindings.pagerduty, output.root_bindings.bmc_helix]) == jsonencode([["kubernetes/gitops/alternatives/pagerduty/alertmanagerconfig.template.yaml", "external-services.pagerduty"], []])
    error_message = "Each binding follows its own bool; both off leaves both empty."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X12
run "x12_bmc" {
  command = plan
  variables {
    pagerduty = false
    bmc_helix = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.pagerduty, output.effective_functions.bmc_helix]) == jsonencode([false, true])
    error_message = "Independent bools."
  }

  assert {
    condition     = jsonencode([output.root_bindings.pagerduty, output.root_bindings.bmc_helix]) == jsonencode([[], ["observability.event_integration_adapter", "ops/lambdas/event_forwarder"]])
    error_message = "Each binding follows its own bool; both off leaves both empty."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X12
run "x12_both" {
  command = plan
  variables {
    pagerduty = true
    bmc_helix = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.pagerduty, output.effective_functions.bmc_helix]) == jsonencode([true, true])
    error_message = "Independent bools."
  }

  assert {
    condition     = jsonencode([output.root_bindings.pagerduty, output.root_bindings.bmc_helix]) == jsonencode([["kubernetes/gitops/alternatives/pagerduty/alertmanagerconfig.template.yaml", "external-services.pagerduty"], ["observability.event_integration_adapter", "ops/lambdas/event_forwarder"]])
    error_message = "Each binding follows its own bool; both off leaves both empty."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X13
run "x13_sumo_only" {
  command = plan
  variables {
    siem                     = "sumo_logic_cloud_siem"
    solarwinds_observability = false
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_sumo, output.effective_functions.solarwinds]) == jsonencode([true, false])
    error_message = "Sumo Logic SIEM and SolarWinds are independent."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X13
run "x13_solarwinds_only" {
  command = plan
  variables {
    solarwinds_observability = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_sumo, output.effective_functions.solarwinds]) == jsonencode([false, true])
    error_message = "Sumo Logic SIEM and SolarWinds are independent."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X13
run "x13_both" {
  command = plan
  variables {
    siem                     = "sumo_logic_cloud_siem"
    solarwinds_observability = true
  }

  assert {
    condition     = jsonencode([output.effective_functions.siem_sumo, output.effective_functions.solarwinds]) == jsonencode([true, true])
    error_message = "Sumo Logic SIEM and SolarWinds are independent."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X14
run "x14_no_firewall_selector" {
  command = plan
  variables {
    siem                     = "sumo_logic_cloud_siem"
    solarwinds_observability = true
    pagerduty                = true
  }

  assert {
    condition     = jsonencode(keys(output.modes)) == jsonencode(["ai_search", "apm", "artifact_registry", "bmc_helix", "event_streaming", "gitops", "kustomize", "log_analytics", "metrics_storage", "opentelemetry_adot", "pagerduty", "prometheus_collector", "relational_database", "secrets_management", "siem", "solarwinds_observability", "sonarqube", "trivy", "vault_dynamic_credentials", "visualization"])
    error_message = "Switching SaaS selections on never inserts another selector such as a firewall."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}

# TF-X15
run "x15_unselected_bindings_empty" {
  command = plan

  assert {
    condition     = length(output.root_bindings.log_analytics) == 0 && length(output.root_bindings.ai_search) == 0 && length(output.root_bindings.siem) == 0
    error_message = "Unselected OR services bind nothing."
  }

  assert {
    condition     = output.or_implementation.siem.status == "not_selected" && output.or_implementation.siem.source == null
    error_message = "An unselected service has no implementation source."
  }

  assert {
    condition     = length(output.root_bindings.pagerduty) == 0 && length(output.root_bindings.solarwinds_observability) == 0 && length(output.root_bindings.bmc_helix) == 0
    error_message = "Empty optional selections bind nothing."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "A selection never activates anything."
  }
}
