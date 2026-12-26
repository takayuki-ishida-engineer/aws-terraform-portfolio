# gate purpose_candidates.tf length(var.new_purposes) == 0
# gate purpose_candidates.tf var.registry_key_ref == null
# Offline plan behind the gates. The repository keeps them closed.
mock_provider "aws" {}

variables {
  project        = "project"
  aws_account_id = "000000000000"
  new_purposes   = ["flink", "spark"]
  registry_key_ref = {
    keys = {
      "logs"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }
      "data"        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }
      "ops"         = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }
      "security"    = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }
      "backup"      = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }
      "eks-secrets" = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" }
    }
  }
}

run "new_images_have_their_own_repositories_and_key" {
  command = plan
  assert {
    condition     = toset(keys(module.repositories.repositories)) == toset(["istio-pilot", "istio-proxy", "lbc"]) && join(",", keys(module.new_repositories)) == "application"
    error_message = "The three legacy repositories stay on their own, and no add-on image is approved yet."
  }
  assert {
    condition     = module.new_repositories["application"].repositories["flink"].name == "project-prod-ecr-flink" && length(local.repositories) == 5
    error_message = "Each new image has one repository with the name of its purpose."
  }
}

run "a_legacy_image_is_never_a_new_one" {
  command = plan
  variables {
    new_purposes = ["lbc"]
  }
  expect_failures = [var.new_purposes]
}
