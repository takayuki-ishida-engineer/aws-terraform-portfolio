locals {
  operations_scope_valid = try(var.scope.partition == "aws" && var.scope.region == "ca-central-1" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && var.scope.account_id != "000000000000", false)
  operations_key         = try(var.operations_key_ref.keys.ops.key_arn, null)
  operations_asl         = "${path.root}/../../../../../ops/state-machines/o4-approval-readback.asl.json"
  operations_table_names = ["ops-findings", "ops-operations", "ops-analysis", "ops-idempotency"]
}

variable "operations_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.operations_key_ref == null ? true : try(
      local.operations_scope_valid &&
      toset(keys(var.operations_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in values(var.operations_key_ref.keys) : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.operations_key_ref.keys : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn)) &&
      k.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}"]), false
    )
    error_message = "Require scoped operations key ref and its exact reviewed dependencies."
  }
}

variable "operations_identity_ref" {
  type    = object({ roles = map(string), permission_boundary_arn = string })
  default = null

  validation {
    condition = var.operations_identity_ref == null ? true : try(
      local.operations_scope_valid &&
      length(var.operations_identity_ref.roles) > 0 &&
      length(var.operations_identity_ref.roles) <= 256 &&
      alltrue([for k, arn in var.operations_identity_ref.roles : can(regex("^[a-z][a-z0-9_]{1,40}$", k)) &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]) &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.operations_identity_ref.permission_boundary_arn)), false
    )
    error_message = "Require scoped operations identity ref and its exact reviewed dependencies."
  }
}

variable "operations_external_roles" {
  type = object({
    schema_version = number, status = string, activation_permitted = bool
    scope          = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    roles          = map(object({ role_arn = string, permission_boundary_arn = string, evidence_sha256 = string }))
  })
  default = null

  validation {
    condition = var.operations_external_roles == null ? true : try(
      local.operations_scope_valid &&
      var.operations_external_roles.schema_version == 1 &&
      var.operations_external_roles.status == "BLOCKED" &&
      var.operations_external_roles.scope == var.scope &&
      var.operations_external_roles.activation_permitted == false &&
      length(var.operations_external_roles.roles) > 0 &&
      length(distinct([for r in values(var.operations_external_roles.roles) : lower(r.role_arn)])) == length(var.operations_external_roles.roles) &&
      alltrue([for k, r in var.operations_external_roles.roles :
        contains(["ops_readback", "ops_event_pipe"], k) &&
        !contains(keys(var.operations_identity_ref.roles), k) &&
        !contains([for arn in values(var.operations_identity_ref.roles) : lower(arn)], lower(r.role_arn)) &&
        can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", r.role_arn)) &&
        !strcontains(r.role_arn, "AWSReservedSSO_") &&
        r.permission_boundary_arn == var.operations_identity_ref.permission_boundary_arn &&
        can(regex("^[0-9a-f]{64}$", r.evidence_sha256))
      ]), false
    )
    error_message = "Require scoped operations external roles and its exact reviewed dependencies."
  }
}

variable "operations_schedule_reference" {
  type = object({
    schema_version = number, status = string, activation_permitted = bool
    scope          = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    handoff        = object({ schedule_group = string, queue_arn = string, scheduler_role_arn = string, cron_expressions = map(string), timezone = string, compatible = bool })
    dlq_arn        = string
  })
  default = null

  validation {
    condition = var.operations_schedule_reference == null ? true : try(
      local.operations_scope_valid &&
      var.operations_schedule_reference.schema_version == 1 &&
      var.operations_schedule_reference.status == "BLOCKED" &&
      var.operations_schedule_reference.scope == var.scope &&
      var.operations_schedule_reference.activation_permitted == false &&
      var.operations_schedule_reference.handoff.compatible &&
      var.scope.environment == "prod" &&
      var.operations_schedule_reference.handoff.schedule_group == "${var.scope.project}-${var.scope.environment}-schedule-instance" &&
      var.operations_schedule_reference.handoff.queue_arn == "arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-sqs-schedule" &&
      var.operations_schedule_reference.handoff.scheduler_role_arn == "arn:aws:iam::${var.scope.account_id}:role/${var.scope.project}-${var.scope.environment}-role-schedule-instance" &&
      var.operations_schedule_reference.dlq_arn == "arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:${var.scope.project}-${var.scope.environment}-sqs-schedule-dlq" &&
      var.operations_schedule_reference.handoff.timezone == "America/Toronto" &&
      var.operations_schedule_reference.handoff.cron_expressions == tomap({ start = "cron(0 8 ? * MON,TUE,WED,THU,FRI *)", stop = "cron(0 19 ? * MON,TUE,WED,THU,FRI *)" }), false
    )
    error_message = "Require scoped operations schedule reference and its exact reviewed dependencies."
  }
}

variable "operations_design" {
  type = object({
    tables             = optional(object({ approved_pitr_days = number }))
    policy_store       = optional(object({ application_name = string, environment_name = string, profile_name = string }))
    readback_workflow  = optional(object({ name = string, role_key = string, definition_sha256 = string }))
    events             = optional(object({ name = string, retention_days = number, sources = set(string), pipe = optional(object({ role_key = string })) }))
    maintenance        = optional(object({ window_name = string, approved_patch_cron = string, duration_hours = number, cutoff_hours = number }))
    developer_schedule = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.operations_design == null
    error_message = "M2a blocks operations activation."
  }

  validation {
    condition = var.operations_design == null ? true : try(
      local.operations_scope_valid &&
      var.configuration == null &&
      (var.operations_design.tables != null || var.operations_design.policy_store != null || var.operations_design.readback_workflow != null || var.operations_design.events != null || var.operations_design.maintenance != null || var.operations_design.developer_schedule) &&
      (var.operations_design.tables == null ? true : (local.operations_key != null &&
        var.operations_design.tables.approved_pitr_days >= 1 &&
        var.operations_design.tables.approved_pitr_days <= 35 &&
      floor(var.operations_design.tables.approved_pitr_days) == var.operations_design.tables.approved_pitr_days)) &&
      (try(var.operator_inputs.tables, null) == null ? true : var.operator_inputs.tables == tomap({ for n in local.operations_table_names : n => n })) &&
      (var.operations_design.policy_store == null ? true : (var.operations_design.policy_store.environment_name == var.scope.environment &&
        alltrue([for name in [var.operations_design.policy_store.application_name, var.operations_design.policy_store.profile_name] : length(name) <= 64 &&
      can(regex("^${var.scope.project}-${var.scope.environment}-[A-Za-z0-9_-]+$", name))]))) &&
      (try(var.operator_inputs.policy_store, null) == null ? true : var.operator_inputs.policy_store == {
        application = var.operations_design.policy_store.application_name, environment = var.operations_design.policy_store.environment_name, profile = var.operations_design.policy_store.profile_name
      }) &&
      (var.operations_design.readback_workflow == null ? true : (
        var.operations_design.policy_store != null &&
        var.operations_design.tables != null &&
        var.operations_design.events != null &&
        local.operations_key != null && var.operations_design.readback_workflow.name == "${var.scope.project}-${var.scope.environment}-sfn-approval-readback" &&
        var.operations_design.readback_workflow.role_key == "ops_readback" &&
        var.operations_external_roles.roles.ops_readback.role_arn != null &&
        can(regex("^[a-f0-9]{64}$", var.operations_design.readback_workflow.definition_sha256)) &&
        var.operations_design.readback_workflow.definition_sha256 == filesha256(local.operations_asl)
      )) &&
      (var.operations_design.events == null ? true : (
        local.operations_key != null &&
        var.operations_design.events.name == "${var.scope.project}-${var.scope.environment}-eventbus-ops" &&
        var.operations_design.events.retention_days == floor(var.operations_design.events.retention_days) &&
        var.operations_design.events.retention_days >= 1 &&
        var.operations_design.events.retention_days <= 365 &&
        length(var.operations_design.events.sources) > 0 &&
        length(var.operations_design.events.sources) <= 16 &&
        length(setsubtract(var.operations_design.events.sources, ["aws.backup", "aws.cloudwatch", "aws.ssm", "aws.securityhub", "aws.guardduty", "aws.inspector2", "aws.config", "portfolio.operations"])) == 0 &&
        (var.operations_design.events.pipe == null ? true : (var.operations_design.events.pipe.role_key == "ops_event_pipe" &&
          var.operations_external_roles.roles.ops_event_pipe.role_arn != null &&
        var.operations_event_source_reference.queue_arn != null))
      )) &&
      (var.operations_design.maintenance == null ? true : (var.operations_design.maintenance.window_name == "${var.scope.project}-${var.scope.environment}-ssm-maintenance" &&
        length(var.operations_design.maintenance.approved_patch_cron) <= 256 &&
        can(regex("^cron[(][A-Za-z0-9*,?/#-]+( [A-Za-z0-9*,?/#-]+){5}[)]$", var.operations_design.maintenance.approved_patch_cron)) &&
        floor(var.operations_design.maintenance.duration_hours) == var.operations_design.maintenance.duration_hours &&
        var.operations_design.maintenance.duration_hours >= 1 &&
        var.operations_design.maintenance.duration_hours <= 24 &&
        floor(var.operations_design.maintenance.cutoff_hours) == var.operations_design.maintenance.cutoff_hours &&
        var.operations_design.maintenance.cutoff_hours >= 0 &&
      var.operations_design.maintenance.cutoff_hours < var.operations_design.maintenance.duration_hours)) &&
      (!var.operations_design.developer_schedule || (local.operations_key != null && var.scope.environment == "prod" &&
      var.operations_schedule_reference != null)), false
    )
    error_message = "Require scoped operations design and its exact reviewed dependencies."
  }
}

variable "operations_event_source_reference" {
  type    = object({ schema_version = number, status = string, activation_permitted = bool, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), queue_arn = string, queue_kms_key_arn = optional(string), source_purpose = string, evidence_sha256 = string })
  default = null

  validation {
    condition = var.operations_event_source_reference == null ? true : try(
      local.operations_scope_valid &&
      var.operations_event_source_reference.schema_version == 1 &&
      var.operations_event_source_reference.status == "BLOCKED" &&
      var.operations_event_source_reference.scope == var.scope &&
      var.operations_event_source_reference.activation_permitted == false &&
      var.operations_event_source_reference.source_purpose == "operations-intake" &&
      can(regex("^arn:aws:sqs:${var.scope.region}:${var.scope.account_id}:[a-zA-Z0-9_-]{1,80}$", var.operations_event_source_reference.queue_arn)) &&
      !can(regex("(?i)(schedule|dlq|backup|vendor)", split(":", var.operations_event_source_reference.queue_arn)[5])) &&
      (var.operations_event_source_reference.queue_kms_key_arn == null ? true : var.operations_event_source_reference.queue_kms_key_arn == var.operations_key_ref.keys.ops.key_arn) &&
      can(regex("^[a-f0-9]{64}$", var.operations_event_source_reference.evidence_sha256)), false
    )
    error_message = "Require scoped operations event source reference and its exact reviewed dependencies."
  }
}

variable "operations_ec2_reference" {
  type    = object({ schema_version = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), launch_template_id = string, asg_arn = string, ami_admission_status = string, architecture_compatibility_status = string })
  default = null

  validation {
    condition = var.operations_ec2_reference == null ? true : try(
      local.operations_scope_valid &&
      var.operations_ec2_reference.schema_version == 1 &&
      var.operations_ec2_reference.status == "BLOCKED" &&
      var.operations_ec2_reference.scope == var.scope &&
      can(regex("^arn:aws:autoscaling:${var.scope.region}:${var.scope.account_id}:autoScalingGroup:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}:autoScalingGroupName/[A-Za-z0-9_.-]{1,255}$", var.operations_ec2_reference.asg_arn)) &&
      can(regex("^lt-([a-f0-9]{8}|[a-f0-9]{17})$", var.operations_ec2_reference.launch_template_id)) &&
      var.operations_ec2_reference.ami_admission_status == "BOUND_OFFLINE" &&
      var.operations_ec2_reference.architecture_compatibility_status == "BLOCKED", false
    )
    error_message = "Require scoped operations ec2 reference and its exact reviewed dependencies."
  }
}

variable "operations_database_reference" {
  type    = object({ schema_version = number, status = string, activation_permitted = bool, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), backup_target = object({ resource_arn = string, backup_mode = string }) })
  default = null

  validation {
    condition = var.operations_database_reference == null ? true : try(
      local.operations_scope_valid &&
      var.operations_database_reference.schema_version == 1 &&
      var.operations_database_reference.status == "BLOCKED" &&
      var.operations_database_reference.scope == var.scope &&
      var.operations_database_reference.activation_permitted == false &&
      var.operations_database_reference.backup_target.backup_mode == "native" &&
      can(regex("^arn:aws:rds:${var.scope.region}:${var.scope.account_id}:(db|cluster):[A-Za-z][A-Za-z0-9-]{0,62}$", var.operations_database_reference.backup_target.resource_arn)) &&
      !endswith(var.operations_database_reference.backup_target.resource_arn, "-") &&
      !strcontains(var.operations_database_reference.backup_target.resource_arn, "--"), false
    )
    error_message = "Require scoped operations database reference and its exact reviewed dependencies."
  }
}

variable "operations_approval_reference" {
  type    = object({ schema_version = number, status = string, activation_permitted = bool, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string }), topic_arn = string, key_arn = optional(string), approver_arns = set(string), evidence_sha256 = string })
  default = null

  validation {
    condition = var.operations_approval_reference == null ? true : try(
      local.operations_scope_valid &&
      var.operations_approval_reference.schema_version == 1 &&
      var.operations_approval_reference.status == "BLOCKED" &&
      var.operations_approval_reference.scope == var.scope &&
      var.operations_approval_reference.activation_permitted == false &&
      contains(["stg", "prod"], var.scope.environment) &&
      can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:Automation[A-Za-z0-9_-]{0,246}$", var.operations_approval_reference.topic_arn)) &&
      (var.operations_approval_reference.key_arn == null ? true : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.operations_approval_reference.key_arn))) &&
      length(var.operations_approval_reference.approver_arns) >= 1 &&
      length(var.operations_approval_reference.approver_arns) <= 10 &&
      alltrue([for arn in var.operations_approval_reference.approver_arns : can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]) &&
      can(regex("^[a-f0-9]{64}$", var.operations_approval_reference.evidence_sha256)), false
    )
    error_message = "Require scoped operations approval reference and its exact reviewed dependencies."
  }
}

locals {
  operations_prepared = var.operations_design == null ? null : {
    dynamodb_table = var.operations_design.tables == null ? null : {
      key_arn            = local.operations_key
      approved_pitr_days = var.operations_design.tables.approved_pitr_days
    }
    ops_automation = var.operations_design.policy_store == null && var.operations_design.readback_workflow == null ? null : {
      policy_store = var.operations_design.policy_store
      readback_workflow = var.operations_design.readback_workflow == null ? null : {
        key_arn           = local.operations_key
        name              = var.operations_design.readback_workflow.name
        role_arn          = var.operations_external_roles.roles.ops_readback.role_arn
        definition        = file(local.operations_asl)
        definition_sha256 = var.operations_design.readback_workflow.definition_sha256
      }
    }
    eventing = var.operations_design.events == null ? null : {
      helix          = var.helix_dispatch != null
      name           = var.operations_design.events.name
      retention_days = var.operations_design.events.retention_days
      sources        = var.operations_design.events.sources
      key_arn        = local.operations_key
      pipe = var.operations_design.events.pipe == null ? null : {
        role_arn   = var.operations_external_roles.roles.ops_event_pipe.role_arn
        source_arn = var.operations_event_source_reference.queue_arn
      }
    }
    ssm_operations = var.operations_design.maintenance == null && !var.operations_design.developer_schedule ? null : {
      maintenance = var.operations_design.maintenance
      developer_schedule = var.operations_design.developer_schedule ? {
        key_arn            = local.operations_key
        schedule_group     = var.operations_schedule_reference.handoff.schedule_group
        queue_arn          = var.operations_schedule_reference.handoff.queue_arn
        scheduler_role_arn = var.operations_schedule_reference.handoff.scheduler_role_arn
        dlq_arn            = var.operations_schedule_reference.dlq_arn
        cron_expressions   = var.operations_schedule_reference.handoff.cron_expressions
        timezone           = var.operations_schedule_reference.handoff.timezone
      } : null
    }
  }

  operations_resources = module.composition.operations_resources_candidate
  operations_inventory = { for k, t in local.operations_resources.tables : k => {
    resource_arn   = t.table_arn
    resource_type  = "DynamoDB"
    source_key_arn = t.key_arn
  } }
  operations_bus      = try(local.operations_resources.events.event_bus_arn, null)
  operations_workflow = try(local.operations_resources.policy_workflow.readback_workflow.state_machine_arn, null)
  operations_envelope = {
    schema_version       = 1
    scope                = var.scope
    status               = "BLOCKED"
    activation_permitted = false
  }
}

output "operations_reference_candidate" {
  value = merge(local.operations_envelope, {
    resources = local.operations_resources
    operations_ref = local.operations_bus != null && try(length(local.operations_workflow) > 0, false) && length(local.operations_inventory) == 4 ? {
      event_bus_arn      = local.operations_bus
      state_machine_arns = { approval_readback = local.operations_workflow }
      tables             = { for k, t in local.operations_inventory : k => t.resource_arn }
    } : null
    blockers = ["Q3", "B09", "B10", "B11", "APPROVAL_LEDGER_EXECUTOR_UNIMPLEMENTED", "POLICY_CONTENT_UNAPPROVED", "DISPATCH_DISABLED", "SERVICE_PERMISSION_READBACK_PENDING"]
  })
}

output "operations_backup_inventory_candidate" {
  value = merge(local.operations_envelope, { resources = local.operations_inventory })
  precondition {
    condition = length(local.operations_inventory) == 0 ? true : try(
      toset(keys(local.operations_inventory)) == toset(local.operations_table_names) &&
      alltrue([for k, t in local.operations_resources.tables :
        t.table_name == k && t.table_arn == "arn:aws:dynamodb:${var.scope.region}:${var.scope.account_id}:table/${k}" &&
        t.key_arn == local.operations_key
      ]), false
    )
    error_message = "Require the four actual scoped operations tables with their ops key."
  }
}

output "operations_notification_reference_candidate" {
  value = merge(local.operations_envelope, {
    topic_arn         = try(local.operations_resources.events.topic_arn, null)
    topic_kms_key_arn = try(local.operations_resources.events.key_arn, null)
    topic_owner       = "eventing"
    key_owner         = "kms"
    blockers          = ["SERVICE_TOPIC_AND_KEY_POLICY_PENDING", "DELIVERY_EVIDENCE_PENDING", "SEPARATE_FAILURE_ROUTE_PENDING"]
  })
}

variable "helix_dispatch" {
  type    = object({ composite_alarm_arn = string, events_queue_arn = string })
  default = null
  validation {
    condition     = var.helix_dispatch == null
    error_message = "M2a blocks Helix dispatch."
  }
  validation {
    condition = var.helix_dispatch == null ? true : try(
      local.selection_bound && local.selection_functions.bmc_helix && var.scope.environment == "prod" &&
      var.operations_design.events != null && var.operations_design.tables != null &&
      var.operations_design.readback_workflow != null && local.operations_key != null &&
      var.operations_identity_ref.roles.ops_helix_bus_forward == "arn:aws:iam::${var.scope.account_id}:role/${var.scope.project}-prod-role-ops-helix-bus-forward" &&
      var.helix_dispatch.events_queue_arn == "arn:aws:sqs:ca-central-1:${var.scope.account_id}:${var.scope.project}-prod-sqs-helix" &&
    can(regex("^arn:aws:cloudwatch:ca-central-1:${var.scope.account_id}:alarm:${var.scope.project}-prod-[A-Za-z0-9_-]+-composite$", var.helix_dispatch.composite_alarm_arn)), false)
    error_message = "Require the selected primary composite, dedicated queue and bound forwarding identity."
  }
}

locals {
  helix_rules      = var.helix_dispatch == null ? toset([]) : toset(["forward", "dispatch"])
  transport_events = local.operations_resources.events
}

resource "aws_cloudwatch_event_rule" "helix" {
  for_each       = local.helix_rules
  name           = "${var.scope.project}-prod-rule-helix-${each.key}"
  event_bus_name = each.key == "forward" ? "default" : split("/", local.operations_bus)[1]
  state          = "DISABLED"
  event_pattern = jsonencode({
    source  = ["aws.cloudwatch"], "detail-type" = ["CloudWatch Alarm State Change"],
    account = [var.scope.account_id], region = [var.scope.region], resources = [var.helix_dispatch.composite_alarm_arn],
    detail  = { state = { value = ["ALARM", "OK", "INSUFFICIENT_DATA"] } }
  })
}

resource "aws_cloudwatch_event_target" "helix" {
  for_each       = aws_cloudwatch_event_rule.helix
  rule           = each.value.name
  event_bus_name = each.value.event_bus_name
  target_id      = each.key == "forward" ? "helix-bus" : "helix-queue"
  arn            = each.key == "forward" ? local.operations_bus : var.helix_dispatch.events_queue_arn
  role_arn       = each.key == "forward" ? var.operations_identity_ref.roles.ops_helix_bus_forward : null
  dead_letter_config {
    arn = local.transport_events.queue_arn
  }
  retry_policy {
    maximum_event_age_in_seconds = 86400
    maximum_retry_attempts       = 185
  }
}

output "operations_helix_transport_candidate" {
  value = merge(local.operations_envelope, { transport_ref = try(local.selection_bound && local.selection_functions.bmc_helix &&
    local.operations_key != null && alltrue([for k in [local.transport_events.bus_key_arn, local.transport_events.archive_key_arn,
    local.transport_events.queue_key_arn, local.transport_events.key_arn] : k == local.operations_key]), false) ? {
    event_bus_arn     = local.operations_bus, transport_dlq_arn = local.transport_events.queue_arn,
    failure_topic_arn = local.transport_events.topic_arn, ops_key_arn = local.transport_events.bus_key_arn
  } : null })
}
