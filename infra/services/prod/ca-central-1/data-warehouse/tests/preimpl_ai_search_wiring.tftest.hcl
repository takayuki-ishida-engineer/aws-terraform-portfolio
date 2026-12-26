# Pre-implementation native test candidate (not run): the AI search collection stays
# inert under the M2a rule and is separate from the A4 data search domain.
mock_provider "aws" {}

variables {
  scope = {
    project     = "project"
    environment = "prod"
    partition   = "aws"
    account_id  = "000000000000"
    region      = "ca-central-1"
  }
}

run "inert_by_default" {
  command = plan
  assert {
    condition     = length(output.ai_search_collection_candidate) == 0
    error_message = "Nothing may be created while ai_search_collection is null."
  }
}

run "configuration_refused" {
  command = plan
  variables {
    ai_search_collection = {
      kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000006"
      network = {
        vpc_id                             = "vpc-0123456789abcdef0"
        subnet_ids                         = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
        approved_source_security_group_ids = { "eks-node" = "sg-0123456789abcdef0" }
      }
      writer_principal_arns = ["arn:aws:iam::000000000000:role/project-prod-role-embedding"]
    }
  }
  expect_failures = [var.ai_search_collection]
}
