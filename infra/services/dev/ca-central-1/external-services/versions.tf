terraform {
  required_version = "~> 1.17.0"

  # Versions are the latest releases on registry.terraform.io read on 2026-12-12/13
  # (pass 11). The .terraform.lock.hcl for this root is a protected-file candidate
  # (docs/preimplementation/pass11-fulfillment.md, lock candidate); it is not committed here.
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.72.0" # matches every other root of this repository
    }
    datadog = {
      source  = "DataDog/datadog"
      version = "~> 4.33.0"
    }
    newrelic = {
      source  = "newrelic/newrelic"
      version = "~> 3.102.4"
    }
    signalfx = {
      source  = "splunk-terraform/signalfx"
      version = "~> 9.37.0"
    }
    dynatrace = {
      source  = "dynatrace-oss/dynatrace"
      version = "~> 1.109.0"
    }
    sumologic = {
      source  = "SumoLogic/sumologic"
      version = "~> 3.5.1"
    }
    splunk = {
      source  = "splunk/splunk"
      version = "~> 1.6.4"
    }
    elasticstack = {
      source  = "elastic/elasticstack"
      version = "~> 0.17.0"
    }
    pagerduty = {
      source  = "PagerDuty/pagerduty"
      version = "~> 3.37.0"
    }
    grafana = {
      source  = "grafana/grafana"
      version = "~> 5.2.0"
    }
    swo = {
      source  = "solarwinds/swo"
      version = "~> 0.2.18"
    }
  }
}
