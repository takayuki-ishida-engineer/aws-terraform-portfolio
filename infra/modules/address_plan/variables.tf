variable "consumer" {
  description = "Root whose share of infra/catalog/address-budget.json is checked."
  type        = string
  nullable    = false
}

variable "tier" {
  description = "Subnet tier of the network plan."
  type        = string
  nullable    = false

  validation {
    condition     = contains(["private", "public", "database", "warehouse"], var.tier)
    error_message = "tier is private, public, database or warehouse."
  }
}

variable "scope" {
  description = "Scope of the calling root."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
}

variable "plan" {
  description = "Scope and subnets of the network root output network_subnet_capacity_candidate."
  type = object({
    scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    subnets = map(object({
      tier                          = string
      subnet_id                     = string
      planning_status               = string
      planned_non_network_peak_ipv4 = number
      planned_remaining_ipv4        = number
      required_free_ipv4            = number
    }))
  })
  nullable = false
}

variable "subnet_ids" {
  description = "Subnets that the calling root uses."
  type        = set(string)
  nullable    = false

  validation {
    condition     = length(var.subnet_ids) > 0
    error_message = "Name at least one subnet."
  }
}

variable "node_ipv4" {
  description = "Addresses that a node holds at least: MINIMUM_IP_TARGET of the VPC CNI and the address of its first interface. Null for a root without nodes."
  type        = number
  default     = null
}

variable "demand" {
  description = "What the reviewed sizes of the calling root can take per subnet at the same time."
  type = object({
    cluster     = optional(bool, false)
    nodes       = optional(number, 0)
    node_groups = optional(number, 0)
    fixed       = optional(number, 0)
  })
  nullable = false

  validation {
    condition     = alltrue([for value in [var.demand.nodes, var.demand.node_groups, var.demand.fixed] : value >= 0 && floor(value) == value])
    error_message = "Addresses and nodes are whole numbers."
  }
}
