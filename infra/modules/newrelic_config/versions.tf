terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    newrelic = {
      source  = "newrelic/newrelic"
      version = ">= 3.102.4, < 4.0.0"
    }
  }
}
