mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
}

run "disabled_inventory" {
  command = plan
  assert {
    condition     = length(aws_securityhub_account.this) == 0 && length(aws_securityhub_standards_subscription.selected) == 0 && length(aws_guardduty_detector.this) == 0 && length(aws_inspector2_enabler.this) == 0 && length(aws_accessanalyzer_analyzer.this) == 0 && length(aws_accessanalyzer_analyzer.unused) == 0 && length(aws_macie2_account.strict) == 0 && length(aws_securityhub_account_v2.unified) == 0
    error_message = "Unexpected draft resource inventory or contract."
  }
}
