# Pre-implementation native test candidate (not run). The module has no provider and
# creates no resource; these runs check the resolved selection document only.
variables {
  environment = "dev"
}

run "dev_defaults" {
  command = plan

  assert {
    condition     = output.or_implementation.apm.value == "cloudwatch_application_signals" && output.or_implementation.relational_database.value == "rds_postgresql" && output.or_implementation.metrics_storage.value == "self_managed_prometheus"
    error_message = "DEV defaults must follow the Technology Selection Matrix."
  }
  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "Defaults are not deviations."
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
}

run "prod_defaults" {
  command = plan
  variables {
    environment = "prod"
  }

  assert {
    condition     = output.or_implementation.apm.value == "datadog" && output.or_implementation.relational_database.value == "aurora_postgresql" && output.or_implementation.metrics_storage.value == "amazon_managed_prometheus"
    error_message = "PROD defaults must follow the Technology Selection Matrix."
  }
}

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
}

# Pass 7: AppDynamics moved from reference_only to preimplementation_external_input
# (documented routes implemented; vendor inputs outstanding). The reference_only list
# is still asserted, now empty for that selection, and the new list is asserted.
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

run "rejects_dynamic_credentials_without_vault" {
  command = plan
  variables {
    vault_dynamic_credentials = true
  }
  expect_failures = [output.technology_selection_reference]
}

run "rejects_amp_without_collector" {
  command = plan
  variables {
    metrics_storage      = "amazon_managed_prometheus"
    prometheus_collector = false
    opentelemetry_adot   = false
  }
  expect_failures = [output.technology_selection_reference]
}

run "rejects_unknown_value" {
  command = plan
  variables {
    gitops = "jenkins"
  }
  expect_failures = [var.gitops]
}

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
}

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
}

# Pass 6 (unverified): the AppDynamics interface needs the OTLP export collector.
run "rejects_appdynamics_without_otel_collector" {
  command = plan
  variables {
    apm                = "splunk_appdynamics"
    opentelemetry_adot = false
  }
  expect_failures = [output.technology_selection_reference]
}

run "appdynamics_binds_the_export_interface" {
  command = plan
  variables {
    apm = "splunk_appdynamics"
  }

  assert {
    condition     = contains(output.root_bindings.apm, "kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml")
    error_message = "AppDynamics binds the in-cluster OTLP export interface."
  }
}

run "bmc_helix_binds_the_event_adapter" {
  command = plan
  variables {
    bmc_helix = true
  }

  assert {
    condition     = contains(output.root_bindings.bmc_helix, "observability.event_integration_adapter")
    error_message = "BMC Helix binds the vendor-neutral event integration adapter."
  }
}
