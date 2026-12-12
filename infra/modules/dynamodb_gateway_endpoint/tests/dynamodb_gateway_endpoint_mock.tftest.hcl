# Pre-implementation native test (mock provider only, synthetic account
# 000000000000). No real AWS call.
mock_provider "aws" {}

variables {
  expected_scope  = { environment = "stg", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix     = "test-stg"
  vpc_id          = "vpc-0123456789abcdef0"
  route_table_ids = ["rtb-0aaaaaaaaaaaaaaa1", "rtb-0bbbbbbbbbbbbbbb1"]
  policy_json = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "OpsStateTables"
      Effect    = "Allow"
      Principal = "*"
      Action    = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"]
      Resource  = ["arn:aws:dynamodb:ca-central-1:000000000000:table/test-stg-ddb-ops"]
      Condition = { ArnEquals = { "aws:PrincipalArn" = ["arn:aws:iam::000000000000:role/test-stg-role-ops"] } }
    }]
  })
}

run "scoped_gateway_endpoint" {
  command = plan

  assert {
    condition     = aws_vpc_endpoint.this.vpc_endpoint_type == "Gateway" && aws_vpc_endpoint.this.service_name == "com.amazonaws.ca-central-1.dynamodb"
    error_message = "A Region DynamoDB gateway endpoint is expected."
  }
  assert {
    condition     = length(aws_vpc_endpoint.this.route_table_ids) == 2 && aws_vpc_endpoint.this.tags["Name"] == "test-stg-vpce-dynamodb"
    error_message = "The endpoint must use the explicit tables and the naming rule."
  }
}

run "rejects_wildcard_action" {
  command = plan

  variables {
    policy_json = jsonencode({
      Version   = "2012-10-17"
      Statement = [{ Effect = "Allow", Principal = "*", Action = "dynamodb:*", Resource = "arn:aws:dynamodb:ca-central-1:000000000000:table/test-stg-ddb-ops", Condition = { ArnEquals = { "aws:PrincipalArn" = "arn:aws:iam::000000000000:role/test-stg-role-ops" } } }]
    })
  }

  expect_failures = [var.policy_json]
}

run "rejects_foreign_principal" {
  command = plan

  variables {
    policy_json = jsonencode({
      Version   = "2012-10-17"
      Statement = [{ Effect = "Allow", Principal = "*", Action = "dynamodb:GetItem", Resource = "arn:aws:dynamodb:ca-central-1:000000000000:table/test-stg-ddb-ops", Condition = { ArnEquals = { "aws:PrincipalArn" = "arn:aws:iam::111111111111:role/other" } } }]
    })
  }

  expect_failures = [var.policy_json]
}

run "rejects_missing_condition" {
  command = plan

  variables {
    policy_json = jsonencode({
      Version   = "2012-10-17"
      Statement = [{ Effect = "Allow", Principal = "*", Action = "dynamodb:GetItem", Resource = "arn:aws:dynamodb:ca-central-1:000000000000:table/test-stg-ddb-ops" }]
    })
  }

  expect_failures = [var.policy_json]
}
