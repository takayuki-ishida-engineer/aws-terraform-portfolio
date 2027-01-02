# Offline plan of the log destinations and the evidence bucket with synthetic values and a mock provider.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  expected_scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-prod"
  buckets = {
    network-logs = {
      kms_key_arn     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      protect_objects = true
      service_writers = [
        { service = "log_delivery", prefix = "vpc", source_arns = ["arn:aws:logs:ca-central-1:000000000000:*"] },
        { service = "log_delivery", prefix = "cloudfront", source_arns = ["arn:aws:logs:us-east-1:000000000000:delivery-source:*"] },
      ]
    }
    lb-logs = {
      encryption      = "s3"
      protect_objects = true
      service_writers = [{ service = "elb", prefix = "alb", source_arns = ["arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/app/*"] }]
    }
    evidence = {
      kms_key_arn        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
      protect_objects    = true
      conditional_writes = true
      object_lock        = { mode = "GOVERNANCE", days = 365 }
      writers            = ["arn:aws:iam::000000000000:role/test-prod-role-sec-evidence"]
    }
  }
}

run "each_service_writes_only_its_prefix" {
  command = plan
  assert {
    condition     = join(",", [for s in data.aws_iam_policy_document.this["network-logs"].statement : s.sid if s.effect == "Allow"]) == "AllowLogDeliveryCheck0,AllowLogDeliveryCheck1,AllowLogDelivery0,AllowLogDelivery1"
    error_message = "Both log delivery sources need a bucket check and a write statement."
  }
  assert {
    condition     = one([for s in data.aws_iam_policy_document.this["lb-logs"].statement : one(s.resources) if s.sid == "AllowLoadBalancerLogs0"]) == "arn:aws:s3:::test-prod-s3-lb-logs/alb/AWSLogs/000000000000/*"
    error_message = "Load balancers write below the prefix and the account only."
  }
}

run "audit_readers_see_the_records_of_this_account_only" {
  command = plan
  variables {
    buckets = {
      audit = {
        kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
        readers     = ["arn:aws:iam::000000000000:role/test-prod-role-investigator"]
      }
      app-data = {
        kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
        readers     = ["arn:aws:iam::000000000000:role/test-prod-role-app"]
      }
    }
  }
  assert {
    condition = one([for s in data.aws_iam_policy_document.this["audit"].statement : join(",", concat(sort(s.actions), sort(s.resources))) if s.sid == "AllowNamedReaders"]) == join(",", [
      "s3:GetObject", "s3:GetObjectVersion", "arn:aws:s3:::test-prod-s3-audit/AWSLogs/000000000000/*",
    ])
    error_message = "A reader of the audit bucket reads the records of this account only."
  }
  assert {
    condition = one([for s in data.aws_iam_policy_document.this["audit"].statement : join(",", concat(sort(s.actions), sort(s.resources), [one(s.condition).variable], one(s.condition).values)) if s.sid == "AllowNamedReadersList"]) == join(",", [
      "s3:ListBucket", "arn:aws:s3:::test-prod-s3-audit", "s3:prefix", "AWSLogs/000000000000/*",
    ])
    error_message = "A reader of the audit bucket lists the records of this account only."
  }
  assert {
    condition = one([for s in data.aws_iam_policy_document.this["app-data"].statement : join(",", concat(sort(s.actions), sort(s.resources))) if startswith(s.sid, "AllowNamedReaders")]) == join(",", [
      "s3:GetObject", "s3:GetObjectVersion", "s3:ListBucket", "arn:aws:s3:::test-prod-s3-app-data", "arn:aws:s3:::test-prod-s3-app-data/*",
    ])
    error_message = "Readers of the other buckets keep one statement."
  }
}

run "nobody_removes_or_replaces_records" {
  command = plan
  assert {
    condition     = alltrue([for k in ["network-logs", "lb-logs", "evidence"] : contains([for s in data.aws_iam_policy_document.this[k].statement : s.sid if s.effect == "Deny"], "DenyObjectRemoval")])
    error_message = "Log and evidence objects must not be removable."
  }
  assert {
    condition     = contains([for s in data.aws_iam_policy_document.this["evidence"].statement : s.sid], "DenyOverwrite") && !contains([for s in data.aws_iam_policy_document.this["network-logs"].statement : s.sid], "DenyOverwrite")
    error_message = "Only the own evidence writer can send the conditional header; vended log services cannot."
  }
}

run "load_balancer_logs_on_a_kms_bucket_are_refused" {
  command = plan
  variables {
    buckets = { lb-logs = {
      kms_key_arn     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      service_writers = [{ service = "elb", prefix = "alb", source_arns = ["arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/app/*"] }]
    } }
  }
  expect_failures = [var.buckets]
}

run "log_delivery_from_another_account_is_refused" {
  command = plan
  variables {
    buckets = { network-logs = {
      kms_key_arn     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      service_writers = [{ service = "log_delivery", prefix = "vpc", source_arns = ["arn:aws:logs:ca-central-1:111111111111:*"] }]
    } }
  }
  expect_failures = [var.buckets]
}

run "log_delivery_without_prefix_is_refused" {
  command = plan
  variables {
    buckets = { network-logs = {
      kms_key_arn     = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      service_writers = [{ service = "log_delivery", source_arns = ["arn:aws:logs:ca-central-1:000000000000:*"] }]
    } }
  }
  expect_failures = [var.buckets]
}
