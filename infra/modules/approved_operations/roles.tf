# Roles that AWS services assume. As with the functions, the boundary of a role is exactly
# its own list.

locals {
  service_roles = merge(
    { for name, machine in { ops-workflow = "operations", ops-intake = "signal-intake", ops-report = "unused-access", ops-export = "record-export" } : name => {
      service                             = "states.amazonaws.com", source = local.machine_arns[machine], statements = jsonencode(local.statements.services[name])
    } },
    {
      ops-events   = { service = "events.amazonaws.com", source = "arn:aws:events:${local.region}:${local.account}:rule/*", statements = jsonencode(local.statements.services["ops-events"]) }
      ops-schedule = { service = "scheduler.amazonaws.com", source = "arn:aws:scheduler:${local.region}:${local.account}:schedule/default/${local.prefix}-schedule-ops-*", statements = jsonencode(local.statements.services["ops-schedule"]) }
      ops-rollback = { service = "appconfig.amazonaws.com", source = "arn:aws:appconfig:${local.region}:${local.account}:*", statements = jsonencode(local.statements.services["ops-rollback"]) }
    },
    { for runbook, d in local.own_documents : "run-${d.file}" => {
      service = "ssm.amazonaws.com", source = "${local.ssm}:automation-execution/*", statements = jsonencode(local.statements.documents[d.file])
    } },
  )
}

resource "aws_iam_policy" "ceiling" {
  for_each    = local.service_roles
  name        = "${local.prefix}-policy-sec-ceiling-${each.key}"
  description = "Permissions boundary of the service role ${each.key}: exactly its own list."
  policy      = jsonencode({ Version = "2012-10-17", Statement = jsondecode(each.value.statements) })
  tags        = { Name = "${local.prefix}-policy-sec-ceiling-${each.key}", service = "policy" }
}

resource "aws_iam_role" "service" {
  for_each             = local.service_roles
  name                 = "${local.prefix}-role-sec-${each.key}"
  max_session_duration = 3600
  permissions_boundary = aws_iam_policy.ceiling[each.key].arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = each.value.service }
      Condition = { StringEquals = { "aws:SourceAccount" = local.account }, ArnLike = { "aws:SourceArn" = each.value.source } }
    }]
  })
  tags = { Name = "${local.prefix}-role-sec-${each.key}", service = "role" }
}

resource "aws_iam_role_policy" "service" {
  for_each = local.service_roles
  name     = "${local.prefix}-policy-sec-${each.key}"
  role     = aws_iam_role.service[each.key].id
  policy   = jsonencode({ Version = "2012-10-17", Statement = jsondecode(each.value.statements) })
}
