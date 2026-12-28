# Typed readback of the AWS prefix lists that nodes may reach (G2-007). The plain list of IDs
# in terraform.tfvars has no owner, no service and no Region, so a wrong ID could open a way
# to somebody else's addresses. With this reference every configured ID needs a reviewed row,
# and every purpose that needs a list must have one.
#
# Source of the rows: ec2:DescribeManagedPrefixLists and the S3 gateway endpoint of the
# network root. AWS owns the lists; the project only names them.

locals {
  # Purposes with their service. ECR reads image layers from S3.
  prefix_list_purposes = { ecr-layers = "s3", object-storage = "s3", tables = "dynamodb" }
}

variable "node_prefix_list_reference" {
  description = "Reviewed prefix lists by purpose. Null is accepted only while no prefix list is configured or the configured list has no reference yet (state LEGACY in the output)."
  type = object({
    region          = string
    evidence_sha256 = string
    lists           = map(object({ id = string, name = string, owner = string }))
  })
  default = null

  validation {
    condition = var.node_prefix_list_reference == null ? true : (
      var.node_prefix_list_reference.region == local.region && can(regex("^[0-9a-f]{64}$", var.node_prefix_list_reference.evidence_sha256)) && length(var.node_prefix_list_reference.lists) >= 1 &&
      alltrue([for purpose, row in var.node_prefix_list_reference.lists : (
        contains(keys(local.prefix_list_purposes), purpose) && row.owner == "AWS" && can(regex("^pl-[0-9a-f]{8,17}$", row.id)) &&
        row.name == "com.amazonaws.${local.region}.${local.prefix_list_purposes[purpose]}"
      )])
    )
    error_message = "Every list needs a known purpose, the owner AWS and the service name of this Region."
  }
  validation {
    condition     = var.node_prefix_list_reference == null ? true : toset([for row in values(var.node_prefix_list_reference.lists) : row.id]) == var.node_https_egress_prefix_list_ids
    error_message = "The reviewed lists and node_https_egress_prefix_list_ids must be the same set. No list may be missing and none may be extra."
  }
  validation {
    condition     = var.node_prefix_list_reference == null ? true : contains(keys(var.node_prefix_list_reference.lists), "ecr-layers")
    error_message = "Nodes cannot start images without the way to the image layers."
  }
}

output "node_prefix_list_state" {
  description = "REVIEWED with a reference, NONE without a list, LEGACY for IDs without a reviewed row."
  value       = var.node_prefix_list_reference != null ? "REVIEWED" : length(var.node_https_egress_prefix_list_ids) == 0 ? "NONE" : "LEGACY"
}
