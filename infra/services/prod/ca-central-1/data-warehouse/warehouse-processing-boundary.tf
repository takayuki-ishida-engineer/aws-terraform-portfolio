variable "warehouse_network_reference" {
  type = object({
    interface_version = number
    scope             = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id            = string
    vpc_cidr          = string
    subnets = map(object({
      tier              = string, subnet_key = string, subnet_id = string, vpc_id = string, cidr_block = string
      availability_zone = string, availability_zone_id = string, route_table_id = string
      planning_status   = string, planned_remaining_ipv4 = number, required_free_ipv4 = number
    }))
  })
  default = null

  validation {
    condition = var.warehouse_network_reference == null ? true : try(
      var.warehouse_network_reference.interface_version == 1 && var.warehouse_network_reference.scope == var.scope &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.warehouse_network_reference.vpc_id)) &&
      can(cidrnetmask(var.warehouse_network_reference.vpc_cidr)) && cidrsubnet(var.warehouse_network_reference.vpc_cidr, 0, 0) == var.warehouse_network_reference.vpc_cidr &&
      can(regex("/(1[6-9]|2[0-8])$", var.warehouse_network_reference.vpc_cidr)) &&
      length(var.warehouse_network_reference.subnets) <= 256 && length(distinct([for r in var.warehouse_network_reference.subnets : r.subnet_id])) == length(var.warehouse_network_reference.subnets) &&
      alltrue([for k, r in var.warehouse_network_reference.subnets :
        k == "${r.tier}/${r.subnet_key}" && can(regex("^[A-Za-z0-9_-]{1,128}$", r.subnet_key)) &&
        contains(["private", "public", "firewall", "database", "warehouse"], r.tier) &&
        r.vpc_id == var.warehouse_network_reference.vpc_id && can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", r.subnet_id)) &&
        can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", r.route_table_id)) &&
        can(regex("^${var.scope.region}[a-z]$", r.availability_zone)) && can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", r.availability_zone_id)) &&
        alltrue([for other in var.warehouse_network_reference.subnets : (other.availability_zone == r.availability_zone) == (other.availability_zone_id == r.availability_zone_id)]) &&
        can(cidrnetmask(r.cidr_block)) && cidrsubnet(r.cidr_block, 0, 0) == r.cidr_block &&
        tonumber(split("/", r.cidr_block)[1]) >= tonumber(split("/", var.warehouse_network_reference.vpc_cidr)[1]) &&
        tonumber(split("/", r.cidr_block)[1]) <= 28 &&
        cidrhost(format("%s/%s", split("/", r.cidr_block)[0], split("/", var.warehouse_network_reference.vpc_cidr)[1]), 0) == cidrhost(var.warehouse_network_reference.vpc_cidr, 0) &&
        contains(["within_static_ceiling", "unassessed", "missing_budget", "insufficient"], r.planning_status) &&
        alltrue([for n in [r.planned_remaining_ipv4, r.required_free_ipv4] : n == null ? true : floor(n) == n && n >= 0 && n <= pow(2, 32 - tonumber(split("/", r.cidr_block)[1])) - 5])
    ]), false)
    error_message = "Require consistent scoped warehouse_network_reference metadata from its designated producer."
  }
}

variable "warehouse_endpoint_reference" {
  type = object({
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    connection = object({
      interface_version = number
      vpc_id            = string
      gateway = map(object({
        endpoint_id                         = string, service_name = string, endpoint_type = string, prefix_list_id = string
        configured_warehouse_route_table_id = string, configured_route_table_ids = list(string)
        observed_route_table_ids            = list(string), policy_mode = string, configured_policy_sha256 = string
      }))
      interface = map(object({
        endpoint_id        = string, service_name = string, endpoint_type = string, private_dns_enabled = bool
        security_group_ids = list(string), configured_source_private_subnet_keys = list(string)
        policy_mode        = string, configured_policy_sha256 = string
      }))
    })
  })
  default = null

  validation {
    condition = try(alltrue([
      for wh_endpoints in [try(concat(
        [for e in var.warehouse_endpoint_reference.connection.gateway : e.endpoint_id],
        [for e in var.warehouse_endpoint_reference.connection.interface : e.endpoint_id]
        ), [])] : (
        var.warehouse_endpoint_reference == null ? true : try(
          var.warehouse_endpoint_reference.scope == var.scope && var.warehouse_endpoint_reference.activation_permitted == false &&
          var.warehouse_endpoint_reference.connection.interface_version == 1 && var.warehouse_endpoint_reference.connection.vpc_id == var.warehouse_network_reference.vpc_id &&
          length(wh_endpoints) <= 128 && length(distinct(wh_endpoints)) == length(wh_endpoints) &&
          alltrue([for id in wh_endpoints : can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
          alltrue([for k, e in var.warehouse_endpoint_reference.connection.gateway :
            e.service_name == "com.amazonaws.${var.scope.region}.${k}" && e.endpoint_type == "Gateway" &&
            can(regex("^pl-([0-9a-f]{8}|[0-9a-f]{17})$", e.prefix_list_id)) &&
            contains(["structured", "legacy"], e.policy_mode) && can(regex("^[0-9a-f]{64}$", e.configured_policy_sha256)) &&
            (e.configured_warehouse_route_table_id == null ? true : contains(e.configured_route_table_ids, e.configured_warehouse_route_table_id)) &&
            alltrue([for ids in [e.configured_route_table_ids, e.observed_route_table_ids] :
              length(distinct(ids)) == length(ids) && alltrue([for id in ids : can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
            ])
          ]) &&
          alltrue([for k, e in var.warehouse_endpoint_reference.connection.interface :
            e.service_name == "com.amazonaws.${var.scope.region}.${k}" && e.endpoint_type == "Interface" &&
            length(e.security_group_ids) > 0 && length(distinct(e.security_group_ids)) == length(e.security_group_ids) &&
            alltrue([for id in e.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
            length(distinct(e.configured_source_private_subnet_keys)) == length(e.configured_source_private_subnet_keys) &&
            alltrue([for key in e.configured_source_private_subnet_keys : contains(keys(local.wh_private), key)]) &&
            (e.policy_mode == "scoped" ? can(regex("^[0-9a-f]{64}$", e.configured_policy_sha256)) : e.policy_mode == "service_default" && e.configured_policy_sha256 == null)
        ]), false)
      )
    ]), false)
    error_message = "Require consistent scoped warehouse_endpoint_reference metadata from its designated producer."
  }
}

variable "warehouse_compute_reference" {
  type = object({
    schema_version = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id         = string, cluster_name = string, cluster_arn = string, node_security_group_id = string
  })
  default = null

  validation {
    condition = var.warehouse_compute_reference == null ? true : try(
      var.warehouse_compute_reference.schema_version == 1 && var.warehouse_compute_reference.status == "BLOCKED" && var.warehouse_compute_reference.scope == var.scope &&
      var.warehouse_compute_reference.vpc_id == var.warehouse_network_reference.vpc_id &&
      can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$", var.warehouse_compute_reference.cluster_name)) &&
      var.warehouse_compute_reference.cluster_arn == "arn:${var.scope.partition}:eks:${var.scope.region}:${var.scope.account_id}:cluster/${var.warehouse_compute_reference.cluster_name}" &&
    can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.warehouse_compute_reference.node_security_group_id)), false)
    error_message = "Require consistent scoped warehouse_compute_reference metadata from its designated producer."
  }
}

variable "warehouse_storage_reference" {
  type = object({
    schema_version        = number, status = string, scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    buckets               = map(object({ bucket_name = string, bucket_arn = string }))
    kms_domain_by_purpose = map(string)
  })
  default = null

  validation {
    condition = var.warehouse_storage_reference == null ? true : try(
      var.warehouse_storage_reference.schema_version == 1 && var.warehouse_storage_reference.status == "BLOCKED" && var.warehouse_storage_reference.scope == var.scope &&
      length(var.warehouse_storage_reference.buckets) <= 100 && length(distinct([for b in var.warehouse_storage_reference.buckets : b.bucket_arn])) == length(var.warehouse_storage_reference.buckets) &&
      alltrue([for k, b in var.warehouse_storage_reference.buckets :
        can(regex("^[a-z0-9-]{1,64}$", k)) && can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", b.bucket_name)) &&
        !strcontains(b.bucket_name, "..") && b.bucket_arn == "arn:${var.scope.partition}:s3:::${b.bucket_name}" &&
        (contains(["data-raw", "data-processed", "data-artifacts"], k) ? var.warehouse_storage_reference.kms_domain_by_purpose[k] == "data" : true)
    ]), false)
    error_message = "Require consistent scoped warehouse_storage_reference metadata from its designated producer."
  }
}

variable "warehouse_key_ref" {
  type = object({
    keys = map(object({ key_arn = string, alias_name = string }))
  })
  default = null

  validation {
    condition = var.warehouse_key_ref == null ? true : try(
      toset(keys(var.warehouse_key_ref.keys)) == toset(["logs", "data", "ops", "security", "backup", "eks-secrets"]) &&
      length(distinct([for k in var.warehouse_key_ref.keys : k.key_arn])) == 6 &&
      alltrue([for domain, k in var.warehouse_key_ref.keys :
        can(regex("^arn:${var.scope.partition}:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k.key_arn)) && k.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}"
    ]), false)
    error_message = "Require consistent scoped warehouse_key_ref metadata from its designated producer."
  }
}

variable "warehouse_identity_ref" {
  type = object({
    roles = map(string), permission_boundary_arn = string
  })
  default = null

  validation {
    condition = var.warehouse_identity_ref == null ? true : try(
      length(var.warehouse_identity_ref.roles) > 0 && length(var.warehouse_identity_ref.roles) <= 256 &&
      can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.warehouse_identity_ref.permission_boundary_arn)) &&
    alltrue([for k, arn in var.warehouse_identity_ref.roles : can(regex("^[a-zA-Z0-9_-]{1,128}$", k)) && length(arn) <= 2048 && can(regex("^arn:${var.scope.partition}:iam::${var.scope.account_id}:role/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,64}$", arn))]), false)
    error_message = "Require consistent scoped warehouse_identity_ref metadata from its designated producer."
  }
}

locals {
  wh_endpoints = try(concat(
    [for e in var.warehouse_endpoint_reference.connection.gateway : e.endpoint_id],
    [for e in var.warehouse_endpoint_reference.connection.interface : e.endpoint_id]
  ), [])
  wh_s3         = try(var.warehouse_endpoint_reference.connection.gateway["s3"], null)
  wh_interfaces = try(var.warehouse_endpoint_reference.connection.interface, {})
  wh_private    = try({ for r in var.warehouse_network_reference.subnets : r.subnet_key => r if r.tier == "private" }, {})
  wh_data       = try({ for k, b in var.warehouse_storage_reference.buckets : k => b if contains(["data-raw", "data-processed"], k) }, {})
  wh_data_key   = try(var.warehouse_key_ref.keys["data"].key_arn, null)
  wh_log_key    = try(var.warehouse_key_ref.keys["logs"].key_arn, null)
  wh_vpc        = try(var.warehouse_network_reference.vpc_id, null)
}

locals {
  wh_catalog       = try(var.warehouse_processing_design.catalog, null)
  wh_quality       = try(var.warehouse_processing_design.quality, null)
  wh_emr           = try(var.warehouse_processing_design.emr, null)
  wh_mwaa          = try(var.warehouse_processing_design.mwaa, null)
  wh_delivery      = try(var.operator_inputs.mwaa_delivery, null)
  wh_plan          = try(jsondecode(local.wh_delivery.publication_plan_json), null)
  wh_roles         = try(var.warehouse_identity_ref.roles, {})
  wh_services      = toset(concat(local.wh_emr == null ? [] : ["emr"], local.wh_mwaa == null ? [] : ["mwaa"]))
  wh_subnet_keys   = { for svc in local.wh_services : svc => var.warehouse_processing_design[svc].subnet_keys }
  wh_endpoint_keys = { for svc in local.wh_services : svc => var.warehouse_processing_design[svc].endpoint_service_keys }
  wh_processing_roles = try(concat(
    [for svc in local.wh_services : local.wh_roles[var.warehouse_processing_design[svc].execution_role_key]],
    local.wh_quality == null ? [] : distinct([for q in local.wh_quality : local.wh_roles[q.evaluation_role_key]])
  ), null)
  wh_spark_valid = var.spark_job == null ? false : try(length(var.spark_job.manifest_json) <= 16384 &&
    sha256(var.spark_job.manifest_json) == var.spark_job.manifest_sha256 &&
    local.spark_manifest.scope.project == var.scope.project &&
    local.spark_manifest.scope.account_id == var.scope.account_id &&
    local.spark_manifest.scope.region == var.scope.region &&
    local.spark_manifest.scope.environment == var.scope.environment &&
    local.spark_manifest.scope.partition == var.scope.partition &&
    local.spark_manifest.schema == "emr-spark-versioned-job-v1" &&
    can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", local.spark_manifest.bucket_arn)) &&
    can(regex("^([A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*[.]py$", local.spark_manifest.key)) &&
    length(local.spark_manifest.key) <= 1024 &&
    can(regex("^[A-Za-z0-9._~+/-]+$", local.spark_manifest.version_id)) &&
    length(local.spark_manifest.version_id) <= 1024 &&
    local.spark_manifest.version_id != "null" &&
    can(regex("^[0-9a-f]{64}$", local.spark_manifest.sha256)) &&
    endswith(local.spark_manifest.key, format("/%s/validate_parquet.py", local.spark_manifest.sha256)) &&
    can(regex("^[0-9a-f]{64}$", local.spark_manifest.contract_sha256)) &&
    can(regex("^[A-Za-z0-9_-]+[.]json$", local.spark_manifest.contract_filename)) &&
    startswith(local.spark_manifest.execution_role_arn, format("arn:%s:iam::%s:role/", var.scope.partition, var.scope.account_id)) &&
    can(regex("^arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]+$", local.spark_manifest.execution_role_arn)) &&
    can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", local.spark_manifest.contract_bucket_arn)) &&
    can(regex("^([A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*[.]json$", local.spark_manifest.contract_key)) &&
    length(local.spark_manifest.contract_key) <= 1024 &&
    endswith(local.spark_manifest.contract_key, format("/%s/%s", local.spark_manifest.contract_sha256, local.spark_manifest.contract_filename)) &&
    can(regex("^[A-Za-z0-9._~+/-]+$", local.spark_manifest.contract_version_id)) &&
    length(local.spark_manifest.contract_version_id) <= 1024 &&
  local.spark_manifest.contract_version_id != "null", false)
  wh_delivery_valid = local.wh_delivery == null ? false : try(length(local.wh_delivery.publication_plan_json) <= 32768 &&
    sha256(local.wh_delivery.publication_plan_json) == local.wh_delivery.publication_plan_sha256 &&
    local.wh_plan.schema == "warehouse-dbt-publication-plan-v1" &&
    can(regex("^[0-9]{12}$", local.wh_delivery.bucket_owner_account_id)) &&
    jsonencode(local.wh_plan.scope) == jsonencode(var.scope) &&
    local.wh_plan.source_bucket_arn == local.wh_delivery.bucket_arn &&
    local.wh_plan.dag_s3_path == local.wh_delivery.dag_s3_path &&
    local.wh_plan.startup_script_s3_path == local.wh_delivery.startup_script_s3_path &&
    local.wh_plan.package_s3_key == local.wh_delivery.package_s3_key &&
    local.wh_delivery.package_s3_key == format("%s/warehouse-dbt.package.json", local.wh_delivery.dag_s3_path) &&
    local.wh_plan.package_local_path == "/usr/local/airflow/dags/warehouse-dbt.package.json" &&
    toset(keys(local.wh_plan.writer_roles)) == toset(["Code", "Package", "Trust"]) &&
    length(toset(values(local.wh_plan.writer_roles))) == 3 &&
    toset(keys(local.wh_plan.writer_identity_policies)) == toset(values(local.wh_plan.writer_roles)) &&
    alltrue([for arn in concat(values(local.wh_plan.writer_roles), [local.wh_delivery.execution_role_arn]) : startswith(arn, format("arn:%s:iam::%s:role/", var.scope.partition, var.scope.account_id))]) &&
    !contains(values(local.wh_plan.writer_roles), local.wh_delivery.execution_role_arn) &&
    toset(local.wh_plan.destinations.Code) == toset([for name in ["warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py"] : format("%s/%s/%s", local.wh_delivery.bucket_arn, local.wh_delivery.dag_s3_path, name)]) &&
    toset(local.wh_plan.destinations.Package) == toset([format("%s/%s", local.wh_delivery.bucket_arn, local.wh_delivery.package_s3_key)]) &&
    toset(local.wh_plan.destinations.Trust) == toset([format("%s/%s", local.wh_delivery.bucket_arn, local.wh_delivery.startup_script_s3_path)]) &&
    toset(keys(local.wh_plan.code_sha256)) == toset(["warehouse_dbt.py", "warehouse_dbt_discovery.py", "warehouse_dbt_deployment.py"]) &&
    alltrue([for sha in values(local.wh_plan.code_sha256) : can(regex("^[a-f0-9]{64}$", sha))]) &&
    local.wh_plan.bucket_policy.Version == "2012-10-17" &&
    length(local.wh_plan.bucket_policy.Statement) == 11 &&
  alltrue([for row in local.wh_plan.bucket_policy.Statement : row.Effect == "Deny"]), false)
}

variable "warehouse_processing_design" {
  type = object({
    catalog = optional(object({
      database_name    = string
      database_purpose = string
      database_prefix  = string
      tables = map(object({
        purpose           = string
        prefix            = string
        columns           = list(object({ name = string, type = string }))
        partition_keys    = optional(list(object({ name = string, type = string })), [])
        definition_sha256 = string
      }))
    }))
    quality = optional(map(object({
      name                = string
      table_key           = string
      ruleset             = string
      ruleset_sha256      = string
      evaluation_role_key = string
    })))
    emr = optional(object({
      name                   = string
      approved_release_label = string
      subnet_keys            = set(string)
      endpoint_service_keys  = set(string)
      execution_role_key     = string
      cpu_vcpu               = number
      memory_gb              = number
      disk_gb                = number
      idle_timeout_minutes   = number
      read_locations         = map(string) # purpose => exact prefix
      write_locations        = map(string)
      catalog_table_keys     = set(string)
    }))
    mwaa = optional(object({
      name                     = string
      approved_airflow_version = string
      environment_class        = string
      subnet_keys              = set(string)
      endpoint_service_keys    = set(string)
      execution_role_key       = string
    }))
  })
  default = null

  validation {
    condition     = var.warehouse_processing_design == null
    error_message = "M2a draft only. warehouse_processing_design must remain null pending authorization."
  }

  validation {
    condition = try(alltrue([
      for wh_catalog in [try(var.warehouse_processing_design.catalog, null)] : alltrue([
        for wh_emr in [try(var.warehouse_processing_design.emr, null)] : alltrue([
          for wh_mwaa in [try(var.warehouse_processing_design.mwaa, null)] : alltrue([
            for wh_services in [toset(concat(wh_emr == null ? [] : ["emr"], wh_mwaa == null ? [] : ["mwaa"]))] : alltrue([
              for wh_endpoint_keys in [{ for svc in wh_services : svc => var.warehouse_processing_design[svc].endpoint_service_keys }] : alltrue([
                for wh_quality in [try(var.warehouse_processing_design.quality, null)] : alltrue([
                  for wh_processing_roles in [try(concat(
                    [for svc in wh_services : local.wh_roles[var.warehouse_processing_design[svc].execution_role_key]],
                    wh_quality == null ? [] : distinct([for q in wh_quality : local.wh_roles[q.evaluation_role_key]])
                    ), null)] : alltrue([
                    for wh_subnet_keys in [{ for svc in wh_services : svc => var.warehouse_processing_design[svc].subnet_keys }] : (
                      var.warehouse_processing_design == null ? true : try(
                        var.configuration == null && (wh_catalog != null || length(wh_services) > 0) &&
                        length(distinct(wh_processing_roles)) == length(wh_processing_roles) &&
                        alltrue([for svc in wh_services :
                          length(wh_subnet_keys[svc]) >= 1 && length(wh_subnet_keys[svc]) <= 16 &&
                          (svc != "mwaa" || length(wh_subnet_keys[svc]) == 2) &&
                          length(distinct([for k in wh_subnet_keys[svc] : local.wh_private[k].availability_zone_id])) == length(wh_subnet_keys[svc]) &&
                          alltrue([for k in wh_subnet_keys[svc] : contains(local.wh_s3.configured_route_table_ids, local.wh_private[k].route_table_id)]) &&
                          length(wh_endpoint_keys[svc]) > 0 && length(wh_endpoint_keys[svc]) <= 64 &&
                          alltrue([for k in wh_endpoint_keys[svc] :
                            local.wh_interfaces[k].private_dns_enabled && length(local.wh_interfaces[k].security_group_ids) == 1
                          ])
                      ]), false)
                    )
                  ])
                ])
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Select scoped processing services with distinct roles, private AZs, S3 routes and explicitly selected private DNS endpoints."
  }

  validation {
    condition = try(alltrue([
      for wh_catalog in [try(var.warehouse_processing_design.catalog, null)] : alltrue([
        for wh_quality in [try(var.warehouse_processing_design.quality, null)] : (
          wh_catalog == null ? var.warehouse_processing_design == null || wh_quality == null : try(
            can(regex("^[a-z][a-z0-9_]{0,62}$", wh_catalog.database_name)) &&
            contains(keys(local.wh_data), wh_catalog.database_purpose) &&
            can(regex("^[a-z0-9][a-z0-9/_=-]{0,198}/$", wh_catalog.database_prefix)) && !strcontains(wh_catalog.database_prefix, "//") &&
            length(wh_catalog.tables) > 0 && length(wh_catalog.tables) <= 100 &&
            alltrue([for name, t in wh_catalog.tables :
              can(regex("^[a-z][a-z0-9_]{0,62}$", name)) &&
              length(t.columns) > 0 &&
              length(t.columns) <= 1000 &&
              length(t.partition_keys) <= 100 &&
              length(distinct([for c in concat(t.columns, t.partition_keys) : c.name])) == length(t.columns) + length(t.partition_keys) &&
              alltrue([for c in concat(t.columns, t.partition_keys) : can(regex("^[a-z][a-z0-9_]{0,62}$", c.name))]) &&
              alltrue([for c in t.columns : contains(["string", "boolean", "tinyint", "smallint", "int", "bigint", "float", "double", "date", "timestamp", "binary"], c.type) || try(can(regex("^decimal[(]([1-9]|[12][0-9]|3[0-8]),(0|[1-9][0-9]?)[)]$", c.type)) &&
              tonumber(split(",", trimsuffix(trimprefix(c.type, "decimal("), ")"))[1]) <= tonumber(split(",", trimsuffix(trimprefix(c.type, "decimal("), ")"))[0]), false)]) &&
              alltrue([for c in t.partition_keys : contains(["string", "boolean", "tinyint", "smallint", "int", "bigint", "float", "double", "date", "timestamp"], c.type)]) &&
              contains(keys(local.wh_data), t.purpose) && can(regex("^[a-z0-9][a-z0-9/_=-]{0,198}/$", t.prefix)) && !strcontains(t.prefix, "//") &&
              alltrue([for other, u in wh_catalog.tables : other == name || u.purpose != t.purpose || !startswith(t.prefix, u.prefix)]) &&
              t.definition_sha256 == sha256(jsonencode({
                name = name, purpose = t.purpose, prefix = t.prefix, columns = t.columns, partition_keys = t.partition_keys
              }))
          ]), false)
        )
      ])
    ]), false)
    error_message = "Require scoped, disjoint Parquet locations and reviewed ordered definitions with unique supported columns and partitions."
  }

  validation {
    condition = try(alltrue([
      for wh_catalog in [try(var.warehouse_processing_design.catalog, null)] : alltrue([
        for wh_quality in [try(var.warehouse_processing_design.quality, null)] : (
          try(var.warehouse_processing_design.quality, null) == null ? true : try(
            length(wh_quality) > 0 && length(wh_quality) <= 100 &&
            length(distinct([for q in wh_quality : q.name])) == length(wh_quality) &&
            alltrue([for id, q in wh_quality :
              can(regex("^[A-Za-z0-9_-]{1,128}$", id)) &&
              can(regex("^[A-Za-z0-9_-]{1,255}$", q.name)) && trimspace(q.ruleset) != "" && length(q.ruleset) <= 65536 && !strcontains(q.ruleset, jsondecode("\"\\u0000\"")) && sha256(q.ruleset) == q.ruleset_sha256 &&
              contains(keys(wh_catalog.tables), q.table_key) && contains(keys(local.wh_roles), q.evaluation_role_key)
          ]), false)
        )
      ])
    ]), false)
    error_message = "Quality requires selected catalog tables, unique rulesets, exact DQDL digests and scoped evaluation roles."
  }

  validation {
    condition = try(alltrue([
      for wh_catalog in [try(var.warehouse_processing_design.catalog, null)] : alltrue([
        for wh_emr in [try(var.warehouse_processing_design.emr, null)] : (
          try(var.warehouse_processing_design.emr, null) == null ? true : try(
            can(regex("^[A-Za-z0-9_-]{1,64}$", wh_emr.name)) &&
            can(regex("^emr-(spark-)?[0-9][A-Za-z0-9._-]{0,60}$", wh_emr.approved_release_label)) &&
            wh_emr.cpu_vcpu > 0 &&
            floor(wh_emr.cpu_vcpu) == wh_emr.cpu_vcpu &&
            wh_emr.memory_gb > 0 &&
            floor(wh_emr.memory_gb) == wh_emr.memory_gb &&
            wh_emr.disk_gb > 0 &&
            floor(wh_emr.disk_gb) == wh_emr.disk_gb &&
            wh_emr.idle_timeout_minutes > 0 &&
            floor(wh_emr.idle_timeout_minutes) == wh_emr.idle_timeout_minutes &&
            wh_emr.idle_timeout_minutes <= 1440 &&
            local.wh_spark_valid && local.spark_manifest.execution_role_arn == local.wh_roles[wh_emr.execution_role_key] &&
            local.spark_manifest.bucket_arn == var.warehouse_storage_reference.buckets["data-artifacts"].bucket_arn &&
            local.spark_manifest.contract_bucket_arn == local.spark_manifest.bucket_arn &&
            length(wh_emr.read_locations) > 0 && length(wh_emr.write_locations) > 0 &&
            alltrue([for locations in [wh_emr.read_locations, wh_emr.write_locations] :
              alltrue([for purpose, prefix in locations :
                contains(keys(local.wh_data), purpose) && can(regex("^[a-z0-9][a-z0-9/_=-]{0,198}/$", prefix)) && !strcontains(prefix, "//")
              ])
            ]) &&
            alltrue([for purpose, w in wh_emr.write_locations :
              alltrue([for source, r in wh_emr.read_locations : purpose != source || (!startswith(w, r) && !startswith(r, w))])
            ]) &&
            alltrue([for k in wh_emr.catalog_table_keys :
              wh_emr.read_locations[wh_catalog.tables[k].purpose] == wh_catalog.tables[k].prefix
            ]) &&
            alltrue([for purpose, r in wh_emr.read_locations :
              alltrue([for key, t in try(wh_catalog.tables, {}) :
                purpose != t.purpose || (!startswith(r, t.prefix) && !startswith(t.prefix, r)) || (r == t.prefix && contains(wh_emr.catalog_table_keys, key))
              ])
          ]), false)
        )
      ])
    ]), false)
    error_message = "EMR requires an admitted Spark manifest, scoped role, explicit capacities and disjoint data paths matching selected catalog tables."
  }

  validation {
    condition = try(alltrue([
      for wh_mwaa in [try(var.warehouse_processing_design.mwaa, null)] : (
        try(var.warehouse_processing_design.mwaa, null) == null ? true : try(
          var.redshift_warehouse != null && local.wh_delivery_valid && local.wh_data_key != null &&
          can(regex("^[A-Za-z][A-Za-z0-9_-]{0,79}$", wh_mwaa.name)) &&
          can(regex("^[0-9]+[.][0-9]+[.][0-9]+$", wh_mwaa.approved_airflow_version)) &&
          can(regex("^mw1[.][a-z0-9]{1,24}$", wh_mwaa.environment_class)) &&
          local.wh_roles[wh_mwaa.execution_role_key] == local.wh_delivery.execution_role_arn &&
          !contains([for b in var.warehouse_storage_reference.buckets : b.bucket_arn], local.wh_delivery.bucket_arn) &&
          sha256(local.wh_delivery.external_owner_receipt_json) == local.wh_delivery.approved_external_owner_receipt_sha256 &&
        can(jsondecode(local.wh_delivery.external_owner_receipt_json)), false)
      )
    ]), false)
    error_message = "MWAA requires the warehouse, execution role, data key, approved publication plan and separate external owner receipt."
  }
}

locals {
  # Group reviewed endpoint references by SG, then use the first service key
  # as the stable rule identity when several services share that SG.
  wh_destinations = try({ for svc in local.wh_services : svc => {
    for key in sort(tolist(local.wh_endpoint_keys[svc])) : one(local.wh_interfaces[key].security_group_ids) => key...
  } }, {})
  wh_endpoint_rules = merge({}, [for svc, groups in local.wh_destinations : {
    for sg, services in groups : "${svc}/${services[0]}" => { service = svc, sg = sg }
  }]...)
  wh_mwaa_ports = local.wh_mwaa == null ? {} : { "443" = 443, "5432" = 5432 }
  wh_prefix     = "${var.scope.project}-${var.scope.environment}"
}

resource "aws_security_group" "warehouse_processing" {
  for_each = local.wh_services
  vpc_id   = local.wh_vpc
  name     = "${local.wh_prefix}-sg-${each.key}"
  tags     = { Name = "${local.wh_prefix}-sg-${each.key}", service = "sg" }
}

resource "aws_vpc_security_group_egress_rule" "warehouse_processing_s3" {
  for_each          = local.wh_services
  security_group_id = aws_security_group.warehouse_processing[each.key].id
  prefix_list_id    = try(local.wh_s3.prefix_list_id, null)
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  tags              = { Name = "${local.wh_prefix}-sg-${each.key}-out-s3", service = "sg" }
}

resource "aws_vpc_security_group_egress_rule" "warehouse_processing_endpoint" {
  for_each                     = local.wh_endpoint_rules
  security_group_id            = aws_security_group.warehouse_processing[each.value.service].id
  referenced_security_group_id = each.value.sg
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = { Name = "${local.wh_prefix}-sg-${each.key}", service = "sg" }
}

resource "aws_vpc_security_group_ingress_rule" "mwaa_self" {
  for_each                     = local.wh_mwaa_ports
  security_group_id            = aws_security_group.warehouse_processing["mwaa"].id
  referenced_security_group_id = aws_security_group.warehouse_processing["mwaa"].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = { Name = "${local.wh_prefix}-sg-mwaa-ingress-self-${each.key}", service = "sg" }
}

resource "aws_vpc_security_group_egress_rule" "mwaa_self" {
  for_each                     = local.wh_mwaa_ports
  security_group_id            = aws_security_group.warehouse_processing["mwaa"].id
  referenced_security_group_id = aws_security_group.warehouse_processing["mwaa"].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  tags                         = { Name = "${local.wh_prefix}-sg-mwaa-egress-self-${each.key}", service = "sg" }
}

locals {
  wh_prepared_subnets = { for svc in local.wh_services : svc => try([
    for k in sort(tolist(local.wh_subnet_keys[svc])) : local.wh_private[k].subnet_id
  ], null) }

  warehouse_prepared = var.warehouse_processing_design == null ? null : {
    glue_catalog = local.wh_catalog == null ? null : {
      database_name = local.wh_catalog.database_name
      location_uri  = try("s3://${local.wh_data[local.wh_catalog.database_purpose].bucket_name}/${local.wh_catalog.database_prefix}", null)
      tables = { for name, t in local.wh_catalog.tables : name => {
        location_uri      = try("s3://${local.wh_data[t.purpose].bucket_name}/${t.prefix}", null)
        columns           = t.columns
        partition_keys    = t.partition_keys
        definition_sha256 = t.definition_sha256
      } }
    }

    glue_data_quality = local.wh_quality == null ? null : {
      for k, q in local.wh_quality : k => {
        name                = q.name
        table_key           = q.table_key
        ruleset             = q.ruleset
        ruleset_sha256      = q.ruleset_sha256
        evaluation_role_arn = try(local.wh_roles[q.evaluation_role_key], null)
      }
    }

    emr_serverless = local.wh_emr == null ? null : {
      name                   = local.wh_emr.name
      approved_release_label = local.wh_emr.approved_release_label
      subnet_ids             = local.wh_prepared_subnets["emr"]
      security_group_ids     = [aws_security_group.warehouse_processing["emr"].id]
      execution_role_arn     = try(local.wh_roles[local.wh_emr.execution_role_key], null)
      cpu_vcpu               = local.wh_emr.cpu_vcpu
      memory_gb              = local.wh_emr.memory_gb
      disk_gb                = local.wh_emr.disk_gb
      idle_timeout_minutes   = local.wh_emr.idle_timeout_minutes
      log_key_arn            = local.wh_log_key
    }

    mwaa_environment = local.wh_mwaa == null ? null : {
      name                        = local.wh_mwaa.name
      approved_airflow_version    = local.wh_mwaa.approved_airflow_version
      environment_class           = local.wh_mwaa.environment_class
      subnet_ids                  = local.wh_prepared_subnets["mwaa"]
      security_group_ids          = [aws_security_group.warehouse_processing["mwaa"].id]
      execution_role_arn          = try(local.wh_roles[local.wh_mwaa.execution_role_key], null)
      kms_key_arn                 = local.wh_data_key
      source_bucket_arn           = try(local.wh_delivery.bucket_arn, null)
      dag_path                    = try(local.wh_delivery.dag_s3_path, null)
      requirements_path           = try(local.wh_delivery.requirements_s3_path, null)
      requirements_object_version = try(local.wh_delivery.requirements_s3_object_version, null)
      startup_script = {
        path           = try(local.wh_delivery.startup_script_s3_path, null)
        object_version = try(local.wh_delivery.startup_script_s3_object_version, null)
      }
    }
  }
}

output "warehouse_processing_candidate" {
  description = "Source metadata only. No job, publication or evaluation is authorized."
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    resources            = module.composition.warehouse_processing_resources_candidate
    activation_permitted = false
    catalog_table_keys   = try(sort(tolist(local.wh_emr.catalog_table_keys)), [])
    spark_job            = local.wh_emr == null || !local.wh_spark_valid ? null : { entry_point = format("s3://%s/%s", split(":::", local.spark_manifest.bucket_arn)[1], local.spark_manifest.key), entry_point_version_id = local.spark_manifest.version_id, entry_point_sha256 = local.spark_manifest.sha256, contract_object = { bucket_arn = local.spark_manifest.contract_bucket_arn, key = local.spark_manifest.contract_key, version_id = local.spark_manifest.contract_version_id, sha256 = local.spark_manifest.contract_sha256, staged_filename = local.spark_manifest.contract_filename }, execution_role_arn = local.spark_manifest.execution_role_arn, entry_point_arguments = ["--contract", local.spark_manifest.contract_filename, "--reviewed-sha256", local.spark_manifest.contract_sha256] }
    data_locations = local.wh_emr == null ? null : {
      for direction, locations in { read = local.wh_emr.read_locations, write = local.wh_emr.write_locations } :
      direction => { for purpose, prefix in locations : purpose => {
        bucket_name = try(local.wh_data[purpose].bucket_name, null)
        bucket_arn  = try(local.wh_data[purpose].bucket_arn, null)
        prefix      = prefix
      } }
    }
  }
}
