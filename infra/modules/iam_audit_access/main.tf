# People access that the Developer and Operator profiles do not cover:
#   Auditor       configuration and findings of the account, never data or secrets
#   Investigator  logs and preserved evidence during an incident, one hour, no write
#   Responder     approves prepared operations of the threat response under the own user
#                 ID and steers the automation. It cannot touch a target by hand.
# The first two profiles cannot change a resource. The explicit denies hold against every
# later managed policy. MFA is enforced by IAM Identity Center for every sign-in (external
# setting, part of the instance attestation of the access root).

locals {
  no_write_no_secret = [
    {
      Sid    = "NoSecretOrData"
      Effect = "Deny"
      Action = [
        "dynamodb:BatchGetItem", "dynamodb:GetItem", "dynamodb:Query", "dynamodb:Scan", "ecr:GetAuthorizationToken", "kms:CreateGrant", "kms:Encrypt",
        "rds-data:*", "redshift-data:*", "secretsmanager:GetSecretValue", "ssm:GetParameter*", "ssm:StartSession", "sts:AssumeRole",
      ]
      Resource = "*"
    },
  ]
  auditor = concat(local.no_write_no_secret, [
    { Sid = "NoObjectContent", Effect = "Deny", Action = ["kms:Decrypt", "logs:GetLogEvents", "logs:StartQuery", "s3:GetObject*"], Resource = "*" },
  ])
  investigator = concat(local.no_write_no_secret, [
    {
      Sid    = "ReadAuditAndSecurityLogs"
      Effect = "Allow"
      Action = [
        "cloudtrail:DescribeTrails", "cloudtrail:GetTrailStatus", "cloudtrail:LookupEvents", "cloudwatch:DescribeAlarms", "cloudwatch:GetMetricData",
        "ec2:Describe*", "guardduty:Get*", "guardduty:List*", "iam:Get*", "iam:List*", "logs:Describe*", "logs:FilterLogEvents", "logs:GetLogEvents",
        "logs:GetQueryResults", "logs:StartQuery", "logs:StopQuery", "securityhub:Get*", "securityhub:List*",
      ]
      Resource  = "*"
      Condition = { StringEquals = { "aws:RequestedRegion" = [var.target_region, "us-east-1"] } }
    },
    {
      Sid      = "ReadPreservedEvidence"
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:GetObjectAttributes", "s3:GetObjectVersion", "s3:ListBucket"]
      Resource = flatten([for b in sort(tolist(var.evidence_bucket_arns)) : [b, "${b}/*"]])
    },
    {
      Sid       = "DecryptThroughStorageOnly"
      Effect    = "Allow"
      Action    = ["kms:Decrypt"]
      Resource  = sort(tolist(var.evidence_key_arns))
      Condition = { StringLike = { "kms:ViaService" = ["s3.${var.target_region}.amazonaws.com", "logs.${var.target_region}.amazonaws.com"] } }
    },
  ])
}

# One way to the private endpoints: port forwarding through the access host, without a shell.
# The session ends with the sign-in, and nobody can resume or end the session of another person.
resource "aws_ssoadmin_permission_set" "host_access" {
  for_each         = var.host_access == null ? {} : { this = var.host_access }
  name             = "Portfolio-Host-Access"
  description      = "Port forwarding through the developer access host. No shell, no other host, no change."
  instance_arn     = var.instance_arn
  session_duration = "PT1H"
  tags             = { Name = "${var.name_prefix}-host-access", project = var.project_tag }
}

resource "aws_ssoadmin_permission_set_inline_policy" "host_access" {
  for_each           = aws_ssoadmin_permission_set.host_access
  instance_arn       = var.instance_arn
  permission_set_arn = each.value.arn
  inline_policy = jsonencode({ Version = "2012-10-17", Statement = [
    {
      Sid       = "OneTaggedHost"
      Effect    = "Allow"
      Action    = ["ssm:StartSession"]
      Resource  = ["arn:aws:ec2:${var.target_region}:${var.host_access.account_id}:instance/*"]
      Condition = { StringEquals = { "ssm:resourceTag/project" = var.project_tag, "ssm:resourceTag/Name" = var.host_access.host_name }, BoolIfExists = { "ssm:SessionDocumentAccessCheck" = "true" } }
    },
    {
      Sid      = "PortForwardingOnly"
      Effect   = "Allow"
      Action   = ["ssm:StartSession"]
      Resource = ["arn:aws:ssm:${var.target_region}::document/AWS-StartPortForwardingSessionToRemoteHost"]
    },
    {
      Sid       = "OwnSessions"
      Effect    = "Allow"
      Action    = ["ssm:ResumeSession", "ssm:TerminateSession", "ssmmessages:OpenDataChannel"]
      Resource  = ["arn:aws:ssm:${var.target_region}:${var.host_access.account_id}:session/*"]
      Condition = { StringEquals = { "ssm:resourceTag/aws:ssmmessages:session-id" = "$${aws:userid}" } }
    },
    {
      Sid       = "FindTheHost"
      Effect    = "Allow"
      Action    = ["ec2:DescribeInstances", "ssm:DescribeInstanceInformation", "ssm:DescribeSessions"]
      Resource  = ["*"]
      Condition = { StringEquals = { "aws:RequestedRegion" = var.target_region } }
    },
  ] })
}

# The leading key of an approval is the user ID of the session (role ID:session name), so
# that nobody can approve in the name of another person.
resource "aws_ssoadmin_permission_set" "responder" {
  for_each         = var.response == null ? {} : { this = var.response }
  name             = "Portfolio-Responder"
  description      = "Approves and releases prepared containment operations. No direct change of a target."
  instance_arn     = var.instance_arn
  session_duration = "PT1H"
  tags             = { Name = "${var.name_prefix}-responder", project = var.project_tag }
}

resource "aws_ssoadmin_permission_set_inline_policy" "responder" {
  for_each           = aws_ssoadmin_permission_set.responder
  instance_arn       = var.instance_arn
  permission_set_arn = each.value.arn
  inline_policy = jsonencode({ Version = "2012-10-17", Statement = jsondecode(templatefile(
    "${path.module}/policies/responder.json.tftpl", merge(var.response, {
      region = var.target_region
      # The workflow and its executions. Without a workflow the statement names one that does not exist.
      operation_workflows = flatten([for arn in [coalesce(var.response.operation_workflow_arn, "arn:aws:states:${var.target_region}:000000000000:stateMachine:none")] : [arn, "${replace(arn, ":stateMachine:", ":execution:")}:*"]])
    })
  )) })
}

resource "aws_ssoadmin_permission_set" "auditor" {
  name             = "Portfolio-Auditor"
  description      = "Account configuration and findings, read only. No object content, log content or secret value."
  instance_arn     = var.instance_arn
  session_duration = "PT4H"
  tags             = { Name = "${var.name_prefix}-auditor", project = var.project_tag }
}

resource "aws_ssoadmin_managed_policy_attachment" "auditor" {
  instance_arn       = var.instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.auditor.arn
  managed_policy_arn = "arn:aws:iam::aws:policy/SecurityAudit"

  # The denies must exist before the broad read policy is attached.
  depends_on = [aws_ssoadmin_permission_set_inline_policy.auditor]
}

resource "aws_ssoadmin_permission_set_inline_policy" "auditor" {
  instance_arn       = var.instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.auditor.arn
  inline_policy      = jsonencode({ Version = "2012-10-17", Statement = local.auditor })
}

resource "aws_ssoadmin_permission_set" "investigator" {
  name             = "Portfolio-Investigator"
  description      = "Logs and preserved evidence during an incident. No change, no secret value, no workload data."
  instance_arn     = var.instance_arn
  session_duration = "PT1H"
  tags             = { Name = "${var.name_prefix}-investigator", project = var.project_tag }
}

resource "aws_ssoadmin_permission_set_inline_policy" "investigator" {
  instance_arn       = var.instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.investigator.arn
  inline_policy      = jsonencode({ Version = "2012-10-17", Statement = local.investigator })
}
