terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    datadog = {
      source  = "DataDog/datadog"
      version = ">= 4.33.0, < 5.0.0"
    }
  }
}
