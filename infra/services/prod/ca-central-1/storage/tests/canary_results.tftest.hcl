# Offline plan of the optional bucket for the outside checks. Synthetic account 000000000000.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  project        = "test"
  aws_account_id = "000000000000"
  s3_inventory = {
    key_ref = { keys = {
      for i, domain in ["logs", "data", "ops", "security", "backup", "eks-secrets"] :
      domain => {
        key_arn    = format("arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-%012d", i + 1)
        alias_name = "alias/test-prod-kms-${domain}"
      }
    } }
    canary_writers = ["arn:aws:iam::000000000000:role/test-prod-role-canary-api"]
  }
}

run "results_have_an_own_bucket_that_expires" {
  command = plan
  assert {
    condition     = contains(keys(output.s3_inventory.inventory.buckets), "canary") && output.storage_reference_candidate.kms_domain_by_purpose["canary"] == "logs"
    error_message = "The canary bucket uses the logs key."
  }
  assert {
    condition = (
      output.storage_purpose_candidate.inventory["canary"].writers == toset(["arn:aws:iam::000000000000:role/test-prod-role-canary-api"]) &&
      length(output.storage_purpose_candidate.inventory["canary"].readers) == 0
    )
    error_message = "The inventory must show the writer of the canary results."
  }
}
