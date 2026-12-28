# gate instance-schedule.tf var.instance_schedule == null
# Offline plan behind the gate: the schedule controller of the access host. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.developer_access.aws_iam_role.this
  override_during = plan
  values          = { arn = "arn:aws:iam::111111111111:role/project-prod-role-bastion", id = "project-prod-role-bastion" }
}
override_resource {
  target          = module.developer_access.aws_security_group.this
  override_during = plan
  values          = { id = "sg-00000000000000001" }
}
override_resource {
  target          = module.developer_access.aws_instance.this
  override_during = plan
  values          = { id = "i-00000000000000001", private_ip = "10.40.1.10" }
}
override_resource {
  target          = module.instance_schedule["this"].aws_sqs_queue.commands
  override_during = plan
  values          = { arn = "arn:aws:sqs:ca-central-1:111111111111:project-prod-sqs-schedule" }
}
override_resource {
  target          = module.instance_schedule["this"].aws_sqs_queue.dlq
  override_during = plan
  values          = { arn = "arn:aws:sqs:ca-central-1:111111111111:project-prod-sqs-schedule-dlq" }
}
override_resource {
  target          = module.instance_schedule["this"].aws_iam_role.scheduler
  override_during = plan
  values          = { arn = "arn:aws:iam::111111111111:role/project-prod-role-schedule-instance" }
}

variables {
  project         = "project"
  aws_account_id  = "111111111111"
  prod_host_image = { id = "ami-00000000000000001", parameter_version = 1, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
  network_reference = {
    interface_version = 1, scope = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "111111111111" }
    vpc_id            = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16", private_subnet_ids = { private1 = "subnet-00000000000000001" }
  }
  subnet_key = "private1"
  instance_schedule = {
    lambda_artifact                = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/instance-schedule.zip", s3_object_version = "synthetic-1" }
    notification_topic_arn         = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
    notification_topic_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    queue_kms_key_arn              = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003"
    ebs_kms_key_arn                = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002"
  }
}

run "the_host_has_the_office_schedule" {
  command = plan
  assert {
    condition     = output.developer_access_schedule_reference_candidate.handoff.compatible && output.developer_access_schedule_reference_candidate.status == "BLOCKED"
    error_message = "The group, the role, both queues and the hours are those of the reviewed schedule."
  }
}

run "other_hours_are_refused" {
  command = plan
  variables {
    instance_schedule = {
      lambda_artifact        = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/instance-schedule.zip", s3_object_version = "synthetic-1" }
      notification_topic_arn = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
      schedule               = { stop_hour = 23 }
    }
  }
  expect_failures = [var.instance_schedule]
}
