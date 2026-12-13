# =============================================================================
# Elastic Stack configuration (pass 11): log_analytics = elastic_stack,
# ai_search = elasticsearch, siem = elastic_security.
#
# The cluster itself is ECK-managed (kubernetes/gitops/alternatives/eck). This module
# configures it through the official provider: an ILM policy for the portfolio's log
# data streams, a read-only analyst role scoped to them and, optionally, Elastic
# Security detection rules on CloudTrail. No API key, user or password is created
# here (each would be a secret in state); the provider authenticates with an API key
# from the operator environment (ELASTICSEARCH_API_KEY / KIBANA_API_KEY) and verifies
# the cluster certificate against the ECK CA (ca_file in the root, never insecure).
# =============================================================================

locals {
  base    = "${var.project}-${var.environment}"
  pattern = "logs-${local.base}*"
  lc      = var.lifecycle_policy
}

resource "elasticstack_elasticsearch_index_lifecycle" "logs" {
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
  lifecycle_name = elasticstack_elasticsearch_index_lifecycle.logs.name
}

resource "elasticstack_elasticsearch_security_role" "analyst" {
  name        = "${local.base}-analyst"
  description = "Read-only search on ${local.pattern} (Terraform managed)."
  cluster     = ["monitor"]

  indices {
    names      = [local.pattern]
    privileges = ["read", "view_index_metadata"]
  }
}

locals {
  detections = var.security_detections ? {
    root_usage = {
      name     = "AWS root user activity (${local.base})"
      query    = "event.dataset:aws.cloudtrail and aws.cloudtrail.user_identity.type:Root and not event.action:ConsoleLogin"
      severity = "high"
      risk     = 73
    }
    trail_tamper = {
      name     = "CloudTrail logging stopped or deleted (${local.base})"
      query    = "event.dataset:aws.cloudtrail and event.action:(StopLogging or DeleteTrail or UpdateTrail)"
      severity = "critical"
      risk     = 99
    }
    kms_deletion = {
      name     = "KMS key scheduled for deletion (${local.base})"
      query    = "event.dataset:aws.cloudtrail and event.action:ScheduleKeyDeletion"
      severity = "high"
      risk     = 73
    }
  } : {}
}

resource "elasticstack_kibana_security_detection_rule" "this" {
  for_each = local.detections

  name        = each.value.name
  description = "CloudTrail detection for ${local.base} (Terraform managed)."
  type        = "query"
  query       = each.value.query
  language    = "kuery"
  enabled     = true
  severity    = each.value.severity
  risk_score  = each.value.risk
  from        = "now-15m"
  to          = "now"
  interval    = "5m"
  index       = [local.pattern]
  author      = ["${var.project} platform team"]
  tags        = [var.project, var.environment, "cloudtrail"]
  max_signals = 100
}
