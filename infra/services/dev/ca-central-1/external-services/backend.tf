terraform {
  # DEV rule: local state (AGENTS.md, Terraform state and scope). An optional DEV S3
  # backend is switched on only through an untracked backend_override.tf.
  backend "local" {}
}
