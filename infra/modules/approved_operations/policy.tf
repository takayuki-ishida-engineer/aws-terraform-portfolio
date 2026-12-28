# Limits of the operations (AppConfig). Git and Terraform own the baseline. People change a
# limit for a short time only through the runbook POLICY-OVERRIDE, which writes a record and
# never this profile, so that one writer remains.
#
# Two validators run before a version is deployed: the schema refuses unknown fields and
# impossible numbers, the function compares the content with the runbook catalog and with
# the Owner decisions. A failing claim function during the bake time rolls the version back.
# The claim notes each version it sees and refuses one that was rolled back.

resource "aws_appconfig_application" "this" {
  name        = "${local.prefix}-appconfig-operations"
  description = "Limits of the approved operations."
  tags        = { Name = "${local.prefix}-appconfig-operations", service = "appconfig" }
}

resource "aws_appconfig_environment" "this" {
  application_id = aws_appconfig_application.this.id
  name           = var.scope.environment
  description    = "Limits in force in this environment."
  monitor {
    alarm_arn      = aws_cloudwatch_metric_alarm.policy.arn
    alarm_role_arn = aws_iam_role.service["ops-rollback"].arn
  }
  tags = { Name = "${local.prefix}-appconfig-operations-${var.scope.environment}", service = "appconfig" }
}

resource "aws_appconfig_configuration_profile" "this" {
  application_id     = aws_appconfig_application.this.id
  name               = "${local.prefix}-operations-baseline"
  description        = "Baseline written by Terraform only."
  location_uri       = "hosted"
  type               = "AWS.Freeform"
  kms_key_identifier = var.keys.operations
  validator {
    type    = "JSON_SCHEMA"
    content = file("${path.module}/policy.schema.json")
  }
  validator {
    type    = "LAMBDA"
    content = module.policy_function.function_arns["ops-policy"]
  }
  tags       = { Name = "${local.prefix}-operations-baseline", service = "appconfig" }
  depends_on = [aws_lambda_permission.policy]
}

resource "aws_lambda_permission" "policy" {
  statement_id   = "AppConfigOnly"
  action         = "lambda:InvokeFunction"
  function_name  = module.policy_function.function_names["ops-policy"]
  principal      = "appconfig.amazonaws.com"
  source_account = local.account
  source_arn     = "arn:aws:appconfig:${local.region}:${local.account}:application/${aws_appconfig_application.this.id}/*"
}

resource "aws_appconfig_hosted_configuration_version" "this" {
  application_id           = aws_appconfig_application.this.id
  configuration_profile_id = aws_appconfig_configuration_profile.this.configuration_profile_id
  description              = "Baseline ${jsondecode(file("${path.module}/../../catalog/operations-policy.json")).version}"
  content                  = file("${path.module}/../../catalog/operations-policy.json")
  content_type             = "application/json"

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_appconfig_deployment_strategy" "this" {
  name                           = "${local.prefix}-operations-all-at-once"
  description                    = "One step, then ten minutes with the rollback alarm."
  deployment_duration_in_minutes = 0
  growth_factor                  = 100
  final_bake_time_in_minutes     = 10
  replicate_to                   = "NONE"
  tags                           = { Name = "${local.prefix}-operations-all-at-once", service = "appconfig" }
}

resource "aws_appconfig_deployment" "this" {
  application_id           = aws_appconfig_application.this.id
  environment_id           = aws_appconfig_environment.this.environment_id
  configuration_profile_id = aws_appconfig_configuration_profile.this.configuration_profile_id
  configuration_version    = aws_appconfig_hosted_configuration_version.this.version_number
  deployment_strategy_id   = aws_appconfig_deployment_strategy.this.id
  kms_key_identifier       = var.keys.operations
  description              = "Deployed by Terraform after review."
  tags                     = { Name = "${local.prefix}-operations", service = "appconfig" }
}

# A refused claim is an error of the function as well. Several in five minutes mean that the
# new limits do not work.
resource "aws_cloudwatch_metric_alarm" "policy" {
  alarm_name          = "${local.prefix}-alarm-ops-policy"
  alarm_description   = "The claim function fails repeatedly. AppConfig rolls a version in deployment back."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = local.own_functions["ops-claim"] }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 3
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  actions_enabled     = var.enabled
  alarm_actions       = [local.topic_arn]
  tags                = { Name = "${local.prefix}-alarm-ops-policy", service = "alarm" }
}
