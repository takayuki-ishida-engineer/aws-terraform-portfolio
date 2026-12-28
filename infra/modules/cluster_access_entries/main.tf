# Access entries for principals that work in the cluster without an EKS access policy. Each
# entry only names a Kubernetes group; the rights of the group are the reviewed roles of
# infra/catalog/cluster-access.json, applied by the protected bootstrap.
#
#   mwaa-dbt   execution role of MWAA: Pods of the dbt namespace
#   responder  permission set for incidents: two Pod labels, cordon, read
#   auditor    permission set for audits: read without data and secrets
#
# The Argo CD role has its own entry, which EKS creates. It never appears here, so that its
# rights cannot grow through a second path.
#
# Evidence: EKS User Guide "Grant IAM users access to Kubernetes with EKS access entries".

resource "aws_eks_access_entry" "this" {
  for_each          = var.entries
  cluster_name      = var.cluster_name
  principal_arn     = each.value
  type              = "STANDARD"
  kubernetes_groups = [local.groups[each.key]]
  tags              = { Name = "${var.scope.project}-${var.scope.environment}-access-${each.key}", service = "eks" }
}

locals {
  groups = { mwaa-dbt = "portfolio:mwaa-dbt", responder = "portfolio:incident-responders", auditor = "portfolio:auditors" }
}
