# Offline plan of the boundaries with synthetic values and a mock provider. The asserts read the documents,
# they are no IAM evaluation. The evaluation cases stand in cicd/contracts/test_iam_boundary.py.
mock_provider "aws" {}

variables {
  scope   = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  network = { vpc_id = "vpc-0123456789abcdef0", nat_public_ips = ["192.0.2.10", "192.0.2.11"] }
}

run "ceilings_per_role_class" {
  command = plan
  assert {
    condition     = toset(keys(aws_iam_policy.this)) == toset(["workload", "controller", "service", "person"]) && alltrue([for d in output.documents : length([for s in jsondecode(d).Statement : s if s.Effect == "Allow"]) == 1])
    error_message = "Each boundary has one ceiling statement and denies only."
  }
  assert {
    condition     = contains([for s in jsondecode(output.documents["workload"]).Statement : s.Sid], "OnlyFromTheWorkloadNetwork") && !contains([for s in jsondecode(output.documents["service"]).Statement : s.Sid], "OnlyFromTheWorkloadNetwork") && !contains([for s in jsondecode(output.documents["controller"]).Statement : s.Sid], "NoExposureChange")
    error_message = "The network origin rule belongs to roles inside the VPC only."
  }
}

run "pass_role_is_closed_by_default" {
  command = plan
  assert {
    condition     = one([for s in jsondecode(output.documents["service"]).Statement : s.NotResource if s.Sid == "NamedPassRoleOnly"]) == ["arn:aws:iam::000000000000:role/none"]
    error_message = "Without a named role nothing may be passed."
  }
}

run "wildcard_pass_role_is_refused" {
  command = plan
  variables {
    passable_role_arns = ["arn:aws:iam::000000000000:role/project-prod-*"]
  }
  expect_failures = [var.passable_role_arns]
}

run "private_nat_address_is_refused" {
  command = plan
  variables {
    network = { vpc_id = "vpc-0123456789abcdef0", nat_public_ips = ["10.40.10.4"] }
  }
  expect_failures = [var.network]
}
