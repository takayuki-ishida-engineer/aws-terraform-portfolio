terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # registry.terraform.io elastic/elasticstack, latest 0.17.0 on 2026-12-12 (published
    # by Elastic). Targets the ECK-managed cluster of
    # kubernetes/gitops/alternatives/eck/elastic.template.yaml.
    elasticstack = {
      source  = "elastic/elasticstack"
      version = ">= 0.17.0, < 0.18.0"
    }
  }
}
