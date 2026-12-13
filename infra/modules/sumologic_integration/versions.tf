terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.72.0, < 7.0.0"
    }
    # registry.terraform.io SumoLogic/sumologic, latest 3.5.1 on 2026-12-12 (published
    # by Sumo Logic).
    sumologic = {
      source  = "SumoLogic/sumologic"
      version = ">= 3.5.1, < 4.0.0"
    }
  }
}
