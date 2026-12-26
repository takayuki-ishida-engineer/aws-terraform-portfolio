# gate isolation.tf var.backup_isolation == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  backup_isolation = {
    main_vault_name = "project-prod-backup-vault"
    backup_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-backup"
    lock            = { minimum_days = 14, maximum_days = 400 }
    isolated = {
      minimum_days = 35
      maximum_days = 90
      resources    = { database = { arn = "arn:aws:rds:ca-central-1:000000000000:cluster:project-prod-aurora", type = "Aurora" } }
    }
    region_settings = { mode = "existing", opt_in = { Aurora = true }, readback = { Aurora = true } }
    restore_network = {
      isolated_vpc_id       = "vpc-0123456789abcdef1"
      production_vpc_id     = "vpc-0123456789abcdef0"
      subnet_group_vpc_id   = "vpc-0123456789abcdef1"
      security_group_vpc_id = "vpc-0123456789abcdef1"
      evidence_sha256       = "0000000000000000000000000000000000000000000000000000000000000000"
    }
  }
}

run "isolated_copy_is_wired" {
  command = plan
  assert {
    condition     = output.backup_isolation_candidate.isolation.main_vault_lock == "GOVERNANCE" && output.backup_isolation_candidate.restore_vpc_id == "vpc-0123456789abcdef1"
    error_message = "Lock, isolated copy and restore network come from the reviewed design."
  }
}

run "restore_into_production_is_refused" {
  command = plan
  variables {
    backup_isolation = {
      main_vault_name = "project-prod-backup-vault"
      backup_role_arn = "arn:aws:iam::000000000000:role/project-prod-role-backup"
      lock            = { minimum_days = 14, maximum_days = 400 }
      isolated = {
        minimum_days = 35
        maximum_days = 90
        resources    = { database = { arn = "arn:aws:rds:ca-central-1:000000000000:cluster:project-prod-aurora", type = "Aurora" } }
      }
      region_settings = { mode = "existing", opt_in = { Aurora = true }, readback = { Aurora = true } }
      restore_network = {
        isolated_vpc_id       = "vpc-0123456789abcdef0"
        production_vpc_id     = "vpc-0123456789abcdef0"
        subnet_group_vpc_id   = "vpc-0123456789abcdef0"
        security_group_vpc_id = "vpc-0123456789abcdef0"
        evidence_sha256       = "0000000000000000000000000000000000000000000000000000000000000000"
      }
    }
  }
  expect_failures = [var.backup_isolation]
}
