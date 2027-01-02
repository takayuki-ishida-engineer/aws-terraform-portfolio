variable "name_prefix" {
  description = "Name prefix <project>-<env>: 2-63 lowercase letters, digits or hyphens, starting with a letter and not ending with a hyphen."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,61}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-63 lowercase letters, digits or hyphens, start with a letter and not end with a hyphen."
  }
}

variable "vpc_cidr" {
  description = "Canonical IPv4 network CIDR for the VPC, with an AWS-supported prefix length from /16 to /28."
  type        = string
  nullable    = false

  validation {
    condition = try(
      cidrnetmask(var.vpc_cidr) != "" &&
      tonumber(split("/", var.vpc_cidr)[1]) >= 16 &&
      tonumber(split("/", var.vpc_cidr)[1]) <= 28 &&
      cidrhost(var.vpc_cidr, 0) == split("/", var.vpc_cidr)[0],
      false
    )
    error_message = "vpc_cidr must be a canonical IPv4 network CIDR with a prefix length from /16 to /28."
  }
}

variable "private_subnets" {
  description = "At least one private subnet, keyed by stable caller-chosen identity; each value supplies an IPv4 network CIDR and an explicit Availability Zone name."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  nullable = false

  validation {
    condition     = length(var.private_subnets) > 0 && alltrue([for key in keys(var.private_subnets) : trimspace(key) != ""])
    error_message = "private_subnets must contain at least one subnet and no empty or whitespace-only keys."
  }

  validation {
    condition = alltrue([for subnet in var.private_subnets : try(
      cidrnetmask(subnet.cidr_block) != "" &&
      tonumber(split("/", subnet.cidr_block)[1]) >= 16 &&
      tonumber(split("/", subnet.cidr_block)[1]) <= 28 &&
      cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0],
      false
    )])
    error_message = "Every private subnet must have a canonical IPv4 network CIDR with a prefix length from /16 to /28."
  }

  validation {
    condition     = alltrue([for subnet in var.private_subnets : can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+[a-z]$", subnet.availability_zone))])
    error_message = "Every private subnet must supply a nonempty Availability Zone name, such as a region name followed by its zone letter."
  }
}

variable "public_subnets" {
  description = "Optional public subnets keyed by stable identity; an empty map omits the entire public networking path. Public IPv4 assignment remains disabled."
  type = map(object({
    cidr_block        = string
    availability_zone = string
  }))
  default  = {}
  nullable = false

  validation {
    condition     = alltrue([for key in keys(var.public_subnets) : trimspace(key) != ""])
    error_message = "public_subnets must not contain empty or whitespace-only keys."
  }

  validation {
    condition = alltrue([for subnet in var.public_subnets : try(
      cidrnetmask(subnet.cidr_block) != "" &&
      tonumber(split("/", subnet.cidr_block)[1]) >= 16 &&
      tonumber(split("/", subnet.cidr_block)[1]) <= 28 &&
      cidrhost(subnet.cidr_block, 0) == split("/", subnet.cidr_block)[0],
      false
    )])
    error_message = "Every public subnet must have a canonical IPv4 network CIDR with a prefix length from /16 to /28."
  }

  validation {
    condition     = alltrue([for subnet in var.public_subnets : can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+[a-z]$", subnet.availability_zone))])
    error_message = "Every public subnet must supply a nonempty Availability Zone name, such as a region name followed by its zone letter."
  }
}

variable "tags" {
  description = "Caller tags; the module-owned Name and service tags take precedence on every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "private_routing" {
  description = "Explicit layout and optional zonal NAT mappings. Omitted private AZs have no NAT default; null NAT creates isolated per-AZ tables."
  type = object({
    mode = optional(string, "legacy_shared")
    nat = optional(object({
      public_subnet_key_by_nat_az = map(string)
      nat_az_by_private_az        = map(string)
    }))
  })
  default  = {}
  nullable = false

  validation {
    condition     = contains(["legacy_shared", "per_az"], var.private_routing.mode)
    error_message = "private_routing.mode must be legacy_shared or per_az."
  }
  validation {
    condition     = var.private_routing.nat == null ? true : try(length(var.private_routing.nat.public_subnet_key_by_nat_az) > 0 && length(var.private_routing.nat.nat_az_by_private_az) > 0, false)
    error_message = "Use null to disable NAT; an enabled NAT object must contain nonempty gateway and routing maps."
  }
}

variable "expected_scope" {
  description = "Required for opt-in extensions: expected commercial ca-central-1 account scope, checked against the actual VPC ARN. Not authentication."
  type        = object({ partition = string, region = string, account_id = string })
  default     = null
  validation {
    condition     = var.expected_scope == null ? true : try(var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id)), false)
    error_message = "Extension scope must be aws/ca-central-1 and an explicit 12-digit account ID. Other extension catalogs require separate review."
  }
}

variable "gateway_endpoints" {
  description = "Optional S3 gateway on selected private AZ tables. Supply either reviewed read-only policy_json or structured_policy from trusted producer inputs. The VPC module validates both modes."
  type = map(object({
    private_route_table_azs = set(string)
    policy_json             = optional(string)
    structured_policy = optional(object({
      ecr_layer_download = bool
      bindings = map(object({
        purpose              = string
        role_arn             = string
        bucket_arn           = string
        bucket_owner_account = string
        bucket_region        = string
        object_prefix        = string
        bucket_actions       = set(string)
        list_actions         = set(string)
        object_actions       = set(string)
      }))
    }))
  }))
  default  = {}
  nullable = false
  validation {
    condition     = alltrue([for service, endpoint in var.gateway_endpoints : service == "s3" && try(length(endpoint.private_route_table_azs) > 0, false)])
    error_message = "Only the use-justified S3 gateway service is implemented; select at least one explicit private AZ table."
  }
  validation {
    condition = alltrue([for endpoint in var.gateway_endpoints : endpoint == null ? false : endpoint.policy_json != null ? try(
      jsondecode(endpoint.policy_json).Version == "2012-10-17" &&
      startswith(jsonencode(jsondecode(endpoint.policy_json).Statement), "[") &&
      length(setsubtract(toset(keys(jsondecode(endpoint.policy_json))), toset(["Version", "Statement"]))) == 0 &&
      length(jsondecode(endpoint.policy_json).Statement) > 0 &&
      alltrue([for statement in jsondecode(endpoint.policy_json).Statement :
        statement.Effect == "Allow" &&
        length(setsubtract(toset(keys(statement)), toset(["Sid", "Effect", "Principal", "Action", "Resource", "Condition"]))) == 0 &&
        statement.Principal == "*" &&
        toset(keys(statement.Condition)) == toset(["ArnEquals"]) &&
        toset(keys(statement.Condition.ArnEquals)) == toset(["aws:PrincipalArn"]) &&
        length(try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]])) > 0 &&
        alltrue([for principal in try(tolist(statement.Condition.ArnEquals["aws:PrincipalArn"]), [statement.Condition.ArnEquals["aws:PrincipalArn"]]) : can(regex("^arn:aws:iam::[0-9]{12}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", principal))]) &&
        length(try(tolist(statement.Action), [statement.Action])) > 0 &&
        alltrue([for action in try(tolist(statement.Action), [statement.Action]) : contains(["s3:GetObject", "s3:GetObjectVersion", "s3:ListBucket", "s3:GetBucketLocation"], action)]) &&
        length(try(tolist(statement.Resource), [statement.Resource])) > 0 &&
        alltrue([for resource in try(tolist(statement.Resource), [statement.Resource]) : can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9](/[^*?]*\\*?)?$", resource))]) &&
        alltrue([for action in try(tolist(statement.Action), [statement.Action]) : alltrue([for resource in try(tolist(statement.Resource), [statement.Resource]) : contains(["s3:ListBucket", "s3:GetBucketLocation"], action) ? !strcontains(resource, "/") : strcontains(resource, "/")])])
    ]), false) : true])
    error_message = "Endpoint policy must use 2012-10-17 Allow statements, Principal=*, mandatory ArnEquals aws:PrincipalArn literal IAM role conditions, scoped bucket/object ARNs and supported read-only actions; no missing/empty role condition, role/action/bucket wildcard, unsupported operator/key or mixed bucket/object scope."
  }
  validation {
    condition = alltrue([for endpoint in var.gateway_endpoints : try(
      (endpoint.policy_json != null) != (endpoint.structured_policy != null), false
    )])
    error_message = "Specify exactly one of policy_json and structured_policy for each gateway."
  }

  validation {
    condition = alltrue([for endpoint in var.gateway_endpoints : try(
      endpoint.structured_policy == null ? true : (
        endpoint.structured_policy.ecr_layer_download != null &&
        length(endpoint.structured_policy.bindings) <= 32 &&
        (endpoint.structured_policy.ecr_layer_download || length(endpoint.structured_policy.bindings) > 0) &&
        alltrue([for id, b in endpoint.structured_policy.bindings :
          can(regex("^[a-z][a-z0-9-]{0,62}$", id)) &&
          can(regex("^arn:aws:iam::[0-9]{12}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", b.role_arn)) &&
          can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", b.bucket_arn)) &&
          !can(regex("^arn:aws:s3:::(xn--|sthree-|amzn-s3-demo-|prod-.*-starport-layer-bucket$)|(-s3alias|--ol-s3|--x-s3|--table-s3|[.]mrap)$", b.bucket_arn)) &&
          can(regex("^[0-9]{12}$", b.bucket_owner_account)) &&
          b.bucket_region == "ca-central-1" &&
          length(b.object_prefix) <= 200 &&
          can(regex("^([A-Za-z0-9][A-Za-z0-9._=-]*/)+$", b.object_prefix)) &&
          (b.purpose != "eck_snapshot" || b.object_prefix == "elasticsearch/")
        ])
      ), false
    )])
    error_message = "Structured S3 requires an explicit ECR flag and up to 32 named bindings with literal roles, regional general-purpose buckets and slash-terminated prefixes. Only ECR bootstrap permits zero bindings."
  }

  validation {
    condition = alltrue([for endpoint in var.gateway_endpoints : try(
      endpoint.structured_policy == null ? true : alltrue([
        for id, b in endpoint.structured_policy.bindings : alltrue([
          for other_id, other in endpoint.structured_policy.bindings :
          (b.role_arn != other.role_arn || b.purpose == other.purpose) &&
          (b.bucket_arn != other.bucket_arn ||
            (b.purpose == other.purpose && b.role_arn != other.role_arn && b.object_prefix == other.object_prefix) ||
            (!startswith(b.object_prefix, other.object_prefix) && !startswith(other.object_prefix, b.object_prefix))
          ) if id != other_id
        ])
      ]), false
    )])
    error_message = "Roles cannot span purposes. Duplicate or overlapping bucket prefixes are forbidden except identical prefixes for distinct roles of one purpose."
  }

  validation {
    condition = alltrue([for endpoint in var.gateway_endpoints : try(
      endpoint.structured_policy == null ? true : alltrue([
        for b in endpoint.structured_policy.bindings :
        length(setsubtract(b.bucket_actions, ["s3:GetBucketLocation"])) == 0 &&
        length(setsubtract(b.list_actions, ["s3:ListBucket", "s3:ListBucketVersions"])) == 0 &&
        (!contains(b.list_actions, "s3:ListBucketVersions") || !contains(["kafka_s3_sink", "redshift_unload"], b.purpose)) &&
        (contains(b.object_actions, "s3:PutObject") || length(setintersection(b.object_actions, ["s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"])) == 0) &&
        (
          (b.purpose == "application_data" &&
            length(setsubtract(b.object_actions, ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"])) == 0 &&
            length(setintersection(b.object_actions, ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"])) > 0
          ) ||
          (b.purpose == "eck_snapshot" &&
            length(setsubtract(b.object_actions, ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"])) == 0 &&
            contains(b.object_actions, "s3:GetObject") && contains(b.object_actions, "s3:PutObject")
          ) ||
          (contains(["kafka_s3_sink", "redshift_unload"], b.purpose) &&
            length(setsubtract(b.object_actions, ["s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"])) == 0 &&
            contains(b.object_actions, "s3:PutObject")
          ) ||
          (contains(["redshift_copy", "security_lake_read"], b.purpose) &&
            length(setsubtract(b.object_actions, ["s3:GetObject", "s3:GetObjectVersion"])) == 0 &&
            length(b.object_actions) > 0
          )
        )
      ]), false
    )])
    error_message = "Supply explicit action sets within the approved purpose limits, including required object operations. Multipart operations require PutObject and only ECK may request DeleteObject."
  }
}

variable "interface_endpoints" {
  description = "Optional per-AZ private DNS endpoints with shared HTTPS ingress (legacy VPC or scoped private subnets) and optional service-specific role bindings validated by the VPC module."
  type = object({
    services                   = set(string)
    subnet_keys                = set(string)
    ingress_mode               = optional(string, "legacy")
    source_private_subnet_keys = optional(set(string), [])
    policy_bindings = optional(map(map(object({
      purpose       = string
      role_arn      = string
      resource_arns = set(string)
      actions       = set(string)
    }))), {})
    account_perimeter = optional(bool, false)
  })
  default = null

  validation {
    condition = var.interface_endpoints == null ? true : !var.interface_endpoints.account_perimeter || try(
      length(setsubtract(setintersection(var.interface_endpoints.services, ["aps-workspaces", "grafana", "grafana-workspace", "oidc-eks"]), keys(var.interface_endpoints.policy_bindings))) == 0, false
    )
    error_message = "The account perimeter needs an own policy binding for aps-workspaces. The grafana, grafana-workspace and oidc-eks endpoints accept anonymous requests and are not admitted with it."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      length(var.interface_endpoints.services) > 0 && length(var.interface_endpoints.subnet_keys) > 0 &&
      length(setsubtract(var.interface_endpoints.services, ["ec2", "ecr.api", "ecr.dkr", "elasticloadbalancing", "logs", "sts", "ssm", "ssmmessages", "ec2messages", "eks", "eks-auth", "monitoring", "xray", "acm-pca", "sqs", "secretsmanager", "kms", "aps-workspaces", "grafana-workspace", "kinesis-firehose", "redshift-serverless", "grafana", "oidc-eks", "glue", "redshift-data", "emr-serverless"])) == 0,
      false
    )
    error_message = "interface_endpoints needs at least one subnet key and at least one reviewed service: ec2, ecr.api, ecr.dkr, elasticloadbalancing, logs, sts, ssm, ssmmessages, ec2messages, or the Architecture 01 candidates eks, eks-auth, monitoring, xray, acm-pca, sqs, secretsmanager, kms, aps-workspaces, grafana-workspace, kinesis-firehose, grafana, oidc-eks, redshift-serverless (pass 9: IAM credentials for the EKS dbt runtime), or the services of the workflow jobs glue, redshift-data, emr-serverless (infra/catalog/data-contracts.json)."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      alltrue([for key in var.interface_endpoints.subnet_keys : trimspace(key) != ""]) &&
      alltrue([for key in var.interface_endpoints.source_private_subnet_keys : trimspace(key) != ""]) &&
      (var.interface_endpoints.ingress_mode == "legacy" ? length(var.interface_endpoints.source_private_subnet_keys) == 0 :
        var.interface_endpoints.ingress_mode == "scoped" && length(var.interface_endpoints.source_private_subnet_keys) > 0
      ), false
    )
    error_message = "Legacy ingress takes no source keys. Scoped ingress requires explicit nonblank private subnet keys."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      alltrue([for service, bindings in var.interface_endpoints.policy_bindings :
        contains(var.interface_endpoints.services, service) &&
        contains(["ecr.api", "ecr.dkr", "aps-workspaces", "secretsmanager"], service) &&
        length(bindings) >= 1 && length(bindings) <= 32 &&
        alltrue([for id, b in bindings :
          can(regex("^[a-z][a-z0-9-]{0,62}$", id)) &&
          can(regex("^arn:aws:iam::[0-9]{12}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", b.role_arn)) &&
          length(b.resource_arns) >= 1 && length(b.resource_arns) <= 32 &&
          length(b.actions) > 0 && alltrue([for action in b.actions : action != null]) &&
          alltrue([for arn in b.resource_arns : arn != null])
        ])
      ]), false
    )
    error_message = "Only selected ECR API/DKR, AMP data and Secrets Manager services accept policies. Supply 1-32 named literal-role bindings with actions and 1-32 exact resources each."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      lookup(var.interface_endpoints.policy_bindings, "ecr.api", null) == lookup(var.interface_endpoints.policy_bindings, "ecr.dkr", null) &&
      alltrue([for service, bindings in var.interface_endpoints.policy_bindings :
        alltrue([for b in bindings :
          b.purpose == "ecr_pull" &&
          length(setsubtract(["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], b.actions)) == 0 &&
          length(setsubtract(b.actions, ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"])) == 0 &&
          alltrue([for arn in b.resource_arns :
            can(regex("^arn:aws:ecr:ca-central-1:[0-9]{12}:repository/([a-z0-9]+([._-][a-z0-9]+)*/)*[a-z0-9]+([._-][a-z0-9]+)*$", arn)) &&
            length(split(":repository/", arn)[1]) >= 2 && length(split(":repository/", arn)[1]) <= 256
          ])
        ]) if contains(["ecr.api", "ecr.dkr"], service)
      ]), false
    )
    error_message = "ECR API and DKR require identical ecr_pull bindings with exact regional repositories, token, image and download actions and optional layer availability checks."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      alltrue([for service, bindings in var.interface_endpoints.policy_bindings :
        contains(var.interface_endpoints.services, "sts") &&
        length(distinct(flatten([for b in bindings : tolist(b.resource_arns)]))) == 1 &&
        alltrue([for b in bindings :
          length(b.resource_arns) == 1 &&
          alltrue([for arn in b.resource_arns : can(regex("^arn:aws:aps:ca-central-1:[0-9]{12}:workspace/ws-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", arn))]) &&
          alltrue([for other in bindings : b.role_arn != other.role_arn || b.purpose == other.purpose]) &&
          (b.purpose == "amp_ingest" ? b.actions == toset(["aps:RemoteWrite"]) :
            contains(["amp_query", "amp_managed_query"], b.purpose) &&
            length(setsubtract(b.actions, ["aps:QueryMetrics", "aps:GetSeries", "aps:GetLabels", "aps:GetMetricMetadata"])) == 0
          )
        ]) if service == "aps-workspaces"
      ]), false
    )
    error_message = "AMP requires regional STS, one common workspace and distinct roles for RemoteWrite, query and managed query."
  }

  validation {
    condition = var.interface_endpoints == null ? true : try(
      alltrue([for service, bindings in var.interface_endpoints.policy_bindings :
        alltrue([for b in bindings :
          b.purpose == "secret_read" &&
          length(setsubtract(b.actions, ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"])) == 0 &&
          alltrue([for arn in b.resource_arns :
            can(regex("^arn:aws:secretsmanager:ca-central-1:[0-9]{12}:secret:[A-Za-z0-9/_+=.@-]{1,512}-[A-Za-z0-9]{6}$", arn))
          ])
        ]) if service == "secretsmanager"
      ]), false
    )
    error_message = "Secrets Manager accepts only secret_read bindings with full regional Secret ARNs and GetSecretValue or DescribeSecret."
  }
}

variable "warehouse_s3_route_table_id" {
  description = "Optional same-root warehouse route table output for the existing S3 gateway; not an operator override."
  type        = string
  default     = null

  validation {
    condition     = var.warehouse_s3_route_table_id == null ? true : can(regex("^rtb-([0-9a-f]{8}|[0-9a-f]{17})$", var.warehouse_s3_route_table_id))
    error_message = "Warehouse route table must be null or a literal route table ID."
  }

  validation {
    condition     = var.warehouse_s3_route_table_id == null ? true : var.private_routing.mode == "per_az" && contains(keys(var.gateway_endpoints), "s3")
    error_message = "A warehouse route table requires the S3 gateway in per_az mode."
  }
}
