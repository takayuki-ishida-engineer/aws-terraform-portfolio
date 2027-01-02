# Independent data and access contracts on one ECK cluster per environment.
# The root supplies verified TLS and operator credentials outside state.
locals {
  base       = "${var.project}-${var.environment}"
  lc         = var.lifecycle_policy
  detections = var.security_detections ? var.security_rules : {}

  managed_logs         = var.logs_enabled && length(var.ilm_attachment_template_names) == 0
  log_stream_name      = "logs-${local.base}-application"
  security_stream_name = "security-${local.base}-events"
  security_namespace   = replace(local.base, "-", "_")
  security_target_stream_name = !var.security_detections ? null : (
    var.security_external_stream == null ? local.security_stream_name : var.security_external_stream.data_stream_name
  )
  ai_index_name = "ai-${local.base}-documents"
  log_stream_names = !var.logs_enabled ? toset([]) : (
    local.managed_logs ? toset([local.log_stream_name]) : var.external_log_data_stream_names
  )
}

moved {
  from = elasticstack_elasticsearch_index_lifecycle.logs
  to   = elasticstack_elasticsearch_index_lifecycle.logs[0]
}

moved {
  from = elasticstack_elasticsearch_security_role.analyst
  to   = elasticstack_elasticsearch_security_role.analyst[0]
}

resource "elasticstack_elasticsearch_index_lifecycle" "logs" {
  count    = var.logs_enabled ? 1 : 0
  name     = "${local.base}-logs"
  metadata = jsonencode({ managed_by = "terraform", project = var.project, environment = var.environment })

  hot {
    min_age = "0ms"
    set_priority {
      priority = 100
    }
    rollover {
      max_age                = local.lc.rollover_max_age
      max_primary_shard_size = "${local.lc.rollover_max_primary_shard_gb}gb"
    }
  }

  warm {
    min_age = "${local.lc.warm_after_days}d"
    set_priority {
      priority = 50
    }
    readonly {}
    forcemerge {
      max_num_segments = 1
    }
  }

  delete {
    min_age = "${local.lc.retention_days}d"
    delete {}
  }
}

# Bind the existing ILM policy only to explicitly named, externally managed
# log templates. The approved template must already reference its @custom
# component and be dedicated to this project/environment. No adoption here.
resource "elasticstack_elasticsearch_index_template_ilm_attachment" "logs" {
  for_each = var.ilm_attachment_template_names

  index_template = each.key
  lifecycle_name = elasticstack_elasticsearch_index_lifecycle.logs[0].name
}

resource "elasticstack_elasticsearch_index_template" "logs" {
  count          = local.managed_logs ? 1 : 0
  name           = local.log_stream_name
  index_patterns = [local.log_stream_name]
  priority       = 501
  metadata       = jsonencode({ managed_by = "terraform", project = var.project, environment = var.environment, purpose = "logs" })
  data_stream {}
  template {
    settings = jsonencode({ "index.lifecycle.name" = elasticstack_elasticsearch_index_lifecycle.logs[0].name })
    mappings = jsonencode({ properties = { "@timestamp" = { type = "date" } } })
  }
}
resource "elasticstack_elasticsearch_data_stream" "logs" {
  count      = local.managed_logs ? 1 : 0
  name       = local.log_stream_name
  depends_on = [elasticstack_elasticsearch_index_template.logs]
  lifecycle { prevent_destroy = true }
}

resource "elasticstack_elasticsearch_security_role" "analyst" {
  count       = var.logs_enabled ? 1 : 0
  name        = "${local.base}-analyst"
  description = "Read-only search on exact log streams for ${local.base} (Terraform managed)."
  cluster     = ["monitor"]

  indices {
    names      = local.log_stream_names
    privileges = ["read", "view_index_metadata"]
  }
}

resource "elasticstack_elasticsearch_index_lifecycle" "security" {
  count    = var.security_detections ? 1 : 0
  name     = "${local.base}-security"
  metadata = jsonencode({ managed_by = "terraform", project = var.project, environment = var.environment, purpose = "security" })

  hot {
    min_age = "0ms"
    set_priority {
      priority = 100
    }
    rollover {
      max_age                = local.lc.rollover_max_age
      max_primary_shard_size = "${local.lc.rollover_max_primary_shard_gb}gb"
    }
  }

  delete {
    min_age = "${var.security_retention_days}d"
    delete {}
  }
}

resource "elasticstack_elasticsearch_index_template" "security" {
  count          = var.security_detections && var.security_external_stream == null ? 1 : 0
  name           = local.security_stream_name
  index_patterns = [local.security_stream_name]
  priority       = 501
  metadata       = jsonencode({ managed_by = "terraform", project = var.project, environment = var.environment, purpose = "security" })
  data_stream {}
  template {
    settings = jsonencode({ "index.lifecycle.name" = elasticstack_elasticsearch_index_lifecycle.security[0].name })
    mappings = jsonencode({ properties = { "@timestamp" = { type = "date" } } })
  }
}
resource "elasticstack_elasticsearch_data_stream" "security" {
  count      = var.security_detections && var.security_external_stream == null ? 1 : 0
  name       = local.security_stream_name
  depends_on = [elasticstack_elasticsearch_index_template.security]
  lifecycle { prevent_destroy = true }
}

resource "elasticstack_elasticsearch_index_template_ilm_attachment" "security_external" {
  count          = var.security_detections && var.security_external_stream != null ? 1 : 0
  index_template = var.security_external_stream.index_template_name
  lifecycle_name = elasticstack_elasticsearch_index_lifecycle.security[0].name
}

resource "elasticstack_elasticsearch_security_role" "security_analyst" {
  depends_on  = [elasticstack_elasticsearch_data_stream.security]
  count       = var.security_detections ? 1 : 0
  name        = "${local.base}-security-analyst"
  description = "Read security events for ${local.base} (Terraform managed)."

  indices {
    names      = [local.security_target_stream_name]
    privileges = ["read", "view_index_metadata"]
  }
}

resource "elasticstack_kibana_security_detection_rule" "this" {
  for_each   = local.detections
  depends_on = [elasticstack_elasticsearch_data_stream.security]

  name        = each.value.name
  description = each.value.description
  type        = "query"
  query       = each.value.query
  language    = "kuery"
  enabled     = var.security_external_stream == null
  severity    = each.value.severity
  risk_score  = each.value.risk
  from        = "now-15m"
  to          = "now"
  interval    = "5m"
  index       = [local.security_target_stream_name]
  author      = ["${var.project} platform team"]
  tags        = sort(tolist(setunion(toset([var.project, var.environment]), each.value.tags)))
  max_signals = 100
}

resource "elasticstack_elasticsearch_index" "ai" {
  count               = var.ai_search == null ? 0 : 1
  name                = local.ai_index_name
  use_existing        = false
  deletion_protection = true
  mappings = jsonencode({
    _meta = { embedding_model = var.ai_search.embedding_model }
    properties = {
      embedding = {
        type       = "dense_vector"
        dims       = var.ai_search.embedding_dimensions
        index      = true
        similarity = "cosine"
      }
      # Same fields as data/vector-search/vector_client.py, which filters, sorts and replaces by them.
      audience      = { type = "keyword" }
      part          = { type = "integer" }
      source        = { type = "keyword" }
      source_sha256 = { type = "keyword" }
      text          = { type = "text" }
    }
  })
  lifecycle { prevent_destroy = true }
}

resource "elasticstack_elasticsearch_security_role" "ai_reader" {
  count       = var.ai_search != null ? 1 : 0
  name        = "${local.base}-ai-reader"
  description = "Read vector documents for ${local.base} (Terraform managed)."

  indices {
    names      = [elasticstack_elasticsearch_index.ai[0].name]
    privileges = ["read", "view_index_metadata"]
  }
}

resource "elasticstack_elasticsearch_security_role" "ai_writer" {
  count       = var.ai_search != null ? 1 : 0
  name        = "${local.base}-ai-writer"
  description = "Index vector documents for ${local.base} (Terraform managed)."

  indices {
    names      = [elasticstack_elasticsearch_index.ai[0].name]
    privileges = ["delete", "index", "read", "view_index_metadata"] # replacing a document finds and deletes its old parts
  }
}
