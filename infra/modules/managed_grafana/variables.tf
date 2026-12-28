variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = try(contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id)) && var.expected_scope.account_id != "000000000000", false)
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix)) && try(endswith(var.name_prefix, "-${var.expected_scope.environment}"), false)
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens ending in the environment suffix."
  }
}

variable "grafana_version" {
  description = "Explicit reviewed Grafana major.minor supported by Amazon Managed Grafana (verify externally)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["9.4", "10.4", "12.4", "13.2"], var.grafana_version)
    error_message = "grafana_version must be an explicitly reviewed provider version (9.4, 10.4, 12.4 or 13.2)."
  }
}

variable "authentication_providers" {
  description = "User authentication: AWS_SSO (IAM Identity Center, external prerequisite) and/or SAML."
  type        = set(string)
  default     = ["AWS_SSO"]
  nullable    = false
  validation {
    condition     = length(var.authentication_providers) > 0 && length(setsubtract(var.authentication_providers, ["AWS_SSO", "SAML"])) == 0
    error_message = "authentication_providers must be a non-empty subset of AWS_SSO and SAML."
  }
}

variable "amp_workspace_arns" {
  description = "Exactly one selected same-scope AMP workspace from the composition producer."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.amp_workspace_arns) == (var.metrics_storage == "amazon_managed_prometheus" ? 1 : 0) && alltrue([for arn in var.amp_workspace_arns : can(regex("^arn:${var.expected_scope.partition}:aps:${var.expected_scope.region}:${var.expected_scope.account_id}:workspace/ws-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", arn))])
    error_message = "Supply one scoped AMP workspace only when AMP is selected."
  }
}

variable "cloudwatch_read" {
  description = "Grant Region-bounded CloudWatch metrics / Logs Insights read as a separate capability pending approval."
  type        = bool
  default     = false
  nullable    = false
}

variable "vpc_configuration" {
  description = "Private VPC connectivity of the workspace to data sources: 2-6 private subnets in two or more AZs and 1-5 security groups."
  type = object({
    subnet_ids         = set(string)
    security_group_ids = set(string)
  })
  nullable = false
  validation {
    condition = try(
      length(var.vpc_configuration.subnet_ids) >= 2 && length(var.vpc_configuration.subnet_ids) <= 6 &&
      length(var.vpc_configuration.security_group_ids) >= 1 && length(var.vpc_configuration.security_group_ids) <= 5 &&
      alltrue([for id in var.vpc_configuration.subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      alltrue([for id in var.vpc_configuration.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))]), false
    )
    error_message = "vpc_configuration needs 2-6 subnet IDs and 1-5 security group IDs."
  }
}

variable "network_access_vpce_ids" {
  description = "Interface VPC endpoints (grafana-workspace service) allowed to reach the workspace. Required: the workspace never accepts public access."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.network_access_vpce_ids) > 0 && length(var.network_access_vpce_ids) <= 5 && alltrue([for id in var.network_access_vpce_ids : can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "Supply 1-5 interface VPC endpoint IDs."
  }
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "metrics_storage" {
  type     = string
  nullable = false
  validation {
    condition     = contains(["amazon_managed_prometheus", "self_managed_prometheus"], var.metrics_storage)
    error_message = "Select a supported metrics store; private network reachability is separately attested."
  }
}

variable "network_binding" {
  description = "Non-secret network producer metadata pending independent scope and readiness evidence."
  type = object({
    vpc_id          = string
    account_id      = string
    region          = string
    partition       = string
    subnets         = map(object({ vpc_id = string, availability_zone_id = string, private = bool, available_ipv4 = number }))
    security_groups = map(object({ vpc_id = string }))
    workspace_endpoints = map(object({
      vpc_id = string, service_name = string, endpoint_type = string, state = string, private_dns_enabled = bool
    }))
    aps_workspace_endpoint = optional(object({
      id = string, vpc_id = string, service_name = string, endpoint_type = string, state = string, private_dns_enabled = bool
    }))
  })
  nullable = false

  validation {
    condition = try(
      var.network_binding.partition == var.expected_scope.partition &&
      var.network_binding.region == var.expected_scope.region &&
      var.network_binding.account_id == var.expected_scope.account_id &&
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.network_binding.vpc_id)) &&
      toset(keys(var.network_binding.subnets)) == var.vpc_configuration.subnet_ids &&
      toset(keys(var.network_binding.security_groups)) == var.vpc_configuration.security_group_ids &&
      toset(keys(var.network_binding.workspace_endpoints)) == var.network_access_vpce_ids &&
      alltrue([for sg in var.network_binding.security_groups : sg.vpc_id == var.network_binding.vpc_id]), false
    )
    error_message = "Network scope, VPC, security groups and all configured ID sets must match the producer."
  }
  validation {
    condition = try(
      length(distinct([for subnet in var.network_binding.subnets : subnet.availability_zone_id])) >= 2 &&
      alltrue([for subnet in var.network_binding.subnets :
        subnet.vpc_id == var.network_binding.vpc_id && subnet.private == true &&
        can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", subnet.availability_zone_id)) &&
        subnet.available_ipv4 >= 15 && floor(subnet.available_ipv4) == subnet.available_ipv4
      ]), false
    )
    error_message = "Require private subnets in the same VPC across at least two AZ IDs with at least 15 available IPv4 addresses each."
  }
  validation {
    condition = try(
      (var.metrics_storage != "amazon_managed_prometheus" ? var.network_binding.aps_workspace_endpoint == null : (
        can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", var.network_binding.aps_workspace_endpoint.id)) &&
        !contains(var.network_access_vpce_ids, var.network_binding.aps_workspace_endpoint.id) &&
      var.network_binding.aps_workspace_endpoint.service_name == "com.amazonaws.${var.expected_scope.region}.aps-workspaces")) &&
      alltrue([for ep in var.network_binding.workspace_endpoints :
        ep.service_name == "com.amazonaws.${var.expected_scope.region}.grafana-workspace"
      ]) &&
      # One object type for both kinds: mixed object types would become maps of strings, and then no boolean compares equal.
      alltrue([for ep in concat(
        [for item in var.network_binding.workspace_endpoints : { vpc_id = item.vpc_id, endpoint_type = item.endpoint_type, state = item.state, private_dns_enabled = item.private_dns_enabled }],
        [for item in var.network_binding.aps_workspace_endpoint[*] : { vpc_id = item.vpc_id, endpoint_type = item.endpoint_type, state = item.state, private_dns_enabled = item.private_dns_enabled }]
        ) :
        ep.vpc_id == var.network_binding.vpc_id && ep.endpoint_type == "Interface" &&
        ep.state == "available" && ep.private_dns_enabled == true
      ]), false
    )
    error_message = "Require separate available Grafana workspace and APS workspace interface endpoints with private DNS in the same VPC."
  }
}

variable "role_associations" {
  type     = map(object({ user_ids = set(string), group_ids = set(string) }))
  default  = {}
  nullable = false
  validation {
    condition = try(length(var.role_associations) == 0 || (
      contains(var.authentication_providers, "AWS_SSO") &&
      alltrue([for role, principals in var.role_associations :
        contains(["ADMIN", "EDITOR", "VIEWER"], role) &&
        length(principals.user_ids) + length(principals.group_ids) > 0 &&
        alltrue([for id in setunion(principals.user_ids, principals.group_ids) :
          can(regex("^([0-9a-f]{10}-)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", id))
        ])
      ])
    ), false)
    error_message = "Role associations require AWS_SSO and approved lowercase Identity Store IDs for each ADMIN, EDITOR or VIEWER entry."
  }
  validation {
    condition = try(alltrue([for domain in ["user_ids", "group_ids"] :
      length(distinct(flatten([for entry in var.role_associations : tolist(entry[domain])]))) ==
      sum(concat([0], [for entry in var.role_associations : length(entry[domain])]))
    ]), false)
    error_message = "A user or group cannot be assigned across multiple roles."
  }
}

variable "logs_key_arn" {
  description = "Existing logs-domain key for a new workspace only. An existing workspace requires separate replacement authority."
  type        = string
  default     = null
  validation {
    condition     = var.logs_key_arn == null ? true : can(regex("^arn:aws:kms:ca-central-1:${var.expected_scope.account_id}:key/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.logs_key_arn))
    error_message = "Use the scoped logs key ARN."
  }
}

variable "permissions_boundary_arn" {
  description = "Permissions boundary of the workspace role (class service of the permissions_boundaries module). Null keeps the role without a ceiling."
  type        = string
  default     = null
  validation {
    condition     = var.permissions_boundary_arn == null ? true : can(regex("^arn:aws:iam::[0-9]{12}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a customer managed policy ARN."
  }
}
