# Second trail for data events. Management events stay with the audit_logging trail, so
# nothing is recorded or charged twice.
#
#   objects   read and write of the buckets that hold sensitive data, State or evidence
#   items     item access of the operations tables (approvals, operations)
#   secrets   covered by management events (GetSecretValue is a management event)
#   network   calls through the Secrets Manager endpoint, including the ones that the
#             endpoint policy denies. The documented selector fields of this provider
#             version have no error code, so a busy endpoint would record every call.
#
# logging_enabled stays false until the activation step: the bucket policy, the key
# policy, the Object Lock retention and one test delivery must be read back first.
#
# Evidence: CloudTrail User Guide "Logging data events", "Logging network activity
# events"; provider documentation hashicorp/aws 6.72.0 (advanced_event_selector).

locals {
  name = "${var.scope.project}-${var.scope.environment}-trail-data"
}

resource "aws_cloudtrail" "this" {
  name                          = local.name
  s3_bucket_name                = var.audit_bucket_name
  s3_key_prefix                 = "data"
  kms_key_id                    = var.kms_key_arn
  enable_logging                = var.logging_enabled
  enable_log_file_validation    = true
  is_multi_region_trail         = false
  include_global_service_events = false
  is_organization_trail         = false
  recursive_logging             = false

  advanced_event_selector {
    name = "Objects of sensitive buckets"
    field_selector {
      field  = "eventCategory"
      equals = ["Data"]
    }
    field_selector {
      field  = "resources.type"
      equals = ["AWS::S3::Object"]
    }
    field_selector {
      field       = "resources.ARN"
      starts_with = [for a in sort(tolist(var.sensitive_bucket_arns)) : "${a}/"]
    }
  }

  dynamic "advanced_event_selector" {
    for_each = length(var.operation_table_arns) == 0 ? [] : [sort(tolist(var.operation_table_arns))]
    content {
      name = "Items of the operations tables"
      field_selector {
        field  = "eventCategory"
        equals = ["Data"]
      }
      field_selector {
        field  = "resources.type"
        equals = ["AWS::DynamoDB::Table"]
      }
      field_selector {
        field  = "resources.ARN"
        equals = advanced_event_selector.value
      }
    }
  }

  dynamic "advanced_event_selector" {
    for_each = var.endpoint_activity_services
    content {
      name = "Calls through the endpoint: ${advanced_event_selector.value}"
      field_selector {
        field  = "eventCategory"
        equals = ["NetworkActivity"]
      }
      field_selector {
        field  = "eventSource"
        equals = ["${advanced_event_selector.value}.amazonaws.com"]
      }
    }
  }

  tags = { Name = local.name, service = "trail" }
}
