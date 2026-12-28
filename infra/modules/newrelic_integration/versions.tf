terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.72.0, < 7.0.0"
    }
    # registry.terraform.io newrelic/newrelic, latest 3.102.4 on 2026-12-12 (official
    # New Relic provider).
    newrelic = {
      source  = "newrelic/newrelic"
      version = ">= 3.102.4, < 4.0.0"
    }
  }
}
