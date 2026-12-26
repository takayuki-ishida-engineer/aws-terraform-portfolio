terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.72.0, < 7.0.0"
    }
    # registry.terraform.io splunk-terraform/signalfx, latest 9.37.0 on 2026-12-12
    # (Splunk Observability Cloud provider published by Splunk).
    signalfx = {
      source  = "splunk-terraform/signalfx"
      version = ">= 9.37.0, < 10.0.0"
    }
  }
}
