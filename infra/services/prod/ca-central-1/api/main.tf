# PROD Core API: Cognito authentication and the REST API. The private integration stays closed
# until the network, ingress and certificate contracts are independently received.
locals {
  environment = "prod"
  # Names and tags follow docs/deployment-configuration.md sections 4 and 5.
  name_prefix = "${var.project}-${local.environment}"
  default_tags = {
    project = var.project
    env     = local.environment
    managed = "terraform"
  }
}
module "api_gateway_rest" {
  source         = "../../../../modules/api_gateway_rest"
  providers      = { aws = aws }
  expected_scope = { environment = local.environment, partition = "aws", region = "ca-central-1", account_id = var.aws_account_id }
  name_prefix    = local.name_prefix
  authentication = module.cognito_auth.authentication
  tags           = var.tags
}
module "cognito_auth" {
  source                     = "../../../../modules/cognito_auth"
  providers                  = { aws = aws }
  expected_scope             = { environment = local.environment, partition = "aws", region = "ca-central-1", account_id = var.aws_account_id }
  name_prefix                = local.name_prefix
  deletion_protection        = var.deletion_protection ? "ACTIVE" : "INACTIVE"
  feature_plan               = var.feature_plan
  threat_protection          = var.feature_plan == "PLUS"
  allow_dev_loopback         = false
  callback_urls              = var.callback_urls
  logout_urls                = var.logout_urls
  default_redirect_uri       = var.default_redirect_uri
  resource_server_identifier = var.resource_server_identifier
  scopes                     = var.scopes
  approved_scope_names       = var.approved_scope_names
  mfa_configuration          = var.mfa_configuration
  password_minimum_length    = var.password_minimum_length
  access_token_minutes       = var.access_token_minutes
  id_token_minutes           = var.id_token_minutes
  refresh_token_hours        = var.refresh_token_hours
  tags                       = var.tags
}

output "scope_connection" {
  value = "BLOCKED"
  precondition {
    condition     = var.scope.project == var.project && var.scope.account_id == var.aws_account_id && var.scope.environment == local.environment
    error_message = "Generation and both scopes must agree."
  }
}

variable "scope" {
  type     = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable = false
  validation {
    condition     = var.scope.environment == "prod" && var.scope.partition == "aws" && var.scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.scope.account_id)) && trimspace(var.scope.project) != ""
    error_message = "Use only the reviewed PROD scope in ca-central-1."
  }
}

# 公開してよい参照座標のみ。秘密・生ログ・stateは入力しない。
variable "binding_witness" {
  default = null
  type = object({
    scope        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    generation   = string
    producer     = string
    reviewer     = string
    receipt_id   = string
    evaluated_at = string
    valid_from   = string
    valid_until  = string
    input_sha256 = string
  })
  validation {
    condition = var.binding_witness == null ? true : try(
      var.binding_witness.scope == var.scope &&
      var.scope.environment == "prod" && var.scope.region == "ca-central-1" && var.scope.partition == "aws" &&
      trimspace(var.binding_witness.generation) != "" && trimspace(var.binding_witness.receipt_id) != "" &&
      trimspace(var.binding_witness.producer) != "" && trimspace(var.binding_witness.reviewer) != "" &&
      var.binding_witness.producer != var.binding_witness.reviewer &&
      timecmp(var.binding_witness.valid_from, var.binding_witness.evaluated_at) <= 0 &&
      timecmp(var.binding_witness.evaluated_at, var.binding_witness.valid_until) < 0 &&
    can(regex("^[0-9a-f]{64}$", var.binding_witness.input_sha256)), false)
    error_message = "Require coherent scoped review metadata, independent roles, generation and validity."
  }
}

variable "private_candidate" {
  default = null
  type = object({
    network_vpc                 = string
    ingress_vpc                 = string
    private_subnets             = map(string)
    ingress_subnets             = map(string)
    az_by_key                   = map(string)
    nlb_arn                     = string
    link_sg                     = string
    target_group_arn            = string
    controller_target_group_arn = string
    server_name                 = string
    backend_port                = number
    server_acm                  = string
    backend_client_acm          = string
    truststore_bucket           = string
    truststore_key              = string
    truststore_version          = string
    regional_acl                = string
  })
}
output "private_integration_receipt_check" {
  value = { activation_permitted = false, status = var.private_candidate == null ? "INPUT_REQUIRED" : "BLOCKED" }
  precondition {
    condition = var.private_candidate == null ? var.binding_witness == null : try(
      var.private_candidate.network_vpc == var.private_candidate.ingress_vpc &&
      var.private_candidate.ingress_subnets == var.private_candidate.private_subnets &&
      length(var.private_candidate.private_subnets) == 2 && length(distinct(values(var.private_candidate.private_subnets))) == 2 &&
      toset(keys(var.private_candidate.az_by_key)) == toset(keys(var.private_candidate.private_subnets)) &&
      toset(values(var.private_candidate.az_by_key)) == toset(["cac1-az1", "cac1-az2"]) &&
      startswith(var.private_candidate.nlb_arn, "arn:aws:elasticloadbalancing:ca-central-1:${var.scope.account_id}:loadbalancer/net/") &&
      can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.private_candidate.link_sg)) &&
      startswith(var.private_candidate.target_group_arn, "arn:aws:elasticloadbalancing:ca-central-1:${var.scope.account_id}:targetgroup/") &&
      var.private_candidate.target_group_arn == var.private_candidate.controller_target_group_arn &&
      var.private_candidate.backend_port == 8443 && trimspace(var.private_candidate.server_name) != "" &&
      alltrue([for a in [var.private_candidate.server_acm, var.private_candidate.backend_client_acm] :
      startswith(a, "arn:aws:acm:ca-central-1:${var.scope.account_id}:certificate/")]) &&
      var.private_candidate.server_acm != var.private_candidate.backend_client_acm &&
      trimspace(var.private_candidate.truststore_bucket) != "" && var.private_candidate.truststore_key == "truststore.pem" &&
      !contains(["", "latest", "null"], lower(trimspace(var.private_candidate.truststore_version))) &&
      startswith(var.private_candidate.regional_acl, "arn:aws:wafv2:ca-central-1:${var.scope.account_id}:regional/webacl/") &&
      var.binding_witness.input_sha256 == sha256(jsonencode({ scope = var.scope, generation = var.binding_witness.generation, private_candidate = var.private_candidate })),
    false)
    error_message = "Require the two scoped private AZs, target identity, independent TLS roles and a matching C3 receipt."
  }
}
