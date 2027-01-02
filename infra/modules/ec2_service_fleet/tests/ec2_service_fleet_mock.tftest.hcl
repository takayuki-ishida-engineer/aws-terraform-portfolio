# Offline plan of the fleet with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                    = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  purpose                  = "web"
  image                    = { id = "ami-0123456789abcdef0", root_device_name = "/dev/xvda", evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
  instance_type            = "m7g.large"
  data_key_arn             = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
  permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"
  network                  = { private_subnet_ids = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"], security_group_ids = ["sg-0123456789abcdef0"] }
  standalone_instance_ids  = { access = "i-0123456789abcdef0" }
}

run "private_marked_and_replaceable" {
  command = plan
  assert {
    condition     = one(aws_launch_template.this.metadata_options).http_tokens == "required" && one(aws_launch_template.this.metadata_options).http_put_response_hop_limit == 1 && one(aws_launch_template.this.network_interfaces).associate_public_ip_address == "false"
    error_message = "Session tokens are required and no address is public."
  }
  assert {
    condition     = alltrue([for t in aws_launch_template.this.tag_specifications : t.tags["response"] == "isolate"]) && output.fleet.automatic_containment
    error_message = "The threat response finds its targets by this tag."
  }
  assert {
    condition     = contains(aws_cloudwatch_metric_alarm.recover["access"].alarm_actions, "arn:aws:automate:ca-central-1:ec2:recover")
    error_message = "A standalone host is recovered by CloudWatch."
  }
}

run "quick_target_group_is_accepted" {
  command = plan
  variables {
    target_group_arns = ["arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/project-prod-tg-web/0123456789abcdef"]
  }
  override_data {
    target = data.aws_lb_target_group.serving["arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/project-prod-tg-web/0123456789abcdef"]
    values = { deregistration_delay = "60" }
  }
  assert {
    condition     = aws_autoscaling_group.this.health_check_type == "ELB" && length(aws_autoscaling_group.this.target_group_arns) == 1
    error_message = "A fleet behind a load balancer uses its health check."
  }
}

run "slow_target_group_is_refused" {
  command = plan
  variables {
    target_group_arns = ["arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/project-prod-tg-web/0123456789abcdef"]
  }
  override_data {
    target = data.aws_lb_target_group.serving["arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/project-prod-tg-web/0123456789abcdef"]
    values = { deregistration_delay = "300" }
  }
  expect_failures = [data.aws_lb_target_group.serving["arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/project-prod-tg-web/0123456789abcdef"]]
}

run "other_boundary_is_refused" {
  command = plan
  variables {
    permissions_boundary_arn = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
  }
  expect_failures = [var.permissions_boundary_arn]
}

run "wide_statement_is_refused" {
  command = plan
  variables {
    service_statements = "[{\"Effect\":\"Allow\",\"Action\":[\"s3:*\"],\"Resource\":\"*\"}]"
  }
  expect_failures = [var.service_statements]
}

run "every_resource_in_a_list_is_refused" {
  command = plan
  variables {
    service_statements = "[{\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\"],\"Resource\":[\"*\"]}]"
  }
  expect_failures = [var.service_statements]
}

run "single_subnet_is_refused" {
  command = plan
  variables {
    network = { private_subnet_ids = ["subnet-0123456789abcdef0"], security_group_ids = ["sg-0123456789abcdef0"] }
  }
  expect_failures = [var.network]
}
