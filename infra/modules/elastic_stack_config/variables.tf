variable "project" {
  description = "Required project token."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,14}[a-z0-9]$", var.project))
    error_message = "project must be lowercase letters, digits or hyphens."
  }
}

variable "environment" {
  description = "Required environment token (dev, stg, prod)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "lifecycle_policy" {
  description = "Index lifecycle of the log data streams: rollover at 1 day or 50 GB primary shard (Elastic's recommended shard size bound), warm after 7 days, delete after retention_days."
  type = object({
    rollover_max_age              = optional(string, "1d")
    rollover_max_primary_shard_gb = optional(number, 50)
    warm_after_days               = optional(number, 7)
    retention_days                = optional(number, 30)
  })
  default  = {}
  nullable = false
  validation {
    condition     = var.lifecycle_policy.warm_after_days >= 1 && var.lifecycle_policy.retention_days > var.lifecycle_policy.warm_after_days && var.lifecycle_policy.rollover_max_primary_shard_gb >= 1 && var.lifecycle_policy.rollover_max_primary_shard_gb <= 50
    error_message = "lifecycle_policy needs warm_after_days >= 1, retention_days > warm_after_days and a 1-50 GB shard bound."
  }
}

variable "security_detections" {
  description = "Create a dedicated security stream, analyst role and caller-defined detection rules (siem = elastic_security)."
  type        = bool
  default     = false
  nullable    = false
}

variable "ilm_attachment_template_names" {
  description = "Explicit names of pre-existing, externally managed, dedicated project/environment log index templates that reference their own <template>@custom component. Empty keeps attachments absent. Requires separate ownership and activation approval."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition = alltrue([
      for name in var.ilm_attachment_template_names : try(
        length(name) <= 255 &&
        can(regex("^[a-z0-9][a-z0-9._-]*$", name)) &&
        (name == "logs-${var.project}-${var.environment}" ||
          startswith(name, "logs-${var.project}-${var.environment}-")) &&
        !endswith(name, "-"),
        false
      )
    ])
    error_message = "ILM attachment names must identify dedicated project/environment log templates; shared names, wildcards and @custom names are not accepted."
  }
  validation {
    condition = (
      (length(var.ilm_attachment_template_names) == 0 && length(var.external_log_data_stream_names) == 0) ||
      (var.logs_enabled && length(var.ilm_attachment_template_names) > 0 && length(var.external_log_data_stream_names) > 0)
    )
    error_message = "External logs require enabled logs and both template and stream names. Otherwise leave both sets empty."
  }
}

variable "logs_enabled" {
  description = "Create general log data configuration; independent of SIEM and AI."
  type        = bool
  default     = true
  nullable    = false
  validation {
    condition     = var.logs_enabled || var.security_detections || var.ai_search != null
    error_message = "Select at least one Elastic capability."
  }
}
variable "external_log_data_stream_names" {
  description = "Exact existing log data stream names for approved external template mode. Empty in managed mode."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition = alltrue([for n in var.external_log_data_stream_names : try(
      length(n) <= 255 &&
      can(regex("^[a-z0-9][a-z0-9._-]*$", n)) &&
      (n == "logs-${var.project}-${var.environment}" || startswith(n, "logs-${var.project}-${var.environment}-")) &&
      !endswith(n, "-"), false)])
    error_message = "External stream names must be exact, dedicated project/environment log names."
  }
}
variable "security_retention_days" {
  description = "Security stream retention in days (yearly audit candidate, same rationale as Sumo/Splunk)."
  type        = number
  default     = 365
  nullable    = false
  validation {
    condition     = var.security_retention_days >= 1 && floor(var.security_retention_days) == var.security_retention_days
    error_message = "Security retention must be a positive whole number of days."
  }
}
variable "security_rules" {
  description = "Non-secret, normalized vendor KQL rule definitions provided by caller; no built-in cloud-specific query."
  type = map(object({
    name        = string
    description = string
    query       = string
    severity    = string
    risk        = number
    tags        = set(string)
  }))
  default  = {}
  nullable = false
  validation {
    condition = (var.security_detections ? length(var.security_rules) > 0 : length(var.security_rules) == 0) && alltrue([
      for k, r in var.security_rules : try(
        can(regex("^[a-z][a-z0-9_]{0,62}$", k)) &&
        trimspace(r.name) != "" && trimspace(r.description) != "" && trimspace(r.query) != "" &&
        contains(["low", "medium", "high", "critical"], r.severity) &&
        r.risk >= 0 && r.risk <= 100 && floor(r.risk) == r.risk &&
        alltrue([for t in r.tags : trimspace(t) != ""]), false)])
    error_message = "SIEM needs nonempty reviewed KQL rule definitions; unselected SIEM has none."
  }
}
variable "ai_search" {
  description = "Optional vector index contract. Caller supplies approved embedding model identifier and dimensions. null creates no AI objects."
  type = object({
    embedding_model      = string
    embedding_dimensions = number
  })
  default = null
  validation {
    condition = var.ai_search == null ? true : try(
      can(regex("^[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}$", var.ai_search.embedding_model)) &&
      var.ai_search.embedding_dimensions >= 1 && var.ai_search.embedding_dimensions <= 4096 &&
      floor(var.ai_search.embedding_dimensions) == var.ai_search.embedding_dimensions, false)
    error_message = "AI requires a reviewed non-secret model identifier and explicit whole-number vector dimensions (1–4096)."
  }
}

variable "security_external_stream" {
  description = "Exclusive integration stream and template for the environment. Null retains managed security storage."
  type = object({
    data_stream_name    = string
    index_template_name = string
  })
  default = null
  validation {
    condition = var.security_external_stream == null ? true : try(
      var.security_detections &&
      length(var.security_external_stream.data_stream_name) <= 255 &&
      can(regex("^logs-[a-z0-9_]+([.][a-z0-9_]+)*-${local.security_namespace}$", var.security_external_stream.data_stream_name)) &&
      var.security_external_stream.index_template_name == trimsuffix(var.security_external_stream.data_stream_name, "-${local.security_namespace}") &&
      !contains(local.log_stream_names, var.security_external_stream.data_stream_name) &&
      var.security_external_stream.data_stream_name != local.ai_index_name, false
    )
    error_message = "External security requires detections and an exact dedicated dataset template and environment stream separate from logs and AI."
  }
}
