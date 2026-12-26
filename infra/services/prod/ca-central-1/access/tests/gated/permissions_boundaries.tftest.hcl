# gate permission-ceilings.tf var.permissions_boundaries == null
mock_provider "aws" {}

variables {
  scope                  = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  permissions_boundaries = { vpc_id = "vpc-0123456789abcdef0", nat_public_ips = ["192.0.2.10", "192.0.2.11"], passable_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-emr-serverless"] }
}

run "digests_for_the_boundary_reference" {
  command = plan
  assert {
    condition     = toset(keys(output.permission_ceilings_candidate.boundaries["this"].sha256)) == toset(["workload", "controller", "service", "person"]) && alltrue([for h in output.permission_ceilings_candidate.boundaries["this"].sha256 : can(regex("^[0-9a-f]{64}$", h))]) && !output.permission_ceilings_candidate.activation_permitted
    error_message = "Every boundary needs a digest for the independent review."
  }
}
