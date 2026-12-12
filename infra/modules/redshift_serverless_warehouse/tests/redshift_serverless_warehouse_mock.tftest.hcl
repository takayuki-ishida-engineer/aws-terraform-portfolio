# Pre-implementation native test candidate (pass 10, not run). Mock provider only;
# synthetic account 000000000000, no real API, key, bucket or network.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  network = {
    vpc_id = "vpc-00000000000000001"
    subnets = {
      wh1 = { id = "subnet-00000000000000031", cidr_block = "10.40.30.0/24", az_id = "cac1-az1" }
      wh2 = { id = "subnet-00000000000000032", cidr_block = "10.40.31.0/24", az_id = "cac1-az2" }
    }
    supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
    allowed_source_security_group_ids = { dbt = "sg-00000000000000011" }
    s3_prefix_list_id                 = "pl-00000001"
  }
  enhanced_vpc_routing = false
  capacity             = { base_rpu = 8, max_rpu = 32 }
  usage_limit          = { rpu_hours = 100, period = "monthly", breach_action = "deactivate" }
  encryption = {
    namespace_kms_key_arn    = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000031"
    admin_secret_kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000032"
  }
  data_access = {
    read_bucket_arns  = ["arn:aws:s3:::test-dev-s3-lake"]
    write_bucket_arns = ["arn:aws:s3:::test-dev-s3-lake"]
    kms_key_arns      = ["arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000033"]
  }
}

run "two_az_evr_off_private" {
  command = plan

  assert {
    condition     = aws_redshiftserverless_workgroup.this.publicly_accessible == false && aws_redshiftserverless_workgroup.this.enhanced_vpc_routing == false && aws_redshiftserverless_workgroup.this.port == 5439
    error_message = "Workgroup is private on 5439; EVR off in the two-AZ topology."
  }
  assert {
    condition     = output.security_exception.approval == "NOT_RECORDED" && output.security_exception.status == "EXCEPTION_REQUIRED"
    error_message = "The EVR-off exception is reported and never self-approved."
  }
  assert {
    condition     = length(aws_vpc_security_group_egress_rule.s3) == 0 && length(aws_vpc_security_group_ingress_rule.sql) == 1
    error_message = "No egress without EVR; SQL only from the approved client group."
  }
  assert {
    condition     = aws_redshiftserverless_namespace.this.manage_admin_password == true && aws_redshiftserverless_namespace.this.tags["backup"] == "standard"
    error_message = "Admin secret is Redshift-managed; namespace carries the backup tier tag."
  }
}

run "three_az_evr_on" {
  command = plan
  variables {
    enhanced_vpc_routing = true
    network = {
      vpc_id = "vpc-00000000000000001"
      subnets = {
        wh1 = { id = "subnet-00000000000000031", cidr_block = "10.40.30.0/24", az_id = "cac1-az1" }
        wh2 = { id = "subnet-00000000000000032", cidr_block = "10.40.31.0/24", az_id = "cac1-az2" }
        wh3 = { id = "subnet-00000000000000033", cidr_block = "10.40.32.0/24", az_id = "cac1-az4" }
      }
      supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
      allowed_source_security_group_ids = { dbt = "sg-00000000000000011" }
      s3_prefix_list_id                 = "pl-00000001"
    }
  }

  assert {
    condition     = aws_redshiftserverless_workgroup.this.enhanced_vpc_routing && length(aws_vpc_security_group_egress_rule.s3) == 1 && output.security_exception == null
    error_message = "EVR on routes S3 through the gateway endpoint and needs no exception."
  }
}

run "evr_on_two_az_refused" {
  command = plan
  variables {
    enhanced_vpc_routing = true
  }
  expect_failures = [aws_security_group.this]
}

run "small_subnet_refused_for_rpu" {
  command = plan
  variables {
    enhanced_vpc_routing = true
    capacity             = { base_rpu = 512, max_rpu = 512 }
    network = {
      vpc_id = "vpc-00000000000000001"
      subnets = {
        wh1 = { id = "subnet-00000000000000031", cidr_block = "10.40.30.0/25", az_id = "cac1-az1" }
        wh2 = { id = "subnet-00000000000000032", cidr_block = "10.40.31.0/25", az_id = "cac1-az2" }
        wh3 = { id = "subnet-00000000000000033", cidr_block = "10.40.32.0/25", az_id = "cac1-az4" }
      }
      supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
      allowed_source_security_group_ids = { dbt = "sg-00000000000000011" }
      s3_prefix_list_id                 = "pl-00000001"
    }
  }
  expect_failures = [aws_security_group.this]
}

run "unsupported_az_refused" {
  command = plan
  variables {
    network = {
      vpc_id = "vpc-00000000000000001"
      subnets = {
        wh1 = { id = "subnet-00000000000000031", cidr_block = "10.40.30.0/24", az_id = "cac1-az1" }
        wh2 = { id = "subnet-00000000000000032", cidr_block = "10.40.31.0/24", az_id = "cac1-az9" }
      }
      supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
      allowed_source_security_group_ids = { dbt = "sg-00000000000000011" }
    }
  }
  expect_failures = [var.network]
}
