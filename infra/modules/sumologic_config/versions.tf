terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    sumologic = {
      source  = "SumoLogic/sumologic"
      version = ">= 3.5.1, < 4.0.0"
    }
  }
}
