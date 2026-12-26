# gate service-fleet.tf var.service_fleet == null
# Offline plan behind the gate. The repository keeps the gate closed.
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
  }
}

run "fleet_is_wired" {
  command = plan
  assert {
    condition     = output.service_fleet_candidate.fleet.autoscaling_group_name == "project-prod-asg-web" && output.service_fleet_candidate.fleet.automatic_containment
    error_message = "The default size leaves two healthy peers during a containment."
  }
}
