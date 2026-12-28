# Pre-implementation (local branch asset): reviewed FQDN allowlist rule group
# (infra/modules/network_firewall_rule_group) and the strict-order firewall policy
# candidate (infra/modules/network_firewall_policy) for this root. Both follow the
# root's M2a rule: the inputs stay null, so nothing is created and the existing
# activation state is unchanged.
#
# Connection candidates once authorized:
# - Rule group only (today's Closed Draft contract):
#   network_firewall_rule_group_candidate.rule_group_arn feeds
#   configuration.network_firewall.rule_group_arn; the main-owned network_firewall
#   module then builds its own DEFAULT_ACTION_ORDER policy.
# - Rule group + policy (deny-by-default egress): set network_firewall_policy too.
#   The rule group is built with STRICT_ORDER and referenced by the policy, and
#   the existing optional external policy ARN field remains fixture-only.
#   The Closed Draft creates no firewall and attaches no candidate policy.
# Candidates per environment: the modules' examples/ directories.

variable "network_firewall_rule_group" {
  description = "Egress allowlist candidate: reviewed domains, HOME_NET CIDRs and optional customer managed key."
  type = object({
    allowed_domains = set(string)
    home_net_cidrs  = set(string)
    target_types    = optional(set(string), ["TLS_SNI", "HTTP_HOST"])
    capacity        = optional(number, 1000)
    kms_key_arn     = optional(string)
  })
  default = null
  validation {
    condition     = var.network_firewall_rule_group == null
    error_message = "M2a draft only. network_firewall_rule_group must remain null pending authorization."
  }
}

variable "network_firewall_policy" {
  description = "Strict-order firewall policy candidate that references the egress allowlist rule group. Requires network_firewall_rule_group."
  type = object({
    managed_threat_rule_groups = optional(list(string), [])
    stateful_default_actions   = optional(list(string), ["aws:drop_established", "aws:alert_established"])
    stream_exception_policy    = optional(string, "REJECT")
    tcp_idle_timeout_seconds   = optional(number, 350)
    kms_key_arn                = optional(string)
  })
  default = null
  validation {
    condition     = var.network_firewall_policy == null
    error_message = "M2a draft only. network_firewall_policy must remain null pending authorization."
  }
  validation {
    condition     = var.network_firewall_policy == null || var.network_firewall_rule_group != null
    error_message = "A firewall policy requires the candidate rule group."
  }
}

variable "saas_egress_contract" {
  type = object({
    scope = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    network_base = object({
      interface_version         = number
      scope                     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
      vpc_id                    = string
      protected_private_azs     = list(string)
      protected_private_subnets = map(object({ subnet_id = string, cidr_block = string, availability_zone = string }))
      firewall_subnet_ids_by_az = map(string)
      direct_nat_azs            = list(string)
    })
    routes = map(object({
      selection_id = string
      domains      = map(object({ evidence_ref = string, suffix_approved = bool }))
    }))
  })
  default = null
  validation {
    condition     = var.saas_egress_contract == null
    error_message = "M2a draft only. saas_egress_contract must remain null pending authorization."
  }

  # V1 compatibility integrity only. The independent V2 receipt belongs to B10.
  validation {
    condition = try(alltrue([
      for saas_egress_base in [var.saas_egress_contract == null ? null : var.saas_egress_contract.network_base] : alltrue([
        for saas_egress_selection in [var.saas_egress_contract == null ? null : local.selection_v1] : (
          var.saas_egress_contract == null ? true : try(
            var.saas_egress_contract.scope == var.scope && saas_egress_base.scope == var.scope &&
            var.scope.partition == "aws" && var.scope.region == "ca-central-1" && var.scope.environment == "prod" &&
            can(regex("^[0-9]{12}$", var.scope.account_id)) &&
            can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) &&
            !can(regex("aws|amazon|cognito", var.scope.project)) &&
            saas_egress_selection.interface_version == 1 &&
            saas_egress_selection.environment == var.scope.environment &&
            toset(keys(saas_egress_selection.or)) == toset([
              "apm", "log_analytics", "gitops", "artifact_registry", "event_streaming", "metrics_storage",
              "visualization", "secrets_management", "relational_database", "ai_search", "siem"
            ]) &&
            toset(keys(saas_egress_selection.and)) == toset([
              "opentelemetry_adot", "prometheus_collector", "kustomize", "sonarqube", "trivy", "pagerduty"
            ]) &&
            toset(keys(saas_egress_selection.optional)) == toset([
              "vault_dynamic_credentials", "solarwinds_observability", "bmc_helix"
            ]) &&
            alltrue([for v in saas_egress_selection.or : v != null]) &&
            alltrue([for v in saas_egress_selection.and : v != null]) &&
            alltrue([for v in saas_egress_selection.optional : v != null]) &&
            can(regex("^[0-9a-f]{64}$", saas_egress_selection.sha256)) &&
            saas_egress_selection.sha256 == sha256(jsonencode({
              interface_version = saas_egress_selection.interface_version
              environment       = saas_egress_selection.environment
              or                = saas_egress_selection.or
              and               = saas_egress_selection.and
              optional          = saas_egress_selection.optional
            })), false
          )
        )
      ])
    ]), false)
    error_message = "O-23 requires matching PROD scopes and an intact V1 reference with all 22 selection fields."
  }

  validation {
    condition = try(alltrue([
      for saas_egress_base in [var.saas_egress_contract == null ? null : var.saas_egress_contract.network_base] : alltrue([
        for saas_egress_azs in [saas_egress_base == null ? toset([]) : toset(saas_egress_base.protected_private_azs)] : alltrue([
          for saas_egress_firewall in [saas_egress_base == null ? {} : saas_egress_base.firewall_subnet_ids_by_az] : alltrue([
            for saas_egress_private in [saas_egress_base == null ? {} : saas_egress_base.protected_private_subnets] : alltrue([
              for saas_egress_home_net in [toset([for subnet in saas_egress_private : subnet.cidr_block])] : alltrue([
                for saas_egress_private_ids in [toset([for subnet in saas_egress_private : subnet.subnet_id])] : (
                  var.saas_egress_contract == null ? true : try(
                    saas_egress_base.interface_version == 1 &&
                    can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", saas_egress_base.vpc_id)) &&
                    length(saas_egress_azs) > 0 &&
                    length(saas_egress_azs) == length(saas_egress_base.protected_private_azs) &&
                    length(distinct(saas_egress_base.direct_nat_azs)) == length(saas_egress_base.direct_nat_azs) &&
                    length(setintersection(saas_egress_azs, toset(saas_egress_base.direct_nat_azs))) == 0 &&
                    alltrue([for az in concat(saas_egress_base.protected_private_azs, saas_egress_base.direct_nat_azs, keys(saas_egress_firewall)) :
                      can(regex("^${var.scope.region}[a-z]$", az))
                    ]) &&
                    length(saas_egress_private) > 0 &&
                    length(saas_egress_private_ids) == length(saas_egress_private) &&
                    length(saas_egress_home_net) == length(saas_egress_private) &&
                    toset([for subnet in saas_egress_private : subnet.availability_zone]) == saas_egress_azs &&
                    alltrue([for key, subnet in saas_egress_private :
                      trimspace(key) != "" && can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", subnet.subnet_id)) &&
                      can(cidrnetmask(subnet.cidr_block)) && cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0] &&
                      can(regex("/(1[6-9]|2[0-8])$", subnet.cidr_block))
                    ]) &&
                    length(setsubtract(saas_egress_azs, toset(keys(saas_egress_firewall)))) == 0 &&
                    length(distinct(values(saas_egress_firewall))) == length(saas_egress_firewall) &&
                    alltrue([for id in saas_egress_firewall :
                      can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id)) && !contains(saas_egress_private_ids, id)
                    ]), false
                  )
                )
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require unique scoped subnets, canonical private CIDRs, firewall coverage and no direct NAT in protected AZs."
  }

  validation {
    condition = try(alltrue([
      for saas_egress_routes in [var.saas_egress_contract == null ? {} : var.saas_egress_contract.routes] : alltrue([
        for saas_egress_domain_entries in [flatten([
          for route in saas_egress_routes : keys(route.domains)
          ])] : alltrue([
          for saas_egress_review_entries in [flatten([
            for route in saas_egress_routes : [
              for review in values(route.domains) : review.evidence_ref
            ]
            ])] : alltrue([
            for saas_egress_selection in [var.saas_egress_contract == null ? null : local.selection_v1] : alltrue([
              for saas_egress_selected_ids in [saas_egress_selection == null ? toset([]) : toset(concat(
                [for k, v in saas_egress_selection.or : "or.${k}=${v}"],
                [for k, v in saas_egress_selection.and : "and.${k}=true" if v],
                [for k, v in saas_egress_selection.optional : "optional.${k}=true" if v]
                ))] : (
                var.saas_egress_contract == null ? true : try(
                  length(saas_egress_routes) > 0 &&
                  length(saas_egress_routes) <= 128 &&
                  length(saas_egress_domain_entries) <= 256 &&
                  length(saas_egress_domain_entries) == length(distinct(saas_egress_domain_entries)) &&
                  length(saas_egress_review_entries) == length(distinct(saas_egress_review_entries)) &&
                  length([for r in values(saas_egress_routes) : r if r.selection_id == "optional.bmc_helix=true"]) ==
                  (contains(saas_egress_selected_ids, "optional.bmc_helix=true") ? 1 : 0) &&
                  alltrue([for key, route in saas_egress_routes :
                    can(regex("^[a-z0-9][a-z0-9._-]{0,127}$", key)) &&
                    contains(local.saas_egress_associations, route.selection_id) &&
                    contains(saas_egress_selected_ids, route.selection_id) &&
                    length(route.domains) > 0 && length(route.domains) <= 128 &&
                    (route.selection_id != "optional.bmc_helix=true" ||
                    (length(route.domains) == 1 && !startswith(keys(route.domains)[0], "."))) &&
                    (route.selection_id != "and.pagerduty=true" || (length(route.domains) == 1 && contains(keys(route.domains), "events.pagerduty.com"))) &&
                    alltrue([for domain, review in route.domains :
                      can(regex("^[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}$", domain)) &&
                      length(trimprefix(domain, ".")) <= 253 &&
                      can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$", review.evidence_ref)) &&
                      review.suffix_approved == startswith(domain, ".")
                    ])
                  ]), false
                )
              )
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "Require selected eligible SaaS routes with reviewed lowercase domains and explicit approval for every leading-dot suffix."
  }

  validation {
    condition = try(alltrue([
      for saas_egress_routes in [var.saas_egress_contract == null ? {} : var.saas_egress_contract.routes] : alltrue([
        for saas_egress_domain_entries in [flatten([
          for route in saas_egress_routes : keys(route.domains)
          ])] : alltrue([
          for saas_egress_domains in [toset(saas_egress_domain_entries)] : alltrue([
            for saas_egress_base in [var.saas_egress_contract == null ? null : var.saas_egress_contract.network_base] : alltrue([
              for saas_egress_private in [saas_egress_base == null ? {} : saas_egress_base.protected_private_subnets] : alltrue([
                for saas_egress_home_net in [toset([for subnet in saas_egress_private : subnet.cidr_block])] : (
                  var.saas_egress_contract == null ? true : try(
                    var.network_firewall_rule_group != null && var.network_firewall_policy != null &&
                    var.network_firewall_rule_group.allowed_domains == saas_egress_domains &&
                    var.network_firewall_rule_group.home_net_cidrs == saas_egress_home_net &&
                    var.network_firewall_rule_group.target_types == toset(["TLS_SNI"]) &&
                    var.network_firewall_rule_group.capacity >= 100 && var.network_firewall_rule_group.capacity <= 30000 &&
                    floor(var.network_firewall_rule_group.capacity) == var.network_firewall_rule_group.capacity &&
                    var.network_firewall_policy.stateful_default_actions == tolist(["aws:drop_established", "aws:alert_established"]) &&
                    contains(["DROP", "REJECT"], var.network_firewall_policy.stream_exception_policy) &&
                    length(var.network_firewall_policy.managed_threat_rule_groups) == 0 &&
                    var.network_firewall_policy.tcp_idle_timeout_seconds >= 60 && var.network_firewall_policy.tcp_idle_timeout_seconds <= 6000 &&
                    floor(var.network_firewall_policy.tcp_idle_timeout_seconds) == var.network_firewall_policy.tcp_idle_timeout_seconds &&
                    alltrue([for arn in [var.network_firewall_rule_group.kms_key_arn, var.network_firewall_policy.kms_key_arn] :
                      arn == null ? true : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", arn))
                    ]), false
                  )
                )
              ])
            ])
          ])
        ])
      ])
    ]), false)
    error_message = "O-23 requires the exact projected TLS_SNI domains and HOME_NET, scoped keys and a strict established drop/alert policy without managed groups."
  }
  validation {
    condition     = var.saas_egress_contract == null ? true : try(local.selection_bound && (jsonencode(var.saas_egress_contract.selection_reference) == jsonencode(local.selection_v1)), false)
    error_message = "Require compatible scoped settings for saas_egress_contract."
  }
}

locals {
  saas_egress_selection = var.saas_egress_contract == null ? null : local.selection_v1
  saas_egress_base      = var.saas_egress_contract == null ? null : var.saas_egress_contract.network_base
  saas_egress_routes    = var.saas_egress_contract == null ? {} : var.saas_egress_contract.routes

  # Eligible route associations only. Selection and route completeness remain upstream.
  saas_egress_associations = toset([
    "or.apm=datadog",
    "or.apm=dynatrace",
    "or.apm=new_relic",
    "or.apm=splunk_observability_cloud",
    "or.apm=splunk_appdynamics",
    "or.log_analytics=splunk",
    "or.siem=splunk_enterprise_security",
    "or.siem=sumo_logic_cloud_siem",
    "or.siem=datadog_cloud_siem",
    "or.artifact_registry=jfrog_artifactory",
    "and.pagerduty=true",
    "optional.solarwinds_observability=true",
    "optional.bmc_helix=true",
  ])
  saas_egress_selected_ids = local.saas_egress_selection == null ? toset([]) : toset(concat(
    [for k, v in local.saas_egress_selection.or : "or.${k}=${v}"],
    [for k, v in local.saas_egress_selection.and : "and.${k}=true" if v],
    [for k, v in local.saas_egress_selection.optional : "optional.${k}=true" if v]
  ))
  saas_egress_domain_entries = flatten([
    for route in local.saas_egress_routes : keys(route.domains)
  ])
  saas_egress_review_entries = flatten([
    for route in local.saas_egress_routes : [
      for review in values(route.domains) : review.evidence_ref
    ]
  ])
  saas_egress_domains = toset(local.saas_egress_domain_entries)
  saas_egress_reviewed_suffixes = toset(flatten([
    for route in local.saas_egress_routes : [
      for domain, review in route.domains : domain if startswith(domain, ".") && review.suffix_approved
    ]
  ]))
  saas_egress_private     = local.saas_egress_base == null ? {} : local.saas_egress_base.protected_private_subnets
  saas_egress_private_ids = toset([for subnet in local.saas_egress_private : subnet.subnet_id])
  saas_egress_home_net    = toset([for subnet in local.saas_egress_private : subnet.cidr_block])
  saas_egress_firewall    = local.saas_egress_base == null ? {} : local.saas_egress_base.firewall_subnet_ids_by_az
  saas_egress_azs         = local.saas_egress_base == null ? toset([]) : toset(local.saas_egress_base.protected_private_azs)
}

locals {
  network_firewall_rule_order = var.network_firewall_policy == null ? "DEFAULT_ACTION_ORDER" : "STRICT_ORDER"
}

module "network_firewall_rule_group" {
  source   = "../../../../modules/network_firewall_rule_group"
  for_each = var.network_firewall_rule_group == null ? {} : { candidate = var.network_firewall_rule_group }

  name_prefix           = "${var.scope.project}-${var.scope.environment}"
  o23_reviewed_suffixes = var.saas_egress_contract == null ? null : local.saas_egress_reviewed_suffixes
  allowed_domains       = each.value.allowed_domains
  home_net_cidrs        = each.value.home_net_cidrs
  target_types          = each.value.target_types
  capacity              = each.value.capacity
  rule_order            = local.network_firewall_rule_order
  kms_key_arn           = each.value.kms_key_arn
}

module "network_firewall_policy" {
  source   = "../../../../modules/network_firewall_policy"
  for_each = var.network_firewall_policy == null || var.network_firewall_rule_group == null ? {} : { candidate = var.network_firewall_policy }

  name_prefix = "${var.scope.project}-${var.scope.environment}"
  o23_scope = var.saas_egress_contract == null ? null : {
    partition  = var.scope.partition
    region     = var.scope.region
    account_id = var.scope.account_id
  }
  home_net_cidrs = var.saas_egress_contract == null ? toset([]) : local.saas_egress_home_net
  stateful_rule_groups = [
    { arn = module.network_firewall_rule_group["candidate"].rule_group_arn, priority = 10 },
  ]
  managed_threat_rule_groups = each.value.managed_threat_rule_groups
  active_threat_defense      = true # fixed for PROD
  stateful_default_actions   = each.value.stateful_default_actions
  stream_exception_policy    = each.value.stream_exception_policy
  tcp_idle_timeout_seconds   = each.value.tcp_idle_timeout_seconds
  kms_key_arn                = each.value.kms_key_arn
}

output "network_firewall_rule_group_candidate" {
  value = { for k, m in module.network_firewall_rule_group : k => { rule_group_arn = m.rule_group_arn, rule_order = m.rule_order } }
}

output "network_firewall_policy_candidate" {
  value = { for k, m in module.network_firewall_policy : k => { firewall_policy_arn = m.firewall_policy_arn, rule_group_references = m.rule_group_references } }
}

locals {
  saas_egress_candidate = var.saas_egress_contract == null ? null : {
    interface_version              = 1
    scope                          = var.scope
    selection_sha256               = local.saas_egress_selection.sha256
    vpc_id                         = local.saas_egress_base.vpc_id
    protected_private_azs          = sort(local.saas_egress_base.protected_private_azs)
    protected_private_subnet_cidrs = sort(tolist(local.saas_egress_home_net))
    allowed_domains                = sort(tolist(local.saas_egress_domains))
    reviewed_suffixes              = sort(tolist(local.saas_egress_reviewed_suffixes))
    route_ids                      = sort(keys(local.saas_egress_routes))
    route_selection_ids            = { for k, r in local.saas_egress_routes : k => r.selection_id }
    domain_review_refs = {
      for k, r in local.saas_egress_routes : k => { for d, v in r.domains : d => v.evidence_ref }
    }
    rule_group_arn           = try(module.network_firewall_rule_group["candidate"].rule_group_arn, null)
    firewall_policy_arn      = try(module.network_firewall_policy["candidate"].firewall_policy_arn, null)
    rule_order               = "STRICT_ORDER"
    target_types             = ["TLS_SNI"]
    stateful_default_actions = var.network_firewall_policy.stateful_default_actions
    stream_exception_policy  = var.network_firewall_policy.stream_exception_policy
    status                   = "BLOCKED"
    activation_permitted     = false
    blockers = [
      "B09_EFFECTIVE_ROUTE_PROJECTION_PENDING",
      "B10_TRUSTED_NETWORK_POLICY_BINDING_PENDING",
      "FIREWALL_ATTACHMENT_AND_ENDPOINT_READINESS_PENDING",
      "B11_EGRESS_SECURITY_EVIDENCE_PENDING",
    ]
  }
}

output "saas_egress_candidate" {
  description = "Blocked local O-23 intent only. No publication, attachment or readiness evidence."
  value       = local.saas_egress_candidate
}

output "egress_allowlist_reference_candidate" {
  value = local.saas_egress_candidate == null ? null : {
    schema_version            = 1
    status                    = "BLOCKED"
    activation_permitted      = false
    scope                     = var.scope
    selection_sha256          = local.saas_egress_selection.sha256
    vpc_id                    = local.saas_egress_base.vpc_id
    protected_private_azs     = sort(local.saas_egress_base.protected_private_azs)
    protected_private_subnets = local.saas_egress_private
    firewall_subnet_ids_by_az = local.saas_egress_firewall
    direct_nat_azs            = sort(local.saas_egress_base.direct_nat_azs)
    routes                    = local.saas_egress_routes
    allowed_domains           = sort(tolist(local.saas_egress_domains))
    reviewed_suffixes         = sort(tolist(local.saas_egress_reviewed_suffixes))
    rule_group_arn            = local.saas_egress_candidate.rule_group_arn
    firewall_policy_arn       = local.saas_egress_candidate.firewall_policy_arn
    firewall_arn              = module.network_firewall.firewall_arn
    attached_policy_arn       = module.network_firewall.firewall_policy_arn
    endpoint_ids_by_az        = module.network_firewall.endpoint_ids_by_az
    rule_order                = local.saas_egress_candidate.rule_order
    target_types              = local.saas_egress_candidate.target_types
    stateful_default_actions  = local.saas_egress_candidate.stateful_default_actions
    stream_exception_policy   = local.saas_egress_candidate.stream_exception_policy
  }
}
