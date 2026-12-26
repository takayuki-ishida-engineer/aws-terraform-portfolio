# Preventive policies of the organization for the workload accounts. They set the ceiling
# that no administrator of a workload account can lift. The fixture-only
# org_guardrail_policies module stays unchanged.
#
# The management account (or a delegated administrator for policies) is an external
# prerequisite. Without target_ids the policies are created and nothing is attached.
# Four service control policies leave one of the five direct attachments per target for
# the AWS managed FullAWSAccess policy. The statements are plain JSON templates, so that
# the organization owner and the offline policy evaluation read the same text.
#
#   identity   root user, leaving, long-term credentials, federation trust, security roles
#   detection  audit, detection services, logs and security rules keep running
#   regions    approved Regions and no unused service (all AI services at present)
#   exposure   IMDSv2, public access defaults, anonymous function URLs, encryption
#   perimeter  resource control policy: only principals of the organization reach data
#   ec2        declarative EC2 policy: account defaults that no account can change
#
# Evidence: AWS Organizations User Guide "Service control policy examples", "Resource
# control policy examples", "EC2 policy syntax and examples" and "Quotas" (10,240
# characters per SCP, 5,120 per RCP); AWS Control Tower "Region deny control" (list of
# global services); EC2 User Guide "Require IMDSv2" (ec2:RoleDelivery, http_tokens_enforced).

locals {
  prefix = var.scope.project
  values = {
    project      = var.scope.project
    organization = var.organization_id
    exempt       = sort(tolist(var.exempt_role_arns))
    regions      = sort(tolist(var.approved_regions))
    unused       = [for s in sort(tolist(var.unused_services)) : "${s}:*"]
  }
  statement_policies = {
    identity  = { type = "SERVICE_CONTROL_POLICY", limit = 10240 }
    detection = { type = "SERVICE_CONTROL_POLICY", limit = 10240 }
    regions   = { type = "SERVICE_CONTROL_POLICY", limit = 10240 }
    exposure  = { type = "SERVICE_CONTROL_POLICY", limit = 10240 }
    perimeter = { type = "RESOURCE_CONTROL_POLICY", limit = 5120 }
  }

  ec2_attributes = {
    exception_message = { "@@assign" = "Blocked by the ${local.prefix} organization baseline. Ask the platform owner." }
    vpc_block_public_access = {
      internet_gateway_block = { mode = { "@@assign" = "block_ingress" }, exclusions_allowed = { "@@assign" = "disabled" } }
    }
    serial_console_access        = { status = { "@@assign" = "disabled" } }
    image_block_public_access    = { state = { "@@assign" = "block_new_sharing" } }
    snapshot_block_public_access = { state = { "@@assign" = "block_all_sharing" } }
    instance_metadata_defaults = {
      http_endpoint               = { "@@assign" = "enabled" }
      http_tokens                 = { "@@assign" = "required" }
      http_tokens_enforced        = { "@@assign" = "enabled" }
      http_put_response_hop_limit = { "@@assign" = "1" }
      instance_metadata_tags      = { "@@assign" = "disabled" }
    }
  }

  documents = merge(
    { for name, p in local.statement_policies : name => merge(p, {
      content = jsonencode({ Version = "2012-10-17", Statement = jsondecode(templatefile("${path.module}/policies/${name}.json.tftpl", local.values)) })
    }) },
    { ec2 = { type = "DECLARATIVE_POLICY_EC2", limit = 10000, content = jsonencode({ ec2_attributes = local.ec2_attributes }) } }
  )
  attachments = merge([for name in keys(local.documents) : { for target in var.target_ids : "${name}/${target}" => { policy = name, target = target } }]...)
}

resource "aws_organizations_policy" "this" {
  for_each    = local.documents
  name        = "${local.prefix}-org-${each.key}"
  description = "Workload account baseline: ${each.key}"
  type        = each.value.type
  content     = each.value.content
  tags        = { Name = "${local.prefix}-org-${each.key}", service = "org" }

  lifecycle {
    precondition {
      condition     = length(each.value.content) <= each.value.limit
      error_message = "The policy exceeds the size limit of its type."
    }
  }
}

resource "aws_organizations_policy_attachment" "this" {
  for_each  = local.attachments
  policy_id = aws_organizations_policy.this[each.value.policy].id
  target_id = each.value.target
}
