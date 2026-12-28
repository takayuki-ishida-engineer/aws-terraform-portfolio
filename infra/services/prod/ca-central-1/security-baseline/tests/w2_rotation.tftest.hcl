mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
}

run "w2_rotation_empty" {
  command = plan
  assert {
    condition     = length(output.prod_rotation_candidate.rotations) == 0 && !output.prod_rotation_candidate.activation_permitted
    error_message = "W2 source contract mismatch: w2_rotation_empty."
  }
}
run "w2_rotation_reject_same_generation" {
  command = plan
  variables {
    prod_rotation_refs = { viewer = {
      old_version        = "v1", new_version = "v1", issuer_ref = "fixture/issuer",
      truststore_version = "fixture/v1", consumer_receipts = { test = format("%064d", 0) },
      revocation_ref     = "fixture/revocation"
    } }
  }
  expect_failures = [var.prod_rotation_refs]
}

run "w2_rotation_trust_profiles_remain_separate" {
  command = plan
  assert {
    condition = (
      output.w2_pki_purpose_profile.ca_lifetime_days.root == 3650 &&
      output.w2_pki_purpose_profile.ca_lifetime_days.subordinate == 1825 &&
      output.w2_pki_purpose_profile.certificate_roles.viewer.region == "us-east-1" &&
      output.w2_pki_purpose_profile.certificate_roles.origin_server.region == "ca-central-1" &&
      length(toset([for r in output.w2_pki_purpose_profile.certificate_roles : r.trust_domain])) == 5 &&
      !output.w2_pki_purpose_profile.backend_vpc_link_v2_proven &&
      !output.w2_pki_purpose_profile.activation_permitted
    )
    error_message = "Viewer region, issuer lifetimes, trust domains and the unproven backend boundary must remain explicit."
  }
}
