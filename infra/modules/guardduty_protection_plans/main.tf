# GuardDuty protection plans beyond the foundational sources and the EKS audit logs that
# the threat_detection module owns. Each feature has exactly one owner.
#
# Extended Threat Detection correlates these signals to attack sequences without a
# setting of its own. It sees only the sources that are switched on here.
#
#   S3_DATA_EVENTS          object access anomalies, data theft
#   RDS_LOGIN_EVENTS        unusual database sign-ins (supported engine versions only)
#   EBS_MALWARE_PROTECTION  volume scan after a suspicious instance finding
#   LAMBDA_NETWORK_LOGS     functions that talk to hostile addresses
#   RUNTIME_MONITORING      processes on nodes and hosts. GuardDuty installs and updates
#                           its own EKS add-on and SSM agent, never Terraform or Argo CD.
#                           infra/catalog/managed-agents.json records who owns, updates,
#                           excludes and removes them.
#   AI_PROTECTION           off while no AI service is used. The organization policy
#                           denies those services, and invocation logs do not exist.
#
# The other Region in use (CloudFront, its certificates, log delivery) gets the
# foundational detector. All other Regions are closed by the organization policy.
#
# Evidence: GuardDuty User Guide "Runtime Monitoring", "Extended Threat Detection",
# "AI Protection"; provider documentation hashicorp/aws 6.72.0 (detector_feature).

locals {
  features = {
    S3_DATA_EVENTS         = true
    RDS_LOGIN_EVENTS       = true
    EBS_MALWARE_PROTECTION = true
    LAMBDA_NETWORK_LOGS    = true
    RUNTIME_MONITORING     = true
    AI_PROTECTION          = var.ai_services_in_use
  }
  agents = {
    EKS_ADDON_MANAGEMENT         = var.automatic_agents.eks ? "ENABLED" : "DISABLED"
    EC2_AGENT_MANAGEMENT         = var.automatic_agents.ec2 ? "ENABLED" : "DISABLED"
    ECS_FARGATE_AGENT_MANAGEMENT = "DISABLED" # the design has no Fargate task
  }
}

resource "aws_guardduty_detector_feature" "this" {
  for_each    = local.features
  detector_id = var.detector_id
  name        = each.key
  status      = each.value ? "ENABLED" : "DISABLED"

  dynamic "additional_configuration" {
    for_each = each.key == "RUNTIME_MONITORING" ? local.agents : {}
    content {
      name   = additional_configuration.key
      status = additional_configuration.value
    }
  }
}

resource "aws_guardduty_detector" "other_region" {
  for_each                     = var.other_regions
  region                       = each.value
  enable                       = true
  finding_publishing_frequency = "FIFTEEN_MINUTES"
  tags                         = { Name = "${var.scope.project}-${var.scope.environment}-guardduty-${each.value}", service = "guardduty" }
}

# Only for the State of the delegated GuardDuty administrator: new accounts of the
# organization start with the same detector and features.
resource "aws_guardduty_organization_configuration" "this" {
  count                            = var.organization_administrator ? 1 : 0
  detector_id                      = var.detector_id
  auto_enable_organization_members = "ALL"
}

resource "aws_guardduty_organization_configuration_feature" "this" {
  for_each    = var.organization_administrator ? merge(local.features, { EKS_AUDIT_LOGS = true }) : {}
  detector_id = var.detector_id
  name        = each.key
  auto_enable = each.value ? "ALL" : "NONE"

  dynamic "additional_configuration" {
    for_each = each.key == "RUNTIME_MONITORING" ? local.agents : {}
    content {
      name        = additional_configuration.key
      auto_enable = additional_configuration.value == "ENABLED" ? "ALL" : "NONE"
    }
  }
}
