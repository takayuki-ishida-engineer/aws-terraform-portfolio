variable "expected_scope" {
  description = "Caller contract for the owning API root (environment, partition, Region, account). Not authentication: the root restricts its provider."
  type = object({
    environment = string
    partition   = string
    region      = string
    account_id  = string
  })
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.expected_scope.region)) && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "expected_scope needs environment dev|stg|prod, partition aws, a Region name and a 12-digit account ID."
  }
}

variable "name_prefix" {
  description = "<project>-<env> prefix (docs/deployment-configuration.md section 4)."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,30}-(dev|stg|prod)$", var.name_prefix))
    error_message = "name_prefix must be <project>-<env> in lowercase with hyphens."
  }
}

variable "rest_core" {
  description = "Core api_gateway_rest output rest_core (interface_version 1) plus the API's root resource ID (read by the root with data.aws_api_gateway_resource path \"/\"). The REST API and its Cognito authorizer stay owned by the Core module."
  type = object({
    rest_api_id            = string
    root_resource_id       = string
    authorizer_id          = string
    approved_custom_scopes = list(string)
  })
}

variable "vpc_link" {
  description = <<-EOT
    VPC Link V2 placement. Subnets are the private application subnets (never public,
    database or firewall subnets) with their Availability Zone IDs, and the security group
    is the platform-owned VPC Link client group (private_ingress output
    vpc_link_client_security_group_id: egress TCP 443 to the internal NLB only).
    supported_az_ids is the AWS published list of VPC link V2 AZ IDs for the Region
    (docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-vpc-links-v2.html,
    checked 2026-12-12: ca-central-1 = cac1-az1, cac1-az2). VPC links V2 are immutable:
    a subnet or security group change replaces the link.
  EOT
  type = object({
    subnets            = map(object({ id = string, az_id = string }))
    security_group_ids = set(string)
    supported_az_ids   = set(string)
  })
  validation {
    condition     = length(var.vpc_link.subnets) >= 2 && length(distinct([for s in values(var.vpc_link.subnets) : s.id])) == length(var.vpc_link.subnets) && length(distinct([for s in values(var.vpc_link.subnets) : s.az_id])) == length(var.vpc_link.subnets) && alltrue([for s in values(var.vpc_link.subnets) : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", s.id)) && contains(var.vpc_link.supported_az_ids, s.az_id)])
    error_message = "VPC Link V2 needs private subnets in at least two distinct supported AZ IDs."
  }
  validation {
    condition     = length(var.vpc_link.security_group_ids) == 1 && alltrue([for sg in var.vpc_link.security_group_ids : can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", sg))])
    error_message = "Exactly one dedicated security group (the VPC Link client group) is required."
  }
}

variable "backend" {
  description = <<-EOT
    Private backend. nlb_arn is the internal NLB (TCP 443 passthrough, IP target group on
    the Istio ingress gateway port 8443); the AWS REST private-integration guide passes the
    load balancer ARN as integrationTarget (set-up-private-integration.html, checked
    2026-12-12), which resolves the earlier listener-vs-LB question (P0-01) for REST.
    hostname is the HTTPS server name: API Gateway sends it as Host/SNI and verifies the
    backend certificate against it and against its supported public CA list, so the
    gateway server certificate must chain to a public CA and carry this name.
    client_certificate_arn is the ACM certificate (imported, or ACM-managed from AWS
    Private CA) configured for the stage to present when the Istio gateway requests a client
    certificate (TLS MUTUAL, caCertCredentialName and SPKI pins in kubernetes/tools).
  EOT
  type = object({
    nlb_arn                = string
    hostname               = string
    client_certificate_arn = string
    timeout_milliseconds   = optional(number, 29000)
  })
  validation {
    condition     = can(regex("^arn:aws:elasticloadbalancing:${var.expected_scope.region}:${var.expected_scope.account_id}:loadbalancer/net/[a-zA-Z0-9]([a-zA-Z0-9-]{0,30}[a-zA-Z0-9])?/[0-9a-f]{16}$", var.backend.nlb_arn))
    error_message = "backend.nlb_arn must be a Network Load Balancer ARN (not a listener or target group)."
  }
  validation {
    condition     = length(var.backend.hostname) <= 253 && can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$", var.backend.hostname))
    error_message = "backend.hostname must be an exact DNS name (no IP address, wildcard, scheme or port)."
  }
  validation {
    # An ACM certificate ARN; an AWS Private CA certificate ARN (acm-pca) is not accepted
    # by the stage and must be imported into ACM first (rest-api-acm-client-certificates).
    condition     = can(regex("^arn:aws:acm:${var.expected_scope.region}:${var.expected_scope.account_id}:certificate/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.backend.client_certificate_arn))
    error_message = "backend.client_certificate_arn must be an ACM certificate ARN in this account and Region."
  }
  validation {
    condition     = var.backend.timeout_milliseconds >= 50 && var.backend.timeout_milliseconds <= 29000
    error_message = "timeout_milliseconds must be 50-29000 (REST integration default maximum)."
  }
}

variable "routes" {
  description = <<-EOT
    Routes keyed by a short token. path is one segment ("items") or one segment plus a
    greedy proxy ("items/{proxy+}"). methods are explicit HTTP methods (no ANY). scope is
    one approved custom scope (<resource server>/<scope>) from rest_core: Cognito
    authorizes an access token when any one listed scope matches, so each method lists
    exactly the scope of its tier (read for GET/HEAD, write for POST/PUT/PATCH/DELETE,
    admin for the admin path). Scopes do not separate tenants: the backend enforces
    tenant membership and resource-level authorization from the forwarded identity.
  EOT
  type = map(object({
    path    = string
    methods = set(string)
    scope   = string
  }))
  validation {
    condition = length(var.routes) >= 1 && alltrue([for k, r in var.routes : can(regex("^[a-z][a-z0-9-]{0,30}$", k)) &&
      can(regex("^[a-z][a-z0-9-]{0,62}(/[{]proxy[+][}])?$", r.path)) && length(r.methods) >= 1 &&
    alltrue([for m in r.methods : contains(["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"], m)])])
    error_message = "Routes need a short key, a one-segment path with an optional {proxy+} child and explicit methods (GET, HEAD, POST, PUT, PATCH, DELETE)."
  }
}

variable "stage" {
  description = "Stage name, throttling and access logging. Execution logging stays at ERROR without data trace, so request and response bodies (tokens, personal data) are never logged."
  type = object({
    name                   = string
    throttling_rate_limit  = number
    throttling_burst_limit = number
    log_retention_days     = number
    log_kms_key_arn        = string
    xray_tracing_enabled   = optional(bool, true)
  })
  validation {
    condition     = can(regex("^[a-z][a-z0-9_]{0,63}$", var.stage.name)) && var.stage.throttling_rate_limit > 0 && var.stage.throttling_burst_limit > 0 && contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1096, 1827, 2192, 2557, 2922, 3288, 3653], var.stage.log_retention_days) && can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.stage.log_kms_key_arn))
    error_message = "Stage needs a lowercase name, positive throttling limits, a CloudWatch Logs retention value and a KMS key ARN for the access log group."
  }
}

variable "regional_waf_acl_arn" {
  description = "Regional WAF web ACL (waf_web_acl, REGIONAL scope) associated with the stage. Required for every origin domain. Only a stage without an origin may omit it."
  type        = string
  default     = null
  validation {
    condition     = var.regional_waf_acl_arn == null || can(regex("^arn:aws:wafv2:${var.expected_scope.region}:${var.expected_scope.account_id}:regional/webacl/[A-Za-z0-9_-]+/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.regional_waf_acl_arn))
    error_message = "regional_waf_acl_arn must be a REGIONAL WAFv2 web ACL ARN."
  }
}

variable "origin_domain" {
  description = <<-EOT
    Regional custom domain that CloudFront uses as its origin, with inbound mutual TLS
    (CloudFront origin mTLS presents its client certificate here). truststore_uri and
    truststore_version pin the versioned truststore object in the mtls-truststore purpose
    bucket (s3_purpose_buckets). ownership_verification_certificate_arn is required by API
    Gateway when the server certificate is imported or private-CA issued. security_policy
    stays TLS_1_2: enhanced TLS 1.3 policies cannot enable mutual TLS
    (apigateway-custom-domain-tls-version.html). null: no custom domain (the default
    execute-api endpoint stays disabled, so the API has no public entry).
  EOT
  type = object({
    domain_name                            = string
    certificate_arn                        = string
    truststore_uri                         = string
    truststore_version                     = string
    ownership_verification_certificate_arn = optional(string)
    base_path                              = optional(string, "")
  })
  default = null
  validation {
    condition = var.origin_domain == null ? true : try(
      var.regional_waf_acl_arn != null &&
      length(var.origin_domain.domain_name) <= 253 &&
      can(regex("^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}$", var.origin_domain.domain_name)) &&
      can(regex("^arn:aws:acm:${var.expected_scope.region}:${var.expected_scope.account_id}:certificate/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.origin_domain.certificate_arn)) &&
      (var.origin_domain.ownership_verification_certificate_arn == null ? true :
      can(regex("^arn:aws:acm:${var.expected_scope.region}:${var.expected_scope.account_id}:certificate/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.origin_domain.ownership_verification_certificate_arn))) &&
      can(regex("^s3://[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]/[^[:space:]*?]+[.]pem$", var.origin_domain.truststore_uri)) &&
      !can(regex("(^xn--|^sthree-|^amzn-s3-demo-|[.][.]|[.]-|-[.]|^[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+$|-s3alias$|--ol-s3$|[.]mrap$|--x-s3$|--table-s3$)", split("/", var.origin_domain.truststore_uri)[2])) &&
      can(regex("^[^[:space:]*?]+$", var.origin_domain.truststore_version)) &&
      !contains(["latest", "null"], lower(var.origin_domain.truststore_version)), false
    )
    error_message = "An origin requires Regional WAF, exact same-scope ACM references and a version-pinned S3 PEM truststore."
  }
}

variable "tags" {
  description = "Additional tags. project, env and managed come from the root provider default_tags."
  type        = map(string)
  default     = {}
}

# Keep rest_core and the C4 reference unchanged. This is a PROD-only contract.
variable "prod_origin_authorization" {
  type = object({
    target            = string
    generation        = number
    function_arn      = string
    config_sha256     = string
    key_fingerprints  = map(string)
    identifier        = string
    acl_arn           = string
    acl_generation    = number
    acl_blocked       = bool
    create_domain     = bool
    stage_association = optional(object({
      arn             = string
      stage_arn       = string
      generation      = number
      receipt_sha256  = string
      blocking_proven = bool
      domain_on_stage = optional(string)
    }))
  })
  default = null
  validation {
    condition = var.expected_scope.environment == "prod" ? try(
      var.prod_origin_authorization != null && var.stage.name == "prod" &&
      var.expected_scope.region == "ca-central-1" && var.origin_domain != null &&
      var.prod_origin_authorization.target == var.origin_domain.domain_name &&
      var.prod_origin_authorization.generation >= 1 &&
      var.prod_origin_authorization.generation == floor(var.prod_origin_authorization.generation) &&
      var.prod_origin_authorization.acl_arn == var.regional_waf_acl_arn &&
      var.regional_waf_acl_arn != null &&
      can(regex("^arn:aws:lambda:ca-central-1:${var.expected_scope.account_id}:function:${var.name_prefix}-lambda-origin-admission:[1-9][0-9]*$", var.prod_origin_authorization.function_arn)) &&
      can(regex("^[a-f0-9]{64}$", var.prod_origin_authorization.config_sha256)) &&
      toset(keys(var.prod_origin_authorization.key_fingerprints)) == toset(["A", "B"]) &&
      length(distinct(values(var.prod_origin_authorization.key_fingerprints))) == 2 &&
      alltrue([for hash in values(var.prod_origin_authorization.key_fingerprints) : can(regex("^[a-f0-9]{64}$", hash))]) &&
      (var.prod_origin_authorization.create_domain ? (
        var.prod_origin_authorization.stage_association.blocking_proven &&
        var.prod_origin_authorization.stage_association.stage_arn == "arn:aws:apigateway:ca-central-1::/restapis/${var.rest_core.rest_api_id}/stages/prod" &&
        var.prod_origin_authorization.stage_association.arn == var.regional_waf_acl_arn &&
        var.prod_origin_authorization.stage_association.generation >= 1 &&
        var.prod_origin_authorization.stage_association.generation == var.prod_origin_authorization.acl_generation &&
        (var.prod_origin_authorization.acl_blocked || var.prod_origin_authorization.stage_association.domain_on_stage == var.prod_origin_authorization.target) &&
        can(regex("^[0-9a-f]{64}$", var.prod_origin_authorization.stage_association.receipt_sha256))
      ) : var.prod_origin_authorization.stage_association == null && var.prod_origin_authorization.acl_blocked), false
    ) : var.prod_origin_authorization == null
    error_message = "PROD requires an immutable authorizer, independent key fingerprints and the same API ACL. Create the origin only after the protected stage has been read back."
  }
}
