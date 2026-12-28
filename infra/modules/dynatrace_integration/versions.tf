terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.72.0, < 7.0.0"
    }
    # registry.terraform.io dynatrace-oss/dynatrace, latest 1.109.0 on 2026-12-12
    # (provider maintained by Dynatrace).
    dynatrace = {
      source  = "dynatrace-oss/dynatrace"
      version = ">= 1.109.0, < 2.0.0"
    }
  }
}
