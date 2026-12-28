# This first positive input must encounter the real gate(s) before the isolated runs.
# Synthetic only. Rebuild the linked digests once per test file, using the same short window throughout.
mock_provider "aws" {}

variables {
  scope   = { project = "fixture", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  fixture = jsondecode(file("../../../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json"))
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
  # The stack has no standalone suite in the PROD runner. Read the actual second
  # validation from the private copy. The first validation is the separate null gate.
  stack_predicate = jsondecode(file("../../../../stacks/data-warehouse/main.tf.json")).variable.delivery_v2.validation[1].condition
  stack_changes = {
    airflow             = "3.3.2"
    python              = "3.14"
    build               = "different-build"
    environment_name    = "another-environment"
    constraints_sha256  = sha256("replacement constraints")
    lock_sha256         = sha256("replacement lock")
    requirements_sha256 = sha256("replacement requirements")
    providers_sha256    = sha256("replacement providers")
    b01_receipt_sha256  = sha256("replacement b01_receipt")
  }
  stack_packets = merge({
    matching = var.packet
    unpinned = merge(var.packet, { seal_sha256 = sha256("other auditor record") })
    }, { for key, value in var.stack_changes : key => merge(var.packet, {
      runtime = merge(var.packet.runtime, { (key) = value })
    })
  })
  stack_results = { for key, packet in var.stack_packets : key => templatestring(var.stack_predicate, {
    var = { scope = var.scope, delivery = null, configuration = null, prepared_configuration = null, delivery_v2 = packet }
  }) }
}

run "root_accepts_matching_review_before" {
  command = plan
  variables {
    mwaa_delivery_v2 = var.packet
  }
  assert {
    condition     = var.mwaa_delivery_v2.generation == 7 && filesha256("../../../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json") == "ed9d6f679d6560d96079c2e91d6bfe49c8f5079f2e27e36779c8590b686d71ff" && output.mwaa_v2_review_status == "HOLD" && local.mwaa_review_v2_valid
    error_message = "The isolated positive control must reach the complete, unchanged runtime check without activation."
  }
}

run "stack_compares_each_input_independently" {
  command = plan
  variables {
    mwaa_delivery_v2 = var.packet
  }
  assert {
    condition     = var.stack_results.matching == "true" && toset(keys(var.stack_changes)) == toset(keys(var.packet.runtime))
    error_message = "The real stack predicate must accept the matching control and cover every runtime field."
  }
  assert {
    condition     = var.stack_results.airflow == "false"
    error_message = "The stack must reject a changed airflow independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.python == "false"
    error_message = "The stack must reject a changed python independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.build == "false"
    error_message = "The stack must reject a changed build independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.environment_name == "false"
    error_message = "The stack must reject a changed environment_name independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.constraints_sha256 == "false"
    error_message = "The stack must reject a changed constraints_sha256 independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.lock_sha256 == "false"
    error_message = "The stack must reject a changed lock_sha256 independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.requirements_sha256 == "false"
    error_message = "The stack must reject a changed requirements_sha256 independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.providers_sha256 == "false"
    error_message = "The stack must reject a changed providers_sha256 independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.b01_receipt_sha256 == "false"
    error_message = "The stack must reject a changed b01_receipt_sha256 independently of both adjacent layers."
  }
  assert {
    condition     = var.stack_results.unpinned == "false"
    error_message = "The stack must reject a changed auditor pin independently of both adjacent layers."
  }
}

run "root_refuses_other_airflow" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { airflow = "3.3.2" }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_python" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { python = "3.14" }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_build" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { build = "different-build" }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_environment_name" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { environment_name = "another-environment" }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_constraints_sha256" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { constraints_sha256 = sha256("replacement constraints") }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_lock_sha256" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { lock_sha256 = sha256("replacement lock") }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_requirements_sha256" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { requirements_sha256 = sha256("replacement requirements") }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_providers_sha256" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { providers_sha256 = sha256("replacement providers") }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_other_b01_receipt_sha256" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { runtime = merge(var.packet.runtime, { b01_receipt_sha256 = sha256("replacement b01_receipt") }) })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_refuses_unpinned_seal" {
  command = plan
  variables {
    mwaa_delivery_v2 = merge(var.packet, { seal_sha256 = sha256("other auditor record") })
  }
  expect_failures = [var.mwaa_delivery_v2]
}

run "root_accepts_matching_review_after" {
  command = plan
  variables {
    mwaa_delivery_v2 = var.packet
  }
  assert {
    condition     = var.mwaa_delivery_v2.generation == 7 && filesha256("../../../../modules/mwaa_environment/tests/fixtures/mwaa_delivery_v2.json") == "ed9d6f679d6560d96079c2e91d6bfe49c8f5079f2e27e36779c8590b686d71ff" && output.mwaa_v2_review_status == "HOLD" && local.mwaa_review_v2_valid
    error_message = "The isolated positive control must reach the complete, unchanged runtime check without activation."
  }
}
