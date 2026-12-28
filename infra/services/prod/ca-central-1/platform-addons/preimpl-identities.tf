# Pre-implementation (local branch asset): Pod Identity based platform add-on
# identities for this root. Every input follows the root's M2a rule: it stays null,
# so nothing is created and the existing activation state is unchanged.
#
# - karpenter_controller supersedes configuration.karpenter_prereqs for the controller
#   role and interruption queue (Pod Identity instead of an exact trust JSON; the
#   Karpenter v1 EC2NodeClass role field manages the instance profile). The two are
#   mutually exclusive. karpenter_prereqs creates nothing today, so no state moves.
# - vault_aws_dependencies is used only when secrets_management = hashicorp_vault.
# - workload_identity binds the platform-owned ServiceAccount <project>-application in
#   <project>-app (kubernetes/platform/istio/application-security.yaml).
# All three need the eks-pod-identity-agent add-on (eks_cluster_addons in
# preimpl-eks-addons.tf of this root).

locals {
  preimpl_expected_scope = { environment = var.scope.environment, partition = var.scope.partition, region = var.scope.region, account_id = var.scope.account_id }
  preimpl_name_prefix    = "${var.scope.project}-${var.scope.environment}"
  preimpl_cluster_name   = "${var.scope.project}-${var.scope.environment}-eks"
}

variable "karpenter_controller" {
  description = "Karpenter controller identity candidate: the existing node role ARN (platform output role_arns.nodes) and the zonal shift option."
  type = object({
    node_role_arn      = string
    enable_zonal_shift = optional(bool, false)
    queue_kms_key_arn  = optional(string)
  })
  default = null
  validation {
    condition = var.karpenter_controller == null ? true : try(
      var.eks_cluster_addons != null && var.compute_reference.scope == var.scope &&
      var.compute_network_reference.scope == var.scope &&
      var.compute_reference.vpc_id == var.compute_network_reference.vpc_id &&
      var.karpenter_controller.node_role_arn == var.compute_reference.node_role_arn &&
      (var.karpenter_controller.queue_kms_key_arn == null ? true :
    var.karpenter_controller.queue_kms_key_arn == var.compute_key_ref.keys["ops"].key_arn), false)
    error_message = "Karpenter requires the agent owner, matching compute and network references, platform role and optional ops key."
  }
  validation {
    condition     = var.karpenter_controller == null
    error_message = "M2a draft only. karpenter_controller must remain null pending authorization."
  }
  validation {
    condition     = var.karpenter_controller == null || try(var.configuration.karpenter_prereqs, null) == null
    error_message = "karpenter_controller and configuration.karpenter_prereqs are mutually exclusive."
  }
}

variable "vault_aws_dependencies" {
  description = "Vault server AWS dependencies candidate (awskms seal key, Pod Identity role). Requires secrets_management = hashicorp_vault."
  type = object({
    key_deletion_window_days = optional(number, 30)
  })
  default = null
  validation {
    condition     = var.vault_aws_dependencies == null
    error_message = "M2a draft only. vault_aws_dependencies must remain null pending authorization."
  }
  validation {
    condition     = var.vault_aws_dependencies == null ? true : try(local.selection_bound && (local.selection_functions.app_secrets_vault), false)
    error_message = "Require compatible scoped settings for vault_aws_dependencies."
  }
}

variable "workload_identity" {
  description = "Application workload identity candidate: exact application secret ARNs, their KMS keys and IAM database users (resource ID from the database root output database_iam_auth_resource_id_candidate)."
  type = map(object({
    namespace           = string
    service_account     = string
    secret_arns         = optional(set(string), [])
    secret_kms_key_arns = optional(set(string), [])
    secret_kms_bindings = optional(map(string), {})
    database_iam_auth = optional(object({
      resource_id = string
      db_users    = set(string)
    }))
    # Checked by the module: exact objects, topics, queues and notification topics.
    data_access = optional(object({
      objects = optional(map(object({ bucket_arn = string, prefix = string, access = string, kms_key_arn = string })), {})
      stream = optional(object({
        cluster_arn  = string
        write_topics = optional(set(string), [])
        read_topics  = optional(set(string), [])
        group_names  = optional(set(string), [])
        schemas      = optional(bool, false)
      }))
      queues = optional(map(object({ arn = string, kms_key_arn = string })), {})
      topics = optional(map(object({ arn = string, kms_key_arn = string })), {})
    }))
  }))
  default = null
  validation {
    condition     = var.workload_identity == null
    error_message = "M2a draft only. workload_identity must remain null pending authorization."
  }
  validation {
    condition = var.workload_identity == null ? true : try(length(distinct([
      for app in var.workload_identity : jsonencode([app.namespace, app.service_account])
    ])) == length(var.workload_identity), false)
    error_message = "Each application must have a distinct namespace and ServiceAccount pair."
  }
  validation {
    condition     = var.workload_identity == null ? true : try(local.selection_bound && (alltrue([for w in values(var.workload_identity) : (local.selection_functions.app_secrets_aws || (length(w.secret_arns) + length(w.secret_kms_key_arns) + length(w.secret_kms_bindings) == 0)) && (w.database_iam_auth == null ? true : (!local.selection_functions.vault_dynamic_credentials && startswith(w.database_iam_auth.resource_id, local.selection_functions.database_rds ? "db-" : "cluster-")))])), false)
    error_message = "Require compatible scoped settings for workload_identity."
  }
}

locals {
  vendor_sync_contract = var.vendor_secret_sync_identity == null ? null : jsondecode(file("${path.module}/../../../../../kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.parameters.json"))
  vendor_sync_namespaces = local.vendor_sync_contract == null ? {} : {
    for purpose, entry in local.vendor_sync_contract.entries :
    purpose => entry.namespace == null ? null : replace(entry.namespace, "$${project}", var.scope.project)
  }
  vendor_sync_label_pattern = "^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$"
  legacy_workloads          = var.workload_identity == null ? {} : var.workload_identity
  legacy_workload_pairs     = [for app in local.legacy_workloads : jsonencode([app.namespace, app.service_account])]
  legacy_workload_secrets   = flatten([for app in local.legacy_workloads : tolist(app.secret_arns)])
}

variable "vendor_secret_sync_identity" {
  description = "M2a-only same-scope vendor CSI identity candidate; B09/B10 trusted projection required."
  type = map(object({
    secret_arn      = string
    encryption_mode = string # aws_managed or customer_managed
    kms_key_arn     = optional(string)
  }))
  default = null
  validation {
    condition     = var.vendor_secret_sync_identity == null
    error_message = "M2a draft only. vendor_secret_sync_identity must remain null pending authorization."
  }
  validation {
    condition = try(alltrue([
      for vendor_sync_contract in [var.vendor_secret_sync_identity == null ? null : jsondecode(file("${path.module}/../../../../../kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.parameters.json"))] : alltrue([
        for vendor_sync_namespaces in [vendor_sync_contract == null ? {} : {
          for purpose, entry in vendor_sync_contract.entries :
          purpose => entry.namespace == null ? null : replace(entry.namespace, "$${project}", var.scope.project)
          }] : (
          var.vendor_secret_sync_identity == null ? true : try(
            length(var.vendor_secret_sync_identity) > 0 &&
            vendor_sync_contract.schema_version == 2 &&
            vendor_sync_contract.backend == "aws_secrets_manager" &&
            vendor_sync_contract.install == false &&
            vendor_sync_contract.status == "SOURCE_CANDIDATE_INCOMPLETE" &&
            alltrue([
              for purpose in keys(var.vendor_secret_sync_identity) :
              vendor_sync_contract.entries[purpose].identity_purpose == purpose &&
              can(regex("^[a-z][a-z0-9-]{1,30}[a-z0-9]$", "vendor-${purpose}")) &&
              can(regex(local.vendor_sync_label_pattern, vendor_sync_namespaces[purpose])) &&
              can(regex(local.vendor_sync_label_pattern, "${var.scope.project}-${purpose}-secret-sync"))
            ]), false
          )
        )
      ])
    ]), false)
    error_message = "Supply at least one known AWS CSI purpose with a resolved namespace and valid sync name from the inactive v2 candidate contract."
  }
  validation {
    condition = var.vendor_secret_sync_identity == null ? true : try(alltrue([
      for entry in var.vendor_secret_sync_identity :
      can(regex("^arn:${var.scope.partition}:secretsmanager:${var.scope.region}:${var.scope.account_id}:secret:[A-Za-z0-9/_+=.@-]+-[A-Za-z0-9]{6}$", entry.secret_arn)) &&
      !can(regex(":secret:rds!", entry.secret_arn)) &&
      (entry.encryption_mode == "aws_managed" ? entry.kms_key_arn == null :
        entry.encryption_mode == "customer_managed" &&
        can(regex("^arn:${var.scope.partition}:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", entry.kms_key_arn))
      )
    ]), false)
    error_message = "Each vendor requires a full scoped non-master secret ARN and either aws_managed without a key or customer_managed with a scoped key ARN."
  }
  validation {
    condition = try(alltrue([
      for vendor_sync_contract in [var.vendor_secret_sync_identity == null ? null : jsondecode(file("${path.module}/../../../../../kubernetes/gitops/alternatives/credential-delivery/vendor-csi-sync.parameters.json"))] : alltrue([
        for vendor_sync_namespaces in [vendor_sync_contract == null ? {} : {
          for purpose, entry in vendor_sync_contract.entries :
          purpose => entry.namespace == null ? null : replace(entry.namespace, "$${project}", var.scope.project)
          }] : (
          var.vendor_secret_sync_identity == null ? true : try(
            length(distinct([for entry in var.vendor_secret_sync_identity : entry.secret_arn])) == length(var.vendor_secret_sync_identity) &&
            alltrue([
              for purpose, entry in var.vendor_secret_sync_identity :
              !contains(local.legacy_workload_secrets, entry.secret_arn) &&
              !contains(keys(local.legacy_workloads), "vendor-${purpose}")
            ]) &&
            length(distinct(concat(local.legacy_workload_pairs, [
              for purpose in keys(var.vendor_secret_sync_identity) :
              jsonencode([vendor_sync_namespaces[purpose], "${var.scope.project}-${purpose}-secret-sync"])
            ]))) == length(local.legacy_workload_pairs) + length(var.vendor_secret_sync_identity), false
          )
        )
      ])
    ]), false)
    error_message = "Vendor secrets, role tokens and namespace/ServiceAccount pairs must be unique and separate from application identities."
  }
  validation {
    condition     = var.vendor_secret_sync_identity == null ? true : try(local.selection_bound && (local.selection_functions.app_secrets_aws && local.credential_catalog.schema_version == 2 && alltrue([for purpose, entry in var.vendor_secret_sync_identity : local.credential_routes[purpose] && local.credential_catalog.entries[purpose].identity_purpose == purpose && length(local.credential_catalog.entries[purpose].keys) > 0 && local.credential_catalog.entries[purpose].namespace != null])), false)
    error_message = "Require compatible scoped settings for vendor_secret_sync_identity."
  }
}

module "karpenter_controller" {
  source   = "../../../../modules/karpenter_controller"
  for_each = var.karpenter_controller == null ? {} : { candidate = var.karpenter_controller }

  expected_scope     = local.preimpl_expected_scope
  name_prefix        = local.preimpl_name_prefix
  cluster_name       = var.compute_reference.cluster_name
  node_role_arn      = var.compute_reference.node_role_arn
  enable_zonal_shift = each.value.enable_zonal_shift
  queue_kms_key_arn  = each.value.queue_kms_key_arn
  depends_on         = [module.eks_cluster_addons]
}

module "vault_aws_dependencies" {
  source                   = "../../../../modules/vault_aws_dependencies"
  for_each                 = var.vault_aws_dependencies == null ? {} : { candidate = var.vault_aws_dependencies }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope           = { account_id = var.scope.account_id, region = var.scope.region }
  name_prefix              = local.preimpl_name_prefix
  cluster_name             = local.preimpl_cluster_name
  key_deletion_window_days = each.value.key_deletion_window_days
}

module "workload_identity" {
  source                   = "../../../../modules/workload_identity"
  for_each                 = var.workload_identity == null ? {} : var.workload_identity
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope      = local.preimpl_expected_scope
  name_prefix         = local.preimpl_name_prefix
  application         = each.key
  cluster_name        = local.preimpl_cluster_name
  namespace           = each.value.namespace
  service_account     = each.value.service_account
  secret_arns         = each.value.secret_arns
  secret_kms_key_arns = each.value.secret_kms_key_arns
  secret_kms_bindings = each.value.secret_kms_bindings
  database_iam_auth   = each.value.database_iam_auth
  data_access         = each.value.data_access
}

module "vendor_secret_sync_identity" {
  source                   = "../../../../modules/workload_identity"
  for_each                 = var.vendor_secret_sync_identity == null ? {} : var.vendor_secret_sync_identity
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope      = local.preimpl_expected_scope
  name_prefix         = local.preimpl_name_prefix
  cluster_name        = local.preimpl_cluster_name
  application         = "vendor-${each.key}"
  namespace           = local.vendor_sync_namespaces[each.key]
  service_account     = "${var.scope.project}-${each.key}-secret-sync"
  identity_kind       = "vendor_secret_sync"
  secret_arns         = toset([each.value.secret_arn])
  secret_kms_key_arns = []
  secret_kms_bindings = each.value.encryption_mode == "customer_managed" ? { (each.value.secret_arn) = each.value.kms_key_arn } : {}
  database_iam_auth   = null
}

output "karpenter_controller_candidate" {
  value = { for k, m in module.karpenter_controller : k => { controller_role_arn = m.controller_role_arn, interruption_queue_name = m.interruption_queue_name, interruption_queue_arn = m.interruption_queue_arn, node_role_arn = m.node_role_arn, helm_settings = m.helm_settings } }
}

output "vault_aws_dependencies_candidate" {
  value = { for k, m in module.vault_aws_dependencies : k => { unseal_key_arn = m.unseal_key_arn, server_role_arn = m.server_role_arn, helm_seal_inputs = m.helm_seal_inputs } }
}

output "workload_identity_candidate" {
  value = { for k, m in module.workload_identity : k => { role_arn = m.role_arn, binding = m.binding } }
}

output "vendor_secret_sync_identity_candidate" {
  value = {
    for purpose, identity in module.vendor_secret_sync_identity : purpose => {
      role_arn        = identity.role_arn
      association_id  = identity.pod_identity_association_id
      binding         = identity.binding
      encryption_mode = var.vendor_secret_sync_identity[purpose].encryption_mode
    }
  }
}

variable "eck_workload_identity" {
  description = "ECK snapshot and selected Elastic Security collector identity metadata."
  type = object({
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    snapshot = object({
      oidc_provider_arn = string
      bucket_arn        = string
      encryption_mode   = string
      kms_key_arn       = optional(string)
    })
    security_lake_agent = optional(object({
      subscriber_role_arn = string
      external_id         = string
    }))
  })
  default = null
  validation {
    condition     = var.eck_workload_identity == null
    error_message = "M2a draft only. eck_workload_identity must remain null pending authorization."
  }
  # V1 integrity only. B10 must independently bind the V2 producers.
  validation {
    condition = var.eck_workload_identity == null ? true : try(
      var.eck_workload_identity.selection_reference.interface_version == 1 &&
      var.eck_workload_identity.selection_reference.environment == var.scope.environment &&
      var.eck_workload_identity.selection_reference.or != null &&
      var.eck_workload_identity.selection_reference.and != null &&
      var.eck_workload_identity.selection_reference.optional != null &&
      contains(["unselected", "amazon_opensearch", "elastic_stack", "splunk"], var.eck_workload_identity.selection_reference.or["log_analytics"]) &&
      contains(["unselected", "amazon_opensearch_service", "elasticsearch"], var.eck_workload_identity.selection_reference.or["ai_search"]) &&
      contains(["unselected", "splunk_enterprise_security", "elastic_security", "sumo_logic_cloud_siem", "datadog_cloud_siem"], var.eck_workload_identity.selection_reference.or["siem"]) &&
      can(regex("^[0-9a-f]{64}$", var.eck_workload_identity.selection_reference.sha256)) &&
      var.eck_workload_identity.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.eck_workload_identity.selection_reference.interface_version
        environment       = var.eck_workload_identity.selection_reference.environment
        or                = var.eck_workload_identity.selection_reference.or
        and               = var.eck_workload_identity.selection_reference.and
        optional          = var.eck_workload_identity.selection_reference.optional
      })) &&
      (var.eck_workload_identity.selection_reference.or["log_analytics"] == "elastic_stack" ||
        var.eck_workload_identity.selection_reference.or["ai_search"] == "elasticsearch" ||
      var.eck_workload_identity.selection_reference.or["siem"] == "elastic_security") &&
      var.eck_workload_identity.snapshot != null &&
      (var.eck_workload_identity.security_lake_agent != null) == (var.eck_workload_identity.selection_reference.or["siem"] == "elastic_security"), false
    )
    error_message = "Require intact same-environment ECK selection, snapshot metadata and a collector exactly for Elastic Security."
  }
  validation {
    condition = var.eck_workload_identity == null ? true : try(alltrue([
      for purpose in ["es-snapshot", "security-lake-agent"] :
      !contains(keys(local.legacy_workloads), purpose) &&
      !contains(concat(local.legacy_workload_pairs, var.vendor_secret_sync_identity == null ? [] : [
        for vendor in keys(var.vendor_secret_sync_identity) :
        jsonencode([local.vendor_sync_namespaces[vendor], "${var.scope.project}-${vendor}-secret-sync"])
      ]), jsonencode(["elastic", "${var.scope.project}-${purpose}"]))
    ]), false)
    error_message = "Both ECK role purposes and ServiceAccount pairs must remain exclusive."
  }
  validation {
    condition     = var.eck_workload_identity == null ? true : try(local.selection_bound && ((local.selection_functions.logs_elastic || local.selection_functions.siem_elastic || local.selection_functions.ai_elastic) && jsonencode(var.eck_workload_identity.selection_reference) == jsonencode(local.selection_v1) && (var.eck_workload_identity.security_lake_agent != null) == local.selection_functions.siem_elastic), false)
    error_message = "Require compatible scoped settings for eck_workload_identity."
  }
}

module "eck_workload_identity" {
  source                   = "../../../../modules/eck_workload_identity"
  for_each                 = var.eck_workload_identity == null ? {} : { candidate = var.eck_workload_identity }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  expected_scope = {
    project     = var.scope.project
    environment = var.scope.environment
    partition   = var.scope.partition
    account_id  = var.scope.account_id
    region      = var.scope.region
  }
  cluster_name        = local.preimpl_cluster_name
  snapshot            = each.value.snapshot
  security_lake_agent = each.value.security_lake_agent
}

output "eck_workload_identity_candidate" {
  value = {
    for k, m in module.eck_workload_identity : k => {
      snapshot_binding            = m.snapshot_binding
      security_lake_agent_binding = m.security_lake_agent_binding
      status                      = m.status
    }
  }
}
