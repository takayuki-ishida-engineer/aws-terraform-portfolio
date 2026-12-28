variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "stateful_rule_groups" {
  description = "Customer stateful rule groups in evaluation order (lowest priority first). Every group must use rule_order STRICT_ORDER, for example network_firewall_rule_group with rule_order = \"STRICT_ORDER\"."
  type = list(object({
    arn      = string
    priority = number
  }))
  nullable = false
  validation {
    condition     = length(var.stateful_rule_groups) >= 1 && length(var.stateful_rule_groups) <= 20 && alltrue([for g in var.stateful_rule_groups : can(regex("^arn:aws:network-firewall:[a-z0-9-]+:[0-9]{12}:stateful-rulegroup/[A-Za-z0-9-]{1,128}$", g.arn)) && g.priority >= 1 && g.priority <= 65535 && floor(g.priority) == g.priority])
    error_message = "stateful_rule_groups needs 1-20 same-partition customer stateful rule group ARNs with whole priorities 1-65535."
  }
  validation {
    condition     = length(distinct([for g in var.stateful_rule_groups : g.priority])) == length(var.stateful_rule_groups) && length(distinct([for g in var.stateful_rule_groups : g.arn])) == length(var.stateful_rule_groups)
    error_message = "Each rule group ARN and each priority may appear once."
  }
}

variable "active_threat_defense" {
  description = "Reference the AWS active threat defense group before every customer group. AWS maintains the indicators, including the infrastructure of agentic offensive frameworks. The group is charged separately."
  type        = bool
  default     = false
  nullable    = false
}

variable "managed_threat_rule_groups" {
  description = "Optional AWS managed strict-order threat signature rule group names, for example ThreatSignaturesMalwareStrictOrder. They are referenced in the policy's Region with priorities after the customer groups. Empty by default; each referenced group consumes policy capacity."
  type        = list(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(var.managed_threat_rule_groups) <= 10 && length(distinct(var.managed_threat_rule_groups)) == length(var.managed_threat_rule_groups) && alltrue([for n in var.managed_threat_rule_groups : can(regex("^(AbusedLegitMalwareDomains|AbusedLegitBotNetCommandAndControlDomains|BotNetCommandAndControlDomains|MalwareDomains|ThreatSignatures(Botnet|BotnetWeb|BotnetWindows|DoS|EmergingEvents|Exploits|FUP|IOC|MalwareCoinmining|MalwareMobile|Malware|MalwareWeb|Phishing|Scanners|Suspect|WebAttacks))StrictOrder$", n))])
    error_message = "managed_threat_rule_groups accepts at most 10 distinct AWS managed StrictOrder rule group names."
  }
}

variable "stateful_default_actions" {
  description = "Actions for traffic that matches no stateful rule. The default drops and alerts established flows, which makes the domain allowlist deny-by-default while still letting TCP and TLS handshakes reach the SNI and Host checks."
  type        = list(string)
  default     = ["aws:drop_established", "aws:alert_established"]
  nullable    = false
  validation {
    condition = (
      length(var.stateful_default_actions) >= 1 &&
      length(setsubtract(var.stateful_default_actions, ["aws:drop_strict", "aws:drop_established", "aws:drop_established_app_layer", "aws:alert_strict", "aws:alert_established", "aws:alert_established_app_layer"])) == 0 &&
      length([for a in var.stateful_default_actions : a if startswith(a, "aws:drop_")]) == 1 &&
      length([for a in var.stateful_default_actions : a if startswith(a, "aws:alert_")]) <= 1
    )
    error_message = "stateful_default_actions needs exactly one aws:drop_* action and at most one aws:alert_* action; a pass-by-default policy is not admitted."
  }
}

variable "stream_exception_policy" {
  description = "Handling of flows broken midstream. REJECT sends a TCP reset so clients fail fast."
  type        = string
  default     = "REJECT"
  nullable    = false
  validation {
    condition     = contains(["DROP", "CONTINUE", "REJECT"], var.stream_exception_policy)
    error_message = "stream_exception_policy must be DROP, CONTINUE or REJECT."
  }
}

variable "tcp_idle_timeout_seconds" {
  description = "TCP idle timeout before a flow is considered idle (60-6000 seconds; the service default is 350)."
  type        = number
  default     = 350
  nullable    = false
  validation {
    condition     = var.tcp_idle_timeout_seconds >= 60 && var.tcp_idle_timeout_seconds <= 6000 && floor(var.tcp_idle_timeout_seconds) == var.tcp_idle_timeout_seconds
    error_message = "tcp_idle_timeout_seconds must be a whole number of seconds from 60 to 6000."
  }
}

variable "home_net_cidrs" {
  description = "Optional policy-level HOME_NET override. Empty keeps each rule group's own HOME_NET."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = alltrue([for c in var.home_net_cidrs : can(cidrnetmask(c)) && !startswith(c, "0.0.0.0/")])
    error_message = "home_net_cidrs must hold IPv4 CIDRs and must not contain 0.0.0.0/0."
  }
}

variable "kms_key_arn" {
  description = "Optional customer managed KMS key for the policy. null keeps the AWS owned key."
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

variable "o23_scope" {
  description = "Declared O-23 SaaS egress scope. Null keeps the generic strict policy contract."
  type        = object({ partition = string, region = string, account_id = string })
  default     = null
  validation {
    condition = var.o23_scope == null ? true : try(
      var.o23_scope.partition == "aws" && var.o23_scope.region == "ca-central-1" &&
      can(regex("^[0-9]{12}$", var.o23_scope.account_id)) &&
      length(var.stateful_rule_groups) == 1 &&
      var.stateful_rule_groups[0].priority == 10 &&
      startswith(var.stateful_rule_groups[0].arn, "arn:${var.o23_scope.partition}:network-firewall:${var.o23_scope.region}:${var.o23_scope.account_id}:stateful-rulegroup/") &&
      length(var.managed_threat_rule_groups) == 0 &&
      var.stateful_default_actions == tolist(["aws:drop_established", "aws:alert_established"]) &&
      contains(["DROP", "REJECT"], var.stream_exception_policy) &&
      length(var.home_net_cidrs) > 0 &&
      alltrue([for c in var.home_net_cidrs :
        can(cidrnetmask(c)) && cidrhost(c, 0) == split("/", c)[0] && tonumber(split("/", c)[1]) > 0
      ]) &&
      (var.kms_key_arn == null ? true : startswith(var.kms_key_arn, "arn:aws:kms:${var.o23_scope.region}:${var.o23_scope.account_id}:key/")), false
    )
    error_message = "O-23 requires one scoped priority-10 group, no managed groups, established drop then alert, DROP or REJECT, canonical IPv4 HOME_NET and a scoped key if supplied."
  }
}
