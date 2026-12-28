# CloudFront distribution in front of the Regional REST API domain. PROD implementation
# behind the edge root gate; the fixture-only cloudfront_distribution module stays
# unchanged. The origin needs both a registered leaf and an authorized token.
# The execute-api endpoint stays disabled and errors are never cached.
#
# Evidence: provider documentation 6.72.0 (origin_mtls_config, web_acl_id, standard
# logging v2 through CloudWatch log delivery in us-east-1).

locals {
  name        = "${var.scope.project}-${var.scope.environment}-cloudfront"
  error_codes = [400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]
}

resource "aws_cloudfront_distribution" "this" {
  comment             = local.name
  enabled             = var.enabled
  is_ipv6_enabled     = false
  http_version        = "http2and3"
  price_class         = var.price_class
  aliases             = [var.viewer.domain]
  web_acl_id          = var.web_acl_arn
  retain_on_delete    = false
  wait_for_deployment = true

  origin {
    origin_id   = "regional-rest"
    domain_name = var.origin.domain
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
      origin_mtls_config {
        client_certificate_arn = var.origin.client_certificate_arn
      }
    }
  }

  # Managed policies: CachingDisabled and AllViewerExceptHostHeader. The viewer Host is
  # not forwarded, because the origin certificate and custom domain use their own name.
  default_cache_behavior {
    target_origin_id         = "regional-rest"
    viewer_protocol_policy   = "https-only"
    allowed_methods          = ["DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"]
    cached_methods           = ["GET", "HEAD"]
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
    origin_request_policy_id = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
    compress                 = false
  }

  dynamic "custom_error_response" {
    for_each = local.error_codes
    content {
      error_code            = custom_error_response.value
      error_caching_min_ttl = 0
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    acm_certificate_arn      = var.viewer.certificate_arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  lifecycle {
    postcondition {
      condition = try(
        one(self.default_cache_behavior).cache_policy_id == "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" &&
        one(self.default_cache_behavior).origin_request_policy_id == "b689b0a8-53d0-40ab-baf2-68738e2966ac" &&
        one(self.default_cache_behavior).viewer_protocol_policy == "https-only" &&
        one(one(self.origin).custom_origin_config).origin_protocol_policy == "https-only", false
      )
      error_message = "Pin uncached HTTPS and all viewer headers except Host. Duplicate-header behavior needs separate evidence."
    }
  }

  tags = { Name = local.name, service = "cloudfront" }
}

# Access logs: v2 delivery belongs to us-east-1; the bucket stays in the home Region.
resource "aws_cloudwatch_log_delivery_source" "this" {
  region       = "us-east-1"
  name         = "${local.name}-access"
  log_type     = "ACCESS_LOGS"
  resource_arn = aws_cloudfront_distribution.this.arn
  tags         = { Name = "${local.name}-access", service = "cloudfront" }
}

resource "aws_cloudwatch_log_delivery_destination" "this" {
  region        = "us-east-1"
  name          = "${local.name}-access"
  output_format = "json"
  delivery_destination_configuration {
    destination_resource_arn = "${var.log_bucket_arn}/cloudfront"
  }
  tags = { Name = "${local.name}-access", service = "cloudfront" }
}

resource "aws_cloudwatch_log_delivery" "this" {
  region                   = "us-east-1"
  delivery_source_name     = aws_cloudwatch_log_delivery_source.this.name
  delivery_destination_arn = aws_cloudwatch_log_delivery_destination.this.arn
  # No cookie, query string or authorization field is recorded.
  record_fields = [
    "date", "time", "x-edge-location", "sc-bytes", "c-ip", "cs-method", "cs(Host)", "cs-uri-stem", "sc-status",
    "cs(User-Agent)", "x-edge-result-type", "x-edge-request-id", "x-host-header", "cs-protocol", "cs-bytes",
    "time-taken", "ssl-protocol", "ssl-cipher", "x-edge-response-result-type", "cs-protocol-version", "c-port", "c-country",
  ]
  s3_delivery_configuration {
    suffix_path                 = "/{yyyy}/{MM}/{dd}/{HH}"
    enable_hive_compatible_path = false
  }
  tags = { Name = "${local.name}-access", service = "cloudfront" }
}
