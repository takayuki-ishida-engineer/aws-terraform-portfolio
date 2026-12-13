# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "elasticstack" {}

variables {
  project     = "test"
  environment = "dev"
}

run "lifecycle_and_role" {
  command = plan
  assert {
    condition     = elasticstack_elasticsearch_index_lifecycle.logs.delete.min_age == "30d" && elasticstack_elasticsearch_index_lifecycle.logs.warm.min_age == "7d"
    error_message = "Warm after 7 days, delete after 30 days."
  }
  assert {
    condition     = length(elasticstack_kibana_security_detection_rule.this) == 0
    error_message = "No detections unless selected."
  }
}

run "detections" {
  command = plan
  variables {
    security_detections = true
  }
  assert {
    condition     = length(elasticstack_kibana_security_detection_rule.this) == 3
    error_message = "Three CloudTrail detections."
  }
}

run "rejects_retention_before_warm" {
  command = plan
  variables {
    lifecycle_policy = { warm_after_days = 10, retention_days = 5 }
  }
  expect_failures = [var.lifecycle_policy]
}
