# prod_candidate_only reads the committed root terraform.tfvars. Do not add
# file-level inputs or higher-priority var-files/env. Keep the independent
# literal assertions; later runs override only the attributes under test.

run "prod_candidate_only" {
  command = plan
  assert {
    condition = (
      output.technology_selection_reference.environment == "prod" &&
      output.technology_selection_reference.interface_version == 1 &&
      jsonencode(output.technology_selection_reference.or) == jsonencode({
        apm                 = "datadog"
        log_analytics       = "unselected"
        gitops              = "eks_argocd_capability"
        artifact_registry   = "amazon_ecr"
        event_streaming     = "amazon_msk"
        metrics_storage     = "amazon_managed_prometheus"
        visualization       = "self_managed_grafana"
        secrets_management  = "aws_secrets_manager"
        relational_database = "aurora_postgresql"
        ai_search           = "amazon_opensearch_service"
        siem                = "unselected"
      }) &&
      jsonencode(output.technology_selection_reference.and) == jsonencode({
        opentelemetry_adot   = true
        prometheus_collector = true
        kustomize            = true
        sonarqube            = true
        trivy                = true
        pagerduty            = true
      }) &&
      jsonencode(output.technology_selection_reference.optional) == jsonencode({
        vault_dynamic_credentials = false
        solarwinds_observability  = false
        bmc_helix                 = false
      }) &&
      length(output.technology_selection_reference.or) == 11 &&
      length(output.technology_selection_reference.and) == 6 &&
      length(output.technology_selection_reference.optional) == 3 &&
      output.technology_selection_reference.or["ai_search"] == "amazon_opensearch_service" &&
      output.technology_selection_reference.or["log_analytics"] == "unselected" &&
      output.technology_selection_reference.or["siem"] == "unselected" &&
      output.technology_selection_reference.and["kustomize"] &&
      output.selection_reference_candidate == null &&
      output.activation.activation_permitted == false
    )
    error_message = "Keep the production selection separate from scoped handoff and activation."
  }
}
run "prod_reject_dev_reference" {
  command = plan
  variables {
    selection_scope = {
      project = "fixture", environment = "dev", partition = "aws",
      region  = "ca-central-1", account_id = "123456789012"
    }
  }
  expect_failures = [var.selection_scope]
}
run "prod_jfrog_application_only" {
  command = plan
  variables {
    artifact_registry = "jfrog_artifactory"
  }
  assert {
    condition = (
      output.technology_selection_reference.or["artifact_registry"] == "jfrog_artifactory" &&
      output.activation.activation_permitted == false
    )
    error_message = "The alternate application registry must not activate deployment."
  }
}

run "prod_reject_zero_account" {
  command = plan
  variables {
    selection_scope = {
      project = "fixture", environment = "prod", partition = "aws",
      region  = "ca-central-1", account_id = "000000000000"
    }
  }
  expect_failures = [var.selection_scope]
}

run "prod_scoped_candidate_is_not_a_receipt" {
  command = plan
  variables {
    selection_scope = {
      project = "fixture", environment = "prod", partition = "aws",
      region  = "ca-central-1", account_id = "123456789012"
    }
  }
  assert {
    condition = (
      output.selection_reference_candidate.scope == var.selection_scope &&
      output.selection_reference_candidate.selection.sha256 == output.technology_selection_reference.sha256 &&
      output.selection_projection_candidate.status == "BLOCKED" &&
      !output.selection_projection_candidate.activation_permitted &&
      contains(output.selection_projection_candidate.blockers, "B10_TRUSTED_SELECTION_PENDING")
    )
    error_message = "An offline producer candidate is not an issued consumer receipt."
  }
}


# Fixed application registry choices do not rewrite locked platform references.
# Numeric identifiers in this test file are synthetic fixtures only.
run "prod_jfrog_surface_and_vendor_context" {
  command = plan
  variables {
    apm               = "cloudwatch_application_signals"
    artifact_registry = "jfrog_artifactory"
    pagerduty         = false
    selection_scope = {
      project = "fixture", environment = "prod", partition = "aws",
      region  = "ca-central-1", account_id = "123456789012"
    }
  }
  assert {
    condition = (
      jsonencode(output.root_bindings["artifact_registry"]) == jsonencode([
        "artifactory.artifactory_repositories",
        "artifactory.artifactory_oidc (jfrog_platform_oidc)"
      ]) &&
      output.selection_projection_candidate.functions.registry_artifactory_app &&
      !output.selection_projection_candidate.functions.registry_ecr_app &&
      contains(output.selection_projection_candidate.blockers, "VENDOR_CONTEXT_PENDING") &&
      !output.selection_projection_candidate.activation_permitted
    )
    error_message = "JFrog is application-only; external setup still needs a separate contract. Platform mirror routing is not a C1 binding."
  }
}

run "prod_appdynamics_otig_only" {
  command = plan
  variables {
    apm = "splunk_appdynamics"
  }
  assert {
    condition = (
      jsonencode(output.root_bindings["apm"]) == jsonencode([
        "kubernetes/gitops/alternatives/apm/appdynamics-otig-export.template.yaml",
        "kubernetes/gitops/alternatives/apm/appdynamics.parameters.json",
        "kubernetes/addons/adot"
      ]) &&
      output.selection_reference_candidate == null &&
      !output.activation.activation_permitted
    )
    error_message = "PROD cannot publish the historical DEV OTIS path; OTIG remains an unactivated candidate."
  }
}

run "prod_reject_wrong_partition" {
  command = plan
  variables {
    selection_scope = {
      project     = "fixture"
      environment = "prod"
      partition   = "aws-cn"
      region      = "ca-central-1"
      account_id  = "123456789012"
    }
  }
  expect_failures = [var.selection_scope]
}

run "prod_reject_wrong_region" {
  command = plan
  variables {
    selection_scope = {
      project     = "fixture"
      environment = "prod"
      partition   = "aws"
      region      = "us-east-1"
      account_id  = "123456789012"
    }
  }
  expect_failures = [var.selection_scope]
}

run "prod_reject_wrong_project" {
  command = plan
  variables {
    selection_scope = {
      project     = "awsdemo"
      environment = "prod"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "123456789012"
    }
  }
  expect_failures = [var.selection_scope]
}

run "prod_reject_wrong_account_id" {
  command = plan
  variables {
    selection_scope = {
      project     = "fixture"
      environment = "prod"
      partition   = "aws"
      region      = "ca-central-1"
      account_id  = "synthetic"
    }
  }
  expect_failures = [var.selection_scope]
}


# QA10-02. Elastic is O-07 self-managed ECK in each environment. The following
# flags and source paths are only a candidate, not a route authorization.
run "prod_elastic_selection_does_not_request_saas_context" {
  command = plan
  variables {
    apm               = "cloudwatch_application_signals"
    log_analytics     = "elastic_stack"
    ai_search         = "elasticsearch"
    siem              = "elastic_security"
    artifact_registry = "amazon_ecr"
    pagerduty         = false
    selection_scope = {
      project = "fixture", environment = "prod", partition = "aws",
      region  = "ca-central-1", account_id = "123456789012"
    }
  }
  assert {
    condition = (
      output.selection_projection_candidate.functions.logs_elastic &&
      output.selection_projection_candidate.functions.ai_elastic &&
      output.selection_projection_candidate.functions.siem_elastic &&
      !output.selection_projection_candidate.functions.siem_splunk &&
      !output.selection_projection_candidate.functions.siem_sumo &&
      !output.selection_projection_candidate.functions.siem_datadog &&
      contains(output.root_bindings["siem"], "external-services.module.elastic_security_lake_fleet") &&
      !contains(output.selection_projection_candidate.blockers, "VENDOR_CONTEXT_PENDING") &&
      output.selection_projection_candidate.status == "BLOCKED" &&
      !output.selection_projection_candidate.activation_permitted
    )
    error_message = "Self-managed ECK stays selected and blocked, keeps the Security Lake binding, and cannot request SaaS context on its own."
  }
}

run "prod_elastic_with_independent_apm_keeps_vendor_context_pending" {
  command = plan
  variables {
    apm               = "datadog"
    siem              = "elastic_security"
    artifact_registry = "amazon_ecr"
    pagerduty         = false
    selection_scope = {
      project = "fixture", environment = "prod", partition = "aws",
      region  = "ca-central-1", account_id = "123456789012"
    }
  }
  assert {
    condition = (
      output.selection_projection_candidate.functions.apm_datadog &&
      output.selection_projection_candidate.functions.siem_elastic &&
      !output.selection_projection_candidate.functions.siem_datadog &&
      contains(output.root_bindings["siem"], "external-services.module.elastic_security_lake_fleet") &&
      contains(output.selection_projection_candidate.blockers, "VENDOR_CONTEXT_PENDING") &&
      output.selection_projection_candidate.status == "BLOCKED" &&
      !output.selection_projection_candidate.activation_permitted
    )
    error_message = "Independently selected Datadog APM still requires its own vendor context, not Datadog SIEM or an Elastic SaaS route."
  }
}
