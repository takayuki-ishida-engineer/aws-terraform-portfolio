terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # registry.terraform.io grafana/grafana, latest 5.2.0 on 2026-12-12 (published by
    # Grafana Labs). Works against the self-managed Grafana (kubernetes/addons/grafana)
    # and the Amazon Managed Grafana workspace (infra/modules/managed_grafana).
    grafana = {
      source  = "grafana/grafana"
      version = ">= 5.2.0, < 6.0.0"
    }
  }
}
