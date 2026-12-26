# Offline plan of the responder profile with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  name_prefix          = "project-prod-access"
  project_tag          = "project"
  instance_arn         = "arn:aws:sso:::instance/ssoins-0123456789abcdef"
  target_region        = "ca-central-1"
  evidence_bucket_arns = ["arn:aws:s3:::project-prod-s3-evidence"]
  evidence_key_arns    = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"]
  response = {
    table_arn              = "arn:aws:dynamodb:ca-central-1:000000000000:table/project-prod-ddb-response"
    action_queue_arn       = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response-actions"
    intake_queue_arn       = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response"
    dead_letter_queue_arns = ["arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response-dlq"]
    key_arn                = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    operation_workflow_arn = "arn:aws:states:ca-central-1:000000000000:stateMachine:project-prod-sfn-operations"
  }
}

run "approval_only_under_the_own_user_id" {
  command = plan
  assert {
    condition = one([for s in jsondecode(aws_ssoadmin_permission_set_inline_policy.responder["this"].inline_policy).Statement : s.Condition["ForAllValues:StringEquals"]["dynamodb:LeadingKeys"][0]
    if s.Sid == "ApproveOnlyAsMyself"]) == "APPROVER#$${aws:userid}"
    error_message = "The approval key must be bound to the session of the person."
  }
  assert {
    condition     = aws_ssoadmin_permission_set.responder["this"].session_duration == "PT1H" && length(jsondecode(aws_ssoadmin_permission_set_inline_policy.responder["this"].inline_policy).Statement) == 9
    error_message = "The responder session is short and has the reviewed nine statements."
  }
}

run "only_the_operation_workflow_can_be_started" {
  command = plan
  assert {
    condition = [for s in jsondecode(aws_ssoadmin_permission_set_inline_policy.responder["this"].inline_policy).Statement : s.Resource if s.Sid == "StartAndReadOperations"][0] == [
      "arn:aws:states:ca-central-1:000000000000:stateMachine:project-prod-sfn-operations", "arn:aws:states:ca-central-1:000000000000:execution:project-prod-sfn-operations:*"
    ]
    error_message = "Responders start and read this one workflow."
  }
}

run "no_response_no_profile" {
  command = plan
  variables {
    response = null
  }
  assert {
    condition     = length(aws_ssoadmin_permission_set.responder) == 0 && length(aws_ssoadmin_permission_set_inline_policy.responder) == 0
    error_message = "Without the threat response there is nothing to approve."
  }
}

run "other_table_is_refused" {
  command = plan
  variables {
    response = {
      table_arn              = "arn:aws:dynamodb:ca-central-1:000000000000:table/project-prod-app"
      action_queue_arn       = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response-actions"
      intake_queue_arn       = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-response"
      dead_letter_queue_arns = []
      key_arn                = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    }
  }
  expect_failures = [var.response]
}
