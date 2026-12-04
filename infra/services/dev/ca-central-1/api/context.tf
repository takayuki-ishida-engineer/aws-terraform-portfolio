module "context" {
  source = "../../../../modules/context"
  scope = {
    project     = var.project
    environment = local.environment
    partition   = "aws"
    account_id  = var.aws_account_id
    region      = "ca-central-1"
  }
}
