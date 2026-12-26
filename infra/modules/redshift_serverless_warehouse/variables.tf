variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "network" {
  description = <<-EOT
    Isolated warehouse subnets (network root output network_data_tier.warehouse_*), with
    CIDR and AZ ID, the Region's supported Redshift Serverless AZ IDs (external fact,
    supplied by the root) and the security groups allowed to open SQL connections
    (dbt / application pods). s3_prefix_list_id is the S3 gateway endpoint prefix list,
    used for the enhanced-VPC-routing egress rule.
  EOT
  type = object({
    vpc_id                            = string
    subnets                           = map(object({ id = string, cidr_block = string, az_id = string }))
    supported_az_ids                  = set(string)
    allowed_source_security_group_ids = map(string)
    s3_prefix_list_id                 = optional(string)
    endpoint_security_group_id        = optional(string)
  })
  validation {
    condition = try(
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.vpc_id)) &&
      length(var.network.subnets) >= 2 &&
      length(distinct([for s in var.network.subnets : s.id])) == length(var.network.subnets) &&
      length(distinct([for s in var.network.subnets : s.az_id])) == length(var.network.subnets) &&
      alltrue([for az in var.network.supported_az_ids : can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", az))]) &&
      alltrue([for s in var.network.subnets : cidrsubnet(s.cidr_block, 0, 0) == s.cidr_block && can(regex("/(1[6-9]|2[0-8])$", s.cidr_block))]) &&
      length(distinct(values(var.network.allowed_source_security_group_ids))) == length(var.network.allowed_source_security_group_ids) &&
      alltrue([for id in var.network.allowed_source_security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      (var.network.endpoint_security_group_id == null || can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.endpoint_security_group_id))) &&
    (var.network.s3_prefix_list_id == null || can(regex("^pl-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.s3_prefix_list_id))), false)
    error_message = "Require valid VPC, dedicated subnets in distinct supported AZs and distinct SQL source SGs."
  }
  validation {
    condition     = alltrue([for s in values(var.network.subnets) : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", s.id)) && contains(var.network.supported_az_ids, s.az_id) && can(cidrnetmask(s.cidr_block))]) && length(var.network.allowed_source_security_group_ids) >= 1
    error_message = "Warehouse subnets must be in supported AZ IDs; at least one approved SQL client security group is required."
  }
}

variable "enhanced_vpc_routing" {
  description = <<-EOT
    true: COPY/UNLOAD and other data traffic is forced through the VPC (S3 gateway
    endpoint, flow logs, endpoint and bucket policies apply). AWS requires three subnets
    in three or more AZs with EVR and two AZs without it
    (serverless-usage-considerations.html, checked 2026-12-12). false is the 2-AZ
    reference design and needs a recorded security exception approval (output
    security_exception); this module never records that approval itself.
  EOT
  type        = bool
}

variable "capacity" {
  description = "Base and maximum RPUs. Base 4-512 (step 8 from 8) or 1024 where offered; max_capacity caps scaling cost."
  type = object({
    base_rpu = number
    max_rpu  = number
  })
  validation {
    condition     = (var.capacity.base_rpu == 4 || var.capacity.base_rpu == 1024 || (var.capacity.base_rpu >= 8 && var.capacity.base_rpu <= 512 && var.capacity.base_rpu % 8 == 0)) && var.capacity.max_rpu >= var.capacity.base_rpu && var.capacity.max_rpu <= 5632
    error_message = "base_rpu must be 4, 8-512 in steps of 8, or 1024 (Regions that offer it); max_rpu must be at least base_rpu."
  }
}

variable "usage_limit" {
  description = "Compute usage limit (RPU-hours per period) and breach action: deactivate stops queries (cost cap), emit-metric and log only alert."
  type = object({
    rpu_hours     = number
    period        = string
    breach_action = string
  })
  validation {
    condition     = var.usage_limit.rpu_hours >= 1 && contains(["daily", "weekly", "monthly"], var.usage_limit.period) && contains(["log", "emit-metric", "deactivate"], var.usage_limit.breach_action)
    error_message = "usage_limit needs positive RPU-hours, a daily|weekly|monthly period and log|emit-metric|deactivate."
  }
}

variable "encryption" {
  description = "Customer managed KMS keys: namespace data and the Secrets Manager admin secret that Redshift manages (manage_admin_password; the value never enters Terraform)."
  type = object({
    namespace_kms_key_arn    = string
    admin_secret_kms_key_arn = string
  })
  validation {
    condition     = var.encryption.namespace_kms_key_arn != var.encryption.admin_secret_kms_key_arn && alltrue([for k in values(var.encryption) : can(regex("^arn:${var.expected_scope.partition}:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k))])
    error_message = "Both encryption keys must be KMS key ARNs (no aliases, no AWS owned keys)."
  }
}

variable "data_access" {
  description = "S3 access of the namespace default IAM role (COPY reads, UNLOAD writes) and the bucket KMS keys. The bucket policies (s3_purpose_buckets readers / writers) must name the same role."
  type = object({
    read_prefixes     = optional(map(set(string)), {})
    read_bucket_arns  = set(string)
    write_bucket_arns = optional(set(string), [])
    write_prefix      = optional(string, "unload/")
    kms_key_arns      = set(string)
  })
  validation {
    condition = try(
      length(var.data_access.kms_key_arns) > 0 &&
      alltrue([for k in var.data_access.kms_key_arns : can(regex("^arn:${var.expected_scope.partition}:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", k))]) &&
      length(var.data_access.write_prefix) <= 200 && !strcontains(var.data_access.write_prefix, "//") &&
      (length(var.data_access.read_prefixes) == 0 || toset(keys(var.data_access.read_prefixes)) == var.data_access.read_bucket_arns) &&
      alltrue([for b, prefixes in var.data_access.read_prefixes :
        length(prefixes) > 0 && length(prefixes) <= 100 && alltrue([for p in prefixes :
          can(regex("^[a-z0-9][a-z0-9/_=-]{0,198}/$", p)) && !strcontains(p, "//") &&
          (!contains(var.data_access.write_bucket_arns, b) || (!startswith(p, var.data_access.write_prefix) && !startswith(var.data_access.write_prefix, p)))
        ])
    ]), false)
    error_message = "Require scoped CMKs and exact, nonempty read prefixes separate from UNLOAD."
  }
  validation {
    condition     = length(var.data_access.read_bucket_arns) >= 1 && alltrue([for b in setunion(var.data_access.read_bucket_arns, var.data_access.write_bucket_arns) : can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", b))]) && can(regex("^[a-z0-9][a-z0-9/_-]*/$", var.data_access.write_prefix))
    error_message = "data_access needs bucket ARNs (no object wildcards) and a write prefix ending in /."
  }
}

variable "database_name" {
  description = "Initial database name."
  type        = string
  default     = "analytics"
  validation {
    condition     = can(regex("^[a-z][a-z0-9_]{0,62}$", var.database_name))
    error_message = "database_name must be a lowercase identifier."
  }
}

variable "admin_username" {
  description = "Admin user name (not secret). The password is generated and stored in Secrets Manager by Redshift."
  type        = string
  default     = "warehouse_admin"
  validation {
    condition     = can(regex("^[a-z][a-z0-9_]{0,62}$", var.admin_username)) && !contains(["admin", "rdsadmin", "redshift"], var.admin_username)
    error_message = "admin_username must be a lowercase identifier and not a reserved name."
  }
}

variable "max_query_execution_seconds" {
  description = "Workgroup max_query_execution_time; stops runaway queries (cost and contention). 0-86399."
  type        = number
  default     = 3600
  validation {
    condition     = var.max_query_execution_seconds >= 0 && var.max_query_execution_seconds <= 86399
    error_message = "max_query_execution_seconds must be 0-86399."
  }
}

variable "backup_tier" {
  description = "AWS Backup tier tag on the namespace (backup_protection selects backup=<tier>, env=<env>). null: native recovery points only."
  type        = string
  default     = "standard"
  validation {
    condition     = var.backup_tier == null || can(regex("^[a-z]{3,16}$", var.backup_tier))
    error_message = "backup_tier must be a short lowercase tier name or null."
  }
}

variable "tags" {
  description = "Additional tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}

variable "permissions_boundary_arn" {
  type    = string
  default = null
  validation {
    condition     = var.permissions_boundary_arn == null || can(regex("^arn:${var.expected_scope.partition}:iam::${var.expected_scope.account_id}:policy/([A-Za-z0-9+=,.@_-]+/)*[A-Za-z0-9+=,.@_-]{1,128}$", var.permissions_boundary_arn))
    error_message = "Require an IAM permissions boundary policy ARN in this account."
  }
}
