variable "ingress_subnet_key" {
  type     = string
  nullable = false
  validation {
    condition     = try(contains(keys(var.network_reference.private_subnet_ids), var.ingress_subnet_key) && var.network_reference.subnet_azs.private[var.ingress_subnet_key] == var.active_workload_az, false)
    error_message = "DEV ingress must select an approved private subnet in the explicit active worker AZ."
  }
}

# STG/PROD: further internal NLB subnets, one per additional node AZ, so the NLB has a
# node in every enabled AZ (cross-zone load balancing stays as the private_ingress
# module sets it). DEV keeps a single-AZ NLB, so the set must stay empty there.
variable "ingress_additional_subnet_keys" {
  description = "Additional private subnet keys for the internal NLB (STG/PROD only), each in a node group AZ other than active_workload_az."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition = try(local.environment == "dev" ? length(var.ingress_additional_subnet_keys) == 0 : alltrue([
      for k in var.ingress_additional_subnet_keys :
      contains(keys(var.network_reference.private_subnet_ids), k) &&
      var.network_reference.subnet_azs.private[k] != var.active_workload_az &&
      contains([for n in var.node_group.subnet_keys : var.network_reference.subnet_azs.private[n]], var.network_reference.subnet_azs.private[k])
    ]), false)
    error_message = "DEV allows no additional ingress subnet. STG/PROD keys must be private subnets in node group AZs other than active_workload_az."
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
