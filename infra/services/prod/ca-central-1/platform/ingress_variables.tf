variable "ingress_subnet_key" {
  type     = string
  nullable = false
  validation {
    condition     = try(contains(keys(var.network_reference.private_subnet_ids), var.ingress_subnet_key) && var.network_reference.subnet_azs.private[var.ingress_subnet_key] == var.active_workload_az, false)
    error_message = "Ingress must select an approved private subnet in the primary worker AZ."
  }
}

# Further internal NLB subnets, one per additional node AZ, so the NLB has a node in
# every enabled AZ (cross-zone load balancing stays as the private_ingress module sets it).
variable "ingress_additional_subnet_keys" {
  description = "Additional private subnet keys for the internal NLB, each in a node group AZ other than active_workload_az."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition = try(alltrue([
      for k in var.ingress_additional_subnet_keys :
      contains(keys(var.network_reference.private_subnet_ids), k) &&
      var.network_reference.subnet_azs.private[k] != var.active_workload_az &&
      contains([for n in var.node_group.subnet_keys : var.network_reference.subnet_azs.private[n]], var.network_reference.subnet_azs.private[k])
    ]), false)
    error_message = "Additional keys must be private subnets in node group AZs other than active_workload_az."
  }
}
variable "gateway_target_port" {
  type     = number
  nullable = false
  validation {
    condition     = var.gateway_target_port >= 1 && var.gateway_target_port <= 65535 && floor(var.gateway_target_port) == var.gateway_target_port
    error_message = "Supply an explicit integer Gateway Pod TCP target port 1-65535."
  }
}
