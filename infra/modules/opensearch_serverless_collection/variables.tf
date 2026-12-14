variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "purpose" {
  description = "Responsibility of the collection. logs: Technology Selection log_analytics = amazon_opensearch (TIMESERIES). vector: ai_search = amazon_opensearch_service, RAG vector / hybrid search only (VECTORSEARCH). A4 data search stays on the separate managed domain (infra/modules/opensearch)."
  type        = string
  nullable    = false
  validation {
    condition     = contains(["logs", "vector"], var.purpose)
    error_message = "purpose must be logs or vector."
  }
}

variable "kms_key_arn" {
  description = "Customer managed KMS key in the expected account and Region for collection encryption."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.kms_key_arn))
    error_message = "kms_key_arn must be a KMS key ARN in the expected account and Region."
  }
}

variable "network" {
  description = "Private access only: the collection gets its own OpenSearch Serverless VPC endpoint in 2-6 private subnets; only the listed source security groups reach it on TCP 443."
  type = object({
    vpc_id                             = string
    subnet_ids                         = set(string)
    approved_source_security_group_ids = map(string)
  })
  nullable = false
  validation {
    condition = (
      can(regex("^vpc-([0-9a-f]{8}|[0-9a-f]{17})$", var.network.vpc_id)) &&
      length(var.network.subnet_ids) >= 2 && length(var.network.subnet_ids) <= 6 &&
      alltrue([for id in var.network.subnet_ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))]) &&
      length(var.network.approved_source_security_group_ids) >= 1 && length(var.network.approved_source_security_group_ids) <= 10 &&
      alltrue([for purpose, id in var.network.approved_source_security_group_ids : can(regex("^[a-z0-9]+(-[a-z0-9]+)*$", purpose)) && can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    )
    error_message = "network needs a VPC ID, 2-6 private subnet IDs and 1-10 approved source security groups (lowercase-hyphen purpose => sg- ID)."
  }
}

variable "dashboards_access" {
  description = "Also allow OpenSearch Dashboards through the same VPC endpoint (never public)."
  type        = bool
  default     = false
  nullable    = false
}

variable "standby_replicas" {
  description = "Standby replicas in another AZ. Keep true for STG/PROD; DEV may use false to halve the minimum OCU cost."
  type        = bool
  default     = true
  nullable    = false
}

variable "writer_principal_arns" {
  description = "IAM role ARNs in the expected account that create indexes and write documents (for example the log forwarder Firehose role or an embedding pipeline role)."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(var.writer_principal_arns) <= 10 && alltrue([for arn in var.writer_principal_arns : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/[A-Za-z0-9+=,.@_/-]{1,512}$", arn))])
    error_message = "writer_principal_arns must be at most 10 IAM role ARNs in the expected account."
  }
}

variable "reader_principal_arns" {
  description = "IAM role ARNs in the expected account that only describe and read (for example the application's Pod Identity role or Grafana)."
  type        = set(string)
  default     = []
  nullable    = false
  validation {
    condition     = length(var.reader_principal_arns) <= 10 && alltrue([for arn in var.reader_principal_arns : can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/[A-Za-z0-9+=,.@_/-]{1,512}$", arn))])
    error_message = "reader_principal_arns must be at most 10 IAM role ARNs in the expected account."
  }
}

variable "retention_days" {
  description = "Minimum index retention for purpose logs (1-3650 days). Must be null for vector: RAG indexes are managed by their pipeline."
  type        = number
  default     = null
  validation {
    condition     = var.retention_days == null || try(var.retention_days >= 1 && var.retention_days <= 3650 && floor(var.retention_days) == var.retention_days, false)
    error_message = "retention_days must be a whole number of days from 1 to 3650."
  }
}

variable "tags" {
  description = "Additional non-secret tags. Module-owned Name and service tags take precedence."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "vector_index_names" {
  description = "Literal vector indexes. Null preserves the legacy collection-wide index scope."
  type        = set(string)
  default     = null

  validation {
    condition = var.vector_index_names == null ? true : try(
      var.purpose == "vector" && length(var.vector_index_names) >= 1 && length(var.vector_index_names) <= 64 &&
      alltrue([for name in var.vector_index_names : can(regex("^[a-z0-9][a-z0-9_-]{0,62}$", name))]), false)
    error_message = "Only vector collections accept a selection of 1 to 64 literal lowercase index names."
  }

  validation {
    condition = var.vector_index_names == null ? true : try(
      length(var.writer_principal_arns) > 0 && length(var.reader_principal_arns) > 0 &&
      length(setintersection(var.writer_principal_arns, var.reader_principal_arns)) == 0, false)
    error_message = "Scoped vector access requires separate nonempty writer and reader role sets."
  }
}
