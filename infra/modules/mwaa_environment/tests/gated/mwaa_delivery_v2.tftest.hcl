# This first positive input must encounter the real gate(s) before the isolated runs.
# Synthetic only. Rebuild the linked digests once per test file, using the same short window throughout.
mock_provider "aws" {}

variables {
  scope   = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  fixture = jsondecode(file("../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json"))
  start   = timestamp()
  expires = timeadd(var.start, "45s")
  plan    = merge(var.fixture.plan, { issued_at = var.start, expires_at = var.expires })
  owner = {
    schema           = "mwaa-owner-observation-v2"
    generation       = 7
    owner_account_id = "000000000000"
    plan_sha256      = sha256(jsonencode(var.plan))
    objects          = var.plan.reviewed_objects
    protections      = var.fixture.protections
    applied_policy   = { Version = "2012-10-17", Statement = concat(var.plan.bucket_policy.Statement, [var.fixture.tls, var.fixture.freeze]) }
    writer_policies  = var.plan.writer_identity_policies
    read_policy      = var.plan.execution_read_policy
    checked_at       = var.start
    valid_until      = var.expires
    sealed           = true
  }
  seal = {
    schema                = "mwaa-seal-observation-v2"
    scope                 = var.scope
    generation            = 7
    audit_role_arn        = var.plan.audit_role_arn
    owner_sha256          = sha256(jsonencode(var.owner))
    plan_sha256           = sha256(jsonencode(var.plan))
    bucket_arn            = var.plan.bucket_arn
    owner_account_id      = "000000000000"
    objects               = var.plan.reviewed_objects
    current_sync          = { for key, obj in var.plan.reviewed_objects : key => obj if startswith(key, "releases/7/dags/") }
    writer_effective_puts = { for arn in values(var.plan.writer_roles) : arn => [] }
    mutation_deny         = var.fixture.freeze
    active_uploads        = []
    delete_markers        = []
    changed_keys          = []
    frozen_at             = var.start
    checked_at            = var.start
    valid_until           = var.expires
  }
  release = {
    schema       = "mwaa-release-review-v2"
    scope        = var.scope
    generation   = 7
    runtime      = var.plan.runtime
    plan_sha256  = sha256(jsonencode(var.plan))
    owner_sha256 = sha256(jsonencode(var.owner))
    seal_sha256  = sha256(jsonencode(var.seal))
    expires_at   = var.expires
  }
  packet = {
    release_sha256 = sha256(jsonencode(var.release))
    release_json   = jsonencode(var.release)
    plan_json      = jsonencode(var.plan)
    owner_json     = jsonencode(var.owner)
    seal_sha256    = sha256(jsonencode(var.seal))
    seal_json      = jsonencode(var.seal)
    generation     = 7
    runtime        = var.plan.runtime
  }
  # Re-pin each linked digest so these fail on the seal's contents.
  altered_seals = {
    extra_key = merge(var.seal, {
      current_sync = merge(var.seal.current_sync, { "releases/7/dags/extra.py" = var.plan.reviewed_objects[var.plan.job_config_s3_key] })
    })
    stale_key = merge(var.seal, {
      current_sync = merge(var.seal.current_sync, {
        (var.plan.job_config_s3_key) = merge(var.seal.current_sync[var.plan.job_config_s3_key], { version_id = "replaced" })
      })
    })
    writer_access = merge(var.seal, {
      writer_effective_puts = merge(var.seal.writer_effective_puts, { (var.plan.writer_roles.Code) = var.plan.destinations.Code })
    })
    weakened_deny = merge(var.seal, {
      mutation_deny = merge(var.fixture.freeze, { NotAction = ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"] })
    })
    before_issue = merge(var.seal, { frozen_at = timeadd(var.start, "-1s") })
    short_window = merge(var.seal, { valid_until = timeadd(var.expires, "-1s") })
  }
  altered_releases = { for key, seal in var.altered_seals : key => merge(var.release, { seal_sha256 = sha256(jsonencode(seal)) }) }
  repinned = { for key, release in var.altered_releases : key => merge(var.packet, {
    seal_json      = jsonencode(var.altered_seals[key])
    seal_sha256    = release.seal_sha256
    release_json   = jsonencode(release)
    release_sha256 = sha256(jsonencode(release))
  }) }
}

run "input_accepts_matching_review_before" {
  command = plan
  variables {
    delivery_v2 = var.packet
  }
  assert {
    condition     = var.delivery_v2.generation == 7 && filesha256("../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json") == "ed9d6f679d6560d96079c2e91d6bfe49c8f5079f2e27e36779c8590b686d71ff" && local.v2_subject_valid && local.v2_objects_valid && local.v2_policies_valid && local.v2_observation_valid && local.v2_seal_valid && output.delivery_v2_review_status == "HOLD"
    error_message = "The isolated positive control must reach the complete, unchanged runtime check without activation."
  }
}

run "input_refuses_other_airflow" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { airflow = "3.3.2" }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_python" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { python = "3.14" }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_build" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { build = "different-build" }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_environment_name" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { environment_name = "another-environment" }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_constraints_sha256" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { constraints_sha256 = sha256("replacement constraints") }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_lock_sha256" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { lock_sha256 = sha256("replacement lock") }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_requirements_sha256" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { requirements_sha256 = sha256("replacement requirements") }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_providers_sha256" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { providers_sha256 = sha256("replacement providers") }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_other_b01_receipt_sha256" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { b01_receipt_sha256 = sha256("replacement b01_receipt") }) })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_refuses_unpinned_seal" {
  command = plan
  variables {
    delivery_v2 = merge(var.packet, { seal_sha256 = sha256("other auditor record") })
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_extra_key" {
  command = plan
  variables {
    delivery_v2 = var.repinned.extra_key
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_stale_key" {
  command = plan
  variables {
    delivery_v2 = var.repinned.stale_key
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_writer_access" {
  command = plan
  variables {
    delivery_v2 = var.repinned.writer_access
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_weakened_deny" {
  command = plan
  variables {
    delivery_v2 = var.repinned.weakened_deny
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_freeze_before_issue" {
  command = plan
  variables {
    delivery_v2 = var.repinned.before_issue
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "module_refuses_repinned_short_window" {
  command = plan
  variables {
    delivery_v2 = var.repinned.short_window
  }
  expect_failures = [output.delivery_v2_review_status]
}

run "input_accepts_matching_review_after" {
  command = plan
  variables {
    delivery_v2 = var.packet
  }
  assert {
    condition     = var.delivery_v2.generation == 7 && filesha256("../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json") == "ed9d6f679d6560d96079c2e91d6bfe49c8f5079f2e27e36779c8590b686d71ff"
    error_message = "The isolated positive control must reach the complete, unchanged runtime check without activation."
  }
}
