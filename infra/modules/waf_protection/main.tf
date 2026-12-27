# One web ACL for one entrance: "viewer" (CloudFront), "api" (REST API stage) or
# "login" (Cognito user pool). The fixture-only waf_web_acl module stays unchanged.
#
# Order: reject foreign hosts, then known hostile sources, then rate limits, then
# request contents, then the paid inspections. Rate limits stand before the content
# rules, so that a burst is stopped without paying for the expensive rules.
#
# Evidence: AWS WAF Developer Guide "IP reputation rule groups" (the list blocks the
# infrastructure of agentic offensive frameworks since 2026-12-17; AWS recommends it
# together with the anonymous IP list, rate rules and Bot Control), "API Security",
# "Logging to CloudWatch Logs" (name prefix aws-waf-logs-); Amazon Cognito Developer
# Guide "Associate a web ACL with a user pool" (no request body for managed login,
# account takeover prevention is refused); provider documentation 6.72.0.

locals {
  name       = "${var.scope.project}-${var.scope.environment}-waf-${var.purpose}"
  acl_region = var.purpose == "viewer" ? "us-east-1" : var.scope.region
  sources    = ["AWSManagedRulesAmazonIpReputationList", "AWSManagedRulesAnonymousIpList"]
  contents   = ["AWSManagedRulesKnownBadInputsRuleSet", "AWSManagedRulesCommonRuleSet", "AWSManagedRulesSQLiRuleSet"]
  # name => priority
  managed = merge(
    { for i, n in local.sources : n => 10 + i },
    { for i, n in local.contents : n => 60 + i },
    var.api_security ? { AWSManagedRulesAPISecurityRuleSet = 90 } : {}
  )
  sensitive = { for i, k in sort(keys(var.sensitive_paths)) : k => merge(var.sensitive_paths[k], { priority = 30 + i }) }
}

resource "aws_wafv2_web_acl" "this" {
  region      = local.acl_region
  name        = local.name
  description = "Entrance protection: ${var.purpose}"
  scope       = var.purpose == "viewer" ? "CLOUDFRONT" : "REGIONAL"

  default_action {
    allow {}
  }

  # The State owner verifies the generation receipt independently before any change.
  dynamic "rule" {
    for_each = var.purpose == "api" && try(var.api_guard.blocked, false) ? [1] : []
    content {
      name     = "emergency-stop"
      priority = 0
      action {
        block {}
      }
      statement {
        size_constraint_statement {
          comparison_operator = "GE"
          size                = 0
          field_to_match {
            uri_path {}
          }
          text_transformation {
            priority = 0
            type     = "NONE"
          }
        }
      }
      visibility_config {
        cloudwatch_metrics_enabled = true
        metric_name                = "emergency-stop"
        sampled_requests_enabled   = false
      }
    }
  }

  dynamic "rule" {
    for_each = var.viewer_host == null ? [] : [var.viewer_host]
    content {
      name     = "deny-other-host"
      priority = 0
      action {
        block {}
      }
      statement {
        not_statement {
          statement {
            byte_match_statement {
              positional_constraint = "EXACTLY"
              search_string         = rule.value
              field_to_match {
                single_header {
                  name = "host"
                }
              }
              text_transformation {
                priority = 0
                type     = "LOWERCASE"
              }
            }
          }
        }
      }
      visibility_config {
        cloudwatch_metrics_enabled = true
        metric_name                = "deny-other-host"
        sampled_requests_enabled   = false
      }
    }
  }

  dynamic "rule" {
    for_each = local.managed
    content {
      name     = rule.key
      priority = rule.value
      override_action {
        dynamic "none" {
          for_each = contains(var.count_only, rule.key) ? [] : [1]
          content {}
        }
        dynamic "count" {
          for_each = contains(var.count_only, rule.key) ? [1] : []
          content {}
        }
      }
      statement {
        managed_rule_group_statement {
          name        = rule.key
          vendor_name = "AWS"
        }
      }
      visibility_config {
        cloudwatch_metrics_enabled = true
        metric_name                = rule.key
        sampled_requests_enabled   = false
      }
    }
  }

  rule {
    name     = "rate-all"
    priority = 20
    action {
      block {}
    }
    statement {
      rate_based_statement {
        aggregate_key_type    = "IP"
        evaluation_window_sec = 300
        limit                 = var.requests_per_five_minutes
      }
    }
    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "rate-all"
      sampled_requests_enabled   = false
    }
  }

  # Sign-in and other paths where few requests already matter.
  dynamic "rule" {
    for_each = local.sensitive
    content {
      name     = "rate-${rule.key}"
      priority = rule.value.priority
      action {
        block {}
      }
      statement {
        rate_based_statement {
          aggregate_key_type    = "IP"
          evaluation_window_sec = rule.value.window_seconds
          limit                 = rule.value.limit
          scope_down_statement {
            byte_match_statement {
              positional_constraint = "STARTS_WITH"
              search_string         = rule.value.path_prefix
              field_to_match {
                uri_path {}
              }
              text_transformation {
                priority = 0
                type     = "NORMALIZE_PATH"
              }
              text_transformation {
                priority = 1
                type     = "LOWERCASE"
              }
            }
          }
        }
      }
      visibility_config {
        cloudwatch_metrics_enabled = true
        metric_name                = "rate-${rule.key}"
        sampled_requests_enabled   = false
      }
    }
  }

  dynamic "rule" {
    for_each = var.bot_control == null ? [] : [var.bot_control]
    content {
      name     = "AWSManagedRulesBotControlRuleSet"
      priority = 80
      override_action {
        dynamic "none" {
          for_each = contains(var.count_only, "AWSManagedRulesBotControlRuleSet") ? [] : [1]
          content {}
        }
        dynamic "count" {
          for_each = contains(var.count_only, "AWSManagedRulesBotControlRuleSet") ? [1] : []
          content {}
        }
      }
      statement {
        managed_rule_group_statement {
          name        = "AWSManagedRulesBotControlRuleSet"
          vendor_name = "AWS"
          managed_rule_group_configs {
            aws_managed_rules_bot_control_rule_set {
              inspection_level        = rule.value.inspection_level
              enable_machine_learning = rule.value.inspection_level == "TARGETED"
            }
          }
        }
      }
      visibility_config {
        cloudwatch_metrics_enabled = true
        metric_name                = "AWSManagedRulesBotControlRuleSet"
        sampled_requests_enabled   = false
      }
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = local.name
    sampled_requests_enabled   = false
  }

  tags = merge({ Name = local.name, service = "waf" }, var.purpose == "api" ? {
    guard_generation = tostring(try(var.api_guard.generation, 0))
  } : {})
}

resource "aws_wafv2_web_acl_association" "this" {
  for_each     = var.purpose == "login" ? var.resource_arns : toset([])
  resource_arn = each.value
  web_acl_arn  = aws_wafv2_web_acl.this.arn
}

# AWS requires the prefix aws-waf-logs- and the Region of the web ACL.
resource "aws_cloudwatch_log_group" "this" {
  region                      = local.acl_region
  name                        = "aws-waf-logs-${local.name}"
  retention_in_days           = var.logs.retention_in_days
  kms_key_id                  = var.logs.kms_key_arn
  deletion_protection_enabled = true
  log_group_class             = "STANDARD"
  tags                        = { Name = "aws-waf-logs-${local.name}", service = "waf" }
}

resource "aws_wafv2_web_acl_logging_configuration" "this" {
  region                  = local.acl_region
  resource_arn            = aws_wafv2_web_acl.this.arn
  log_destination_configs = [aws_cloudwatch_log_group.this.arn]

  # Tokens, session cookies and authorization codes never enter the log.
  redacted_fields {
    single_header {
      name = "authorization"
    }
  }
  redacted_fields {
    single_header {
      name = "cookie"
    }
  }
  redacted_fields {
    query_string {}
  }
}
