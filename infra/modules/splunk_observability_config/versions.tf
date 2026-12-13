terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    signalfx = {
      source  = "splunk-terraform/signalfx"
      version = ">= 9.37.0, < 10.0.0"
    }
  }
}
