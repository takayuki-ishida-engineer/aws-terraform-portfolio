terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    platform = {
      source  = "jfrog/platform"
      version = ">= 2.2.11, < 3.0.0"
    }
  }
}
