mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "dev"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "baseline_managed_keys" {
  command = plan

  variables {
    configuration = { kms_mode = "aws_managed" }
  }

  assert {
    condition     = length(aws_kms_key.domain) == 0 && length(aws_kms_alias.domain) == 0 && output.key_ref == null
    error_message = "Baseline AWS-managed mode cannot create customer keys."
  }
}

run "six_customer_keys_and_aliases" {
  command = plan

  variables {
    configuration = {
      kms_mode = "customer_managed"
      policies_by_domain = { for domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
        domain => jsonencode({
          Version = "2012-10-17"
          Statement = [{
            Effect    = "Allow"
            Action    = "kms:DescribeKey"
            Principal = { AWS = "arn:aws:iam::000000000000:role/synthetic" }
            Resource  = "*"
          }]
        })
      }
    }
  }

  assert {
    condition     = length(aws_kms_key.domain) == 6 && length(aws_kms_alias.domain) == 6 && length(output.key_ref.keys) == 6
    error_message = "Each strict domain must have its own key and alias."
  }

  assert {
    condition = alltrue([
      for domain, key in aws_kms_key.domain :
      key.enable_key_rotation && key.deletion_window_in_days == 30 &&
      key.tags["Name"] == "project-dev-kms-${domain}" &&
      aws_kms_alias.domain[domain].name == "alias/project-dev-kms-${domain}"
    ])
    error_message = "Fixed rotation, retention, tags and alias naming must hold."
  }
}

run "missing_domain_refused" {
  command = plan

  variables {
    configuration = { kms_mode = "customer_managed", policies_by_domain = { logs = "{}" } }
  }

  expect_failures = [var.configuration]
}

run "unknown_mode_refused" {
  command = plan

  variables {
    configuration = { kms_mode = "unknown" }
  }

  expect_failures = [var.configuration]
}
