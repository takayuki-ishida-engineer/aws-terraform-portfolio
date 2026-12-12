variable "expected_scope" {
  description = "Caller contract for the owning root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix. The hosted zone Name tag is <name_prefix>-r53-<purpose>."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "zone" {
  description = <<-EOT
    Public hosted zone. Either create one (create = true, domain = the delegated
    sub-domain owned by this environment, for example dev.example.com) or use an existing
    zone (zone_id). Registering or delegating the parent domain is an operator step
    outside Terraform; the module outputs the name servers to delegate.
  EOT
  type = object({
    domain  = string
    create  = optional(bool, false)
    zone_id = optional(string)
  })
  validation {
    condition     = can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", var.zone.domain))
    error_message = "zone.domain must be a lowercase DNS name without a trailing dot."
  }
  validation {
    condition     = var.zone.create != (var.zone.zone_id != null)
    error_message = "Set create = true or give zone_id, not both and not neither."
  }
  validation {
    condition     = var.zone.zone_id == null || can(regex("^Z[0-9A-Z]{1,31}$", var.zone.zone_id))
    error_message = "zone_id must be a Route 53 hosted zone ID."
  }
}

variable "cloudfront_aliases" {
  description = "Viewer names (inside zone.domain) aliased to the CloudFront distribution with A and AAAA alias records. DNS only: Route 53 is not on the request path."
  type = map(object({
    name                = string
    distribution_domain = string
  }))
  default = {}
  validation {
    condition     = alltrue([for k, a in var.cloudfront_aliases : can(regex("\\.cloudfront\\.net$", a.distribution_domain))])
    error_message = "distribution_domain must be the distribution's *.cloudfront.net domain name."
  }
  validation {
    condition     = alltrue([for k, a in var.cloudfront_aliases : a.name == var.zone.domain || endswith(a.name, ".${var.zone.domain}")])
    error_message = "Every alias name must be inside zone.domain."
  }
}

variable "acm_validation_records" {
  description = "DNS validation records of ACM certificates (domain_validation_options from the certificate owner, for example the us-east-1 CloudFront certificate and the Regional API certificate). Record names are deduplicated."
  type = list(object({
    name  = string
    type  = string
    value = string
  }))
  default = []
  validation {
    condition     = alltrue([for r in var.acm_validation_records : r.type == "CNAME"])
    error_message = "ACM DNS validation uses CNAME records."
  }
}

variable "caa_issuers" {
  description = "CAA issuers for zone.domain. The default allows Amazon only (ACM), which blocks issuance by any other public CA. Empty disables the CAA record."
  type        = list(string)
  default     = ["amazon.com", "amazontrust.com", "awstrust.com", "amazonaws.com"]
}

variable "query_log_group_arn" {
  description = "Optional CloudWatch Logs group in us-east-1 for public DNS query logging. Its resource policy must allow route53.amazonaws.com (owned by the observability root). null disables query logging."
  type        = string
  default     = null
  validation {
    condition     = var.query_log_group_arn == null || can(regex("^arn:aws:logs:us-east-1:${var.expected_scope.account_id}:log-group:/aws/route53/[A-Za-z0-9._/-]+$", var.query_log_group_arn))
    error_message = "query_log_group_arn must be a same-account us-east-1 log group under /aws/route53/."
  }
}

variable "dnssec" {
  description = <<-EOT
    Optional DNSSEC signing for a zone this module creates. kms_key_arn: an asymmetric
    ECC_NIST_P256 SIGN_VERIFY key in us-east-1 whose key policy allows
    dnssec-route53.amazonaws.com (KMS root). The DS record in the parent zone is an
    operator step; the module outputs it.
  EOT
  type = object({
    kms_key_arn = string
  })
  default = null
  validation {
    condition     = var.dnssec == null || can(regex("^arn:aws:kms:us-east-1:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.dnssec.kms_key_arn))
    error_message = "dnssec.kms_key_arn must be a same-account us-east-1 key ARN."
  }
  validation {
    condition     = var.dnssec == null || var.zone.create
    error_message = "DNSSEC is managed here only for a zone this module creates."
  }
}
