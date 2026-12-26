variable "pki_design" {
  type    = object({ root = object({ organization = string, common_name = string, validity_days = number }), subordinate = object({ organization = string, common_name = string, validity_days = number }) })
  default = null

  validation {
    condition     = var.pki_design == null
    error_message = "Workload PKI activation remains blocked pending Q3 approval."
  }

  validation {
    condition = var.pki_design == null ? true : try(
      var.configuration == null &&
      var.scope.partition == "aws" && var.scope.region == "ca-central-1" &&
      contains(["dev", "stg", "prod"], var.scope.environment) &&
      can(regex("^[0-9]{12}$", var.scope.account_id)) &&
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) &&
      alltrue([for subject in [var.pki_design.root, var.pki_design.subordinate] : (
        subject.organization == trimspace(subject.organization) &&
        can(regex("^[ -~]{1,64}$", subject.organization)) &&
        can(regex("^[A-Za-z0-9][A-Za-z0-9.-]{0,63}$", subject.common_name)) &&
        subject.validity_days > 0 && floor(subject.validity_days) == subject.validity_days
      )]) &&
      lower(var.pki_design.root.common_name) != lower(var.pki_design.subordinate.common_name) &&
      var.pki_design.root.validity_days == 3650 &&
      var.pki_design.subordinate.validity_days == 1825 &&
      var.pki_design.subordinate.validity_days <= var.pki_design.root.validity_days - 1 &&
      keys(var.operator_inputs.pca_subjects_and_validity) == tolist(["root", "subordinate"]) &&
      alltrue([for tier in ["root", "subordinate"] : (
        var.operator_inputs.pca_subjects_and_validity[tier].common_name == var.pki_design[tier].common_name &&
        var.operator_inputs.pca_subjects_and_validity[tier].validity_days == var.pki_design[tier].validity_days
      )]) &&
      var.operator_inputs.certificate_parameter_name == local.pki_parameter_name,
      false
    )
    error_message = "Require exclusive scoped PKI design, distinct valid subjects, a longer root lifetime and matching operator subjects, days and backend parameter path."
  }
}

locals {
  pki_parameter_name     = format("/%s/%s/%s/pki/backend-client-certificate-arn", var.scope.project, var.scope.environment, var.scope.region)
  pki_prepared_ca        = var.pki_design == null ? null : var.pki_design
  pki_prepared_parameter = var.pki_design == null ? null : { certificate_parameter_name = local.pki_parameter_name }
  pki_hierarchy          = module.composition.pki_resources_candidate.hierarchy
  pki_parameter          = module.composition.pki_resources_candidate.parameter
}

output "pki_reference_candidate" {
  description = "Offline metadata only. Installation, trust, rotation and issuer readiness require independent evidence."
  value = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = var.scope
    activation_permitted = false
    purpose              = "workload"
    pki_ref = local.pki_hierarchy == null || local.pki_parameter == null ? null : {
      root_ca_arn                = local.pki_hierarchy.root_ca_arn
      subordinate_ca_arn         = local.pki_hierarchy.subordinate_ca_arn
      certificate_parameter_name = local.pki_parameter.name
    }
    hierarchy = local.pki_hierarchy
    parameter = local.pki_parameter
    blockers = sort([
      "B10_TRUSTED_HANDOFF_PENDING",
      "CERTIFICATE_ROTATION_WRITER_PENDING",
      "DEDICATED_ORIGIN_CLIENT_CA_PENDING",
      "O10_BACKEND_CLIENT_CERTIFICATE_COMPATIBILITY_OPEN",
      "PCA_ISSUER_TEMPLATE_COMPATIBILITY_PENDING",
      "PCA_REVOCATION_DESIGN_PENDING",
      "PCA_RUNTIME_STATUS_UNVERIFIED",
      "Q3_ACTIVATION_PENDING",
      "TRUSTSTORE_VERSION_AND_REVOCATION_EVIDENCE_PENDING",
    ])
  }
}

variable "prod_rotation_refs" {
  type = map(object({
    old_version        = string
    new_version        = string
    issuer_ref         = string
    truststore_version = string
    consumer_receipts  = map(string)
    revocation_ref     = string
  }))
  default  = {}
  nullable = false
  validation {
    condition = try(alltrue([for purpose, r in var.prod_rotation_refs :
      contains(["viewer", "origin-server", "origin-client", "backend-client", "mesh"], purpose) &&
      r.old_version != r.new_version &&
      alltrue([for s in [r.old_version, r.new_version, r.issuer_ref, r.truststore_version, r.revocation_ref] :
      can(regex("^[a-zA-Z0-9_./:@+=-]{1,256}$", s))]) &&
      length(r.consumer_receipts) > 0 &&
      alltrue([for k, h in r.consumer_receipts :
      trimspace(k) != "" && can(regex("^[a-f0-9]{64}$", h))])
    ]), false)
    error_message = "Use distinct certificate generations and consumer receipts."
  }
}
output "prod_rotation_candidate" {
  value = {
    scope                = var.scope
    rotations            = var.prod_rotation_refs
    status               = "BLOCKED"
    activation_permitted = false
  }
}

# Source profile, not an issued certificate. No certificate bytes/keys and no
# renewal, revocation, deletion or truststore update are performed here.
output "w2_pki_purpose_profile" {
  value = {
    scope            = var.scope
    ca_lifetime_days = { root = 3650, subordinate = 1825 }
    # Null is an unresolved issuance location, never a default region.
    certificate_roles = {
      viewer         = { region = "us-east-1", consumer = "cloudfront", trust_domain = "viewer" }
      origin_server  = { region = "ca-central-1", consumer = "regional-api", trust_domain = "origin-server" }
      origin_client  = { region = null, consumer = "origin-mtls", trust_domain = "origin-client" }
      backend_client = { region = null, consumer = "gateway", trust_domain = "backend-client" }
      mesh           = { region = null, consumer = "workload-mesh", trust_domain = "mesh" }
    }
    automatic_revocation       = false
    backend_vpc_link_v2_proven = false
    activation_permitted       = false
  }
}
