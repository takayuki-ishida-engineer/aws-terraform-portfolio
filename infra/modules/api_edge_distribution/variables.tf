variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "viewer" {
  description = "Public host name and its us-east-1 certificate."
  type        = object({ domain = string, certificate_arn = string })
  nullable    = false
  validation {
    condition = (
      can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", var.viewer.domain)) &&
      can(regex("^arn:aws:acm:us-east-1:${var.scope.account_id}:certificate/[0-9a-f-]{36}$", var.viewer.certificate_arn))
    )
    error_message = "viewer needs a lowercase host name and a us-east-1 certificate ARN of the same account."
  }
}

variable "origin" {
  description = "Regional custom domain of the REST API and the client certificate that only this distribution presents. The domain needs mutual TLS and a disabled execute-api endpoint."
  type        = object({ domain = string, client_certificate_arn = string })
  nullable    = false
  validation {
    condition = (
      can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", var.origin.domain)) &&
      !can(regex("execute-api|cloudfront\\.net$", var.origin.domain)) && var.origin.domain != var.viewer.domain &&
      can(regex("^arn:aws:acm:us-east-1:${var.scope.account_id}:certificate/[0-9a-f-]{36}$", var.origin.client_certificate_arn)) &&
      var.origin.client_certificate_arn != var.viewer.certificate_arn
    )
    error_message = "origin needs its own custom domain (never execute-api) and a separate us-east-1 client certificate."
  }
}

variable "web_acl_arn" {
  description = "Viewer web ACL of the waf_protection module (CLOUDFRONT scope)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:wafv2:us-east-1:${var.scope.account_id}:global/webacl/${var.scope.project}-${var.scope.environment}-waf-viewer/[0-9a-f-]{36}$", var.web_acl_arn))
    error_message = "web_acl_arn must be the viewer web ACL of the same project, environment and account."
  }
}

variable "log_bucket_arn" {
  description = "network-logs bucket of the storage root (log_delivery writer for us-east-1)."
  type        = string
  nullable    = false
  validation {
    condition     = var.log_bucket_arn == "arn:aws:s3:::${var.scope.project}-${var.scope.environment}-s3-network-logs"
    error_message = "Access logs go only to the network-logs bucket of the same project and environment."
  }
}

variable "enabled" {
  description = "Whether the distribution answers. The first apply keeps it disabled until the origin and the certificates are read back."
  type        = bool
  default     = false
  nullable    = false
}

variable "price_class" {
  description = "Edge locations that serve the distribution."
  type        = string
  default     = "PriceClass_100"
  nullable    = false
  validation {
    condition     = contains(["PriceClass_100", "PriceClass_200", "PriceClass_All"], var.price_class)
    error_message = "price_class must be PriceClass_100, PriceClass_200 or PriceClass_All."
  }
}
