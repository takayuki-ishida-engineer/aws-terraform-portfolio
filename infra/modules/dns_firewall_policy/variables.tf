variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "vpc_id" {
  description = "VPC whose Resolver queries are filtered."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.vpc_id))
    error_message = "vpc_id must be a VPC ID."
  }
}

variable "allowed_domains" {
  description = "Reviewed destination names from the flow catalog. A leading dot covers the domain and its subdomains."
  type        = set(string)
  nullable    = false
  validation {
    condition = length(var.allowed_domains) > 0 && alltrue([
      for d in var.allowed_domains : can(regex("^\\.?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", d))
    ])
    error_message = "allowed_domains needs lowercase domain names without wildcards; a leading dot is the only suffix form."
  }
  validation {
    condition     = length(setintersection(var.allowed_domains, [".com", ".net", ".org", ".io", ".amazonaws.com", ".aws"])) == 0
    error_message = "A public suffix or all of amazonaws.com is not a reviewed destination. Name the Regional service domains."
  }
}

variable "managed_domain_lists" {
  description = "AWS managed lists by exact name with the list ID of this Region (EXTERNAL INPUT, console or ListFirewallDomainLists). The ID is read back and compared with the name."
  type        = map(object({ list_id = string, action = optional(string, "BLOCK") }))
  nullable    = false
  validation {
    condition = alltrue([
      for name in ["AWSManagedDomainsAggregateThreatList", "AWSManagedDomainsAmazonGuardDutyThreatList"] : contains(keys(var.managed_domain_lists), name)
      ]) && alltrue([
      for name, l in var.managed_domain_lists :
      contains(["AWSManagedDomainsAggregateThreatList", "AWSManagedDomainsAmazonGuardDutyThreatList", "AWSManagedDomainsBotnetCommandandControl", "AWSManagedDomainsMalwareDomainList"], name) &&
      can(regex("^rslvr-fdl-[0-9a-z]{8,32}$", l.list_id)) && contains(["BLOCK", "ALERT"], l.action)
    ])
    error_message = "Provide the aggregate and the GuardDuty threat list with their Regional list IDs; the action is BLOCK or ALERT."
  }
}

variable "advanced_protection" {
  description = "DNS Firewall Advanced: tunnelling and generated domains. ALERT is the starting value that AWS recommends before blocking."
  type        = map(object({ action = string, confidence_threshold = string }))
  default = {
    DNS_TUNNELING  = { action = "BLOCK", confidence_threshold = "HIGH" }
    DGA            = { action = "BLOCK", confidence_threshold = "HIGH" }
    DICTIONARY_DGA = { action = "ALERT", confidence_threshold = "HIGH" }
  }
  nullable = false
  validation {
    condition = toset(keys(var.advanced_protection)) == toset(["DNS_TUNNELING", "DGA", "DICTIONARY_DGA"]) && alltrue([
      for p in values(var.advanced_protection) : contains(["BLOCK", "ALERT"], p.action) && contains(["LOW", "MEDIUM", "HIGH"], p.confidence_threshold)
    ])
    error_message = "All three threat types need an action BLOCK or ALERT and a confidence threshold LOW, MEDIUM or HIGH."
  }
}

variable "unlisted_domains" {
  description = "Answer for every name that no reviewed entry covers. ALERT only while the list is being completed outside PROD."
  type        = string
  default     = "BLOCK"
  nullable    = false
  validation {
    condition     = var.unlisted_domains == "BLOCK" || (var.unlisted_domains == "ALERT" && var.scope.environment != "prod")
    error_message = "PROD blocks names that are not reviewed. ALERT is accepted only in DEV and STG."
  }
}
