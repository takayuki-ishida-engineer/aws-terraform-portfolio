# Threat response of one account and Region: intake, decision, approval, containment and
# release (design: docs/threat-response.md, code: ops/lambdas/threat_response).
#
#   event rules -> intake queue -> decide   (reads targets, issues one approval)
#                                   |
#                     action queue -> contain (changes one target, issues nothing)
#   schedule ----------------------> watch   (heartbeat, late answers, open notices)
#   event rules -> topic: a second path to people that needs none of the functions
#
# The functions run with three roles and exact boundaries (protected_functions). Automation is
# off until a person writes the control record "enforce" into the table; without the
# record every containment waits for an approval.
#
# Evidence: policy v33 R5 section 06B; DynamoDB Developer Guide "Using IAM policy
# conditions for fine-grained access control" (dynamodb:LeadingKeys) and "Using IAM with
# DynamoDB transactions" (a put inside a transaction needs PutItem); IAM condition keys
# iam:PolicyARN and iam:PermissionsBoundary; EC2 "Security group connection tracking";
# Network Firewall API StartFlowFlush and DescribeFlowOperation (a started flush is not a
# completed one; both support no resource in a policy, so the code names the one firewall);
# SSM runbook AWSSupport-ContainEC2Instance (model of
# the steps: standby first, saved groups, release with the saved state).

locals {
  prefix      = "${var.scope.project}-${var.scope.environment}"
  account     = var.scope.account_id
  region      = var.scope.region
  namespace   = "${local.prefix}/response"
  policy_path = "/response/"
  role_names  = { for f in keys(local.function) : f => "${local.prefix}-role-sec-${f}" }
  function    = { for f in ["decide", "contain", "watch"] : f => "${local.prefix}-lambda-response-${f}" }

  protected_role_arns = sort(concat(
    ["arn:aws:iam::${local.account}:role/${local.prefix}-role-sec-*"],
    [for name in var.targets.protected_role_names : "arn:aws:iam::${local.account}:role/${name}"],
  ))
  # The names are fixed, so the plan knows the ARNs and the policies before the resources exist.
  queue_arns = { for k, q in local.queues : k => "arn:aws:sqs:${local.region}:${local.account}:${local.prefix}-sqs-${q.name}" }
  topic_arns = { for k, name in local.topics : k => "arn:aws:sns:${local.region}:${local.account}:${local.prefix}-sns-${name}" }
  table_arn  = "arn:aws:dynamodb:${local.region}:${local.account}:table/${local.prefix}-ddb-response"
  values = {
    account             = local.account
    region              = local.region
    project             = var.scope.project
    prefix              = local.prefix
    namespace           = local.namespace
    policy_path         = local.policy_path
    vpc_id              = var.targets.vpc_id
    intake_queue        = local.queue_arns["intake"]
    action_queue        = local.queue_arns["actions"]
    topics              = [local.topic_arns["people"], local.topic_arns["escalation"]]
    table               = local.table_arn
    evidence_bucket     = var.evidence_bucket_name
    boundaries          = sort(tolist(var.targets.boundary_arns))
    protected_role_arns = local.protected_role_arns
  }
  statements = { for f in keys(local.function) : f => jsondecode(templatefile("${path.module}/policies/${f}.json.tftpl", merge(local.values, {
    keys = f == "contain" ? distinct([var.keys.operations, var.keys.evidence]) : [var.keys.operations]
  }))) }

  settings = {
    ACCOUNT             = local.account
    REGION              = local.region
    PROJECT             = var.scope.project
    ENVIRONMENT         = var.scope.environment
    TABLE               = aws_dynamodb_table.this.name
    TOPIC               = aws_sns_topic.this["people"].arn
    ESCALATION_TOPIC    = aws_sns_topic.this["escalation"].arn
    INTAKE_QUEUE        = aws_sqs_queue.this["intake"].url
    ACTION_QUEUE        = aws_sqs_queue.this["actions"].url
    EVIDENCE_BUCKET     = var.evidence_bucket_name
    ISOLATION_GROUP     = aws_security_group.isolation.id
    FIREWALL_ARN        = var.targets.firewall_arn == null ? "" : var.targets.firewall_arn
    POLICY_PATH         = local.policy_path
    METRIC_NAMESPACE    = local.namespace
    BOUNDARY_ARNS       = jsonencode(sort(tolist(var.targets.boundary_arns)))
    APPROVER_ROLE_IDS   = jsonencode(sort(tolist(var.approver_role_ids)))
    PROTECTED_USERS     = jsonencode(sort(tolist(var.targets.protected_user_names)))
    KNOWN_USERS         = jsonencode(sort(tolist(var.targets.known_user_names)))
    PROTECTED_ROLES     = jsonencode(sort(tolist(var.targets.protected_role_names)))
    PROTECTED_INSTANCES = jsonencode(sort(tolist(var.targets.protected_instance_ids)))
    SCHEDULED_INSTANCES = jsonencode(sort(tolist(var.targets.scheduled_instance_ids)))
    FRAMEWORK_NAMES     = jsonencode(local.names.user_agent_words)
    OWN_NAMES           = jsonencode(local.names.own_names)
    FORWARD_RULES       = jsonencode(sort(tolist(var.forwarded_rules)))
    RESPONSE_POLICY     = jsonencode(var.limits)
  }
  names = jsondecode(file("${path.module}/../../catalog/threat-names.json"))
}

# --- Records ----------------------------------------------------------------------------

resource "aws_dynamodb_table" "this" {
  name                        = "${local.prefix}-ddb-response"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "PK"
  range_key                   = "SK"
  deletion_protection_enabled = true

  attribute {
    name = "PK"
    type = "S"
  }
  attribute {
    name = "SK"
    type = "S"
  }
  # Only signals and hourly counters carry the attribute. Operations, approvals and results stay.
  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
  point_in_time_recovery {
    enabled = true
  }
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.keys.operations
  }
  tags = { Name = "${local.prefix}-ddb-response", service = "ddb" }

  lifecycle {
    prevent_destroy = true
  }
}

# --- Isolation group --------------------------------------------------------------------

# No rule in either direction. The name and the tag are fixed, because the executing role may use groups of the project only.
resource "aws_security_group" "isolation" {
  name                   = "${local.prefix}-sg-response-isolation"
  description            = "Isolated instances of an incident. This group never gets a rule."
  vpc_id                 = var.targets.vpc_id
  revoke_rules_on_delete = true
  tags                   = { Name = "${local.prefix}-sg-response-isolation", service = "sg" }
}

# --- Functions (roles and boundaries: protected_functions) --------------------------------

module "functions" {
  source      = "../protected_functions"
  scope       = var.scope
  artifact    = var.artifact
  log_key_arn = var.keys.logs
  functions = { for f, name in local.function : f => {
    name                 = name
    description          = "Threat response: ${f}."
    handler              = "${f == "decide" ? "intake" : f}.handler"
    statements           = jsonencode(local.statements[f])
    environment          = local.settings
    timeout              = f == "contain" ? 240 : 60
    reserved_concurrency = var.reserved_concurrency[f]
  } }
}

resource "aws_lambda_event_source_mapping" "this" {
  for_each                = { decide = "intake", contain = "actions" }
  event_source_arn        = aws_sqs_queue.this[each.value].arn
  function_name           = module.functions.function_arns[each.key]
  enabled                 = var.enabled
  batch_size              = each.key == "contain" ? 1 : 5
  function_response_types = each.key == "contain" ? null : ["ReportBatchItemFailures"]
  scaling_config {
    maximum_concurrency = 2
  }
  tags = { Name = local.function[each.key], service = "lambda" }
}

# --- Own schedule of the watch function -------------------------------------------------

resource "aws_cloudwatch_event_rule" "watch" {
  name                = "${local.prefix}-rule-sec-watch"
  description         = "Runs the watch function of the threat response."
  schedule_expression = "rate(5 minutes)"
  state               = var.enabled ? "ENABLED" : "DISABLED"
  tags                = { Name = "${local.prefix}-rule-sec-watch", service = "rule" }
}

resource "aws_cloudwatch_event_target" "watch" {
  rule      = aws_cloudwatch_event_rule.watch.name
  target_id = "watch"
  arn       = module.functions.function_arns["watch"]
}

resource "aws_lambda_permission" "watch" {
  statement_id   = "ScheduleOnly"
  action         = "lambda:InvokeFunction"
  function_name  = module.functions.function_names["watch"]
  principal      = "events.amazonaws.com"
  source_arn     = aws_cloudwatch_event_rule.watch.arn
  source_account = local.account
}
