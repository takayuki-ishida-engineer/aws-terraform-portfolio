# Automation documents. The JSON files hold the steps; Terraform adds the role and pins the
# parameters that an operator must not choose.

locals {
  own_documents = merge(
    {
      "EXPOSURE-CLOSURE" = { file = "exposure-closure", target_parameter = "SecurityGroupId", fixed = tomap({}) }
      "RB-14"            = { file = "lambda-rollback", target_parameter = "FunctionName", fixed = tomap({}) }
      "EVENT-REPLAY" = { file = "event-replay", target_parameter = "ReplayName", fixed = tomap({
        ArchiveArn = "arn:aws:events:${local.region}:${local.account}:archive/${var.event_bus_name}"
        BusArn     = local.bus_arn
        RuleArn    = "arn:aws:events:${local.region}:${local.account}:rule/${var.event_bus_name}/${local.intake_rule}"
      }) }
    },
    { for runbook, database in { "RB-13" = var.targets.database } : runbook => { file = "db-restore", target_parameter = "SourceIdentifier", fixed = tomap({
      SubnetGroup     = database.subnet_group
      SecurityGroupId = database.security_group_id
      Engine          = database.engine
      InstanceClass   = database.instance_class
    }) } if database != null },
  )
  document_source = { for runbook, d in local.own_documents : runbook => jsondecode(file("${local.code}/ssm-documents/${d.file}.json")) }
  document_role   = { for runbook, d in local.own_documents : runbook => "arn:aws:iam::${local.account}:role/${local.prefix}-role-sec-run-${d.file}" }

  # Names and roles are fixed, so the policies do not depend on the documents themselves.
  document_refs = merge(
    { for runbook, d in local.own_documents : runbook => { name = "${local.prefix}-ssm-${d.file}", role_arn = local.document_role[runbook] } },
    { for runbook, d in var.existing_documents : runbook => { name = d.name, role_arn = d.role_arn } },
  )
  # What the claim hands to the workflow: name, exact version and the parameter that holds the target.
  run_documents = merge(
    { for runbook, d in local.own_documents : runbook => { name = aws_ssm_document.this[runbook].name, version = aws_ssm_document.this[runbook].default_version, target_parameter = d.target_parameter } },
    { for runbook, d in var.existing_documents : runbook => { name = d.name, version = d.version, target_parameter = d.target_parameter } },
  )
}

resource "aws_ssm_document" "this" {
  for_each        = local.own_documents
  name            = "${local.prefix}-ssm-${each.value.file}"
  document_type   = "Automation"
  document_format = "JSON"
  content = jsonencode(merge(local.document_source[each.key], {
    assumeRole = local.document_role[each.key]
    parameters = { for name, spec in local.document_source[each.key].parameters : name => merge(spec, { for value in compact([lookup(each.value.fixed, name, "")]) : "default" => value }, { for value in compact([lookup(each.value.fixed, name, "")]) : "allowedValues" => [value] }) }
  }))
  tags = { Name = "${local.prefix}-ssm-${each.value.file}", service = "ssm" }

  depends_on = [aws_iam_role_policy.service]
}
