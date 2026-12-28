# Approved operations of one account and Region (design: runbook catalog, approval and
# execution contract; code: ops/lambdas/approved_operations, ops/state-machines and
# ops/ssm-documents; contracts per runbook: infra/catalog/runbooks.json).
#
#   two people write request and approval under their own user IDs
#     -> workflow: claim -> start -> wait -> independent check -> final note
#                    |        |                  |
#                 records   one document or     evidence bucket
#                 only      one function
#   operational signals -> intake workflow -> one record per signal, never a repair
#   schedule -> report of unused permissions, export of the operation records
#
# No role can do two of these steps: the claim cannot touch a target, the workflow can
# only start reviewed documents and functions, every document has its own role with the
# exact calls, and the check only reads. The start is possible only while the control
# record of the threat response table says "run".
#
# Evidence: Step Functions Developer Guide "Context object", "Handling errors" and "Data
# at rest encryption"; Systems Manager Automation runbook reference; Service Authorization
# Reference for Systems Manager (StartAutomationExecution: document and execution);
# DynamoDB "Requesting a table export"; EventBridge "Archive and replay"; AppConfig
# "Validators".

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  account = var.scope.account_id
  region  = var.scope.region
  ssm     = "arn:aws:ssm:${local.region}:${local.account}"
  tables  = { for name in ["ops-findings", "ops-operations", "ops-analysis", "ops-idempotency"] : name => "arn:aws:dynamodb:${local.region}:${local.account}:table/${name}" }
  catalog = jsondecode(file("${path.module}/../../catalog/runbooks.json"))
  code    = "${path.module}/../../../ops"

  # Functions that the workflow may call: the two steps and every duty that a runbook names.
  duties          = sort(distinct([for name, row in local.catalog.runbooks : row.duty if row.kind == "function"]))
  function_prefix = "${local.prefix}-lambda-"
  own_functions   = { for duty in ["ops-claim", "ops-verify", "ops-redrive", "ops-policy"] : duty => "${local.function_prefix}${duty}" }
  function_arn    = "arn:aws:lambda:${local.region}:${local.account}:function:"
  machines        = { for name in ["operations", "signal-intake", "unused-access", "record-export"] : name => "${local.prefix}-sfn-${name}" }
  machine_arns    = { for name, full in local.machines : name => "arn:aws:states:${local.region}:${local.account}:stateMachine:${full}" }
  bus_arn         = "arn:aws:events:${local.region}:${local.account}:event-bus/${var.event_bus_name}"
  intake_rule     = "${local.prefix}-rule-ops-intake"
  topic_arn       = "arn:aws:sns:${local.region}:${local.account}:${local.prefix}-sns-operations"
  failure_queue   = "arn:aws:sqs:${local.region}:${local.account}:${local.prefix}-sqs-ops-failed-starts"
  none            = "arn:aws:iam::${local.account}:role/none"

  values = {
    account               = local.account
    region                = local.region
    project               = var.scope.project
    origin_target         = var.origin_target == null ? "" : var.origin_target
    environment           = var.scope.environment
    prefix                = local.prefix
    request_table         = var.request_table_arn
    record_table          = local.tables["ops-operations"]
    lock_table            = local.tables["ops-idempotency"]
    findings_table        = local.tables["ops-findings"]
    findings_name         = "ops-findings"
    analysis_table        = local.tables["ops-analysis"]
    analysis_name         = "ops-analysis"
    exported_tables       = [local.tables["ops-findings"], local.tables["ops-operations"]]
    export_arns           = [for name in ["ops-findings", "ops-operations"] : "${local.tables[name]}/export/*"]
    topic                 = local.topic_arn
    operations_key        = var.keys.operations
    evidence_key          = var.keys.evidence
    evidence_bucket       = var.evidence_bucket_name
    export_bucket         = var.export_bucket_name
    analyzer              = var.analyzer_arn
    bus                   = local.bus_arn
    archive               = "arn:aws:events:${local.region}:${local.account}:archive/${var.event_bus_name}"
    operations_machine    = local.machine_arns["operations"]
    intake_machine        = local.machine_arns["signal-intake"]
    report_machine        = local.machine_arns["unused-access"]
    export_machine        = local.machine_arns["record-export"]
    scheduled_machines    = [local.machine_arns["record-export"], local.machine_arns["unused-access"]]
    failure_queue         = local.failure_queue
    workflow_functions    = [for name in sort(concat(["ops-claim", "ops-verify"], local.duties)) : "${local.function_arn}${local.function_prefix}${name}"]
    document_arns         = sort(concat(["${local.ssm}:automation-execution/*"], [for d in values(local.document_refs) : "${local.ssm}:document/${d.name}"]))
    document_roles        = sort(distinct([for d in values(local.document_refs) : d.role_arn]))
    dead_letter_queues    = length(var.targets.redrive_queues) == 0 ? [local.none] : sort([for q in values(var.targets.redrive_queues) : q.dead_letter_arn])
    source_queues         = length(var.targets.redrive_queues) == 0 ? [local.none] : sort([for q in values(var.targets.redrive_queues) : q.source_arn])
    queue_keys            = sort(distinct(concat([var.keys.operations], [for q in values(var.targets.redrive_queues) : q.key_arn])))
    rollback_functions    = length(var.targets.functions) == 0 ? [local.none] : flatten([for name in sort(tolist(var.targets.functions)) : ["${local.function_arn}${name}", "${local.function_arn}${name}:*"]])
    database_cluster      = try("arn:aws:rds:${local.region}:${local.account}:cluster:${var.targets.database.identifier}", local.none)
    database_subnet_group = try(var.targets.database.subnet_group, "none")
    database_key          = try(var.targets.database.key_arn, local.none)
    claim_function        = local.own_functions["ops-claim"]
    verify_function       = local.own_functions["ops-verify"]
    function_prefix       = local.function_prefix
    table_arn_prefix      = "arn:aws:dynamodb:${local.region}:${local.account}:table/"
    export_key            = var.keys.evidence
  }
  statements = { for part in ["functions", "services", "documents"] : part => jsondecode(templatefile("${path.module}/policies/${part}.json.tftpl", local.values)) }

  environments = {
    ops-claim = {
      SCOPE             = join("/", [local.account, local.region, var.scope.project, var.scope.environment])
      REQUEST_TABLE     = split("/", var.request_table_arn)[1]
      RECORD_TABLE      = "ops-operations"
      LOCK_TABLE        = "ops-idempotency"
      APPLICATION       = aws_appconfig_application.this.id
      ENVIRONMENT_NAME  = aws_appconfig_environment.this.environment_id
      PROFILE           = aws_appconfig_configuration_profile.this.configuration_profile_id
      TOPIC             = local.topic_arn
      CATALOG_SHA256    = filesha256("${path.module}/../../catalog/runbooks.json")
      APPROVER_ROLE_IDS = jsonencode(sort(tolist(var.approver_role_ids)))
      DECISIONS         = jsonencode(var.decisions)
      TARGETS           = jsonencode(local.allowed_targets)
      DOCUMENTS         = jsonencode(local.run_documents)
    }
    ops-verify = merge({
      CERTIFICATE_PARAMETERS = jsonencode({ for section in ["backend-client", "origin-client"] : section => "/${var.scope.project}/${var.scope.environment}/${local.region}/pki/${section}-certificate-arn" })
      LOCK_TABLE             = "ops-idempotency"
      EVIDENCE_BUCKET        = var.evidence_bucket_name
    }, var.origin_target == null ? {} : {
      PROJECT       = var.scope.project
      ORIGIN_TARGET = var.origin_target
    })
    ops-redrive = {
      LOCK_TABLE   = "ops-idempotency"
      RECORD_TABLE = "ops-operations"
      QUEUES = jsonencode({ for name, q in var.targets.redrive_queues : name => {
        source_url      = "https://sqs.${local.region}.amazonaws.com/${local.account}/${split(":", q.source_arn)[5]}"
        dead_letter_url = "https://sqs.${local.region}.amazonaws.com/${local.account}/${split(":", q.dead_letter_arn)[5]}"
      } })
    }
  }
  # Kept apart from the map above: the profile needs this function first, and the claim function needs the profile.
  policy_environment = {
    CATALOG_SHA256 = filesha256("${path.module}/../../catalog/runbooks.json")
    DECISIONS      = jsonencode(var.decisions)
  }
  # "*" only where the role of the document limits the target itself.
  allowed_targets = merge(
    { "RB-07" = sort(keys(var.targets.redrive_queues)), "RB-14" = sort(tolist(var.targets.functions)), "EXPOSURE-CLOSURE" = ["*"], "EVENT-REPLAY" = ["*"] },
    { "RB-13" = var.targets.database == null ? [] : [var.targets.database.identifier] },
    { for runbook, d in var.existing_documents : runbook => sort(tolist(d.targets)) },
    { for runbook, names in var.other_targets : runbook => sort(tolist(names)) },
  )
}

locals {
  function_inputs = { for duty, name in local.own_functions : duty => {
    name                 = name
    description          = "Approved operations: ${trimprefix(duty, "ops-")}."
    handler              = "${trimprefix(duty, "ops-")}.handler"
    statements           = jsonencode([
      for s in local.statements.functions[duty] : s if var.origin_target != null || !startswith(s.Sid, "ReadOrigin")
    ])
    timeout              = duty == "ops-redrive" ? 600 : 60
    reserved_concurrency = duty == "ops-redrive" ? 1 : null
  } }
}

module "functions" {
  source      = "../protected_functions"
  scope       = var.scope
  artifact    = var.artifact
  log_key_arn = var.keys.logs
  functions   = { for duty in ["ops-claim", "ops-redrive", "ops-verify"] : duty => merge(local.function_inputs[duty], { environment = local.environments[duty] }) }
}

# On its own, because the policy profile needs it before the claim function can know the profile.
module "policy_function" {
  source      = "../protected_functions"
  scope       = var.scope
  artifact    = var.artifact
  log_key_arn = var.keys.logs
  functions   = { ops-policy = merge(local.function_inputs["ops-policy"], { environment = local.policy_environment }) }
}
