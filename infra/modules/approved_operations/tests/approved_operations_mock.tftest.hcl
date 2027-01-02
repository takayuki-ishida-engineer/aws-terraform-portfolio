# Offline plan of the approved operations with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/approved-operations.zip", s3_object_version = "synthetic-v1" }
  evidence_bucket_name = "project-prod-s3-evidence"
  export_bucket_name   = "project-prod-s3-ops-exports"
  request_table_arn    = "arn:aws:dynamodb:ca-central-1:000000000000:table/project-prod-ddb-response"
  approver_role_ids    = ["AROAEXAMPLERESPONDER"]
  event_bus_name       = "project-prod-eventbus-ops"
  analyzer_arn         = "arn:aws:access-analyzer:ca-central-1:000000000000:analyzer/project-prod-unused"
  keys = {
    operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  }
  targets = {
    functions = ["project-prod-lambda-api"]
    redrive_queues = {
      orders = {
        source_arn      = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-orders"
        dead_letter_arn = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-orders-dlq"
        key_arn         = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
      }
    }
    database = {
      identifier        = "project-prod-aurora"
      subnet_group      = "project-prod-database"
      security_group_id = "sg-0123456789abcdef0"
      engine            = "aurora-postgresql"
      instance_class    = "db.r7g.large"
      key_arn           = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
    }
  }
}

run "nothing_runs_before_activation" {
  command = plan
  assert {
    condition     = aws_cloudwatch_event_rule.forward.state == "DISABLED" && aws_cloudwatch_event_rule.intake.state == "DISABLED" && alltrue([for s in output.configured.schedule_states : s == "DISABLED"])
    error_message = "Rules and schedules stay off until the activation step."
  }
  assert {
    condition = (
      alltrue([for s in aws_scheduler_schedule.this : s.group_name == "project-prod-schedule-ops"]) &&
      jsondecode(aws_iam_role.service["ops-schedule"].assume_role_policy).Statement[0].Condition.ArnLike["aws:SourceArn"] == "arn:aws:scheduler:ca-central-1:000000000000:schedule-group/project-prod-schedule-ops"
    )
    error_message = "The role of the scheduler trusts exactly the group of these schedules."
  }
  assert {
    condition     = join(",", output.configured.missing_decision) == "EXPOSURE-CLOSURE"
    error_message = "The missing Owner decision must stay visible."
  }
}

run "documents_pin_what_people_must_not_choose" {
  command = plan
  assert {
    condition = alltrue([for name, value in {
      SubnetGroup = "project-prod-database", SecurityGroupId = "sg-0123456789abcdef0", Engine = "aurora-postgresql", InstanceClass = "db.r7g.large"
    } : one(jsondecode(output.documents["RB-13"]).parameters[name].allowedValues) == value && jsondecode(output.documents["RB-13"]).parameters[name].default == value])
    error_message = "Network, engine and size of a restored database come from Terraform."
  }
  assert {
    condition     = jsondecode(output.documents["EVENT-REPLAY"]).parameters.RuleArn.default == "arn:aws:events:ca-central-1:000000000000:rule/project-prod-eventbus-ops/project-prod-rule-ops-intake"
    error_message = "A replay reaches the recording rule only."
  }
  assert {
    condition     = length(distinct([for text in values(output.documents) : jsondecode(text).assumeRole])) == 4
    error_message = "Every document needs its own role."
  }
}

run "one_role_per_step" {
  command = plan
  assert {
    condition     = alltrue([for name, p in output.role_policies : length(jsondecode(p.policy).Statement) == length(jsondecode(p.boundary).Statement) - (contains(["ops-claim", "ops-policy", "ops-redrive", "ops-verify"], name) ? 1 : 0)])
    error_message = "The boundary of a role is its own list, plus the log group of a function."
  }
  assert {
    condition     = length(output.role_policies) == 15
    error_message = "Four functions, four workflows, three service roles and four documents have separate roles."
  }
  assert {
    condition = alltrue([for document in values(output.role_policies["ops-claim"]) : length([
      for s in jsondecode(document).Statement : s if try(
        s.Sid == "DeployedPolicyKey" && join(",", s.Action) == "kms:Decrypt" && s.Resource == var.keys.operations &&
        s.Condition.ArnLike["kms:EncryptionContext:aws:appconfig:deployment:arn"] == "arn:aws:appconfig:ca-central-1:000000000000:application/*/environment/*/deployment/*", false
      )
    ]) == 1]) && contains(output.direct_key_role_arns, "arn:aws:iam::000000000000:role/project-prod-role-sec-ops-claim")
    error_message = "The claim function decrypts the deployed policy and nothing else with its own call, and the key owner learns its role."
  }
}

run "definitions_name_the_functions_of_this_module" {
  command = plan
  assert {
    condition     = jsondecode(output.definitions["operations"]).States.Claim.Parameters.FunctionName == "project-prod-lambda-ops-claim" && jsondecode(output.definitions["signal-intake"]).States.Record.Parameters.TableName == "ops-findings"
    error_message = "The templates must be filled with the names of this scope."
  }
}

run "without_a_database_there_is_no_restore" {
  command = plan
  variables {
    targets = {}
  }
  assert {
    condition     = !contains(keys(output.documents), "RB-13") && length(output.configured.allowed_targets["RB-07"]) == 0
    error_message = "A runbook without a target must not exist or must refuse every target."
  }
}

run "response_functions_are_no_target" {
  command = plan
  variables {
    targets = { functions = ["project-prod-lambda-response-contain"] }
  }
  expect_failures = [var.targets]
}

run "decision_needs_its_id" {
  command = plan
  variables {
    decisions = { "D-10" = "approved" }
  }
  expect_failures = [var.decisions]
}

run "foreign_table_is_refused" {
  command = plan
  variables {
    request_table_arn = "arn:aws:dynamodb:ca-central-1:000000000000:table/other"
  }
  expect_failures = [var.request_table_arn]
}

run "null_omits_origin_reads" {
  command = plan
  assert {
    condition     = alltrue([for p in values(output.role_policies) : !strcontains(p.policy, "-ddb-origin-") && !strcontains(p.boundary, "-ddb-origin-")])
    error_message = "The default grants no access to origin tables."
  }
}

run "origin_reads_are_isolated" {
  command = plan
  variables {
    origin_target = "origin.invalid"
  }
  assert {
    condition = alltrue([for role, p in output.role_policies :
      alltrue([for doc in [p.policy, p.boundary] :
        length([for s in jsondecode(doc).Statement : s if strcontains(jsonencode(s.Resource), "-ddb-origin-")]) == (role == "ops-verify" ? 2 : 0) &&
        alltrue([for s in jsondecode(doc).Statement :
          s.Effect == "Allow" && join(",", s.Action) == "dynamodb:GetItem" && s.Condition.Null["dynamodb:LeadingKeys"] == "false"
          if strcontains(jsonencode(s.Resource), "-ddb-origin-")
        ])
      ])
    ])
    error_message = "Only ops-verify can read the two tables with explicit keys."
  }
}

run "invalid_origin_domain_is_refused" {
  command = plan
  variables {
    origin_target = "*.invalid"
  }
  expect_failures = [var.origin_target]
}
