variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "purpose" {
  description = "Protected entrance: viewer (CloudFront distribution, us-east-1), api (REST API stage) or login (Cognito user pool)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["viewer", "api", "login"], var.purpose)
    error_message = "purpose must be viewer, api or login."
  }
}

variable "resource_arns" {
  description = "Only login owns an association here. The API State owns each REST stage association."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition = var.purpose != "login" ? length(var.resource_arns) == 0 : (
      length(var.resource_arns) > 0 && alltrue([for a in var.resource_arns : can(regex(
        "^arn:aws:cognito-idp:${var.scope.region}:${var.scope.account_id}:userpool/[A-Za-z0-9_-]{1,55}$", a
      ))])
    )
    error_message = "Login needs scoped Cognito user pools. API and viewer accept no association input."
  }
}

variable "api_guard" {
  description = "Protection generation independently received by the edge root. Only a later, separately approved release may lift the emergency block."
  type = object({
    generation          = number
    observed_generation = number
    blocked             = bool
    release_sha256      = optional(string)
  })
  default = null
  validation {
    condition = var.purpose != "api" ? var.api_guard == null : try(
      var.api_guard.generation >= 1 && var.api_guard.generation == floor(var.api_guard.generation) &&
      var.api_guard.observed_generation >= 0 && var.api_guard.observed_generation == floor(var.api_guard.observed_generation) &&
      (var.api_guard.blocked ?
        (var.api_guard.release_sha256 == null && var.api_guard.generation >= var.api_guard.observed_generation) :
        (var.api_guard.observed_generation > 0 && var.api_guard.generation > var.api_guard.observed_generation &&
          can(regex("^[0-9a-f]{64}$", var.api_guard.release_sha256)))
      ), false
    )
    error_message = "A missing or stale API guard, or a release without a newer reviewed generation, is forbidden."
  }
}

variable "viewer_host" {
  description = "Only accepted Host header of the distribution."
  type        = string
  default     = null
  validation {
    condition     = var.purpose == "viewer" ? can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}$", var.viewer_host)) && try(length(var.viewer_host) <= 50, false) : var.viewer_host == null
    error_message = "viewer needs the exact lowercase host name of at most 50 characters; other purposes take none."
  }
}

variable "requests_per_five_minutes" {
  description = "Requests per source address in five minutes before it is blocked. Set from measured traffic; the default is a starting value."
  type        = number
  default     = 2000
  nullable    = false
  validation {
    condition     = var.requests_per_five_minutes >= 10 && var.requests_per_five_minutes <= 100000 && floor(var.requests_per_five_minutes) == var.requests_per_five_minutes
    error_message = "requests_per_five_minutes must be a whole number from 10 to 100000."
  }
}

variable "sensitive_paths" {
  description = "Lower limits for sign-in and other high-impact paths, by short name."
  type = map(object({
    path_prefix    = string
    limit          = number
    window_seconds = optional(number, 300)
  }))
  default  = {}
  nullable = false
  validation {
    condition = length(var.sensitive_paths) <= 20 && alltrue([for k, p in var.sensitive_paths :
      can(regex("^[a-z][a-z0-9-]{1,30}$", k)) && can(regex("^/[a-z0-9/._-]{1,49}$", p.path_prefix)) &&
      p.limit >= 10 && p.limit < var.requests_per_five_minutes && contains([60, 120, 300, 600], p.window_seconds)
    ])
    error_message = "Use at most 20 lowercase path prefixes with a limit from 10 to below the general limit and a window of 60, 120, 300 or 600 seconds."
  }
  validation {
    condition     = var.purpose != "login" || length(var.sensitive_paths) > 0
    error_message = "The login entrance needs a limit for its sign-in paths."
  }
}

variable "bot_control" {
  description = "Optional paid Bot Control (flag security.waf_bot_control). COMMON recognises self-identifying bots; TARGETED adds challenges and machine learning."
  type        = object({ inspection_level = string })
  default     = null
  validation {
    condition     = var.bot_control == null ? true : contains(["COMMON", "TARGETED"], var.bot_control.inspection_level)
    error_message = "inspection_level must be COMMON or TARGETED."
  }
  validation {
    # A CAPTCHA or challenge breaks managed login enrolment of a software token.
    condition     = var.purpose != "login" || try(var.bot_control.inspection_level, "COMMON") == "COMMON"
    error_message = "The login entrance accepts only the COMMON level."
  }
}

variable "api_security" {
  description = "Optional paid API Security rule group (token attacks at once, behaviour after a learning phase). Not offered for user pools."
  type        = bool
  default     = false
  nullable    = false
  validation {
    condition     = !var.api_security || var.purpose != "login"
    error_message = "API Security cannot protect a user pool."
  }
}

variable "count_only" {
  description = "Managed rule groups that only count for an observation period. Empty in the steady state; the source lists can never be weakened."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(setsubtract(var.count_only, ["AWSManagedRulesCommonRuleSet", "AWSManagedRulesSQLiRuleSet", "AWSManagedRulesAPISecurityRuleSet", "AWSManagedRulesBotControlRuleSet"])) == 0
    error_message = "Only the common, SQL injection, API Security and Bot Control groups may be observed in count mode."
  }
}

variable "logs" {
  description = "Web ACL log group. The key must be in the Region of the web ACL, so a viewer key is a us-east-1 key; null uses the service encryption (recorded regional exception)."
  type        = object({ retention_in_days = optional(number, 90), kms_key_arn = optional(string) })
  default     = {}
  nullable    = false
  validation {
    condition = contains([30, 60, 90, 120, 150, 180, 365, 400], var.logs.retention_in_days) && (
      var.logs.kms_key_arn == null ? var.purpose == "viewer" || var.scope.environment == "dev" :
      can(regex("^arn:aws:kms:${var.purpose == "viewer" ? "us-east-1" : var.scope.region}:${var.scope.account_id}:key/[0-9a-f-]{36}$", var.logs.kms_key_arn))
    )
    error_message = "Use 30 to 400 days and a key in the Region of the web ACL; only the viewer ACL or DEV may omit the key."
  }
}
