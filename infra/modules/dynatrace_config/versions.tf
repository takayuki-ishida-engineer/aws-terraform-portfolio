terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    dynatrace = {
      source  = "dynatrace-oss/dynatrace"
      version = ">= 1.109.0, < 2.0.0"
    }
  }
}
