# Pre-implementation native test candidate (not run). No provider and no resource:
# the root publishes the resolved selection document only.

run "committed_selection" {
  command = plan

  assert {
    condition     = output.activation.activation_permitted == false
    error_message = "The selection root never activates anything."
  }
  assert {
    condition     = output.or_implementation.secrets_management.value == "aws_secrets_manager" && output.or_implementation.gitops.value == "eks_argocd_capability"
    error_message = "Committed null selections resolve to the DEV defaults."
  }
  assert {
    condition     = length(output.deviations_from_environment_default) == 0
    error_message = "The committed DEV selection has no deviation."
  }
  assert {
    condition     = length(output.root_bindings.kustomize) == 0 && length(output.root_bindings.prometheus_collector) == 2
    error_message = "Root bindings follow the committed AND selections."
  }
  assert {
    condition     = can(regex("^[0-9a-f]{64}$", output.technology_selection_reference.sha256))
    error_message = "The hand-off carries a content hash."
  }
}

run "kustomize_binding" {
  command = plan
  variables {
    kustomize = true
  }

  assert {
    condition     = tolist(output.root_bindings.kustomize) == tolist(["kubernetes/apps/sample-api"])
    error_message = "Selecting Kustomize binds the sample application layout."
  }
}
