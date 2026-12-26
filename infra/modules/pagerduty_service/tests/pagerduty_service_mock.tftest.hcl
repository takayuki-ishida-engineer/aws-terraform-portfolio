# Pre-implementation native test candidate (pass 11, not run). Mock provider only.
mock_provider "pagerduty" {}

variables {
  project     = "test"
  environment = "prod"
  escalation = [
    { delay_minutes = 15, targets = [{ type = "schedule_reference", id = "PABC123" }] },
    { delay_minutes = 30, targets = [{ type = "user_reference", id = "PXYZ789" }] },
  ]
}

run "service_and_policy" {
  command = plan
  assert {
    condition     = pagerduty_service.this.name == "test-prod" && pagerduty_service.this.incident_urgency_rule[0].urgency == "high"
    error_message = "PROD service pages with high urgency."
  }
  assert {
    condition     = length(pagerduty_escalation_policy.this.rule) == 2 && pagerduty_escalation_policy.this.num_loops == 2
    error_message = "Two escalation levels, repeated twice."
  }
}

run "rejects_short_escalation" {
  command = plan
  variables {
    escalation = [{ delay_minutes = 1, targets = [{ type = "user_reference", id = "PXYZ789" }] }]
  }
  expect_failures = [var.escalation]
}
