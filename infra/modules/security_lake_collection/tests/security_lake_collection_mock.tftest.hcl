# Offline plan of the lake with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  kms_key_arn              = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000000"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  collected_account_ids    = ["000000000000"]
  organization_trail_arn   = "arn:aws:cloudtrail:us-east-1:111111111111:trail/organization"
}

run "six_sources_with_a_customer_key" {
  command = plan
  assert {
    condition     = join(",", output.lake.sources) == "CLOUD_TRAIL_MGMT,EKS_AUDIT,ROUTE53,SH_FINDINGS,VPC_FLOW,WAF" && output.lake.lifecycle_state == "active"
    error_message = "One session must be traceable across audit, network, DNS, Kubernetes and web logs."
  }
  assert {
    condition     = one(one(aws_securitylake_data_lake.this.configuration).encryption_configuration).kms_key_id == var.kms_key_arn
    error_message = "The lake must use the security key."
  }
  assert {
    condition     = aws_iam_role.meta_store.permissions_boundary == var.permissions_boundary_arn
    error_message = "The role of the lake needs the service boundary."
  }
}

run "retired_lake_keeps_its_data" {
  command = plan
  variables {
    lifecycle_state = "retired"
  }
  assert {
    condition     = length(aws_securitylake_aws_log_source.this) == 0 && one(aws_securitylake_data_lake.this.configuration).region == "ca-central-1" && output.lake.kms_key_arn == var.kms_key_arn
    error_message = "Retiring stops the sources and keeps the lake with its key."
  }
}

run "implicit_purge_is_refused" {
  command = plan
  variables {
    lifecycle_state = "deleted"
  }
  expect_failures = [var.lifecycle_state]
}

run "missing_network_source_is_refused" {
  command = plan
  variables {
    sources = ["CLOUD_TRAIL_MGMT", "SH_FINDINGS"]
  }
  expect_failures = [var.sources]
}

run "audit_source_needs_the_organization_trail" {
  command = plan
  variables {
    organization_trail_arn = null
  }
  expect_failures = [var.sources]
}

run "single_account_without_the_audit_source" {
  command = plan
  variables {
    organization_trail_arn = null
    sources                = ["EKS_AUDIT", "ROUTE53", "SH_FINDINGS", "VPC_FLOW", "WAF"]
  }
  assert {
    condition     = output.lake.organization_trail == null && !contains(output.lake.sources, "CLOUD_TRAIL_MGMT")
    error_message = "The missing audit source must stay visible in the output."
  }
}
