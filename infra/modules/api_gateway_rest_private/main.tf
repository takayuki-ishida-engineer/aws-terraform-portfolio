# Pre-implementation (local branch asset, pass 10): REST API private integration over
# VPC Link V2 (Draw.io R5, "[API] Private REST integration / TLS").
#
# Path: CloudFront (origin mTLS) -> Regional custom domain (inbound mTLS, Regional WAF)
# -> REGIONAL REST API method (PROD REQUEST admission, legacy Cognito elsewhere)
# -> HTTP_PROXY / HTTPS integration -> VPC Link V2 ENIs in the private application
# subnets (dedicated client SG) -> internal NLB TCP 443 (passthrough, no TLS
# termination) -> IP target group TCP 8443 -> Istio ingress gateway (TLS MUTUAL: server
# certificate, client CA and SPKI pins) -> application pods (STRICT mesh mTLS).
# No IGW or NAT is on this path: VPC Link V2 ENIs live in the private subnets and the
# NLB is internal.
#
# Three independent TLS segments, never merged into one trust decision:
# 1. CloudFront -> API Gateway: origin mTLS against the versioned truststore (domain).
# 2. API Gateway -> Istio gateway: API Gateway verifies the gateway server certificate
#    (public CA list, hostname = backend.hostname, insecure_skip_verification = false)
#    and must present the stage client certificate (O-10 remains unverified).
# 3. Istio gateway -> pods: mesh mTLS (PeerAuthentication STRICT, istiod CA).
#
# Owned here: VPC link, route resources, methods, integrations, deployment, stage,
# method settings, access log group, WAF association, PROD REQUEST authorizer and optional origin.
# Not owned: the REST API and legacy authorizer (Core api_gateway_rest), Cognito
# (cognito_auth), NLB/listener/target group/security groups (platform private_ingress),
# certificates and the truststore object (external PKI / storage root), the account-level
# API Gateway CloudWatch role (aws_api_gateway_account, an account singleton outside
# this module; access logging needs it).
#
# OPEN (recorded, not assumed): the AWS ACM client-certificate guide does not state
# whether the stage client certificate is presented on VPC Link V2 private
# integrations. The Istio gateway keeps TLS MUTUAL, so if it is not presented the
# handshake fails closed; there is no fallback that disables verification.

locals {
  environment = var.expected_scope.environment
  project     = trimsuffix(var.name_prefix, "-${local.environment}")
  tags        = merge(var.tags, { service = "apigw" })

  segments = toset([for r in values(var.routes) : split("/", r.path)[0]])
  proxied  = toset([for r in values(var.routes) : split("/", r.path)[0] if length(split("/", r.path)) == 2])

  methods = merge([for key, r in var.routes : {
    for m in r.methods : "${key}-${lower(m)}" => {
      segment = split("/", r.path)[0]
      proxy   = length(split("/", r.path)) == 2
      method  = m
      scope   = r.scope
    }
  }]...)

  # Authorizer mappings require end-to-end verification. The application must
  # validate the forwarded token and enforce tenant and resource access itself.
  is_prod          = var.expected_scope.environment == "prod"
  create_domain    = var.origin_domain != null && (!local.is_prod || try(var.prod_origin_authorization.create_domain, false))
  prod_admission   = local.is_prod && var.prod_origin_authorization != null ? { prod = var.prod_origin_authorization } : {}
  identity_headers = local.is_prod ? {
    "integration.request.header.X-Authenticated-Subject" = "context.authorizer.subject"
    "integration.request.header.X-Authenticated-Client"  = "context.authorizer.client_id"
    "integration.request.header.X-Authenticated-Scope"   = "context.authorizer.scope"
  } : {
    "integration.request.header.X-Authenticated-Subject" = "context.authorizer.claims.sub"
    "integration.request.header.X-Authenticated-Client"  = "context.authorizer.claims.client_id"
    "integration.request.header.X-Authenticated-Scope"   = "context.authorizer.claims.scope"
  }

  method_signature = sort([for k, m in local.methods : "${m.segment}${m.proxy ? "/{proxy+}" : ""} ${m.method}"])
}

resource "aws_apigatewayv2_vpc_link" "this" {
  name               = "${var.name_prefix}-vpclink-rest"
  subnet_ids         = sort([for s in values(var.vpc_link.subnets) : s.id])
  security_group_ids = sort(tolist(var.vpc_link.security_group_ids))
  tags               = merge(local.tags, { Name = "${var.name_prefix}-vpclink-rest", service = "vpclink" })

  lifecycle {
    # Immutable resource: a subnet or SG change creates the new link before the old one
    # is removed, so integrations can be repointed and redeployed first.
    create_before_destroy = true
    precondition {
      condition = !local.is_prod || try(
        length(local.methods) == 11 &&
        toset(keys(var.routes)) == toset(["api-read", "api-write", "admin"]) &&
        alltrue([for tier, expected in {
          api-read  = { path = "api/{proxy+}", methods = ["GET", "HEAD"], scope = "read" }
          api-write = { path = "api/{proxy+}", methods = ["POST", "PUT", "PATCH", "DELETE"], scope = "write" }
          admin     = { path = "admin/{proxy+}", methods = ["GET", "POST", "PUT", "PATCH", "DELETE"], scope = "admin" }
          } : var.routes[tier].path == expected.path && var.routes[tier].methods == toset(expected.methods) &&
          var.routes[tier].scope == "${var.prod_origin_authorization.identifier}/${expected.scope}"
        ]), false)
      error_message = "The PROD authorizer and the exact eleven scoped methods must agree."
    }
    precondition {
      condition     = length(distinct(local.method_signature)) == length(local.method_signature)
      error_message = "Each path and method may appear in one route only."
    }
    precondition {
      condition     = alltrue([for r in values(var.routes) : try(can(regex("^[^[:space:]]+$", r.scope)) && contains(var.rest_core.approved_custom_scopes, r.scope), false)])
      error_message = "Every route scope must be one of the approved custom scopes of the Cognito resource server."
    }
    precondition {
      condition     = split(":", var.backend.nlb_arn)[3] == var.expected_scope.region && split(":", var.backend.nlb_arn)[4] == var.expected_scope.account_id && split(":", var.backend.client_certificate_arn)[3] == var.expected_scope.region && split(":", var.backend.client_certificate_arn)[4] == var.expected_scope.account_id
      error_message = "The NLB and the ACM client certificate must be in the API's account and Region."
    }
  }
}

resource "aws_api_gateway_resource" "segment" {
  for_each    = local.segments
  rest_api_id = var.rest_core.rest_api_id
  parent_id   = var.rest_core.root_resource_id
  path_part   = each.key
}

resource "aws_api_gateway_resource" "proxy" {
  for_each    = local.proxied
  rest_api_id = var.rest_core.rest_api_id
  parent_id   = aws_api_gateway_resource.segment[each.key].id
  path_part   = "{proxy+}"
}

resource "aws_api_gateway_authorizer" "origin" {
  for_each                         = local.prod_admission
  name                             = "${var.name_prefix}-auth-origin-admission"
  rest_api_id                      = var.rest_core.rest_api_id
  type                             = "REQUEST"
  identity_source                  = "method.request.header.Authorization"
  authorizer_result_ttl_in_seconds = 0
  authorizer_uri                   = "arn:aws:apigateway:${var.expected_scope.region}:lambda:path/2015-03-31/functions/${each.value.function_arn}/invocations"
}

resource "aws_lambda_permission" "origin" {
  for_each       = local.prod_admission
  statement_id   = "OriginAdmission"
  action         = "lambda:InvokeFunction"
  function_name  = split(":", each.value.function_arn)[6]
  qualifier      = split(":", each.value.function_arn)[7]
  principal      = "apigateway.amazonaws.com"
  source_account = var.expected_scope.account_id
  source_arn     = "arn:aws:execute-api:${var.expected_scope.region}:${var.expected_scope.account_id}:${var.rest_core.rest_api_id}/authorizers/${aws_api_gateway_authorizer.origin[each.key].id}"
}

resource "aws_api_gateway_method" "this" {
  for_each             = local.methods
  rest_api_id          = var.rest_core.rest_api_id
  resource_id          = each.value.proxy ? aws_api_gateway_resource.proxy[each.value.segment].id : aws_api_gateway_resource.segment[each.value.segment].id
  http_method          = each.value.method
  authorization        = local.is_prod ? "CUSTOM" : "COGNITO_USER_POOLS"
  authorizer_id        = local.is_prod ? try(aws_api_gateway_authorizer.origin["prod"].id, null) : var.rest_core.authorizer_id
  authorization_scopes = local.is_prod ? null : [each.value.scope]
  api_key_required     = false
  request_parameters   = each.value.proxy ? { "method.request.path.proxy" = true } : {}
}

resource "aws_api_gateway_integration" "this" {
  for_each                = local.methods
  rest_api_id             = var.rest_core.rest_api_id
  resource_id             = aws_api_gateway_method.this[each.key].resource_id
  http_method             = aws_api_gateway_method.this[each.key].http_method
  integration_http_method = each.value.method
  type                    = "HTTP_PROXY"
  connection_type         = "VPC_LINK"
  connection_id           = aws_apigatewayv2_vpc_link.this.id
  integration_target      = var.backend.nlb_arn
  # The URI sets Host/SNI and the name verified in the backend certificate; it does not
  # select the load balancer (integration_target does).
  uri                  = each.value.proxy ? "https://${var.backend.hostname}/${each.value.segment}/{proxy}" : "https://${var.backend.hostname}/${each.value.segment}"
  timeout_milliseconds = var.backend.timeout_milliseconds
  request_parameters   = merge(local.identity_headers, each.value.proxy ? { "integration.request.path.proxy" = "method.request.path.proxy" } : {})

  tls_config {
    insecure_skip_verification = false
  }
}

resource "aws_api_gateway_deployment" "this" {
  rest_api_id = var.rest_core.rest_api_id
  description = "${var.name_prefix} private integration"

  # Deterministic redeployment: any change to routes, scopes, integrations, the link or
  # the backend identity produces a new deployment snapshot.
  triggers = {
    redeployment = sha1(jsonencode({
      rest_api_id                = var.rest_core.rest_api_id
      authorizer_id              = local.is_prod ? try(aws_api_gateway_authorizer.origin["prod"].id, null) : var.rest_core.authorizer_id
      admission                  = local.is_prod ? try(sha256(jsonencode({ version = var.prod_origin_authorization.function_arn, config = var.prod_origin_authorization.config_sha256, keys = var.prod_origin_authorization.key_fingerprints })), null) : null
      resource_ids               = { for key, method in aws_api_gateway_method.this : key => method.resource_id }
      insecure_skip_verification = false
      methods                    = local.methods
      backend                    = { nlb = var.backend.nlb_arn, host = var.backend.hostname, timeout = var.backend.timeout_milliseconds }
      link                       = aws_apigatewayv2_vpc_link.this.id
      identity                   = local.identity_headers
    }))
  }

  lifecycle {
    create_before_destroy = true
  }

  depends_on = [aws_api_gateway_integration.this, aws_lambda_permission.origin]
}

resource "aws_cloudwatch_log_group" "access" {
  name              = "/${local.project}/${local.environment}/apigw/rest"
  retention_in_days = var.stage.log_retention_days
  kms_key_id        = var.stage.log_kms_key_arn
  tags              = merge(local.tags, { Name = "/${local.project}/${local.environment}/apigw/rest" })
}

resource "aws_api_gateway_stage" "this" {
  rest_api_id   = var.rest_core.rest_api_id
  deployment_id = aws_api_gateway_deployment.this.id
  stage_name    = var.stage.name
  # Backend mTLS: ACM certificate ARN; GetStage is the read-back (GetClientCertificate
  # does not return ACM certificates).
  client_certificate_id = var.backend.client_certificate_arn
  xray_tracing_enabled  = var.stage.xray_tracing_enabled

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.access.arn
    # No tokens, caller identities, raw errors, headers or bodies.
    format = jsonencode({
      requestId          = "$context.requestId"
      extendedRequestId  = "$context.extendedRequestId"
      requestTime        = "$context.requestTime"
      httpMethod         = "$context.httpMethod"
      resourcePath       = "$context.resourcePath"
      status             = "$context.status"
      protocol           = "$context.protocol"
      responseLength     = "$context.responseLength"
      wafResponseCode    = "$context.wafResponseCode"
      integrationStatus  = "$context.integration.status"
      integrationLatency = "$context.integration.latency"
    })
  }

  tags = merge(local.tags, { Name = "${var.name_prefix}-apigw-rest-${var.stage.name}" })
}

resource "aws_api_gateway_method_settings" "all" {
  rest_api_id = var.rest_core.rest_api_id
  stage_name  = aws_api_gateway_stage.this.stage_name
  method_path = "*/*"

  settings {
    metrics_enabled        = true
    logging_level          = "ERROR"
    data_trace_enabled     = false
    throttling_rate_limit  = var.stage.throttling_rate_limit
    throttling_burst_limit = var.stage.throttling_burst_limit
  }
}

resource "aws_wafv2_web_acl_association" "stage" {
  count        = var.regional_waf_acl_arn == null ? 0 : 1
  resource_arn = aws_api_gateway_stage.this.arn
  web_acl_arn  = var.regional_waf_acl_arn

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_api_gateway_domain_name" "origin" {
  count                                  = local.create_domain ? 1 : 0
  domain_name                            = var.origin_domain.domain_name
  regional_certificate_arn               = var.origin_domain.certificate_arn
  ownership_verification_certificate_arn = var.origin_domain.ownership_verification_certificate_arn
  security_policy                        = "TLS_1_2"
  depends_on                             = [aws_wafv2_web_acl_association.stage]

  endpoint_configuration {
    types = ["REGIONAL"]
  }

  mutual_tls_authentication {
    truststore_uri     = var.origin_domain.truststore_uri
    truststore_version = var.origin_domain.truststore_version
  }

  tags = merge(local.tags, { Name = "${var.name_prefix}-apigw-rest-origin" })
}

resource "aws_api_gateway_base_path_mapping" "origin" {
  count       = local.create_domain ? 1 : 0
  api_id      = var.rest_core.rest_api_id
  stage_name  = aws_api_gateway_stage.this.stage_name
  domain_name = aws_api_gateway_domain_name.origin[0].domain_name
  base_path   = var.origin_domain.base_path == "" ? null : var.origin_domain.base_path
}
