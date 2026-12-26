locals {
  region      = "ca-central-1"
  environment = "prod"
  # Names and tags follow docs/deployment-configuration.md sections 4 and 5.
  name_prefix = "${var.project}-${local.environment}"
  default_tags = {
    project = var.project
    env     = local.environment
    managed = "terraform"
  }
}

variable "prod_host_image" {
  type     = object({ id = string, parameter_version = number, evidence_sha256 = string })
  nullable = false
  validation {
    condition = try(
      can(regex("^ami-[0-9a-f]{17}$", var.prod_host_image.id)) &&
      var.prod_host_image.parameter_version >= 1 &&
      floor(var.prod_host_image.parameter_version) == var.prod_host_image.parameter_version &&
      can(regex("^[0-9a-f]{64}$", var.prod_host_image.evidence_sha256)),
    false)
    error_message = "Pin the approved regional AL2023 AMI and source parameter version."
  }
}

module "developer_access" {
  source                   = "../../../../modules/developer_access"
  providers                = { aws = aws }
  permissions_boundary_arn = try(var.role_boundaries.workload, null)

  name_prefix   = local.name_prefix
  vpc_id        = var.network_reference.vpc_id
  vpc_cidr      = var.network_reference.vpc_cidr
  subnet_id     = var.network_reference.private_subnet_ids[var.subnet_key]
  ami_id        = var.prod_host_image.id
  instance_type = var.instance_type
  default_tags  = local.default_tags
  tags          = var.tags
}
