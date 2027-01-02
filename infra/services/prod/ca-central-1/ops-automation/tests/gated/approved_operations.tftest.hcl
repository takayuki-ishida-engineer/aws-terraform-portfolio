# gate approved-operations.tf var.approved_operations_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  approved_operations_design = {
    artifact          = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/approved-operations.zip", s3_object_version = "synthetic-v1" }
    approver_role_ids = ["AROAEXAMPLERESPONDER"]
    analyzer_name     = "project-prod-unused"
    keys = {
      operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
      evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
      logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    }
    targets = { functions = ["project-prod-lambda-api"] }
  }
}

run "operations_are_wired_and_switched_off" {
  command = plan
  assert {
    condition     = !output.approved_operations_candidate.operations.enabled && alltrue([for s in output.approved_operations_candidate.operations.schedule_states : s == "DISABLED"])
    error_message = "Signals, reports and exports must stay off."
  }
  assert {
    condition     = output.approved_operations_candidate.workflow_arn == "arn:aws:states:ca-central-1:000000000000:stateMachine:project-prod-sfn-operations" && length(output.approved_operations_candidate.direct_key_roles) == 5 && contains(output.approved_operations_candidate.direct_key_roles, "arn:aws:iam::000000000000:role/project-prod-role-sec-ops-claim")
    error_message = "The access root and the kms root need these references."
  }
  assert {
    condition     = join(",", output.approved_operations_candidate.operations.allowed_targets["RB-14"]) == "project-prod-lambda-api"
    error_message = "Only the named function can be rolled back."
  }
}

run "switching_on_here_is_refused" {
  command = plan
  variables {
    approved_operations_design = {
      artifact          = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/approved-operations.zip", s3_object_version = "synthetic-v1" }
      approver_role_ids = ["AROAEXAMPLERESPONDER"]
      analyzer_name     = "project-prod-unused"
      keys = {
        operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
        evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
        logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      }
      enabled = true
    }
  }
  expect_failures = [var.approved_operations_design]
}

run "origin_target_reaches_only_verify" {
  command = plan
  variables {
    approved_operations_design = {
      artifact          = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/approved-operations.zip", s3_object_version = "synthetic-v1" }
      approver_role_ids = ["AROAEXAMPLERESPONDER"]
      origin_target     = "origin.invalid"
      analyzer_name     = "project-prod-unused"
      keys = {
        operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
        evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
        logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
      }
      targets = { functions = ["project-prod-lambda-api"] }
    }
  }
  assert {
    condition = alltrue([for role, p in module.approved_operations["this"].role_policies :
      strcontains(p.policy, "head#origin.invalid") == (role == "ops-verify")
    ]) && !output.approved_operations_candidate.activation_permitted
    error_message = "Only the independent verifier receives the origin ledger target behind the closed gate."
  }
}
