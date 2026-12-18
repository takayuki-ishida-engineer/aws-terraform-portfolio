# Pre-implementation native test candidate (not run). No provider and no resource:
# the root publishes the resolved selection document only.
#
# Batch 12A (A07, SA04 section 3; TF-R / TF-X ids). The committed case keeps
# terraform.tfvars; new cases state all nine bools explicitly as native bools and keep
# the eleven OR selections null unless the case changes one. Expected values are
# literals held here. This root is DEV only: no STG or PROD success is built here (A06
# covers other environment defaults). Tests: NOT EXECUTED; nothing is activated.

# TF-R01 (MR) | committed DEV tfvars
run "committed_selection" {
  command = plan

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }

  assert {
    condition     = output.or_implementation.secrets_management.value == "aws_secrets_manager" && output.or_implementation.gitops.value == "eks_argocd_capability"
    error_message = "Committed null selections resolve to the DEV defaults."
  }

  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "The committed DEV selection has no deviation."
  }

  assert {
    condition     = length(output.root_bindings.kustomize) == 0 && length(output.root_bindings.prometheus_collector) == 2
    error_message = "Root bindings follow the committed AND selections."
  }

  assert {
    condition     = can(regex("^[0-9a-f]{64}$", output.technology_selection_reference.sha256))
    error_message = "The hand-off carries a content hash."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference) == jsonencode(merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }))
    error_message = "The hand-off equals the complete V1 literal for the committed 11 OR and 9 bool selections; a 64-digit hash alone is not enough."
  }

  assert {
    condition     = jsonencode(output.activation) == jsonencode({ activation_permitted = false, governed_by = "existing gates and Owner decisions" })
    error_message = "Activation is the fixed closed record."
  }
}

# TF-R01, TF-X15 (ADD) | committed DEV, selection_scope = null
run "null_scope_has_no_candidates" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = null
  }

  assert {
    condition     = output.selection_reference_candidate == null && output.selection_projection_candidate == null
    error_message = "Without a scope neither candidate exists."
  }

  assert {
    condition     = jsonencode(output.technology_selection_reference) == jsonencode(merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }))
    error_message = "The V1 reference is unchanged by an absent scope."
  }
}

# TF-R02, TF-X15 (ADD) | R01 with only the scope set
run "dev_scoped_candidates" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "aws_native", observability_profile_supported = true, observability_amp = false, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R03 (MR)
run "kustomize_binding" {
  command = plan
  variables {
    kustomize = true
  }

  assert {
    condition     = tolist(output.root_bindings.kustomize) == tolist(["kubernetes/apps/sample-api"])
    error_message = "Selecting Kustomize binds the sample application layout."
  }

  assert {
    condition     = output.selection_projection_candidate == null
    error_message = "Without a scope no projection candidate exists."
  }
}

# TF-R03 (ADD) | R02 with kustomize = true; only SAMPLE_APP_KUSTOMIZE_REQUIRED leaves; nothing is rendered
run "kustomize_scope_stays_blocked" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = true
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = true, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = true, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = true, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "aws_native", observability_profile_supported = true, observability_amp = false, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R04 (ADD) | R02 with only scope.environment changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_bad_env" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "stg", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R04 (ADD) | R02 with only scope.partition changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_bad_partition" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "dev", partition = "aws-cn", account_id = "999999999999", region = "ca-central-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R04 (ADD) | R02 with only scope.region changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_bad_region" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "us-east-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R04 (ADD) | R02 with only scope.account_id changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_bad_account" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999", region = "ca-central-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R04 (ADD) | R02 with only scope.project changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_bad_project" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "demo_", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R04 (ADD) | R02 with only scope.project changed. An all-zero 12-digit account passes this root's format check; that is not the upstream non-placeholder guarantee
run "scope_reserved_project" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    selection_scope           = { project = "xcognito", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }
  expect_failures = [var.selection_scope]
}

# TF-R05 (ADD) | R02 with apm = datadog; not releasable
run "vendor_profile_blocked" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    apm                       = "datadog"
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = false, apm_datadog = true, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "datadog", observability_profile_supported = true, observability_amp = false, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED", "VENDOR_CONTEXT_PENDING"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R05 (ADD) | R02 with apm = dynatrace; the legacy profile is null, never coerced
run "unsupported_profile_not_coerced" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    apm                       = "dynatrace"
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "dynatrace", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "dynatrace", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = false, apm_datadog = false, apm_dynatrace = true, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = null, observability_profile_supported = false, observability_amp = false, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "LEGACY_OBSERVABILITY_PROFILE_UNSUPPORTED", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED", "VENDOR_CONTEXT_PENDING"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R06, TF-X01 (ADD) | AMP + ADOT with the collector off: the module precondition holds, the root projection blocks
run "amp_adot_only_binding_blocked" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = false
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    metrics_storage           = "amazon_managed_prometheus"
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = true, metrics_prometheus = false, grafana_self_managed = true, grafana_managed = false, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = false, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "aws_native", observability_profile_supported = true, observability_amp = true, database_engine = "rds" }, activation_permitted = false, blockers = ["AMP_PROMETHEUS_COLLECTOR_REQUIRED_FOR_CURRENT_BINDING", "B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R07, TF-X02 (ADD) | R02 with visualization = amazon_managed_grafana
run "managed_grafana_local_prometheus_blocked" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    visualization             = "amazon_managed_grafana"
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "self_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = false, metrics_prometheus = true, grafana_self_managed = false, grafana_managed = true, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "aws_native", observability_profile_supported = true, observability_amp = false, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "MANAGED_GRAFANA_PRIVATE_PROMETHEUS_ROUTE_UNSUPPORTED", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}

# TF-R07, TF-X02 (ADD) | the R07 contrast: with AMP only the managed-Grafana reason leaves (A06 does not refuse the pair)
run "managed_grafana_amp_route_reason_clears" {
  command = plan
  variables {
    opentelemetry_adot        = true
    prometheus_collector      = true
    kustomize                 = false
    sonarqube                 = false
    trivy                     = true
    pagerduty                 = false
    vault_dynamic_credentials = false
    solarwinds_observability  = false
    bmc_helix                 = false
    visualization             = "amazon_managed_grafana"
    metrics_storage           = "amazon_managed_prometheus"
    selection_scope           = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }
  }

  assert {
    condition     = jsonencode(output.selection_reference_candidate) == jsonencode({ cloud_provider = "aws", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, selection = merge({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } }, { sha256 = sha256(jsonencode({ interface_version = 1, environment = "dev", or = { apm = "cloudwatch_application_signals", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "amazon_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "rds_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false } })) }) })
    error_message = "The reference candidate is exactly cloud_provider, scope and the expected V1 selection."
  }

  assert {
    condition     = jsonencode(output.selection_projection_candidate) == jsonencode({ schema_version = 1, status = "BLOCKED", scope = { project = "demo", environment = "dev", partition = "aws", account_id = "999999999999", region = "ca-central-1" }, functions = { apm_cloudwatch = true, apm_datadog = false, apm_dynatrace = false, apm_newrelic = false, apm_splunk_observability = false, apm_appdynamics = false, logs_aoss = false, logs_elastic = false, logs_splunk = false, gitops_argocd = true, gitops_flux = false, registry_ecr_app = true, registry_artifactory_app = false, stream_msk = true, stream_strimzi = false, metrics_amp = true, metrics_prometheus = false, grafana_self_managed = false, grafana_managed = true, app_secrets_aws = true, app_secrets_vault = false, database_rds = true, database_aurora = false, ai_aoss = false, ai_elastic = false, siem_splunk = false, siem_elastic = false, siem_sumo = false, siem_datadog = false, adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false, vault_dynamic_credentials = false, solarwinds = false, bmc_helix = false }, legacy = { observability_profile = "aws_native", observability_profile_supported = true, observability_amp = true, database_engine = "rds" }, activation_permitted = false, blockers = ["B10_TRUSTED_SELECTION_PENDING", "Q3_ACTIVATION_PENDING", "SAMPLE_APP_KUSTOMIZE_REQUIRED"] })
    error_message = "The projection candidate is BLOCKED with exactly the expected blockers and no activation."
  }

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
}
