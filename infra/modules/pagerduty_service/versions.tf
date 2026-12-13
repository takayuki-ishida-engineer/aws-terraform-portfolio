terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # registry.terraform.io PagerDuty/pagerduty, latest 3.37.0 on 2026-12-12 (published
    # by PagerDuty).
    pagerduty = {
      source  = "PagerDuty/pagerduty"
      version = ">= 3.37.0, < 4.0.0"
    }
  }
}
