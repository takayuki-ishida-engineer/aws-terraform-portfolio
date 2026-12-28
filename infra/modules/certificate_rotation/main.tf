# Rotation of the client certificates that CloudFront and API Gateway present (design P0-03;
# code: ops/lambdas/certificate_rotation).
#
#   weekly schedule -> cert-issue    new key and certificate every 30 days, used by nobody yet
#   approved steps  -> cert-observe  notes that all consumers accept both certificates
#                      cert-switch   writes the reference parameter (or its old value again)
#                      cert-retire   deletes a certificate that nothing uses
#   daily schedule  -> cert-observe  compares receipts, live certificates and parameters
#
# The reference parameter is the only output of the rotation. The api and edge roots take
# the certificate from a receipt with the exact parameter version, and Terraform alone
# writes the stage and the distribution.
#
# Evidence: ACM User Guide "Importing certificates" (a new import needs tags in the same
# call, an import over an existing ARN refuses tags); Service Authorization Reference for
# ACM and AWS Private CA (acm-pca:TemplateArn); API Gateway "Use your own ACM certificate
# for backend mutual TLS"; CloudFront "Origin mutual TLS".

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  account = var.scope.account_id
  region  = var.scope.region
  # The backend parameter belongs to the certificate_automation module, the origin one to this module.
  parameter_names = { for section in keys(var.sections) : section => "/${var.scope.project}/${var.scope.environment}/${local.region}/pki/${section}-certificate-arn" }
  duties          = ["cert-issue", "cert-observe", "cert-retire", "cert-switch"]

  origin_target = can(regex("^[a-z0-9-]+([.][a-z0-9-]+)+$", local.oc.target)) ? local.oc.target : null
  statements    = jsondecode(templatefile("${path.module}/policies/functions.json.tftpl", {
    region          = local.region
    account         = local.account
    origin_target   = local.origin_target == null ? "" : local.origin_target
    project         = var.scope.project
    evidence_bucket = var.evidence_bucket_name
    evidence_key    = var.keys.evidence
    operations_key  = var.keys.operations
    record_table    = "arn:aws:dynamodb:${local.region}:${local.account}:table/ops-operations"
    sections        = sort(keys(var.sections))
    authorities     = sort([for s in values(var.sections) : s.authority_arn])
    certificates    = sort(distinct([for s in values(var.sections) : "arn:aws:acm:${s.region}:${local.account}:certificate/*"]))
    parameters      = sort([for name in values(local.parameter_names) : "arn:aws:ssm:${local.region}:${local.account}:parameter${name}"])
  }))
  environment = {
    PROJECT         = var.scope.project
    ENVIRONMENT     = var.scope.environment
    EVIDENCE_BUCKET = var.evidence_bucket_name
    RECORD_TABLE    = "ops-operations"
    SECTIONS        = jsonencode({ for section, s in var.sections : section => merge(s, { parameter_name = local.parameter_names[section] }) })
  }
  schedules = {
    cert-issue   = { when = "cron(10 5 ? * MON *)", text = "Issues a client certificate when the one in use has fewer than 60 days left." }
    cert-observe = { when = "cron(30 5 * * ? *)", text = "Compares receipts, live certificates and reference parameters." }
  }
}

module "functions" {
  source      = "../protected_functions"
  scope       = var.scope
  artifact    = var.artifact
  log_key_arn = var.keys.logs
  functions = { for duty in local.duties : duty => {
    name                 = "${local.prefix}-lambda-${duty}"
    description          = "Client certificate rotation: ${trimprefix(duty, "cert-")}."
    handler              = "rotate.${trimprefix(duty, "cert-")}_handler"
    statements           = jsonencode(concat(local.statements.read, [
      for s in local.statements[duty] : s if local.origin_target != null || !startswith(s.Sid, "ReadOrigin")
    ]))
    environment          = merge(local.environment, duty == "cert-switch" && local.origin_target != null ? {
      ORIGIN_TARGET = local.origin_target
    } : {})
    timeout              = 120
    reserved_concurrency = 1
  } }
}

resource "aws_ssm_parameter" "origin_client" {
  for_each       = { for section, name in local.parameter_names : section => name if section == "origin-client" }
  name           = each.value
  description    = "Origin client certificate ARN reference. The certificate rotation owns the value."
  type           = "String"
  insecure_value = "UNINITIALIZED"
  tags           = { Name = "${local.prefix}-ssm-origin-client-certificate", service = "ssm" }

  lifecycle {
    ignore_changes  = [insecure_value]
    prevent_destroy = true
  }
}

resource "aws_cloudwatch_event_rule" "this" {
  for_each            = local.schedules
  name                = "${local.prefix}-rule-sec-${each.key}"
  description         = each.value.text
  schedule_expression = each.value.when
  state               = var.enabled ? "ENABLED" : "DISABLED"
  tags                = { Name = "${local.prefix}-rule-sec-${each.key}", service = "rule" }
}

resource "aws_cloudwatch_event_target" "this" {
  for_each  = local.schedules
  rule      = aws_cloudwatch_event_rule.this[each.key].name
  target_id = each.key
  arn       = module.functions.function_arns[each.key]
}

resource "aws_lambda_permission" "schedule" {
  for_each       = local.schedules
  statement_id   = "ScheduleOnly"
  action         = "lambda:InvokeFunction"
  function_name  = module.functions.function_names[each.key]
  principal      = "events.amazonaws.com"
  source_arn     = aws_cloudwatch_event_rule.this[each.key].arn
  source_account = local.account
}

# A difference, an early expiry and a failed renewal are errors of the functions. A missing
# daily run is reported as well.
resource "aws_cloudwatch_metric_alarm" "errors" {
  for_each            = local.schedules
  alarm_name          = "${local.prefix}-alarm-${each.key}-errors"
  alarm_description   = "Certificate rotation: read the log of the function and the receipts before any step."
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
  tags                = { Name = "${local.prefix}-alarm-${each.key}-errors", service = "alarm" }
}

resource "aws_cloudwatch_metric_alarm" "silent" {
  alarm_name          = "${local.prefix}-alarm-cert-observe-silent"
  alarm_description   = "The daily comparison of the client certificates did not run."
  namespace           = "AWS/Lambda"
  metric_name         = "Invocations"
  dimensions          = { FunctionName = "${local.prefix}-lambda-cert-observe" }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  actions_enabled     = var.enabled
  alarm_actions       = [var.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-cert-observe-silent", service = "alarm" }
}
