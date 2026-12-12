# Pre-implementation (local branch asset, pass 9): Pod Identity roles for the
# aws-privateca-issuer, Sigstore policy-controller and dbt workloads
# (infra/modules/platform_addon_identities). The manifests that use them are in
# kubernetes/platform-security/ and kubernetes/apps/data-workloads/.
#
# M2a: platform_addon_identities must stay null, so nothing is created and this
# root's Closed Draft activation is unchanged.

variable "platform_addon_identities" {
  description = "Private CA ARN (private_ca output), the ECR repository names under the image policies (application repositories and, since pass 10, the mirrored <project>-<env>-ecr-istio-proxy repository: clusterimagepolicy.template.yaml), and the Redshift Serverless workgroup ARN for dbt. Environment inputs; never invented."
  type = object({
    privateca_ca_arn        = optional(string)
    signed_repository_names = optional(set(string), [])
    dbt_workgroup_arn       = optional(string)
  })
  default = null

  validation {
    condition     = var.platform_addon_identities == null
    error_message = "M2a draft only. platform_addon_identities must remain null pending authorization."
  }
}

module "platform_addon_identities" {
  source   = "../../../../modules/platform_addon_identities"
  for_each = var.platform_addon_identities == null ? {} : { candidate = var.platform_addon_identities }

  expected_scope    = local.preimpl_expected_scope
  name_prefix       = local.preimpl_name_prefix
  cluster_name      = local.preimpl_cluster_name
  privateca_issuer  = each.value.privateca_ca_arn == null ? null : { ca_arn = each.value.privateca_ca_arn }
  policy_controller = length(each.value.signed_repository_names) == 0 ? null : { repository_names = each.value.signed_repository_names }

  # Namespace and ServiceAccount follow kubernetes/apps/data-workloads/ (<project>-data, <project>-dbt).
  dbt = each.value.dbt_workgroup_arn == null ? null : { namespace = "${var.scope.project}-data", service_account = "${var.scope.project}-dbt", workgroup_arn = each.value.dbt_workgroup_arn }
}

output "platform_addon_identities_candidate" {
  value = { for k, m in module.platform_addon_identities : k => { role_arns = m.role_arns, bindings = m.bindings } }
}
