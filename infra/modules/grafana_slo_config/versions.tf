terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    grafana = {
      source  = "grafana/grafana"
      version = ">= 5.2.0, < 6.0.0"
    }
  }
}
