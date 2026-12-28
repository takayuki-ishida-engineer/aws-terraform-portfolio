# Managed Argo CD (EKS capability) with rights in the workload namespaces only. The
# fixture-only argocd_capability module stays unchanged.
#
# EKS gives the capability role by itself: namespaces and custom resource definitions in the
# whole cluster, all Applications, and secrets and AppProjects in argocd (access policies
# AmazonEKSArgoCDClusterPolicy and AmazonEKSArgoCDPolicy). That cannot be reduced here. The
# admission policies of kubernetes/platform-bootstrap/admission take these rights back and
# must be in force before this module is applied (admission_receipt).
#
# Removal: first the Applications with their finalizers, then the readback of the leftovers,
# then the capability (kubernetes/tools/addon_contract.py leftovers). RETAIN keeps every
# object, and EKS keeps the access entry, so a deleted capability is never a finished
# cleanup.
#
# Evidence: EKS User Guide "Review access policy permissions", "Security considerations for
# EKS Capabilities"; provider documentation hashicorp/aws 6.72.0.

locals {
  prefix     = "${var.scope.project}-${var.scope.environment}"
  namespaces = sort([for suffix in ["app", "data"] : "${var.scope.project}-${suffix}"])
  role_name  = "${local.prefix}-role-argocd"
}

# The role has no AWS permission: Argo CD reads one Git repository and writes to this cluster.
resource "aws_iam_role" "capability" {
  name                 = local.role_name
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Principal = { Service = "capabilities.eks.amazonaws.com" }
    }]
  })
  tags = { Name = local.role_name, service = "role" }
}

resource "aws_eks_capability" "argocd" {
  cluster_name              = var.cluster_name
  capability_name           = "${local.prefix}-argocd"
  type                      = "ARGOCD"
  role_arn                  = aws_iam_role.capability.arn
  delete_propagation_policy = "RETAIN"
  configuration {
    argo_cd {
      namespace = "argocd"
      aws_idc {
        idc_instance_arn = var.identity.instance_arn
        idc_region       = var.identity.region
      }
      network_access {
        vpce_ids = var.vpc_endpoint_ids
      }
      dynamic "rbac_role_mapping" {
        for_each = { VIEWER = var.identity.viewer_group_ids, EDITOR = var.identity.operator_group_ids }
        content {
          role = rbac_role_mapping.key
          dynamic "identity" {
            for_each = sort(tolist(rbac_role_mapping.value))
            content {
              id   = identity.value
              type = "SSO_GROUP"
            }
          }
        }
      }
    }
  }
  tags = { Name = "${local.prefix}-argocd", service = "eks" }
}

resource "aws_eks_access_policy_association" "workloads" {
  cluster_name  = var.cluster_name
  principal_arn = aws_iam_role.capability.arn
  policy_arn    = "arn:aws:eks::aws:cluster-access-policy/AmazonEKSEditPolicy"
  access_scope {
    type       = "namespace"
    namespaces = local.namespaces
  }
  depends_on = [aws_eks_capability.argocd]
}
