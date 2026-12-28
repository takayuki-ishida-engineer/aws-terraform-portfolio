# Pre-implementation (local branch asset, pass 9): Pod Identity roles for the
# aws-privateca-issuer, Sigstore policy-controller and dbt workloads
# (infra/modules/platform_addon_identities). The manifests that use them are in
# kubernetes/platform-bootstrap/security/ and kubernetes/apps/data-workloads/.
#
# M2a: platform_addon_identities must stay null, so nothing is created and this
# root's Closed Draft activation is unchanged.

variable "dbt_warehouse_reference" {
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    vpc_id               = string
    warehouse_ref        = object({ namespace_arn = string, workgroup_arn = string, workgroup_name = string })
    activation_permitted = bool
  })
  default = null

  validation {
    condition = var.dbt_warehouse_reference == null ? true : try(
      var.dbt_warehouse_reference.schema_version == 1 && var.dbt_warehouse_reference.status == "BLOCKED" &&
      var.dbt_warehouse_reference.activation_permitted == false && var.dbt_warehouse_reference.scope == var.scope &&
      var.compute_reference.scope == var.scope && var.dbt_warehouse_reference.vpc_id == var.compute_reference.vpc_id &&
      can(regex("^[a-z0-9-]{3,64}$", var.dbt_warehouse_reference.warehouse_ref.workgroup_name)) &&
      can(regex("^arn:${var.scope.partition}:redshift-serverless:${var.scope.region}:${var.scope.account_id}:namespace/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.dbt_warehouse_reference.warehouse_ref.namespace_arn)) &&
    can(regex("^arn:${var.scope.partition}:redshift-serverless:${var.scope.region}:${var.scope.account_id}:workgroup/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.dbt_warehouse_reference.warehouse_ref.workgroup_arn)), false)
    error_message = "Require the scoped warehouse boundary and actual namespace and workgroup ARNs in the platform VPC."
  }
}

variable "workload_pki_reference" {
  description = "Offline workload hierarchy projection. B10 must authenticate its source independently."
  type = object({
    schema_version       = number
    status               = string
    scope                = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted = bool
    purpose              = string
    pki_ref              = object({ root_ca_arn = string, subordinate_ca_arn = string, certificate_parameter_name = string })
  })
  default = null

  validation {
    condition = var.workload_pki_reference == null ? true : try(
      var.workload_pki_reference.schema_version == 1 &&
      var.workload_pki_reference.status == "BLOCKED" &&
      var.workload_pki_reference.activation_permitted == false &&
      var.workload_pki_reference.purpose == "workload" &&
      var.workload_pki_reference.scope == var.scope &&
      var.scope.partition == "aws" && var.scope.region == "ca-central-1" &&
      can(regex("^[0-9]{12}$", var.scope.account_id)) &&
      (var.workload_pki_reference.pki_ref == null ? true : (
        var.workload_pki_reference.pki_ref.root_ca_arn != var.workload_pki_reference.pki_ref.subordinate_ca_arn &&
        alltrue([for ca in [var.workload_pki_reference.pki_ref.root_ca_arn, var.workload_pki_reference.pki_ref.subordinate_ca_arn] :
          can(regex("^arn:aws:acm-pca:${var.scope.region}:${var.scope.account_id}:certificate-authority/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", ca))
        ]) &&
        var.workload_pki_reference.pki_ref.certificate_parameter_name == format("/%s/%s/%s/pki/backend-client-certificate-arn", var.scope.project, var.scope.environment, var.scope.region)
      )), false
    )
    error_message = "Require blocked workload metadata in this scope with distinct scoped CA ARNs and the exact backend parameter path when populated."
  }
}

variable "platform_addon_identities" {
  description = "Private CA ARN (private_ca output), the ECR repository names under the image policies (application repositories and, since pass 10, the mirrored <project>-<env>-ecr-istio-proxy repository: clusterimagepolicy.template.yaml), and the Redshift Serverless workgroup ARN for dbt. Environment inputs; never invented."
  type = object({
    privateca_ca_arn        = optional(string)
    signed_repository_names = optional(set(string), [])
    dbt_workgroup_arn       = optional(string)
  })
  default = null

  validation {
    condition = try(var.platform_addon_identities.dbt_workgroup_arn, null) == null ? true : try(
      var.platform_addon_identities.dbt_workgroup_arn == var.dbt_warehouse_reference.warehouse_ref.workgroup_arn &&
      var.compute_reference.scope == var.scope && var.compute_reference.cluster_name == local.preimpl_cluster_name &&
    var.eks_cluster_addons != null && var.dbt_execution_candidate == null && var.dbt_irsa_readback_json == null, false)
    error_message = "dbt Pod Identity requires the projected workgroup, matching cluster and agent, with no concurrent IRSA binding."
  }

  validation {
    condition = try(var.platform_addon_identities.privateca_ca_arn, null) == null ? true : try(
      var.platform_addon_identities.privateca_ca_arn == var.workload_pki_reference.pki_ref.subordinate_ca_arn &&
      var.platform_addon_identities.privateca_ca_arn != var.workload_pki_reference.pki_ref.root_ca_arn &&
      var.compute_reference.scope == var.scope &&
      var.compute_reference.cluster_name == local.preimpl_cluster_name &&
      var.eks_cluster_addons != null, false
    )
    error_message = "The issuer requires the workload subordinate CA, matching compute cluster and Pod Identity agent configuration."
  }

  validation {
    condition     = var.platform_addon_identities == null
    error_message = "M2a draft only. platform_addon_identities must remain null pending authorization."
  }
}

module "platform_addon_identities" {
  source                   = "../../../../modules/platform_addon_identities"
  for_each                 = var.platform_addon_identities == null ? {} : { candidate = var.platform_addon_identities }
  permissions_boundary_arn = try(var.role_boundaries.controller, null)

  expected_scope    = local.preimpl_expected_scope
  name_prefix       = local.preimpl_name_prefix
  cluster_name      = each.value.privateca_ca_arn == null && each.value.dbt_workgroup_arn == null ? local.preimpl_cluster_name : try(var.compute_reference.cluster_name, null)
  privateca_issuer  = each.value.privateca_ca_arn == null ? null : { ca_arn = try(var.workload_pki_reference.pki_ref.subordinate_ca_arn, null) }
  policy_controller = length(each.value.signed_repository_names) == 0 ? null : { repository_names = each.value.signed_repository_names }

  # Namespace and ServiceAccount follow kubernetes/apps/data-workloads/ (<project>-data, <project>-dbt).
  dbt = each.value.dbt_workgroup_arn == null ? null : { namespace = "${var.scope.project}-data", service_account = "${var.scope.project}-dbt", workgroup_arn = try(var.dbt_warehouse_reference.warehouse_ref.workgroup_arn, null) }
}

output "platform_addon_identities_candidate" {
  value = { for k, m in module.platform_addon_identities : k => { role_arns = m.role_arns, bindings = m.bindings } }
}

output "workload_pki_issuer_candidate" {
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    activation_permitted = false
    issuer = try(var.platform_addon_identities.privateca_ca_arn, null) == null ? null : {
      ca_arn       = try(var.workload_pki_reference.pki_ref.subordinate_ca_arn, null)
      cluster_name = try(var.compute_reference.cluster_name, null)
      role_arn     = try(module.platform_addon_identities["candidate"].role_arns["privateca-issuer"], null)
      binding      = try(module.platform_addon_identities["candidate"].bindings["privateca-issuer"], null)
      template     = "EndEntityCertificate/V1"
    }
  }
}
