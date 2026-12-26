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
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "vpc_id" {
  description = "Existing VPC (network root output network.vpc_id)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "vpc_cidr" {
  description = "Primary IPv4 CIDR of that VPC (network root vpc_cidr). Used only to check that every database subnet lies inside it; AWS rejects overlap with existing subnets at create time."
  type        = string
  nullable    = false
  validation {
    condition = try(
      cidrnetmask(var.vpc_cidr) != "" && tonumber(split("/", var.vpc_cidr)[1]) >= 16 && tonumber(split("/", var.vpc_cidr)[1]) <= 28 &&
      cidrhost(var.vpc_cidr, 0) == split("/", var.vpc_cidr)[0],
    false)
    error_message = "vpc_cidr must be a canonical IPv4 network CIDR from /16 to /28."
  }
}

variable "database_subnets" {
  description = "Dedicated database subnets keyed by stable identity (for example db1, db2): canonical CIDR inside vpc_cidr and an Availability Zone. At least two AZs, the RDS / Aurora DB subnet group requirement."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  nullable = false

  validation {
    condition = alltrue([for key, subnet in var.database_subnets : can(regex("^[a-z][a-z0-9]{0,9}$", key)) && try(
      cidrnetmask(subnet.cidr_block) != "" &&
      tonumber(split("/", subnet.cidr_block)[1]) >= 16 &&
      tonumber(split("/", subnet.cidr_block)[1]) <= 28 &&
      cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0],
    false) && can(regex("^${var.expected_scope.region}[a-z]$", subnet.availability_zone))])
    error_message = "Every database subnet needs a short lowercase key, a canonical IPv4 /16-/28 CIDR and an AZ of the expected Region."
  }

  validation {
    condition     = length(distinct([for subnet in values(var.database_subnets) : subnet.availability_zone])) >= 2
    error_message = "Database subnets must span at least two Availability Zones (DB subnet group requirement)."
  }

  validation {
    # IPv4 containment: the subnet prefix is not shorter than the VPC prefix and both
    # addresses agree on the VPC prefix bits.
    condition = try(alltrue([for subnet in values(var.database_subnets) :
      tonumber(split("/", subnet.cidr_block)[1]) >= tonumber(split("/", var.vpc_cidr)[1]) &&
      floor(sum([for i, o in split(".", split("/", subnet.cidr_block)[0]) : tonumber(o) * pow(256, 3 - i)]) / pow(2, 32 - tonumber(split("/", var.vpc_cidr)[1]))) ==
      floor(sum([for i, o in split(".", split("/", var.vpc_cidr)[0]) : tonumber(o) * pow(256, 3 - i)]) / pow(2, 32 - tonumber(split("/", var.vpc_cidr)[1])))
    ]), false)
    error_message = "Every database subnet CIDR must lie inside vpc_cidr."
  }

  validation {
    condition     = length(distinct([for subnet in values(var.database_subnets) : subnet.cidr_block])) == length(var.database_subnets)
    error_message = "Database subnet CIDRs must be distinct."
  }

  validation {
    condition = try(alltrue(flatten([
      for i, first in values(var.database_subnets) : [
        for j, second in values(var.database_subnets) : i >= j ||
        cidrhost("${split("/", first.cidr_block)[0]}/${min(tonumber(split("/", first.cidr_block)[1]), tonumber(split("/", second.cidr_block)[1]))}", 0) !=
        cidrhost("${split("/", second.cidr_block)[0]}/${min(tonumber(split("/", first.cidr_block)[1]), tonumber(split("/", second.cidr_block)[1]))}", 0)
      ]
    ])), false)
    error_message = "Subnets within the same isolated tier must not overlap."
  }
}

# Pass 10 (R5 "[DB / DATA] Isolated DB tier and Redshift"): the same module builds the
# isolated warehouse tier, so the route table name carries the purpose, and every tier
# subnet is checked against the subnets that already exist in the VPC.

variable "purpose" {
  description = "Tier purpose token used in the route table name <name_prefix>-rtb-<purpose> (database, warehouse)."
  type        = string
  default     = "database"
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,15}$", var.purpose))
    error_message = "purpose must be a short lowercase token."
  }
}

variable "reserved_cidrs" {
  description = "CIDRs already allocated in the VPC (private, public, firewall and other tier subnets). A tier subnet that overlaps any of them is refused at plan time instead of failing at create time."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition = try(alltrue(flatten([for subnet in values(var.database_subnets) : [for reserved in var.reserved_cidrs :
      !(
        sum([for i, o in split(".", split("/", subnet.cidr_block)[0]) : tonumber(o) * pow(256, 3 - i)]) <
        sum([for i, o in split(".", split("/", reserved)[0]) : tonumber(o) * pow(256, 3 - i)]) + pow(2, 32 - tonumber(split("/", reserved)[1])) &&
        sum([for i, o in split(".", split("/", reserved)[0]) : tonumber(o) * pow(256, 3 - i)]) <
        sum([for i, o in split(".", split("/", subnet.cidr_block)[0]) : tonumber(o) * pow(256, 3 - i)]) + pow(2, 32 - tonumber(split("/", subnet.cidr_block)[1]))
      )
    ]])), false)
    error_message = "A tier subnet CIDR overlaps an existing VPC subnet (reserved_cidrs)."
  }
}

variable "gateway_endpoint_ids" {
  description = "Gateway endpoints (S3) whose prefix-list routes are added to this tier's route table. Empty for the database tier; the warehouse tier needs S3 for Redshift enhanced VPC routing COPY/UNLOAD. A gateway endpoint route is not a default route."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for id in var.gateway_endpoint_ids : can(regex("^vpce-[0-9a-f]{8,17}$", id))])
    error_message = "gateway_endpoint_ids must be VPC endpoint IDs."
  }
}

variable "tags" {
  description = "Additional resource tags."
  type        = map(string)
  default     = {}
  nullable    = false
}
