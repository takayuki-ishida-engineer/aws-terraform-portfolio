# Offline plan of protected functions with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope       = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  artifact    = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/example.zip", s3_object_version = "synthetic-v1" }
  log_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  functions = {
    reader = {
      name        = "project-prod-lambda-example-reader"
      description = "Synthetic reader."
      handler     = "reader.handler"
      statements  = "[{\"Sid\":\"ReadOne\",\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\"],\"Resource\":\"arn:aws:s3:::project-prod-s3-example/*\"}]"
      environment = { REGION = "ca-central-1" }
    }
  }
}

run "boundary_is_the_own_list_plus_the_own_log" {
  command = plan
  assert {
    condition     = [for s in jsondecode(output.policies["reader"].boundary).Statement : s.Sid] == ["ReadOne", "OwnLog"] && [for s in jsondecode(output.policies["reader"].policy).Statement : s.Sid] == ["ReadOne"]
    error_message = "The boundary may contain nothing but the list of the function and its log group."
  }
  assert {
    condition     = output.role_arns["reader"] == "arn:aws:iam::000000000000:role/project-prod-role-sec-reader"
    error_message = "The role needs the protected name prefix."
  }
}

run "a_complete_service_is_refused" {
  command = plan
  variables {
    functions = {
      reader = {
        name        = "project-prod-lambda-example-reader"
        description = "Synthetic reader."
        handler     = "reader.handler"
        statements  = "[{\"Sid\":\"All\",\"Effect\":\"Allow\",\"Action\":[\"s3:*\"],\"Resource\":\"*\"}]"
        environment = {}
      }
    }
  }
  expect_failures = [var.functions]
}

run "foreign_function_name_is_refused" {
  command = plan
  variables {
    functions = {
      reader = {
        name        = "other-lambda-reader"
        description = "Synthetic reader."
        handler     = "reader.handler"
        statements  = "[{\"Sid\":\"ReadOne\",\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\"],\"Resource\":\"arn:aws:s3:::project-prod-s3-example/*\"}]"
        environment = {}
      }
    }
  }
  expect_failures = [var.functions]
}
