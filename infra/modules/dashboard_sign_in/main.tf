# Sign-in of the operators to the dashboards: an own Cognito user pool, apart from the pool of
# the application, so that no customer account ever fits here.
#
# Only an administrator creates accounts, every account needs an authenticator app, and the
# client is public with PKCE, so no client secret exists that Terraform would store in State.
# People get their role from one of three groups. Membership is assigned outside Terraform.
#
# Cost factors: monthly active users; the plan PLUS for the check of leaked passwords.
#
# Evidence: Cognito Developer Guide "User pool app clients", "Using PKCE in authorization
# code grants", "Adding MFA to a user pool", "User pool feature plans".

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  groups = {
    grafana-admins  = "Change data sources and users of the dashboards"
    grafana-editors = "Try queries and draft dashboards"
    grafana-viewers = "Read dashboards"
  }
}

resource "aws_cognito_user_pool" "operators" {
  name                     = "${local.prefix}-cognito-operators"
  user_pool_tier           = "PLUS"
  deletion_protection      = "ACTIVE"
  mfa_configuration        = "ON"
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  admin_create_user_config {
    allow_admin_create_user_only = true
  }
  software_token_mfa_configuration {
    enabled = true
  }
  password_policy {
    minimum_length                   = 14
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = true
    password_history_size            = 10
    temporary_password_validity_days = 1
  }
  account_recovery_setting {
    recovery_mechanism {
      name     = "admin_only"
      priority = 1
    }
  }
  user_pool_add_ons {
    advanced_security_mode = "ENFORCED"
  }
  username_configuration {
    case_sensitive = false
  }
  tags = { Name = "${local.prefix}-cognito-operators", service = "cognito" }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_cognito_user_pool_domain" "operators" {
  user_pool_id          = aws_cognito_user_pool.operators.id
  domain                = var.domain_prefix
  managed_login_version = 2
}

# Managed login shows a page only for a client with a style.
resource "aws_cognito_managed_login_branding" "grafana" {
  user_pool_id                = aws_cognito_user_pool.operators.id
  client_id                   = aws_cognito_user_pool_client.grafana.id
  use_cognito_provided_values = true
  depends_on                  = [aws_cognito_user_pool_domain.operators]
}

resource "aws_cognito_user_group" "this" {
  for_each     = local.groups
  user_pool_id = aws_cognito_user_pool.operators.id
  name         = each.key
  description  = each.value
}

resource "aws_cognito_user_pool_client" "grafana" {
  name                                 = "${local.prefix}-client-grafana"
  user_pool_id                         = aws_cognito_user_pool.operators.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["email", "openid"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["https://${var.grafana_host}/login/generic_oauth"]
  logout_urls                          = ["https://${var.grafana_host}/login"]
  explicit_auth_flows                  = ["ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 15
  id_token_validity                    = 15
  refresh_token_validity               = 8
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "hours"
  }
}
