# Rights on the data lake (Lake Formation) and the query access of the warehouse to Security
# Lake.
#
# Order of use (separate authorized actions, none of them is taken here):
#   1. readback of the current administrators, default permissions and hybrid locations
#   2. this file: settings, location and explicit grants
#   3. readback per role; only then a person removes IAMAllowedPrincipals from old databases
#   4. external schema in the warehouse (data/security-lake/external_schema.sql.template)

variable "lake_access" {
  description = "Reviewed inputs of the lake rights."
  type = object({
    administrator_role_arns = set(string)
    locations               = optional(map(object({ bucket_prefix_arn = string, role_arn = string })), {})
    grants                  = map(object({ principal_arn = string, database = string, tables = set(string), permissions = optional(set(string), ["DESCRIBE", "SELECT"]) }))
    security_lake_query     = optional(object({ sources = set(string), external_id = string }))
  })
  default = null

  validation {
    condition     = var.lake_access == null
    error_message = "M2a draft only. lake_access must remain null pending authorization."
  }
}

module "lake_access" {
  source   = "../../../../modules/lake_access"
  for_each = var.lake_access == null ? {} : { this = var.lake_access }

  scope                   = module.context.scope
  administrator_role_arns = each.value.administrator_role_arns
  locations               = each.value.locations
  grants                  = each.value.grants
  security_lake_query     = each.value.security_lake_query
}

output "lake_access_candidate" {
  description = "Configured rights. No query was run."
  value = var.lake_access == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    access               = module.lake_access["this"].access
    blockers             = ["CURRENT_SETTINGS_READBACK_PENDING", "OLD_DEFAULT_GRANTS_REMOVAL_PENDING", "EXTERNAL_SCHEMA_PENDING"]
  }
}
