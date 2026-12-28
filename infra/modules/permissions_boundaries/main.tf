# Permissions boundaries of the project roles. A boundary grants nothing. It is the
# ceiling above every identity policy, and its explicit denies also hold against a
# resource policy that names the role session directly (an implicit deny would not).
#
#   workload    Pods, nodes and hosts inside the VPC. Their credentials work only from
#               the workload VPC or its NAT addresses, so a stolen credential is
#               worthless outside, and one role cannot step into another one.
#   controller  Cluster controllers that manage load balancers or nodes. Same rules
#               without the network change denies that their own policies bound.
#   service     Execution roles of managed services, which call from AWS networks.
#   person      Permission sets of people. Routes, gateways, firewall and DNS firewall
#               belong to the deployment role, also when a tag would allow the change.
#
# The statements are plain JSON templates, so that the offline policy evaluation in
# cicd/contracts reads the same text. The network rule leaves out the data connections
# that the data service judges itself: it does not pass the network keys, and these
# endpoints are reachable only inside the VPC.
#
# Evidence: IAM User Guide "Permissions boundaries for IAM entities" (evaluation with
# resource-based policies) and "AWS global condition context keys" (aws:SourceVpc,
# aws:SourceIp, aws:ViaAWSService).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  values = {
    region = var.scope.region
    vpc_id = var.network.vpc_id
    # The placeholder keeps the list nonempty. No role of that name exists.
    passable  = sort(concat(["arn:aws:iam::${var.scope.account_id}:role/none"], tolist(var.passable_role_arns)))
    nat_cidrs = [for ip in sort(tolist(var.network.nat_public_ips)) : "${ip}/32"]
  }
  statements = { for part in ["common", "exposure", "network", "person"] : part => jsondecode(templatefile("${path.module}/policies/${part}.json.tftpl", local.values)) }
  documents = {
    workload   = jsonencode({ Version = "2012-10-17", Statement = concat(local.statements.common, local.statements.exposure, local.statements.network) })
    controller = jsonencode({ Version = "2012-10-17", Statement = concat(local.statements.common, local.statements.network) })
    service    = jsonencode({ Version = "2012-10-17", Statement = concat(local.statements.common, local.statements.exposure) })
    person     = jsonencode({ Version = "2012-10-17", Statement = concat(local.statements.common, local.statements.person) })
  }
}

resource "aws_iam_policy" "this" {
  for_each    = local.documents
  name        = "${local.prefix}-policy-boundary-${each.key}"
  description = "Permissions boundary of ${each.key} roles. Grants nothing."
  policy      = each.value
  tags        = { Name = "${local.prefix}-policy-boundary-${each.key}", service = "policy" }

  lifecycle {
    precondition {
      condition     = length(each.value) <= 6144
      error_message = "The boundary exceeds the managed policy size of 6,144 characters."
    }
  }
}
