variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "purpose" {
  description = "Short purpose of the fleet, part of every name."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,15}$", var.purpose)) && var.purpose != "sec"
    error_message = "purpose needs 2 to 16 lowercase letters or digits."
  }
}

variable "image" {
  description = "Admitted image: ID, root device and digest of the build and scan evidence (EXTERNAL INPUT)."
  type        = object({ id = string, root_device_name = string, evidence_sha256 = string })
  nullable    = false
  validation {
    condition     = can(regex("^ami-([0-9a-f]{8}|[0-9a-f]{17})$", var.image.id)) && startswith(var.image.root_device_name, "/dev/") && can(regex("^[0-9a-f]{64}$", var.image.evidence_sha256))
    error_message = "image needs an AMI ID, its root device and the evidence digest."
  }
}

variable "instance_type" {
  description = "Current generation instance type for the architecture of the image."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]*[.][a-z0-9]+$", var.instance_type)) && !startswith(var.instance_type, "t2.")
    error_message = "instance_type must be a type name of a Nitro generation."
  }
}

variable "launch_template_version" {
  description = "Exact version that the group starts. A new version is used only after the approved refresh."
  type        = number
  default     = 1
  nullable    = false
  validation {
    condition     = var.launch_template_version >= 1 && floor(var.launch_template_version) == var.launch_template_version
    error_message = "launch_template_version must be a whole number."
  }
}

variable "root_volume_gib" {
  description = "Size of the encrypted root volume."
  type        = number
  default     = 30
  nullable    = false
  validation {
    condition     = var.root_volume_gib >= 8 && var.root_volume_gib <= 500 && floor(var.root_volume_gib) == var.root_volume_gib
    error_message = "root_volume_gib must be 8 to 500."
  }
}

variable "data_key_arn" {
  description = "Data-domain key of the volumes. Its policy names the Auto Scaling service-linked role."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.data_key_arn))
    error_message = "data_key_arn must be a key ARN of the same account and Region."
  }
}

variable "network" {
  description = "Private subnets of two zones and the groups of the service."
  type        = object({ private_subnet_ids = set(string), security_group_ids = set(string) })
  nullable    = false
  validation {
    condition = length(var.network.private_subnet_ids) >= 2 && length(var.network.security_group_ids) >= 1 && alltrue(concat(
      [for id in var.network.private_subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))], [for id in var.network.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))]
    ))
    error_message = "network needs at least two private subnets and one security group."
  }
}

variable "size" {
  description = "Group size. The desired number belongs to scaling and to the threat response, not to Terraform."
  type        = object({ minimum = optional(number, 3), maximum = optional(number, 6) })
  default     = {}
  nullable    = false
  validation {
    condition     = var.size.minimum >= (var.scope.environment == "prod" ? 2 : 1) && var.size.maximum > var.size.minimum && var.size.maximum <= 50
    error_message = "PROD needs at least two instances and room for a replacement."
  }
}

variable "target_group_arns" {
  description = "Target groups of a load balancer. Empty uses the EC2 status only."
  type        = set(string)
  default     = []
  nullable    = false
}

variable "service_statements" {
  description = "JSON list of the statements that the service itself needs. Null grants only Session Manager."
  type        = string
  default     = null
  validation {
    condition     = var.service_statements == null ? true : try(alltrue([for s in jsondecode(var.service_statements) : alltrue([for a in s.Action : can(regex("^[a-z0-9-]+:[A-Za-z]+$", a))]) && !contains(flatten([s.Resource]), "*")]), false)
    error_message = "Every statement lists exact actions and names its resources."
  }
}

variable "permissions_boundary_arn" {
  description = "Workload boundary of the permissions_boundaries module. The threat response can contain only a role with it."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:policy/${var.scope.project}-${var.scope.environment}-policy-boundary-workload$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be the workload boundary of the same project and environment."
  }
}

variable "standalone_instance_ids" {
  description = "Hosts outside the group that CloudWatch recovers, by short name (for example the access host)."
  type        = map(string)
  default     = {}
  nullable    = false
  validation {
    condition     = alltrue([for name, id in var.standalone_instance_ids : can(regex("^[a-z][a-z0-9-]{1,20}$", name)) && can(regex("^i-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "standalone_instance_ids needs short names and instance IDs."
  }
}

variable "notification_topic_arn" {
  description = "Topic of the recovery alarm. Null notifies nobody; the operations intake still records the alarm."
  type        = string
  default     = null
}
