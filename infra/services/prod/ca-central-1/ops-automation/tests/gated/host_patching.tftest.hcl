# gate host-patching.tf var.host_patching_design == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  host_patching_design = {
    hosts            = { access = { instance_id = "i-0123456789abcdef0", tag_keys = ["Name", "PatchGroup"] } }
    window           = { schedule = "cron(0 0 2 ? * SUN *)" }
    service_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-patch-window"
    log_group_name   = "/project/prod/patches"
  }
}

run "window_is_wired_and_switched_off" {
  command = plan
  assert {
    condition     = !output.host_patching_candidate.patching.enabled && output.host_patching_candidate.patching.patch_group == "project-prod-hosts"
    error_message = "The window waits for the first scan."
  }
}

run "switched_on_with_the_first_change_is_refused" {
  command = plan
  variables {
    host_patching_design = {
      hosts            = { access = { instance_id = "i-0123456789abcdef0", tag_keys = ["Name", "PatchGroup"] } }
      window           = { schedule = "cron(0 0 2 ? * SUN *)" }
      service_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-patch-window"
      log_group_name   = "/project/prod/patches"
      enabled          = true
    }
  }
  expect_failures = [var.host_patching_design]
}
