# Client certificates of the two API sections: issuing CAs below the workload root CA, the
# truststore of the API domain and the rotation functions.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. workload root CA of this root (pki_design), truststore and evidence bucket of the
#      storage root with the four function roles below as writers
#   2. this file with enabled = false; readback of the CAs, of the truststore version and of
#      the four role policies
#   3. enabled = true: the weekly run issues the first certificates, which nobody uses yet
#   4. per section: consumer readback, CERT-DUAL, CERT-SWITCH, then the reference object goes
#      to the api or edge root by pull request, and after its readback CERT-RETIRE
# Rollback: CERT-SWITCH with step rollback and the older reference object. A CA is taken out
# of service by a truststore version without it (docs/certificate-rotation.md).

variable "certificate_design" {
  description = "Reviewed inputs of the client certificates. Names are public subject data."
  type = object({
    root_ca_arn  = string
    authorities  = map(object({ organization = string, common_name = string, validity_days = number }))
    common_names = map(string)
    artifact     = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
    keys         = object({ evidence = string, operations = string, logs = string })
    truststore   = optional(object({ kms_key_arn = string, previous_ca_pem = optional(list(string), []) }))
    enabled      = optional(bool, false)
  })
  default = null

  validation {
    condition     = var.certificate_design == null
    error_message = "M2a draft only. certificate_design must remain null pending authorization."
  }
  validation {
    condition     = var.certificate_design == null ? true : keys(var.certificate_design.authorities) == keys(var.certificate_design.common_names) && !var.certificate_design.enabled
    error_message = "Every section needs a CA and a certificate name, and the rotation starts switched off."
  }
}

locals {
  certificates = var.certificate_design == null ? {} : { this = var.certificate_design }
}

module "purpose_certificate_authorities" {
  source   = "../../../../modules/purpose_certificate_authorities"
  for_each = local.certificates

  scope       = module.context.scope
  root_ca_arn = each.value.root_ca_arn
  authorities = each.value.authorities
  truststore = each.value.truststore == null ? null : {
    bucket_name     = "${module.context.scope.project}-${module.context.scope.environment}-s3-mtls-truststore"
    kms_key_arn     = each.value.truststore.kms_key_arn
    previous_ca_pem = each.value.truststore.previous_ca_pem
  }
}

module "certificate_rotation" {
  source   = "../../../../modules/certificate_rotation"
  for_each = local.certificates

  origin_control       = var.origin_revocation
  scope                = module.context.scope
  enabled              = each.value.enabled
  artifact             = each.value.artifact
  keys                 = each.value.keys
  evidence_bucket_name = "${module.context.scope.project}-${module.context.scope.environment}-s3-evidence"
  topic_arn            = "arn:aws:sns:${module.context.scope.region}:${module.context.scope.account_id}:${module.context.scope.project}-${module.context.scope.environment}-sns-security"
  sections = { for section, rules in module.purpose_certificate_authorities[each.key].issuing_rules : section => {
    authority_arn = rules.certificate_authority_arn
    template_arn  = rules.template_arn
    leaf_days     = rules.leaf_days
    region        = rules.region
    common_name   = each.value.common_names[section]
  } }
}

output "certificate_rotation_candidate" {
  description = "Configured client certificates. Nothing was issued, switched or read."
  value = var.certificate_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    rotation             = module.certificate_rotation["this"].configured
    evidence_writers     = module.certificate_rotation["this"].evidence_writer_role_arns
    truststore           = module.purpose_certificate_authorities["this"].truststore
    # One CA per section, so that a certificate of one section is worthless in the others.
    section_authorities = merge(module.purpose_certificate_authorities["this"].authority_arns, { mesh = try(local.pki_hierarchy.subordinate_ca_arn, null) })
    blockers            = ["CA_READBACK_PENDING", "ROLE_POLICY_READBACK_PENDING", "CONSUMER_READBACK_PENDING", "O10_BACKEND_CLIENT_CERTIFICATE_COMPATIBILITY_OPEN"]
  }
}
