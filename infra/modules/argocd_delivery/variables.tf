variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "cluster_name" {
  description = "Cluster of the platform root."
  type        = string
  nullable    = false
  validation {
    condition     = var.cluster_name == "${var.scope.project}-${var.scope.environment}-eks"
    error_message = "cluster_name must be the cluster of the same project and environment."
  }
}

variable "permissions_boundary_arn" {
  description = "Service boundary of the permissions_boundaries module."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.scope.account_id}:policy/[A-Za-z0-9+=,.@_/-]+$", var.permissions_boundary_arn))
    error_message = "permissions_boundary_arn must be a policy of this account."
  }
}

variable "identity" {
  description = "IAM Identity Center instance and the groups that may see (VIEWER) or synchronize (EDITOR). Nobody gets the role ADMIN: projects and settings belong to the protected bootstrap."
  type        = object({ instance_arn = string, region = string, viewer_group_ids = set(string), operator_group_ids = set(string) })
  nullable    = false
  validation {
    condition = (
      can(regex("^arn:aws:sso:::instance/ssoins-[0-9a-z]{16}$", var.identity.instance_arn)) && length(var.identity.viewer_group_ids) >= 1 && length(var.identity.operator_group_ids) >= 1 &&
      length(setintersection(var.identity.viewer_group_ids, var.identity.operator_group_ids)) == 0 &&
      alltrue([for id in setunion(var.identity.viewer_group_ids, var.identity.operator_group_ids) : can(regex("^([0-9a-f]{10}-)?[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", id))])
    )
    error_message = "identity needs an instance and different viewer and operator groups."
  }
}

variable "vpc_endpoint_ids" {
  description = "Interface endpoints through which people reach the Argo CD API. Without one the API would be public."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.vpc_endpoint_ids) >= 1 && alltrue([for id in var.vpc_endpoint_ids : can(regex("^vpce-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    error_message = "Name at least one interface endpoint."
  }
}

variable "admission_receipt" {
  description = "Readback of the admission policies in this cluster: names in force and digest of the rendered bundle."
  type        = object({ policies = set(string), bundle_sha256 = string })
  nullable    = false
  validation {
    condition = can(regex("^[0-9a-f]{64}$", var.admission_receipt.bundle_sha256)) && length(setsubtract(
      jsondecode(file("${path.module}/../../catalog/cluster-access.json")).granted_by_aws["argocd-capability"].limited_by, var.admission_receipt.policies
    )) == 0
    error_message = "All admission policies that limit the capability must be in force first."
  }
}
