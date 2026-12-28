variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "allowed_domains" {
  description = "Reviewed egress domains. A leading dot (.example.com) also allows every subdomain. Wildcards and URLs are rejected."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.allowed_domains) > 0 && length(var.allowed_domains) <= 500 && alltrue([for d in var.allowed_domains : can(regex("^\\.?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", d))])
    error_message = "allowed_domains needs 1-500 lowercase domain names, optionally with one leading dot; no wildcard, scheme, port or path."
  }
}

variable "target_types" {
  description = "Protocols the generated rules inspect: TLS_SNI (HTTPS) and/or HTTP_HOST (HTTP)."
  type        = set(string)
  default     = ["TLS_SNI", "HTTP_HOST"]
  nullable    = false
  validation {
    condition     = length(var.target_types) > 0 && length(setsubtract(var.target_types, ["TLS_SNI", "HTTP_HOST"])) == 0
    error_message = "target_types must be a non-empty subset of TLS_SNI and HTTP_HOST."
  }
}

variable "home_net_cidrs" {
  description = "HOME_NET: the protected source CIDRs (the VPC CIDR, or the protected private subnet CIDRs)."
  type        = set(string)
  nullable    = false
  validation {
    condition     = length(var.home_net_cidrs) > 0 && alltrue([for c in var.home_net_cidrs : can(cidrnetmask(c)) && !startswith(c, "0.0.0.0/")])
    error_message = "home_net_cidrs needs at least one IPv4 CIDR and must not be 0.0.0.0/0."
  }
}

variable "capacity" {
  description = "Rule group capacity (fixed at creation; changing it replaces the rule group)."
  type        = number
  default     = 1000
  nullable    = false
  validation {
    condition     = var.capacity >= 100 && var.capacity <= 30000
    error_message = "capacity must be 100-30000."
  }
}

variable "rule_order" {
  description = "Stateful rule evaluation order. It must equal the consuming firewall policy's rule_order: DEFAULT_ACTION_ORDER for the Closed Draft network_firewall policy, STRICT_ORDER for the network_firewall_policy candidate (deny-by-default egress)."
  type        = string
  default     = "DEFAULT_ACTION_ORDER"
  nullable    = false
  validation {
    condition     = contains(["DEFAULT_ACTION_ORDER", "STRICT_ORDER"], var.rule_order)
    error_message = "rule_order must be DEFAULT_ACTION_ORDER or STRICT_ORDER."
  }
}

variable "kms_key_arn" {
  description = "Optional customer managed KMS key for the rule group. null uses an AWS owned key."
  type        = string
  default     = null
  validation {
    condition     = var.kms_key_arn == null || can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[0-9a-f-]{36}$", var.kms_key_arn))
    error_message = "kms_key_arn must be null or a KMS key ARN."
  }
}

variable "tags" {
  description = "Additional non-secret tags."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "o23_reviewed_suffixes" {
  description = "Null preserves generic rules. An empty set selects O-23 exact FQDNs only."
  type        = set(string)
  default     = null
  nullable    = true
  validation {
    condition = var.o23_reviewed_suffixes == null ? true : try(
      var.rule_order == "STRICT_ORDER" && var.target_types == toset(["TLS_SNI"]) &&
      alltrue([for d in var.allowed_domains :
        length(trimprefix(d, ".")) <= 253 &&
        startswith(d, ".") == contains(var.o23_reviewed_suffixes, d)
      ]) &&
      alltrue([for d in var.o23_reviewed_suffixes : startswith(d, ".") && contains(var.allowed_domains, d)]) &&
      var.capacity == floor(var.capacity) &&
      length(var.home_net_cidrs) > 0 &&
      alltrue([for c in var.home_net_cidrs :
        can(cidrnetmask(c)) && cidrhost(c, 0) == split("/", c)[0] && tonumber(split("/", c)[1]) > 0
      ]), false
    )
    error_message = "O-23 requires STRICT_ORDER with TLS_SNI only, the exact reviewed suffix set, whole capacity and canonical protected IPv4 HOME_NET."
  }
}
