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
  # The reviewed image lock (finding F18, item 6b-B2) is the only image inventory:
  # one private repository per locked purpose, named by the lock's own contract.
  image_lock = jsondecode(file("${path.module}/../../../../../kubernetes/images.lock.json"))
  purposes   = [for image in local.image_lock.images : image.purpose]

  # Add-on images have their own lock and one approval per image (OD-R08). An image that is not approved has no repository.
  generations  = jsondecode(file("${path.module}/../../../../../kubernetes/image-generations.json")).images
  addon_groups = { for purpose, image in local.generations : image.group => purpose... if image.approved && image.group != "core" }
  new_purpose_groups = merge(
    length(var.new_purposes) == 0 ? {} : { application = var.new_purposes },
    { for group, purposes in local.addon_groups : "addon-${group}" => toset(purposes) }
  )
  repositories = merge(module.repositories.repositories, [for part in module.new_repositories : part.repositories]...)
}

# The three legacy mirror repositories keep AES-256. A key would replace them, so none can be passed (OD-R03).

module "repositories" {
  source = "../../../../modules/ecr_repository"

  name_prefix    = local.name_prefix
  purposes       = toset(local.purposes)
  expected_scope = { account_id = var.aws_account_id, region = local.region }
  force_delete   = var.force_delete
  tags           = var.tags
}

# Application images and approved add-on images: one module per group, each with at most ten repositories and the data key.
module "new_repositories" {
  source   = "../../../../modules/ecr_repository"
  for_each = local.new_purpose_groups

  name_prefix    = local.name_prefix
  purposes       = each.value
  kms_key_arn    = var.registry_key_ref.keys["data"].key_arn
  expected_scope = { account_id = var.aws_account_id, region = local.region }
  force_delete   = var.force_delete
  tags           = var.tags
}
