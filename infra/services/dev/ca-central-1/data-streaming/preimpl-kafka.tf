# Source projection only. Existing MSK and Flink fixtures stay inactive and unchanged.
# B09 effective backend exclusion and B10 versioned stream-ref need separate approvals.
# Preserve E068, E069 and E073. No new state owner or stream-ref v1 substitution.
variable "self_managed_kafka" {
  description = "Candidate metadata from the existing route and Technology Selection producers."
  type = object({
    selection_reference = object({
      interface_version = number
      environment       = string
      or                = map(string)
      and               = map(bool)
      optional          = map(bool)
      sha256            = string
    })
    route_catalog_sha256 = string
    routes = map(object({
      topics            = set(string)
      requires_connect  = bool
      requires_flink    = bool
      replay_source_ref = string
    }))
    topics = map(object({
      partitions     = number
      retention_ms   = number
      cleanup_policy = string
    }))
  })
  default = null

  validation {
    condition     = var.self_managed_kafka == null
    error_message = "M2a draft only. self_managed_kafka must remain null pending authorization."
  }

  # V1 integrity alone cannot attest provenance or the independent V2 digest.
  validation {
    condition = var.self_managed_kafka == null ? true : try(
      var.self_managed_kafka.selection_reference.interface_version == 1 &&
      var.self_managed_kafka.selection_reference.environment == var.scope.environment &&
      var.self_managed_kafka.selection_reference.or != null &&
      var.self_managed_kafka.selection_reference.and != null &&
      var.self_managed_kafka.selection_reference.optional != null &&
      var.self_managed_kafka.selection_reference.or["event_streaming"] == "self_managed_kafka" &&
      can(regex("^[0-9a-f]{64}$", var.self_managed_kafka.selection_reference.sha256)) &&
      var.self_managed_kafka.selection_reference.sha256 == sha256(jsonencode({
        interface_version = var.self_managed_kafka.selection_reference.interface_version
        environment       = var.self_managed_kafka.selection_reference.environment
        or                = var.self_managed_kafka.selection_reference.or
        and               = var.self_managed_kafka.selection_reference.and
        optional          = var.self_managed_kafka.selection_reference.optional
      })), false
    )
    error_message = "Require an intact same-environment V1 self-managed Kafka selection."
  }

  validation {
    condition = var.self_managed_kafka == null ? true : try(
      can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) &&
      !can(regex("aws|amazon|cognito", var.scope.project)) &&
      var.scope.environment == "dev" && var.scope.partition == "aws" &&
      var.scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.scope.account_id)) &&
      try(var.configuration.msk_cluster, null) == null &&
      try(var.configuration.msk_connect, null) == null &&
      var.operator_inputs.topic_catalog != null, false
    )
    error_message = "Require DEV scope and the existing topic catalog without MSK Cluster or MSK Connect."
  }

  # The legacy topic_catalog cannot prove schema, route coverage or digest.
  validation {
    condition = var.self_managed_kafka == null ? true : try(
      can(regex("^[0-9a-f]{64}$", var.self_managed_kafka.route_catalog_sha256)) &&
      length(var.self_managed_kafka.routes) > 0 &&
      length(var.self_managed_kafka.topics) > 0 &&
      alltrue([for id, route in var.self_managed_kafka.routes :
        can(regex("^[a-z0-9]([-a-z0-9]{0,22}[a-z0-9])?$", id)) &&
        route.requires_connect != null && route.requires_flink != null &&
        length(route.topics) > 0 &&
        can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$", route.replay_source_ref)) &&
        !can(regex("[.][.]|//|/[.](/|$)|/$", route.replay_source_ref))
      ]) &&
      toset(flatten([for route in var.self_managed_kafka.routes : tolist(route.topics)])) == toset(keys(var.self_managed_kafka.topics)), false
    )
    error_message = "Require an explicit route digest, valid route IDs, replay references and exact topic coverage."
  }

  validation {
    condition = var.self_managed_kafka == null ? true : try(alltrue([
      for name, topic in var.self_managed_kafka.topics :
      can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", name)) &&
      floor(topic.partitions) == topic.partitions && topic.partitions >= 1 && topic.partitions <= 2147483647 &&
      floor(topic.retention_ms) == topic.retention_ms && topic.retention_ms >= 1 && topic.retention_ms <= 9223372036854775807 &&
      contains(["delete", "compact", "compact,delete"], topic.cleanup_policy)
    ]), false)
    error_message = "Require literal DNS-label topics, positive bounded integer partitions and retention, and supported cleanup policies."
  }
  validation {
    condition = var.self_managed_kafka == null ? true : try(local.selection_bound && (local.selection_functions.stream_strimzi && jsonencode(var.self_managed_kafka.selection_reference) == jsonencode(local.selection_v1) && var.streaming_design == null && !(try(var.configuration.msk_cluster,null) != null || try(var.configuration.msk_connect,null) != null || try(var.configuration.flink_application,null) != null || try(var.configuration.firehose_stream,null) != null)), false)
    error_message = "Require compatible scoped settings for self_managed_kafka."
  }
}

# Expected DNS only. Actual listener status and an approved V2 binding are required.
output "self_managed_kafka_candidate" {
  value = var.self_managed_kafka == null ? null : {
    scope                      = var.scope
    backend                    = "self_managed_kafka"
    authentication             = "mtls"
    namespace                  = "kafka"
    cluster_name               = "${var.scope.project}-kafka"
    expected_bootstrap_servers = "${var.scope.project}-kafka-kafka-bootstrap.kafka.svc.cluster.local:9093"
    topics                     = sort(keys(var.self_managed_kafka.topics))
    route_ids                  = sort(keys(var.self_managed_kafka.routes))
    route_catalog_sha256       = var.self_managed_kafka.route_catalog_sha256
    selection_sha256           = var.self_managed_kafka.selection_reference.sha256
    status                     = "NOT_READY"
    activation_permitted       = false
  }
}
