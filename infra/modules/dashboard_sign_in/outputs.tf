output "sign_in" {
  description = "Public values for kubernetes/addons/grafana/values-sign-in.template.yaml, and the domain and the keys host for the firewall list."
  value = {
    client_id = aws_cognito_user_pool_client.grafana.id
    domain    = "${var.domain_prefix}.auth.${var.scope.region}.amazoncognito.com"
    pool_arn  = aws_cognito_user_pool.operators.arn
    keys_url  = "https://${aws_cognito_user_pool.operators.endpoint}/.well-known/jwks.json"
    groups    = keys(local.groups)
  }
}
