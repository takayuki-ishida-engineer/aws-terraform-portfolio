variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "enabled" {
  description = "Whether the schedules run and the alarms notify. The PROD root passes false until the separate activation step."
  type        = bool
  default     = false
  nullable    = false
}

variable "artifact" {
  description = "Reviewed ZIP of ops/lambdas/certificate_rotation with claim.py and policy.py of the approved operations and the pinned cryptography package for arm64."
  type        = object({ s3_bucket = string, s3_key = string, s3_object_version = string })
  nullable    = false
}

variable "keys" {
  description = "Domain keys: evidence (security domain), operations (tables) and logs."
  type        = object({ evidence = string, operations = string, logs = string })
  nullable    = false
  validation {
    condition     = alltrue([for k in values(var.keys) : can(regex("^arn:aws:kms:${var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", k))])
    error_message = "keys must be key ARNs of the same account and Region."
  }
}

variable "evidence_bucket_name" {
  description = "Locked evidence bucket of the storage root. The four functions write below certificates/."
  type        = string
  nullable    = false
  validation {
    condition     = var.evidence_bucket_name == "${var.scope.project}-${var.scope.environment}-s3-evidence"
    error_message = "Receipts go only to the evidence bucket of the same project and environment."
  }
}

variable "topic_arn" {
  description = "Topic of the security people. Its policy must allow the alarms of this account."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:sns:${var.scope.region}:${var.scope.account_id}:[A-Za-z0-9_-]{1,256}$", var.topic_arn))
    error_message = "topic_arn must be a topic of the same account and Region."
  }
}

variable "sections" {
  description = "Client sections with the issuing rules of the purpose_certificate_authorities module and the subject of the certificate. CloudFront reads its certificate in us-east-1, API Gateway in the Region of the API."
  type = map(object({
    authority_arn = string
    template_arn  = string
    leaf_days     = number
    region        = string
    common_name   = string
  }))
  nullable = false
  validation {
    condition     = length(var.sections) >= 1 && length(setsubtract(keys(var.sections), ["origin-client", "backend-client"])) == 0 && length(distinct([for s in values(var.sections) : s.authority_arn])) == length(var.sections)
    error_message = "sections accepts origin-client and backend-client, each with its own CA."
  }
  validation {
    condition = alltrue([for name, s in var.sections :
      can(regex("^arn:aws:acm-pca:${var.scope.region}:${var.scope.account_id}:certificate-authority/[0-9a-f-]{36}$", s.authority_arn)) &&
      s.template_arn == "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1" && s.leaf_days == 90 &&
      s.region == (name == "origin-client" ? "us-east-1" : var.scope.region) && can(regex("^[a-z0-9]([a-z0-9.-]{1,61}[a-z0-9])$", s.common_name))
    ])
    error_message = "A section needs a CA of this account, the client template, 90 days, the Region of its consumer and a lowercase common name."
  }
}
