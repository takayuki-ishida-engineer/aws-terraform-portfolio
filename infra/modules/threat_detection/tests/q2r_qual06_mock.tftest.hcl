mock_provider "aws" {}

variables {
  scope = { "project" : "fixture", "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
}

run "synthetic_selected_services" {
  command = plan
  variables {
    configuration = {
      "analyzer_name" : "fixture-dev-access-analyzer",
      "approved_standard_arns" : [],
      "service_modes" : {
        "securityhub_cspm" : "create",
        "securityhub_unified" : "disabled",
        "guardduty" : "create",
        "inspector" : "disabled",
        "access_analyzer" : "create",
        "macie" : "disabled"
      }
    }
  }
  assert {
    condition     = length(aws_securityhub_account.this) == 1 && !aws_securityhub_account.this["candidate"].enable_default_standards && length(aws_securityhub_account_v2.unified) == 0 && length(aws_securityhub_standards_subscription.selected) == 0 && length(aws_guardduty_detector.this) == 1 && length(aws_accessanalyzer_analyzer.this) == 1 && length(aws_accessanalyzer_analyzer.unused) == 1 && length(aws_macie2_account.strict) == 0
    error_message = "CSPM, Unified Security Hub and Macie must be selected independently."
  }
}

run "existing_guardduty_does_not_create" {
  command = plan
  variables {
    configuration = {
      "analyzer_name" : "fixture-dev-access-analyzer",
      "approved_standard_arns" : [],
      "service_modes" : {
        "securityhub_cspm" : "disabled",
        "securityhub_unified" : "disabled",
        "guardduty" : "existing",
        "inspector" : "disabled",
        "access_analyzer" : "disabled",
        "macie" : "disabled"
      },
      "existing_refs" : {
        "guardduty" : "fixture-existing-guardduty"
      }
    }
  }
  assert {
    condition     = length(aws_guardduty_detector.this) == 0 && output.guardduty_detector_id == null
    error_message = "An existing detector must not be created or claim a Terraform-owned ID."
  }
}

run "reject_existing_without_reference" {
  command = plan
  variables {
    configuration = {
      "analyzer_name" : "fixture-dev-access-analyzer",
      "approved_standard_arns" : [],
      "service_modes" : {
        "securityhub_cspm" : "disabled",
        "securityhub_unified" : "disabled",
        "guardduty" : "existing",
        "inspector" : "disabled",
        "access_analyzer" : "disabled",
        "macie" : "disabled"
      }
    }
  }
  expect_failures = [var.configuration]
}

run "reject_unreviewed_standard" {
  command = plan
  variables {
    configuration = {
      "analyzer_name" : "fixture-dev-access-analyzer",
      "approved_standard_arns" : [
        "arn:aws:securityhub:ca-central-1::standards/fixture/v/1.0.0"
      ],
      "service_modes" : {
        "securityhub_cspm" : "disabled",
        "securityhub_unified" : "disabled",
        "guardduty" : "disabled",
        "inspector" : "disabled",
        "access_analyzer" : "disabled",
        "macie" : "disabled"
      }
    }
  }
  expect_failures = [var.configuration]
}

run "unified_and_strict_macie_are_explicit" {
  command = plan
  variables {
    configuration = {
      analyzer_name          = "fixture-dev-access-analyzer"
      approved_standard_arns = []
      macie_enabled          = true
      securityhub_unified    = true
      service_modes = {
        securityhub_cspm    = "disabled"
        securityhub_unified = "create"
        guardduty           = "disabled"
        inspector           = "create"
        access_analyzer     = "disabled"
        macie               = "create"
      }
    }
  }
  assert {
    condition = (
      length(aws_securityhub_account.this) == 0 &&
      length(aws_securityhub_account_v2.unified) == 1 &&
      toset(aws_inspector2_enabler.this["candidate"].account_ids) == toset(["000000000000"]) &&
      aws_macie2_account.strict["candidate"].status == "ENABLED"
    )
    error_message = "Unified and explicit strict Macie must not select CSPM."
  }
}
