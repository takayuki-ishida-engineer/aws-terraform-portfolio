# gate audit-threat-boundary.tf var.audit_threat_design == null
# gate infra/stacks/security/main.tf.json var.prepared_configuration == null
# gate infra/modules/audit_logging/main.tf.json var.prepared_configuration == null
# Only service readback metadata is simulated. No external role, account or authorization is real.
mock_provider "aws" {}

variables {
  scope             = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope = { project = "project", account_id = "111111111111" }
  operator_inputs = { service_modes = {
    cloudtrail = "create", config = "create", securityhub_cspm = "disabled", securityhub_unified = "disabled", guardduty = "disabled",
    inspector  = "disabled", access_analyzer = "disabled", macie = "disabled", security_lake = "disabled"
  } }
  audit_threat_design = {
    cloudtrail        = { name = "project-prod-audit-trail", insights = true }
    config            = { name = "project-prod-config", recorder_role_key = "config", include_global_resource_types = true }
    account_ownership = { sole_owner = true, decision_id = "OD-ACCOUNT-01" }
  }
  audit_storage_reference = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    activation_permitted = false
    audit = {
      bucket_name                   = "project-prod-s3-audit"
      bucket_arn                    = "arn:aws:s3:::project-prod-s3-audit"
      encryption                    = "kms"
      kms_key_arn                   = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      object_lock                   = { mode = "GOVERNANCE", days = 365 }
      s3_key_prefix                 = ""
      config_destination_compatible = false
      trail_arns                    = ["arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail", "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-trail-data"]
      config_source_arns            = []
    }
    config_delivery = {
      bucket_name = "project-prod-s3-config-delivery"
      bucket_arn  = "arn:aws:s3:::project-prod-s3-config-delivery"
      kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
    }
  }
  audit_key_reference = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    activation_permitted = false
    logs = {
      key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
      alias_name         = "alias/project-prod-kms-logs"
      trail_arns         = ["arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail", "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-trail-data"]
      config_source_arns = ["arn:aws:config:ca-central-1:111111111111:*"]
    }
  }
  security_identity_reference = {
    roles                   = { config = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig" }
    permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }
}

run "no_default_recording" {
  command = plan
  assert {
    condition     = !output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.logging_enabled && !output.audit_threat_reference_candidate.resources.audit_logging.config.recording_enabled && length(aws_scheduler_schedule.audit_watch) == 0 && length(aws_sfn_state_machine.audit_watch) == 0 && length(aws_cloudwatch_metric_alarm.audit_watch) == 0
    error_message = "Creation never requests recording or monitoring on its own."
  }
}

run "only_the_account_trail" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  assert {
    condition     = output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.logging_enabled == var.audit_recording.cloudtrail && output.audit_threat_reference_candidate.resources.audit_logging.config.recording_enabled == var.audit_recording.config && !output.audit_threat_reference_candidate.activation_permitted
    error_message = "Only the requested recorders change and the result grants no activation."
  }
  assert {
    condition     = toset(keys(aws_scheduler_schedule.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_sfn_state_machine.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_cloudwatch_metric_alarm.audit_watch)) == var.audit_recording.approval.services && alltrue([for alarm in aws_cloudwatch_metric_alarm.audit_watch : alarm.treat_missing_data == "breaching" && alarm.metric_name == "ExecutionsSucceeded" && toset(alarm.alarm_actions) == var.audit_recording.approval.notification_topics])
    error_message = "Each selected service needs a separate polling path and an alarm for missing success."
  }
  assert {
    condition     = jsondecode(aws_sfn_state_machine.audit_watch["cloudtrail"].definition).States.Trail.Parameters.Name == var.audit_recording.approval.trail.arn && jsondecode(aws_sfn_state_machine.audit_watch["cloudtrail"].definition).States.Check.Default == "Unhealthy"
    error_message = "Poll the approved account trail only and refuse unknown status."
  }
}

run "only_the_recorder" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  assert {
    condition     = output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.logging_enabled == var.audit_recording.cloudtrail && output.audit_threat_reference_candidate.resources.audit_logging.config.recording_enabled == var.audit_recording.config && !output.audit_threat_reference_candidate.activation_permitted
    error_message = "Only the requested recorders change and the result grants no activation."
  }
  assert {
    condition     = toset(keys(aws_scheduler_schedule.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_sfn_state_machine.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_cloudwatch_metric_alarm.audit_watch)) == var.audit_recording.approval.services && alltrue([for alarm in aws_cloudwatch_metric_alarm.audit_watch : alarm.treat_missing_data == "breaching" && alarm.metric_name == "ExecutionsSucceeded" && toset(alarm.alarm_actions) == var.audit_recording.approval.notification_topics])
    error_message = "Each selected service needs a separate polling path and an alarm for missing success."
  }
  assert {
    condition     = one(jsondecode(aws_sfn_state_machine.audit_watch["config"].definition).States.Recorder.Parameters.ConfigurationRecorderNames) == var.audit_recording.approval.recorder.name && one(jsondecode(aws_sfn_state_machine.audit_watch["config"].definition).States.Delivery.Parameters.DeliveryChannelNames) == var.audit_recording.approval.recorder.name
    error_message = "Poll both Config recording and delivery for the intended channel."
  }
}

run "both_scoped_recorders" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail", "config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  assert {
    condition     = output.audit_threat_reference_candidate.resources.audit_logging.cloudtrail.logging_enabled == var.audit_recording.cloudtrail && output.audit_threat_reference_candidate.resources.audit_logging.config.recording_enabled == var.audit_recording.config && !output.audit_threat_reference_candidate.activation_permitted
    error_message = "Only the requested recorders change and the result grants no activation."
  }
  assert {
    condition     = toset(keys(aws_scheduler_schedule.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_sfn_state_machine.audit_watch)) == var.audit_recording.approval.services && toset(keys(aws_cloudwatch_metric_alarm.audit_watch)) == var.audit_recording.approval.services && alltrue([for alarm in aws_cloudwatch_metric_alarm.audit_watch : alarm.treat_missing_data == "breaching" && alarm.metric_name == "ExecutionsSucceeded" && toset(alarm.alarm_actions) == var.audit_recording.approval.notification_topics])
    error_message = "Each selected service needs a separate polling path and an alarm for missing success."
  }
  assert {
    condition     = jsondecode(aws_sfn_state_machine.audit_watch["cloudtrail"].definition).States.Trail.Parameters.Name == var.audit_recording.approval.trail.arn && jsondecode(aws_sfn_state_machine.audit_watch["cloudtrail"].definition).States.Check.Default == "Unhealthy"
    error_message = "Poll the approved account trail only and refuse unknown status."
  }
  assert {
    condition     = one(jsondecode(aws_sfn_state_machine.audit_watch["config"].definition).States.Recorder.Parameters.ConfigurationRecorderNames) == var.audit_recording.approval.recorder.name && one(jsondecode(aws_sfn_state_machine.audit_watch["config"].definition).States.Delivery.Parameters.DeliveryChannelNames) == var.audit_recording.approval.recorder.name
    error_message = "Poll both Config recording and delivery for the intended channel."
  }
}

run "expired_decision_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2000-01-01T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "other_scope_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "us-east-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "owner_mismatch_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-02"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "other_key_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "changed_recorder_role_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/OtherConfigRole"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "replacement_bucket_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-audit"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "retention_mismatch_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 1
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "unapproved_insights_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = false
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "no_cost_approval_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = false
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "incomplete_evidence_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = ""
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "wrong_probe_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "unapproved_recorder_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = true
      config     = false
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["cloudtrail", "config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-escalation"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          cloudtrail = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-cloudtrail-invoke"
          }
        }
        trail = {
          arn            = "arn:aws:cloudtrail:ca-central-1:111111111111:trail/project-prod-audit-trail"
          bucket_arn     = "arn:aws:s3:::project-prod-s3-audit"
          retention_days = 365
          retention_mode = "GOVERNANCE"
          insights       = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}

run "unconfirmed_topic_is_refused" {
  command = plan
  variables {
    audit_recording = {
      cloudtrail = false
      config     = true
      approval = {
        scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
        services               = ["config"]
        decision_id            = "OD-RECORDING-01"
        ownership_decision_id  = "OD-ACCOUNT-01"
        expires_at             = "2099-12-31T23:59:59Z"
        cost_approved          = true
        access_review_sha256   = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        delivery_review_sha256 = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        monitor_review_sha256  = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        ops_key_arn            = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
        notification_topics    = ["arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security", "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-security-other"]
        boundary_arn           = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
        logs_key_arn           = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001"
        monitor_roles = {
          config = {
            watch  = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-watch"
            invoke = "arn:aws:iam::111111111111:role/project-prod-role-audit-config-invoke"
          }
        }
        recorder = {
          name                 = "project-prod-config"
          role_arn             = "arn:aws:iam::111111111111:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig"
          bucket_arn           = "arn:aws:s3:::project-prod-s3-config-delivery"
          retention_days       = 180
          include_global_types = true
        }
      }
    }
  }
  expect_failures = [var.audit_recording]
}
