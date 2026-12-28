locals {
  service_identity_scope = module.context.scope
  service_scope_valid = try(
    var.scope.partition == "aws" && var.scope.region == "ca-central-1" &&
    var.scope.environment == "prod" &&
    can(regex("^[0-9]{12}$", var.scope.account_id)) &&
    can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)), false
  )
  service_identity_roles = var.service_identity_design == null ? {} : var.service_identity_design
  service_principals = {
    config_recorder          = ["config.amazonaws.com"]
    msk_connect              = ["kafkaconnect.amazonaws.com"]
    flink_application        = ["kinesisanalytics.amazonaws.com"]
    firehose_msk_source      = ["firehose.amazonaws.com"]
    firehose_msk_destination = ["firehose.amazonaws.com"]
    emr_serverless           = ["emr-serverless.amazonaws.com"]
    glue_data_quality        = ["glue.amazonaws.com"]
    mwaa_execution           = ["airflow-env.amazonaws.com", "airflow.amazonaws.com"]
  }
  service_producers = {
    search_master              = "external-approved-access"
    search_application         = "platform-addons"
    vector_writer              = "platform-addons"
    vector_reader              = "platform-addons"
    security_lake_registration = "external-approved-security-lake"
    warehouse_copy             = "data-warehouse"
  }
  service_names = { for k in keys(local.service_principals) :
    k => "${var.scope.project}-${var.scope.environment}-role-${replace(k, "_", "-")}"
  }
  service_identity_expected_names = { for k in keys(local.service_identity_roles) :
    k => { role_name = local.service_names[k], principals = local.service_principals[k] }
  }
  service_region_account = "${var.scope.region}:${var.scope.account_id}"
  service_glue           = "arn:aws:glue:${local.service_region_account}"
  service_source_arns = {
    config_recorder   = ["arn:aws:config:${local.service_region_account}:*"]
    msk_connect       = try(["arn:aws:kafkaconnect:${local.service_region_account}:connector/${local.service_identity_roles.msk_connect.resource_name}/*"], [])
    flink_application = try(local.service_identity_roles.flink_application.resource_name, null) == null ? [] : ["arn:aws:kinesisanalytics:${local.service_region_account}:application/${local.service_identity_roles.flink_application.resource_name}"]
    mwaa_execution    = try(local.service_identity_roles.mwaa_execution.resource_name, null) == null ? [] : ["arn:aws:airflow:${local.service_region_account}:environment/${local.service_identity_roles.mwaa_execution.resource_name}"]
    glue_data_quality = sort(concat(["${local.service_glue}:catalog"], flatten([
      for db, tables in try(local.service_identity_roles.glue_data_quality.glue_tables, {}) :
      [for table in tables : "${local.service_glue}:table/${db}/${table}"]
    ])))
  }
}

variable "service_identity_boundary_reference" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    policy_arn           = string
    policy_version       = string
    policy_sha256        = string
    receipt_sha256       = string
    activation_permitted = bool
  })
  default = null

  validation {
    condition = var.service_identity_boundary_reference == null ? true : try(
      local.service_scope_valid && var.service_identity_boundary_reference.scope == local.service_identity_scope &&
      var.service_identity_boundary_reference.schema_version == 1 &&
      var.service_identity_boundary_reference.status == "BLOCKED" &&
      var.service_identity_boundary_reference.activation_permitted == false &&
      length(var.service_identity_boundary_reference.policy_arn) <= 2048 &&
      can(regex("^arn:aws:iam::${var.scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.service_identity_boundary_reference.policy_arn)) &&
      can(regex("^v[1-9][0-9]*$", var.service_identity_boundary_reference.policy_version)) &&
      alltrue([for digest in [var.service_identity_boundary_reference.policy_sha256, var.service_identity_boundary_reference.receipt_sha256] :
        can(regex("^[0-9a-f]{64}$", digest))
      ]), false
    )
    error_message = "Require scoped, blocked boundary policy and receipt metadata for independent review."
  }
}

variable "service_identity_design" {
  type = map(object({
    resource_name = optional(string)
    glue_tables   = optional(map(set(string)), {})
  }))
  default = null

  validation {
    condition     = var.service_identity_design == null
    error_message = "M2a blocks service role creation."
  }

  validation {
    condition = var.service_identity_design == null ? true : try(
      var.configuration == null && var.service_identity_boundary_reference != null && local.service_scope_valid &&
      length(var.service_identity_design) > 0 &&
      length(distinct(values(local.service_names))) == length(local.service_names) &&
      alltrue([for k, role in var.service_identity_design :
        length(local.service_names[k]) <= 64 &&
        (k == "glue_data_quality" ? (
          role.resource_name == null && length(role.glue_tables) > 0 &&
          length(flatten([for tables in values(role.glue_tables) : tolist(tables)])) <= 64 &&
          alltrue([for db, tables in role.glue_tables :
            can(regex("^[a-z][a-z0-9_]{0,62}$", db)) && length(tables) > 0 &&
            alltrue([for table in tables : can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$", table))])
          ])
          ) : length(role.glue_tables) == 0 && (
          contains(["config_recorder", "emr_serverless"], k) ? role.resource_name == null :
          can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$", role.resource_name))
        ))
      ]) &&
      try(var.service_identity_design.firehose_msk_source.resource_name, null) == try(var.service_identity_design.firehose_msk_destination.resource_name, null),
      false
    )
    error_message = "Select supported roles with a boundary, exact service names, paired Firehose roles and bounded Glue tables."
  }
}

variable "service_identity_existing_references" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    roles                = map(object({ role_arn = string, permissions_boundary_arn = string, producer_root = string, receipt_sha256 = string }))
  })
  default = null

  validation {
    condition = var.service_identity_existing_references == null ? true : try(
      var.service_identity_existing_references.schema_version == 1 &&
      var.service_identity_existing_references.scope == local.service_identity_scope &&
      var.service_identity_existing_references.status == "BLOCKED" &&
      var.service_identity_existing_references.activation_permitted == false &&
      length(var.service_identity_existing_references.roles) > 0 &&
      length(distinct([for r in values(var.service_identity_existing_references.roles) : lower(r.role_arn)])) == length(var.service_identity_existing_references.roles) &&
      alltrue([for k, r in var.service_identity_existing_references.roles :
        r.producer_root == local.service_producers[k] &&
        r.permissions_boundary_arn == var.service_identity_boundary_reference.policy_arn &&
        can(regex("^[0-9a-f]{64}$", r.receipt_sha256)) &&
        can(regex("^arn:aws:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", r.role_arn)) &&
        !contains(values(local.service_names), lower(basename(r.role_arn)))
      ]), false
    )
    error_message = "External requests require distinct same-account roles, the reviewed boundary, designated producers and receipt digests."
  }
}

resource "aws_iam_role" "service_execution" {
  for_each             = local.service_identity_roles
  name                 = local.service_names[each.key]
  path                 = "/"
  permissions_boundary = try(var.service_identity_boundary_reference.policy_arn, null)
  max_session_duration = 3600
  tags                 = { Name = local.service_names[each.key], service = "role", purpose = each.key }
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = local.service_principals[each.key] }
      Condition = merge(
        { StringEquals = { "aws:SourceAccount" = var.scope.account_id } },
        each.key == "emr_serverless" ? {} : {
          (contains(["config_recorder", "msk_connect"], each.key) ? "ArnLike" : "ArnEquals") = {
            "aws:SourceArn" = startswith(each.key, "firehose_") ? ["arn:aws:firehose:${local.service_region_account}:deliverystream/${each.value.resource_name}"] : local.service_source_arns[each.key]
          }
        }
      )
    }]
  })

  lifecycle {
    precondition {
      condition = try(var.service_identity_boundary_reference.scope == local.service_identity_scope &&
      var.service_identity_boundary_reference.policy_arn != null && length(local.service_names[each.key]) <= 64, false)
      error_message = "Bind each execution role to its scoped permissions boundary."
    }
  }
}

locals {
  service_identity_reference_candidate = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = local.service_identity_scope
    activation_permitted = false
    identity_ref = length(aws_iam_role.service_execution) == 0 ? null : {
      roles                   = { for k, r in aws_iam_role.service_execution : k => r.arn }
      permission_boundary_arn = var.service_identity_boundary_reference.policy_arn
    }
    role_metadata = { for k, r in aws_iam_role.service_execution : k => {
      role_arn                 = r.arn
      role_name                = r.name
      permissions_boundary_arn = r.permissions_boundary
      trust_policy_sha256      = sha256(r.assume_role_policy)
      resource_name            = local.service_identity_roles[k].resource_name
    } }
    existing_role_requests          = try(var.service_identity_existing_references.roles, {})
    boundary_policy_version         = try(var.service_identity_boundary_reference.policy_version, null)
    boundary_policy_sha256          = try(var.service_identity_boundary_reference.policy_sha256, null)
    boundary_receipt_sha256         = try(var.service_identity_boundary_reference.receipt_sha256, null)
    service_identity_expected_names = local.service_identity_expected_names
  }
}

output "service_identity_reference_candidate" {
  value = local.service_identity_reference_candidate
}
