# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000 and synthetic resource IDs.
mock_provider "aws" {
  # The network policy embeds the endpoint ID, so the mock value is needed at plan time.
  mock_resource "aws_opensearchserverless_vpc_endpoint" {
    override_during = plan
    defaults        = { id = "vpce-0123456789abcdef0" }
  }
}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  purpose        = "logs"
  kms_key_arn    = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  network = {
    vpc_id                             = "vpc-0123456789abcdef0"
    subnet_ids                         = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
    approved_source_security_group_ids = { "eks-node" = "sg-0123456789abcdef0" }
  }
  standby_replicas      = false
  writer_principal_arns = ["arn:aws:iam::000000000000:role/test-dev-role-firehose-logs"]
  reader_principal_arns = ["arn:aws:iam::000000000000:role/test-dev-role-grafana"]
  retention_days        = 30
}

run "log_analytics_collection" {
  command = plan

  assert {
    condition     = aws_opensearchserverless_collection.this.name == "test-dev-aoss-logs" && aws_opensearchserverless_collection.this.type == "TIMESERIES" && aws_opensearchserverless_collection.this.standby_replicas == "DISABLED"
    error_message = "purpose logs is a TIMESERIES collection named <prefix>-aoss-logs."
  }
  assert {
    condition     = jsondecode(aws_opensearchserverless_security_policy.encryption.policy).AWSOwnedKey == false && jsondecode(aws_opensearchserverless_security_policy.encryption.policy).KmsARN == "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
    error_message = "Encryption uses the customer managed key."
  }
  assert {
    condition     = jsondecode(aws_opensearchserverless_security_policy.network.policy)[0].AllowFromPublic == false && tolist(jsondecode(aws_opensearchserverless_security_policy.network.policy)[0].SourceVPCEs) == tolist(["vpce-0123456789abcdef0"])
    error_message = "Only the dedicated VPC endpoint may reach the collection."
  }
  assert {
    condition     = length(jsondecode(aws_opensearchserverless_security_policy.network.policy)[0].Rules) == 1
    error_message = "Dashboards stay closed unless requested."
  }
  assert {
    condition     = length(jsondecode(aws_opensearchserverless_access_policy.data[0].policy)) == 2 && jsondecode(aws_opensearchserverless_access_policy.data[0].policy)[1].Rules[1].Permission == ["aoss:DescribeIndex", "aoss:ReadDocument"]
    error_message = "Writers and readers get separate statements; readers cannot write."
  }
  assert {
    condition     = jsondecode(aws_opensearchserverless_lifecycle_policy.retention[0].policy).Rules[0].MinIndexRetention == "30d"
    error_message = "Log retention follows retention_days."
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.https["eks-node"].from_port == 443 && aws_vpc_security_group_ingress_rule.https["eks-node"].cidr_ipv4 == null
    error_message = "Only HTTPS from approved security groups, never a CIDR."
  }
}

run "vector_collection" {
  command = plan
  variables {
    purpose           = "vector"
    retention_days    = null
    standby_replicas  = true
    dashboards_access = true
  }

  assert {
    condition     = aws_opensearchserverless_collection.this.name == "test-dev-aoss-vector" && aws_opensearchserverless_collection.this.type == "VECTORSEARCH" && aws_opensearchserverless_collection.this.standby_replicas == "ENABLED"
    error_message = "purpose vector is a VECTORSEARCH collection with standby replicas."
  }
  assert {
    condition     = length(aws_opensearchserverless_lifecycle_policy.retention) == 0 && length(jsondecode(aws_opensearchserverless_security_policy.network.policy)[0].Rules) == 2
    error_message = "No retention policy for vector; dashboards only when requested, still private."
  }
}

run "no_principals_no_access_policy" {
  command = plan
  variables {
    writer_principal_arns = []
    reader_principal_arns = []
  }

  assert {
    condition     = length(aws_opensearchserverless_access_policy.data) == 0
    error_message = "Without principals no data access is granted."
  }
}

run "rejects_retention_for_vector" {
  command = plan
  variables {
    purpose = "vector"
  }
  expect_failures = [aws_opensearchserverless_lifecycle_policy.retention]
}

run "rejects_cross_account_principal" {
  command = plan
  variables {
    writer_principal_arns = ["arn:aws:iam::111111111111:role/other"]
  }
  expect_failures = [var.writer_principal_arns]
}

run "rejects_foreign_kms_key" {
  command = plan
  variables {
    kms_key_arn = "arn:aws:kms:us-east-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  }
  expect_failures = [var.kms_key_arn]
}

run "rejects_unknown_purpose" {
  command = plan
  variables {
    purpose = "search"
  }
  expect_failures = [var.purpose]
}

run "rejects_single_subnet" {
  command = plan
  variables {
    network = {
      vpc_id                             = "vpc-0123456789abcdef0"
      subnet_ids                         = ["subnet-0123456789abcdef0"]
      approved_source_security_group_ids = { "eks-node" = "sg-0123456789abcdef0" }
    }
  }
  expect_failures = [var.network]
}
