terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.72.0, < 7.0.0"
    }
    # registry.terraform.io DataDog/datadog, latest 4.33.0 on 2026-12-12 (partner tier,
    # published by Datadog).
    datadog = {
      source  = "DataDog/datadog"
      version = ">= 4.33.0, < 5.0.0"
    }
  }
}
