# Scheduled log queries, daily and weekly report, impact of image vulnerabilities (code:
# ops/lambdas/operations_reports; queries: infra/catalog/log-queries.json).
#
#   schedules         -> log-queries   one reviewed query over one closed window (RB-01, RB-03)
#   06:30 UTC         -> ops-summary   open decisions, unclear results, times to detect and repair
#   Inspector finding -> image-impact  which released workload uses the digest
#
# All three only read and write records of the table ops-analysis. A signal goes to the
# operations bus and becomes one finding there. Nothing here changes a resource, and no
# GitHub credential exists.
#
# Cost factors: scanned log volume per query, two scans of small tables per day.
#
# Evidence: CloudWatch Logs User Guide "Analyzing log data with Logs Insights" (an encrypted
# log group needs kms:Decrypt of the caller); Service Authorization Reference for CloudWatch
# Logs (StartQuery also needs FilterLogEvents and DescribeLogGroups); Amazon Inspector User Guide "Amazon EventBridge
# event schema"; Lambda Developer Guide "Capturing records of asynchronous invocations".

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  base    = "${var.scope.region}:${var.scope.account_id}"
  queries = jsondecode(file("${path.module}/../../catalog/log-queries.json")).queries
  table   = "arn:aws:dynamodb:${local.base}:table/ops-analysis"
  bus     = "arn:aws:events:${local.base}:event-bus/${var.event_bus_name}"
  read_tables = {
    FINDINGS_TABLE   = "arn:aws:dynamodb:${local.base}:table/ops-findings"
    OPERATIONS_TABLE = "arn:aws:dynamodb:${local.base}:table/ops-operations"
    REQUEST_TABLE    = "arn:aws:dynamodb:${local.base}:table/${local.prefix}-ddb-response"
  }
  own_records = [
    { Sid = "OwnRecords", Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:PutItem"], Resource = [local.table], Condition = { "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = ["ANALYSIS#*"] }, Null = { "dynamodb:LeadingKeys" = "false" } } },
    { Sid = "KeysThroughServices", Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = [var.keys.operations], Condition = { StringEquals = { "kms:ViaService" = ["dynamodb.${var.scope.region}.amazonaws.com", "events.${var.scope.region}.amazonaws.com", "sns.${var.scope.region}.amazonaws.com", "sqs.${var.scope.region}.amazonaws.com"] } } },
  ]
  functions = {
    log-queries = {
      handler = "queries.handler"
      timeout = 420
      statements = [
        { Sid = "ReviewedGroups", Effect = "Allow", Action = ["logs:FilterLogEvents", "logs:StartQuery"], Resource = flatten([for arn in values(var.log_group_arns) : [arn, "${arn}:*"]]) },
        { Sid = "OwnQueries", Effect = "Allow", Action = ["logs:DescribeLogGroups", "logs:GetQueryResults", "logs:StopQuery"], Resource = ["*"] },
        { Sid = "EncryptedLogs", Effect = "Allow", Action = ["kms:Decrypt"], Resource = [var.keys.logs], Condition = { StringEquals = { "kms:ViaService" = "logs.${var.scope.region}.amazonaws.com" } } },
        { Sid = "Signals", Effect = "Allow", Action = ["events:PutEvents"], Resource = [local.bus], Condition = { StringEquals = { "events:source" = "${local.prefix}.analysis" } } },
      ]
      environment = { QUERIES_SHA256 = filesha256("${path.module}/../../catalog/log-queries.json"), LOG_GROUPS = jsonencode(var.log_group_arns), OPERATIONS_BUS = var.event_bus_name, PREFIX = local.prefix }
    }
    ops-summary = {
      handler = "report.handler"
      timeout = 300
      statements = [
        { Sid = "ReadRecords", Effect = "Allow", Action = ["dynamodb:Scan"], Resource = concat([local.table], sort(values(local.read_tables))) },
        { Sid = "RequestTableKey", Effect = "Allow", Action = ["kms:Decrypt"], Resource = [var.keys.response], Condition = { StringEquals = { "kms:ViaService" = "dynamodb.${var.scope.region}.amazonaws.com" } } },
        { Sid = "TellPeople", Effect = "Allow", Action = ["sns:Publish"], Resource = [var.topic_arn] },
      ]
      environment = merge({ for name, arn in local.read_tables : name => split("/", arn)[1] }, { TOPIC = var.topic_arn })
    }
    image-impact = {
      handler     = "impact.handler"
      timeout     = 60
      statements  = [{ Sid = "FailureQueue", Effect = "Allow", Action = ["sqs:SendMessage"], Resource = [var.failure_queue_arn] }]
      environment = { RELEASE_INDEX_SHA256 = var.release_index_sha256 }
    }
  }
  # Minutes after the window: late log events are still counted.
  schedules = merge(
    { for name, q in local.queries : name => { function = "log-queries", when = q.period_minutes == 60 ? "cron(5 * * * ? *)" : "cron(5/${q.period_minutes} * * * ? *)", field = "query", value = name } },
    {
      report-daily  = { function = "ops-summary", when = "cron(30 6 * * ? *)", field = "kind", value = "daily" }
      report-weekly = { function = "ops-summary", when = "cron(45 6 ? * MON *)", field = "kind", value = "weekly" }
    },
  )
}

module "functions" {
  source      = "../protected_functions"
  scope       = var.scope
  artifact    = var.artifact
  log_key_arn = var.keys.logs
  functions = { for duty, f in local.functions : duty => {
    name                 = "${local.prefix}-lambda-${duty}"
    description          = "Operations: ${replace(duty, "-", " ")}."
    handler              = f.handler
    statements           = jsonencode(concat(f.statements, local.own_records))
    environment          = merge({ ANALYSIS_TABLE = "ops-analysis" }, f.environment)
    timeout              = f.timeout
    reserved_concurrency = duty == "log-queries" ? length(local.queries) : 1
  } }
}

# --- Starts ---------------------------------------------------------------------------------

resource "aws_cloudwatch_event_rule" "schedule" {
  for_each            = local.schedules
  name                = "${local.prefix}-rule-ops-${each.key}"
  description         = "Starts ${each.value.function} for ${each.value.value}."
  schedule_expression = each.value.when
  state               = var.enabled ? "ENABLED" : "DISABLED"
  tags                = { Name = "${local.prefix}-rule-ops-${each.key}", service = "rule" }
}

resource "aws_cloudwatch_event_target" "schedule" {
  for_each  = local.schedules
  rule      = aws_cloudwatch_event_rule.schedule[each.key].name
  target_id = each.key
  arn       = module.functions.function_arns[each.value.function]
  input_transformer {
    input_paths    = { time = "$.time" }
    input_template = "{\"${each.value.field}\": \"${each.value.value}\", \"scheduled_at\": <time>}"
  }
}

resource "aws_cloudwatch_event_rule" "image" {
  name        = "${local.prefix}-rule-ops-image-impact"
  description = "Inspector findings about container images."
  state       = var.enabled ? "ENABLED" : "DISABLED"
  event_pattern = jsonencode({
    account       = [var.scope.account_id]
    source        = ["aws.inspector2"]
    "detail-type" = ["Inspector2 Finding"]
    detail        = { type = ["PACKAGE_VULNERABILITY"], severity = ["CRITICAL", "HIGH"], resources = { type = ["AWS_ECR_CONTAINER_IMAGE"] } }
  })
  tags = { Name = "${local.prefix}-rule-ops-image-impact", service = "rule" }
}

resource "aws_cloudwatch_event_target" "image" {
  rule      = aws_cloudwatch_event_rule.image.name
  target_id = "image-impact"
  arn       = module.functions.function_arns["image-impact"]
}

resource "aws_lambda_permission" "start" {
  for_each       = merge({ for k, s in local.schedules : k => { function = s.function, rule = aws_cloudwatch_event_rule.schedule[k].arn } }, { image = { function = "image-impact", rule = aws_cloudwatch_event_rule.image.arn } })
  statement_id   = "Rule-${each.key}"
  action         = "lambda:InvokeFunction"
  function_name  = module.functions.function_names[each.value.function]
  principal      = "events.amazonaws.com"
  source_arn     = each.value.rule
  source_account = var.scope.account_id
}

resource "aws_lambda_function_event_invoke_config" "image" {
  function_name                = module.functions.function_names["image-impact"]
  maximum_event_age_in_seconds = 3600
  maximum_retry_attempts       = 2
  destination_config {
    on_failure {
      destination = var.failure_queue_arn
    }
  }
}

# --- Alarms ---------------------------------------------------------------------------------

resource "aws_cloudwatch_metric_alarm" "errors" {
  for_each            = local.functions
  alarm_name          = "${local.prefix}-alarm-ops-${each.key}-errors"
  alarm_description   = "Read the log line with result FAILED. A missing report or query is no empty one."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = "${local.prefix}-lambda-${each.key}" }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-ops-${each.key}-errors", service = "alarm" }
}

resource "aws_cloudwatch_metric_alarm" "silent" {
  alarm_name          = "${local.prefix}-alarm-ops-summary-silent"
  alarm_description   = "The daily report did not run."
  namespace           = "AWS/Lambda"
  metric_name         = "Invocations"
  dimensions          = { FunctionName = "${local.prefix}-lambda-ops-summary" }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-ops-summary-silent", service = "alarm" }
}
