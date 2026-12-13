terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # registry.terraform.io solarwinds/swo, latest 0.2.18 on 2026-12-12 (published by
    # SolarWinds; pre-1.0, so the minor version is pinned).
    swo = {
      source  = "solarwinds/swo"
      version = ">= 0.2.18, < 0.3.0"
    }
  }
}
