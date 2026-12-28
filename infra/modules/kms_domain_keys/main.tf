# The six customer managed keys of one environment and their complete key policies.
# The kms_key module accepts only the synthetic account and stays unchanged for the
# offline fixtures; PROD keys come from here.
#
#   logs         log groups, audit trails, Config delivery, log delivery to S3
#   data         buckets, databases, streams, warehouse, search, node and host volumes
#   ops          queues, topics, event bus, state machines, operations tables
#   security     secrets, truststore, Security Lake, incident evidence
#   backup       recovery points
#   eks-secrets  envelope encryption of Kubernetes Secrets
#
# Rules of every policy
#   - Administrators manage a key and cannot use it. Nobody may schedule its deletion:
#     that needs a reviewed policy change first.
#   - Roles use a key only through the AWS services of its domain. The statement
#     delegates to IAM, so each role still needs its own exact permission.
#   - Schedules, pipes, workflow roles of Step Functions and the cluster role call KMS
#     themselves. Only these are named one by one (direct_use_role_arns). The service-linked
#     role of Auto Scaling is a principal of its own, for encrypted volumes of its instances.
#   - An AWS service that calls KMS by itself is bound to the encryption context or to
#     the source account. The one exception is EventBridge: it sends no source to an
#     encrypted topic. The topic and queue policies name the exact rules instead.
#   - A grant can only be made for an AWS resource.
#
# Evidence: AWS KMS Developer Guide "Key policies", "Condition keys" (kms:ViaService with
# its service list, kms:GrantIsForAWSResource); CloudWatch Logs "Encrypt log data";
# CloudTrail "Configure AWS KMS key policies"; Amazon SNS "Key management" (EventBridge
# limit); EC2 Auto Scaling "Required key policy for use with encrypted volumes"; Security
# Lake "Data protection"; Managed Grafana and Managed Prometheus "Encryption at rest".

locals {
  prefix  = "${var.scope.project}-${var.scope.environment}"
  account = var.scope.account_id
  region  = var.scope.region
  root    = { AWS = "arn:aws:iam::${local.account}:root" }

  via = {
    logs        = ["s3", "firehose", "logs", "grafana"]
    data        = ["s3", "rds", "dynamodb", "kafka", "kinesis", "firehose", "es", "aoss", "aps", "redshift", "redshift-serverless", "glue", "airflow", "sqs", "ec2", "ecr", "malware-protection"]
    ops         = ["sns", "sqs", "events", "states", "lambda", "ssm", "dynamodb"]
    security    = ["secretsmanager", "s3", "securitylake", "ssm"]
    backup      = ["backup", "ec2", "rds", "dynamodb", "s3"]
    eks-secrets = []
  }

  trails = ["arn:aws:cloudtrail:${local.region}:${local.account}:trail/${local.prefix}-audit-trail", "arn:aws:cloudtrail:${local.region}:${local.account}:trail/${local.prefix}-trail-data"]

  administration = [
    {
      Sid       = "Administration"
      Effect    = "Allow"
      Principal = local.root
      Action = [
        "kms:CancelKeyDeletion", "kms:CreateAlias", "kms:DeleteAlias", "kms:Describe*", "kms:Enable*", "kms:Get*", "kms:List*", "kms:PutKeyPolicy",
        "kms:RevokeGrant", "kms:TagResource", "kms:UntagResource", "kms:Update*",
      ]
      Resource  = "*"
      Condition = { ArnEquals = { "aws:PrincipalArn" = sort(tolist(var.administrator_role_arns)) } }
    },
    {
      Sid       = "ReadableForAudit"
      Effect    = "Allow"
      Principal = local.root
      Action    = ["kms:DescribeKey", "kms:GetKeyPolicy", "kms:GetKeyRotationStatus", "kms:ListGrants", "kms:ListKeyPolicies", "kms:ListResourceTags"]
      Resource  = "*"
    },
    {
      Sid       = "GrantsForServices"
      Effect    = "Allow"
      Principal = local.root
      Action    = ["kms:CreateGrant"]
      Resource  = "*"
      Condition = { StringEquals = { "kms:CallerAccount" = local.account }, Bool = { "kms:GrantIsForAWSResource" = "true" } }
    },
  ]

  through_services = { for domain, names in local.via : domain => [for sid in ["UseThroughServices"] : {
    Sid       = sid
    Effect    = "Allow"
    Principal = local.root
    Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*"]
    Resource  = "*"
    Condition = { StringEquals = { "kms:CallerAccount" = local.account, "kms:ViaService" = [for n in names : "${n}.${local.region}.amazonaws.com"] } }
  } if length(names) > 0] }

  named_roles = { for domain in keys(local.via) : domain => [for sid in ["NamedRoles"] : {
    Sid       = sid
    Effect    = "Allow"
    Principal = local.root
    Action    = ["kms:Encrypt", "kms:Decrypt", "kms:GenerateDataKey*"]
    Resource  = "*"
    Condition = { ArnEquals = { "aws:PrincipalArn" = sort(tolist(lookup(var.direct_use_role_arns, domain, toset([])))) } }
  } if length(lookup(var.direct_use_role_arns, domain, toset([]))) > 0] }

  services = {
    logs = [
      {
        Sid       = "LogGroups"
        Effect    = "Allow"
        Principal = { Service = "logs.${local.region}.amazonaws.com" }
        Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
        Resource  = "*"
        Condition = { ArnLike = { "kms:EncryptionContext:aws:logs:arn" = [
          "arn:aws:logs:${local.region}:${local.account}:log-group:/${var.scope.project}/${var.scope.environment}/*",
          "arn:aws:logs:${local.region}:${local.account}:log-group:/aws/*",
          "arn:aws:logs:${local.region}:${local.account}:log-group:aws-waf-logs-${local.prefix}-*",
        ] } }
      },
      {
        Sid       = "LogDeliveryToBuckets"
        Effect    = "Allow"
        Principal = { Service = "delivery.logs.amazonaws.com" }
        Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
        Resource  = "*"
        Condition = {
          StringEquals = { "aws:SourceAccount" = local.account }
          ArnLike      = { "aws:SourceArn" = ["arn:aws:logs:${local.region}:${local.account}:*", "arn:aws:logs:us-east-1:${local.account}:*"] }
        }
      },
      {
        Sid       = "ConfigDelivery"
        Effect    = "Allow"
        Principal = { Service = "config.amazonaws.com" }
        Action    = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource  = "*"
        Condition = { StringEquals = { "aws:SourceAccount" = local.account } }
      },
      {
        Sid       = "TrailDelivery"
        Effect    = "Allow"
        Principal = { Service = "cloudtrail.amazonaws.com" }
        Action    = ["kms:GenerateDataKey*", "kms:DescribeKey", "kms:Decrypt"]
        Resource  = "*"
        Condition = { StringEquals = { "aws:SourceArn" = local.trails } }
      },
    ]
    # The service-linked role has no KMS permission of its own, so it is a direct principal.
    # MWAA encrypts its queue and its own log groups with the one key of the environment.
    data = concat([for statement in [
      {
        Sid       = "VolumesOfScalingGroups"
        Effect    = "Allow"
        Principal = { AWS = sort(tolist(var.volume_service_role_arns)) }
        Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
        Resource  = "*"
      },
      {
        Sid       = "GrantsOfScalingGroups"
        Effect    = "Allow"
        Principal = { AWS = sort(tolist(var.volume_service_role_arns)) }
        Action    = ["kms:CreateGrant"]
        Resource  = "*"
        Condition = { Bool = { "kms:GrantIsForAWSResource" = "true" } }
      },
      ] : statement if length(var.volume_service_role_arns) > 0], [for names in [sort(tolist(var.workflow_environment_names))] : {
      Sid       = "WorkflowLogGroups"
      Effect    = "Allow"
      Principal = { Service = "logs.${local.region}.amazonaws.com" }
      Action    = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
      Resource  = "*"
      Condition = { ArnLike = { "kms:EncryptionContext:aws:logs:arn" = [for name in names : "arn:aws:logs:${local.region}:${local.account}:log-group:airflow-${name}-*"] } }
    } if length(names) > 0])
    ops = [
      {
        Sid       = "EventRules"
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = ["kms:Decrypt", "kms:GenerateDataKey*"]
        Resource  = "*"
      },
      {
        Sid       = "NotifyingServices"
        Effect    = "Allow"
        Principal = { Service = ["backup.amazonaws.com", "budgets.amazonaws.com", "cloudwatch.amazonaws.com", "costalerts.amazonaws.com", "sns.amazonaws.com"] }
        Action    = ["kms:Decrypt", "kms:GenerateDataKey*"]
        Resource  = "*"
        Condition = { StringEquals = { "aws:SourceAccount" = local.account } }
      },
    ]
    security    = []
    backup      = []
    eks-secrets = []
  }

  policies = { for domain in keys(local.via) : domain => jsonencode({
    Version   = "2012-10-17"
    Statement = concat(local.administration, local.through_services[domain], local.named_roles[domain], local.services[domain])
  }) }
}

resource "aws_kms_key" "this" {
  for_each                 = local.policies
  description              = "${local.prefix} ${each.key} domain"
  policy                   = each.value
  key_usage                = "ENCRYPT_DECRYPT"
  customer_master_key_spec = "SYMMETRIC_DEFAULT"
  enable_key_rotation      = true
  rotation_period_in_days  = 365
  deletion_window_in_days  = 30
  tags                     = { Name = "${local.prefix}-kms-${each.key}", service = "kms" }

  lifecycle {
    prevent_destroy = true
    precondition {
      condition     = length(each.value) <= 32768
      error_message = "A key policy holds at most 32,768 characters."
    }
  }
}

resource "aws_kms_alias" "this" {
  for_each      = aws_kms_key.this
  name          = "alias/${local.prefix}-kms-${each.key}"
  target_key_id = each.value.key_id
}
