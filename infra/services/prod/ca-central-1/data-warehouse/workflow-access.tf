# Two checks and one route that the processing services need besides warehouse-processing-boundary.tf.
#
#   service zones    a service starts only in zones that it supports. The matrix is a readback per account and Region.
#                    A subnet in another zone is refused. It is never dropped or replaced silently.
#   endpoints        MWAA without internet access needs the interface endpoints below and the S3 gateway endpoint
#                    (Amazon MWAA User Guide "Creating the required VPC service endpoints").
#   Kubernetes API   MWAA reaches the private endpoint of the cluster on 443 to start the dbt Pod. Its rights there are
#                    the group portfolio:mwaa-dbt of infra/catalog/cluster-access.json.

locals {
  workflow_required_endpoints = {
    emr  = try(length(local.wh_emr.catalog_table_keys) > 0, false) ? ["glue"] : []
    mwaa = ["kms", "logs", "monitoring", "sqs"]
  }
  workflow_missing_endpoints = { for svc in local.wh_services : svc => sort(tolist(setsubtract(local.workflow_required_endpoints[svc], local.wh_endpoint_keys[svc]))) }
}

variable "service_zone_reference" {
  description = "Zone IDs that each processing service supports, read back in this account and Region (EXTERNAL INPUT, infra/catalog/data-contracts.json names the calls)."
  type = object({
    region          = string
    services        = map(set(string))
    evidence_sha256 = string
  })
  default = null

  validation {
    condition = var.service_zone_reference == null ? true : (
      var.service_zone_reference.region == var.scope.region && can(regex("^[0-9a-f]{64}$", var.service_zone_reference.evidence_sha256)) &&
      alltrue([for zones in values(var.service_zone_reference.services) : length(zones) >= 2 && alltrue([for z in zones : can(regex("^[a-z]{3,5}[0-9]+-az[1-9][0-9]*$", z))])])
    )
    error_message = "service_zone_reference needs the Region, zone IDs per service and the digest of the readback."
  }
  validation {
    condition = length(local.wh_services) == 0 ? true : try(alltrue(flatten([
      for svc in local.wh_services : [for key in local.wh_subnet_keys[svc] : contains(var.service_zone_reference.services[svc], local.wh_private[key].availability_zone_id)]
    ])), false)
    error_message = "A selected subnet lies in a zone without a confirmed support of the service. Choose another subnet; none is replaced automatically."
  }
}

variable "workflow_cluster_access" {
  description = "Security group of the private Kubernetes API that MWAA may reach on 443."
  type        = object({ cluster_security_group_id = string })
  default     = null

  validation {
    condition     = var.workflow_cluster_access == null
    error_message = "M2a draft only. workflow_cluster_access must remain null pending authorization."
  }
  validation {
    condition = var.workflow_cluster_access == null ? true : (
      contains(local.wh_services, "mwaa") && can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.workflow_cluster_access.cluster_security_group_id)) &&
      var.workflow_cluster_access.cluster_security_group_id != try(var.warehouse_compute_reference.node_security_group_id, null)
    )
    error_message = "The route needs MWAA in this root and the security group of the cluster, not the one of the nodes."
  }
}

resource "aws_vpc_security_group_egress_rule" "mwaa_cluster" {
  for_each                     = var.workflow_cluster_access == null ? {} : { this = var.workflow_cluster_access }
  security_group_id            = aws_security_group.warehouse_processing["mwaa"].id
  referenced_security_group_id = each.value.cluster_security_group_id
  description                  = "Workflow service to the private Kubernetes API"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = { Name = "${local.wh_prefix}-sg-mwaa-out-cluster", service = "sg" }
}

resource "aws_vpc_security_group_ingress_rule" "mwaa_cluster" {
  for_each                     = var.workflow_cluster_access == null ? {} : { this = var.workflow_cluster_access }
  security_group_id            = each.value.cluster_security_group_id
  referenced_security_group_id = aws_security_group.warehouse_processing["mwaa"].id
  description                  = "Workflow service starts the dbt Pod"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  tags                         = { Name = "${local.wh_prefix}-sg-cluster-in-mwaa", service = "sg" }
}

output "workflow_access_candidate" {
  description = "Zones and endpoints that were checked. No connection was tried."
  value = length(local.wh_services) == 0 ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    required_endpoints   = { for svc in local.wh_services : svc => local.workflow_required_endpoints[svc] }
    cluster_route        = var.workflow_cluster_access != null
    blockers             = ["ZONE_READBACK_PENDING", "KUBERNETES_ACCESS_READBACK_PENDING"]
  }

  precondition {
    condition     = alltrue([for missing in values(local.workflow_missing_endpoints) : length(missing) == 0]) && (length(local.wh_services) == 0 || local.wh_s3 != null)
    error_message = "A processing service without internet access needs its endpoints: ${jsonencode(local.workflow_missing_endpoints)} and the S3 gateway endpoint."
  }
}
