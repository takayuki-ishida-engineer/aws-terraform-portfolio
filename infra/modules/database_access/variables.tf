variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens, starting with a letter and ending with a letter or digit."
  }
}

variable "engine" {
  description = "Relational database OR selection (technology_selection relational_database): rds_postgresql or aurora_postgresql. Selects the parameter group type."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["rds_postgresql", "aurora_postgresql"], var.engine)
    error_message = "engine must be rds_postgresql or aurora_postgresql."
  }
}

variable "parameter_group_family" {
  description = "Explicit parameter group family matching the reviewed engine major version, for example postgres17 or aurora-postgresql17. Verify availability externally."
  type        = string
  nullable    = false
  validation {
    condition     = (var.engine == "rds_postgresql" && can(regex("^postgres[0-9]{2}$", var.parameter_group_family))) || (var.engine == "aurora_postgresql" && can(regex("^aurora-postgresql[0-9]{2}$", var.parameter_group_family)))
    error_message = "Use postgresNN for rds_postgresql and aurora-postgresqlNN for aurora_postgresql."
  }
}

variable "vpc_id" {
  description = "VPC of the database subnets (network root output)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "database_subnet_ids" {
  description = "Dedicated database subnet IDs by key (vpc_database_tier output database_subnet_ids). Two or more, in two or more AZs; AZ coverage is checked by AWS and by database_subnet_azs."
  type        = map(string)
  nullable    = false
  validation {
    condition     = length(var.database_subnet_ids) >= 2 && alltrue([for id in values(var.database_subnet_ids) : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) && length(distinct(values(var.database_subnet_ids))) == length(var.database_subnet_ids)
    error_message = "Supply at least two distinct database subnet IDs."
  }
}

variable "database_subnet_azs" {
  description = "Availability Zone per database subnet key (vpc_database_tier output database_subnet_azs)."
  type        = map(string)
  nullable    = false
  validation {
    condition     = toset(keys(var.database_subnet_azs)) == toset(keys(var.database_subnet_ids)) && length(distinct(values(var.database_subnet_azs))) >= 2 && alltrue([for az in values(var.database_subnet_azs) : can(regex("^${var.expected_scope.region}[a-z]$", az))])
    error_message = "database_subnet_azs must cover every subnet key, in two or more AZs of the expected Region."
  }
}

variable "approved_source_security_group_ids" {
  description = "Approved application sources, purpose => security group ID (for example eks-node). Only these reach TCP 5432. No CIDR or world source is accepted."
  type        = map(string)
  nullable    = false
  validation {
    condition = length(var.approved_source_security_group_ids) > 0 && length(var.approved_source_security_group_ids) <= 10 && length(distinct(values(var.approved_source_security_group_ids))) == length(var.approved_source_security_group_ids) && alltrue([for purpose, id in var.approved_source_security_group_ids :
      can(regex("^[a-z0-9]+(-[a-z0-9]+)*$", purpose)) && can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))
    ])
    error_message = "Supply 1-10 approved sources with unique IDs as lowercase-hyphen purpose => sg- ID."
  }
}

variable "additional_static_parameters" {
  description = "Optional reviewed extra parameters (pending-reboot). rds.force_ssl cannot be overridden."
  type        = map(string)
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for k in keys(var.additional_static_parameters) : lower(k) != "rds.force_ssl"]) && length(var.additional_static_parameters) <= 20
    error_message = "rds.force_ssl is module-fixed to 1; at most 20 additional parameters."
  }
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}
