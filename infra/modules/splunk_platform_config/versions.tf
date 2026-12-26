terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # registry.terraform.io splunk/splunk, latest 1.6.4 on 2026-12-12 (published by
    # Splunk). Its provider block defaults insecure_skip_verify to true; the root that
    # configures it must set false (certificate verification is never disabled).
    splunk = {
      source  = "splunk/splunk"
      version = ">= 1.6.4, < 2.0.0"
    }
  }
}
