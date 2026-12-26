terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    elasticstack = {
      source  = "elastic/elasticstack"
      version = ">= 0.17.0, < 0.18.0"
    }
  }
}
