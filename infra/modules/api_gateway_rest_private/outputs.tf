output "vpc_link_id" {
  description = "VPC Link V2 ID."
  value       = aws_apigatewayv2_vpc_link.this.id
}

output "stage" {
  description = "Stage reference for CloudFront, WAF and monitoring. No invoke URL: the execute-api endpoint stays disabled."
  value = {
    name           = aws_api_gateway_stage.this.stage_name
    arn            = aws_api_gateway_stage.this.arn
    execution_arn  = aws_api_gateway_stage.this.execution_arn
    log_group_name = aws_cloudwatch_log_group.access.name
  }
}

output "origin_domain" {
  description = "Regional domain target for the CloudFront origin and the Route 53 alias. Null until the protected domain is created."
  value = !local.create_domain ? null : {
    domain_name          = aws_api_gateway_domain_name.origin[0].domain_name
    regional_domain_name = aws_api_gateway_domain_name.origin[0].regional_domain_name
    regional_zone_id     = aws_api_gateway_domain_name.origin[0].regional_zone_id
  }
}

output "route_contract" {
  description = "Method, path and required scope per route; the backend authorization matrix starts from this."
  value       = { for k, m in local.methods : k => { path = "/${m.segment}${m.proxy ? "/{proxy+}" : ""}", method = m.method, scope = m.scope } }
}

output "backend_requirements" {
  description = "What the Istio ingress gateway must satisfy for this integration (kubernetes/tools runtime contract)."
  value = {
    server_name                        = var.backend.hostname
    server_certificate                 = "chain to a CA on the API Gateway supported list; SAN covers server_name"
    request_client_cert                = true
    stage_client_certificate_v2_status = "UNVERIFIED"
    client_certificate_arn             = var.backend.client_certificate_arn
    forwarded_identity                 = keys(local.identity_headers)
    nlb_listener_port                  = 443
    gateway_target_port                = 8443
    insecure_skip_verify               = false
    tenant_authorization_by            = "application"
  }
}

output "api_reference_payload" {
  value = {
    rest_api_id   = var.rest_core.rest_api_id
    authorizer_id = var.rest_core.authorizer_id
    stage_name    = aws_api_gateway_stage.this.stage_name
  }
}

output "prod_origin_authorization" {
  description = "Separate from the v1 API reference. A planned binding is not a live association receipt."
  value = var.prod_origin_authorization == null ? null : {
    target           = var.prod_origin_authorization.target
    generation       = var.prod_origin_authorization.generation
    function_arn     = var.prod_origin_authorization.function_arn
    key_fingerprints = var.prod_origin_authorization.key_fingerprints
    config_sha256    = var.prod_origin_authorization.config_sha256
    ttl              = aws_api_gateway_authorizer.origin["prod"].authorizer_result_ttl_in_seconds
    scopes           = { for k, m in local.methods : k => m.scope }
    context          = local.identity_headers
    association      = one(aws_wafv2_web_acl_association.stage[*].web_acl_arn)
    activation       = false
  }
}
