# gate audit-threat-boundary.tf var.audit_threat_design == null
# gate infra/stacks/security/main.tf.json var.prepared_configuration == null
# gate infra/modules/audit_logging/main.tf.json var.prepared_configuration == null
# gate infra/modules/threat_detection/main.tf.json var.prepared_configuration == null
# Offline plan behind the four gates of the audit and detection services. The repository keeps them closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  operator_inputs = { service_modes = {
    cloudtrail = "create", config = "create", securityhub_cspm = "create", securityhub_unified = "create", guardduty = "create",
    inspector  = "create", access_analyzer = "create", macie = "create", security_lake = "disabled"
  } }
  audit_threat_design = {
    cloudtrail = { name = "project-prod-audit-trail" }
    config     = { name = "project-prod-config", recorder_role_key = "config", include_global_resource_types = true }
    detection = {
      analyzer_name            = "project-prod-access-analyzer"
      approved_standard_arns   = ["arn:aws:securityhub:ca-central-1::standards/aws-foundational-security-best-practices/v/1.0.0"]
      guardduty_eks_audit_logs = true
    }
    account_ownership = { sole_owner = true, decision_id = "OD-ACCOUNT-01" }
  }
  audit_storage_reference = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    activation_permitted = false
    audit = {
      bucket_name                   = "project-prod-s3-audit"
      bucket_arn                    = "arn:aws:s3:::project-prod-s3-audit"
      encryption                    = "kms"
      kms_key_arn                   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      object_lock                   = { mode = "GOVERNANCE", days = 365 }
      s3_key_prefix                 = ""
      config_destination_compatible = false
      trail_arns                    = ["arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-audit-trail", "arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-trail-data"]
      config_source_arns            = []
    }
    config_delivery = {
      bucket_name = "project-prod-s3-config-delivery"
      bucket_arn  = "arn:aws:s3:::project-prod-s3-config-delivery"
      kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    }
  }
  audit_key_reference = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    activation_permitted = false
    logs = {
      key_arn            = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      alias_name         = "alias/project-prod-kms-logs"
      trail_arns         = ["arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-audit-trail", "arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-trail-data"]
      config_source_arns = ["arn:aws:config:ca-central-1:000000000000:*"]
    }
  }
  security_identity_reference = {
    roles                   = { config = "arn:aws:iam::000000000000:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig" }
    permission_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  }
}

run "eight_services_are_created_without_logging" {
  command = plan
  assert {
    condition     = !output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.logging_enabled && !output.audit_threat_reference_candidate.resources.audit_logging.config.recording_enabled
    error_message = "Trail and recorder must exist, and neither may start by itself."
  }
  assert {
    condition     = output.audit_threat_reference_candidate.resources.audit_logging.config.bucket_arn == "arn:aws:s3:::project-prod-s3-config-delivery" && output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.bucket_arn == "arn:aws:s3:::project-prod-s3-audit"
    error_message = "The trail uses the locked bucket and AWS Config its own bucket."
  }
  assert {
    condition     = output.audit_threat_reference_candidate.resources.threat_detection.ecr_scan_filter == "project-prod-ecr-*" && contains(output.audit_threat_reference_candidate.resources.threat_detection.inspector_resource_types, "LAMBDA") && output.audit_threat_reference_candidate.resources.threat_detection.guardduty_eks_audit_logs == "ENABLED"
    error_message = "Only repositories of this project are scanned, and functions are scanned too."
  }
  assert {
    condition     = contains(output.audit_threat_reference_candidate.blockers, "CONFIG_RECORDER_ROLE_PERMISSION_PENDING") && !contains(output.audit_threat_reference_candidate.blockers, "CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED")
    error_message = "The destination problem is solved; the role readback stays open."
  }
}

run "config_without_its_own_bucket_is_refused" {
  command = plan
  variables {
    audit_storage_reference = {
      schema_version       = 1
      status               = "BLOCKED"
      scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      activation_permitted = false
      audit = {
        bucket_name                   = "project-prod-s3-audit"
        bucket_arn                    = "arn:aws:s3:::project-prod-s3-audit"
        encryption                    = "kms"
        kms_key_arn                   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
        object_lock                   = { mode = "GOVERNANCE", days = 365 }
        s3_key_prefix                 = ""
        config_destination_compatible = false
        trail_arns                    = ["arn:aws:cloudtrail:ca-central-1:000000000000:trail/project-prod-audit-trail"]
        config_source_arns            = ["arn:aws:config:ca-central-1:000000000000:*"]
      }
    }
  }
  expect_failures = [var.audit_threat_design]
}

run "second_owner_of_the_account_is_refused" {
  command = plan
  variables {
    audit_threat_design = {
      cloudtrail = { name = "project-prod-audit-trail" }
      config     = { name = "project-prod-config", recorder_role_key = "config", include_global_resource_types = true }
      detection = {
        analyzer_name            = "project-prod-access-analyzer"
        approved_standard_arns   = ["arn:aws:securityhub:ca-central-1::standards/aws-foundational-security-best-practices/v/1.0.0"]
        guardduty_eks_audit_logs = true
      }
      account_ownership = { sole_owner = false, decision_id = "OD-ACCOUNT-01" }
    }
  }
  expect_failures = [var.audit_threat_design]
}
