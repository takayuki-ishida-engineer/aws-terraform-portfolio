# gate capacity-schedule.tf var.capacity_schedules == null
# gate service-fleet.tf var.service_fleet == null
# Offline plan behind the gates. The repository keeps both gates closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  service_fleet = {
    purpose       = "web"
    image         = { id = "ami-0123456789abcdef0", root_device_name = "/dev/xvda", evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
    instance_type = "m7g.large"
    data_key_arn  = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
    network       = { private_subnet_ids = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"], security_group_ids = ["sg-0123456789abcdef0"] }
    boundary_arn  = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-workload"
    size          = { minimum = 3, maximum = 8 }
  }
  capacity_schedules = {
    day   = { recurrence = "0 8 * * MON-FRI", minimum = 4, maximum = 8 }
    night = { recurrence = "0 19 * * MON-FRI", minimum = 3, maximum = 5 }
  }
}

run "limits_of_the_fleet_only" {
  command = plan
  assert {
    condition     = output.capacity_schedule_candidate.schedules["night"].minimum == 3 && output.capacity_schedule_candidate.schedules["day"].desired == -1
    error_message = "The schedule stays inside the limits of the fleet and leaves the desired number alone."
  }
}

run "a_schedule_without_its_fleet_is_refused" {
  command = plan
  variables {
    service_fleet = null
  }
  expect_failures = [var.capacity_schedules]
}
