# Offline plan of the size schedules with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  group = { name = "project-prod-asg-web", tag_keys = ["Name", "response"], floor = 2, ceiling = 8 }
  schedules = {
    day   = { recurrence = "0 8 * * MON-FRI", minimum = 4, maximum = 8 }
    night = { recurrence = "0 19 * * MON-FRI", minimum = 2, maximum = 4 }
  }
}

run "limits_change_and_the_number_stays" {
  command = plan
  assert {
    condition     = alltrue([for s in aws_autoscaling_schedule.this : s.desired_capacity == -1 && s.min_size >= 2 && s.time_zone == "America/Toronto"])
    error_message = "Scaling keeps the desired number."
  }
}

run "zero_is_refused" {
  command = plan
  variables {
    schedules = { day = { recurrence = "0 8 * * MON-FRI", minimum = 4, maximum = 8 }, night = { recurrence = "0 19 * * MON-FRI", minimum = 0, maximum = 4 } }
  }
  expect_failures = [var.schedules]
}

run "node_group_of_the_cluster_is_refused" {
  command = plan
  variables {
    group = { name = "project-prod-asg-nodes", tag_keys = ["eks:cluster-name"], floor = 2, ceiling = 8 }
  }
  expect_failures = [var.group]
}

run "foreign_group_is_refused" {
  command = plan
  variables {
    group = { name = "eks-system-0000", tag_keys = ["Name"], floor = 2, ceiling = 8 }
  }
  expect_failures = [var.group]
}
