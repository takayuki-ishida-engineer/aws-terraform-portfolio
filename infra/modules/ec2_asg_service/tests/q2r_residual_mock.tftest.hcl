mock_provider "aws" {}

variables {
  scope = { project = "fixture", environment = "dev", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "residual_positive" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-ec2", ami_id = "ami-00000000000000000", instance_type = "t4g.micro", private_subnet_ids = ["subnet-00000000"], security_group_ids = ["sg-00000000"], instance_profile_arn = "arn:aws:iam::000000000000:instance-profile/fixture-dev-profile", min_size = 0, max_size = 0, desired_capacity = 0 }
  }
  assert {
    condition     = length(aws_launch_template.this) == 1 && aws_launch_template.this["candidate"].metadata_options[0].http_tokens == "required" && !aws_launch_template.this["candidate"].network_interfaces[0].associate_public_ip_address && length(aws_autoscaling_group.this) == 0
    error_message = "The fixture must stay inside the registered synthetic resource boundary."
  }
}

run "residual_unqualified_input_rejected" {
  command = plan
  variables {
    configuration = { name = "fixture-dev-ec2", ami_id = "ami-00000000000000000", instance_type = "t4g.micro", private_subnet_ids = ["subnet-00000000"], security_group_ids = ["sg-00000000"], instance_profile_arn = "arn:aws:iam::000000000000:instance-profile/fixture-dev-profile", min_size = 0, max_size = 0, desired_capacity = 1 }
  }
  expect_failures = [var.configuration]
}
