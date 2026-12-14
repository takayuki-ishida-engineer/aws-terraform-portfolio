# Platform base precedes the streaming boundary. Only the later phase owns this rule.
variable "streaming_egress_reference" {
  type = object({
    schema_version                     = number
    scope                              = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id                             = string
    broker_security_group_id           = string
    application_client                 = bool
    application_node_security_group_id = string
  })
  default = null

  validation {
    condition     = var.streaming_egress_reference == null
    error_message = "M2a draft only. streaming_egress_reference must remain null pending authorization."
  }

  validation {
    condition = var.streaming_egress_reference == null ? true : try(
      var.streaming_egress_reference.schema_version == 1 &&
      var.streaming_egress_reference.scope == {
        project     = var.project
        environment = local.environment
        partition   = "aws"
        region      = local.region
        account_id  = var.aws_account_id
      } &&
      var.streaming_egress_reference.vpc_id == var.network_reference.vpc_id &&
      var.streaming_egress_reference.application_client == true &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.streaming_egress_reference.broker_security_group_id)) &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.streaming_egress_reference.application_node_security_group_id)) &&
      var.streaming_egress_reference.application_node_security_group_id != var.streaming_egress_reference.broker_security_group_id, false)
    error_message = "Require the scoped MSK application boundary and distinct node and broker SGs in the platform VPC."
  }
  validation {
    condition = var.streaming_egress_reference == null ? true : try(local.selection_bound && (local.selection_functions.stream_msk), false)
    error_message = "Require compatible scoped settings for streaming_egress_reference."
  }
}

resource "aws_vpc_security_group_egress_rule" "streaming_msk" {
  for_each                     = var.streaming_egress_reference == null ? {} : { candidate = var.streaming_egress_reference }
  security_group_id            = module.eks_platform.security_group_ids.nodes
  referenced_security_group_id = each.value.broker_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 9098
  to_port                      = 9098
  tags                         = merge(var.tags, { Name = "${local.name_prefix}-sg-eks-out-msk-iam", service = "sg" })

  lifecycle {
    precondition {
      condition = try(
        each.value.application_node_security_group_id == module.eks_platform.security_group_ids.nodes &&
        each.value.broker_security_group_id != module.eks_platform.security_group_ids.nodes, false)
      error_message = "The streaming source must be this platform's custom EKS node SG."
    }
  }
}
