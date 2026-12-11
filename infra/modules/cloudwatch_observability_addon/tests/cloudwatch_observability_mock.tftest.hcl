# Pre-implementation native test candidate (not run). Mock provider only.
mock_provider "aws" {}

variables {
  name_prefix   = "test-dev"
  cluster_name  = "test-dev-eks"
  addon_version = "v5.0.0-eksbuild.1"
}

run "application_signals_default" {
  command = plan

  assert {
    condition     = aws_eks_addon.this.addon_name == "amazon-cloudwatch-observability" && one(aws_eks_addon.this.pod_identity_association).service_account == "cloudwatch-agent"
    error_message = "The add-on must bind the cloudwatch-agent service account through Pod Identity."
  }
  assert {
    condition     = toset(keys(aws_iam_role_policy_attachment.agent)) == toset(["CloudWatchAgentServerPolicy", "AWSXRayWriteOnlyAccess"])
    error_message = "Application Signals needs CloudWatchAgentServerPolicy and AWSXRayWriteOnlyAccess only."
  }
  assert {
    condition     = can(jsondecode(aws_eks_addon.this.configuration_values).agent.config.traces.traces_collected.application_signals) && jsondecode(aws_eks_addon.this.configuration_values).agent.config.logs.metrics_collected.kubernetes.enhanced_container_insights == true
    error_message = "Configuration must enable Application Signals traces and enhanced Container Insights."
  }
}

run "container_insights_only" {
  command = plan
  variables {
    application_signals = false
  }
  assert {
    condition     = toset(keys(aws_iam_role_policy_attachment.agent)) == toset(["CloudWatchAgentServerPolicy"]) && !can(jsondecode(aws_eks_addon.this.configuration_values).agent.config.traces)
    error_message = "Without Application Signals there is no X-Ray policy and no traces section."
  }
}

run "rejects_pre_pod_identity_version" {
  command = plan
  variables {
    addon_version = "v3.0.0-eksbuild.1"
  }
  expect_failures = [var.addon_version]
}
