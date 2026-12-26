# Offline plan of the patch window with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope            = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  hosts            = { access = { instance_id = "i-0123456789abcdef0", tag_keys = ["Name", "PatchGroup"] } }
  window           = { schedule = "cron(0 0 2 ? * SUN *)" }
  service_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-patch-window"
  log_group_name   = "/project/prod/patches"
  event_bus        = { name = "project-prod-eventbus-ops", role_arn = "arn:aws:iam::000000000000:role/project-prod-role-sec-ops-events" }
}

run "one_host_after_the_other" {
  command = plan
  assert {
    condition     = aws_ssm_maintenance_window_task.patch.max_concurrency == "1" && aws_ssm_maintenance_window_task.patch.max_errors == "0" && !aws_ssm_maintenance_window.this.enabled
    error_message = "The first error ends the window, and it starts switched off."
  }
  assert {
    condition     = one(aws_ssm_patch_baseline.this.approval_rule).approve_after_days == 7 && !one(aws_ssm_patch_baseline.this.approval_rule).enable_non_security && output.patching.patch_group == "project-prod-hosts"
    error_message = "Only security updates of the vendor, after seven days."
  }
}

run "cluster_node_is_refused" {
  command = plan
  variables {
    hosts = { node = { instance_id = "i-0123456789abcdef0", tag_keys = ["PatchGroup", "eks:cluster-name"] } }
  }
  expect_failures = [var.hosts]
}

run "group_member_is_refused" {
  command = plan
  variables {
    hosts = { web = { instance_id = "i-0123456789abcdef0", tag_keys = ["PatchGroup"], autoscaling_group = "project-prod-asg-web" } }
  }
  expect_failures = [var.hosts]
}

run "host_without_the_tag_is_refused" {
  command = plan
  variables {
    hosts = { other = { instance_id = "i-0123456789abcdef0", tag_keys = ["Name"] } }
  }
  expect_failures = [var.hosts]
}
