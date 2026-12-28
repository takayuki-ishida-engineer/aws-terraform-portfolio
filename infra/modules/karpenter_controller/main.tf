# Pre-implementation (local branch asset): Karpenter controller AWS prerequisites,
# translated from the official Karpenter v1.15.4 CloudFormation template
# (karpenter-provider-aws website/content/en/preview/getting-started/
# getting-started-with-karpenter/cloudformation.yaml, tag v1.15.4):
# six controller policies, the interruption queue with its policy and the five
# EventBridge rules. Identity follows the managed-node-group guide: EKS Pod Identity
# for service account kube-system/karpenter.
#
# Difference from the template: the node role is the existing EKS node role
# (eks_platform role_arns.nodes), so no KarpenterNodeRole is created here.

data "aws_partition" "current" {}

locals {
  partition = data.aws_partition.current.partition
  region    = var.expected_scope.region
  account   = var.expected_scope.account_id
  cluster   = var.cluster_name
  ec2_arn   = "arn:${local.partition}:ec2:${local.region}"
  names = {
    role  = "${var.name_prefix}-role-karpenter"
    queue = "${var.name_prefix}-sqs-karpenter"
  }
  owned_tag = "aws:RequestTag/kubernetes.io/cluster/${local.cluster}"

  # Without a prepared profile the controller creates one per EC2NodeClass and needs the IAM
  # endpoint. With a prepared profile (EC2NodeClass spec.instanceProfile) it never writes IAM.
  profile_writes = [
    {
      Sid      = "AllowScopedInstanceProfileCreationActions"
      Effect   = "Allow"
      Action   = "iam:CreateInstanceProfile"
      Resource = "arn:${local.partition}:iam::${local.account}:instance-profile/*"
      Condition = {
        StringEquals = { (local.owned_tag) = "owned", "aws:RequestTag/eks:eks-cluster-name" = local.cluster, "aws:RequestTag/topology.kubernetes.io/region" = local.region }
        StringLike   = { "aws:RequestTag/karpenter.k8s.aws/ec2nodeclass" = "*" }
      }
    },
    {
      Sid      = "AllowScopedInstanceProfileTagActions"
      Effect   = "Allow"
      Action   = "iam:TagInstanceProfile"
      Resource = "arn:${local.partition}:iam::${local.account}:instance-profile/*"
      Condition = {
        StringEquals = {
          "aws:ResourceTag/kubernetes.io/cluster/${local.cluster}" = "owned"
          "aws:ResourceTag/topology.kubernetes.io/region"          = local.region
          (local.owned_tag)                                        = "owned"
          "aws:RequestTag/eks:eks-cluster-name"                    = local.cluster
          "aws:RequestTag/topology.kubernetes.io/region"           = local.region
        }
        StringLike = { "aws:ResourceTag/karpenter.k8s.aws/ec2nodeclass" = "*", "aws:RequestTag/karpenter.k8s.aws/ec2nodeclass" = "*" }
      }
    },
    {
      Sid      = "AllowScopedInstanceProfileActions"
      Effect   = "Allow"
      Action   = ["iam:AddRoleToInstanceProfile", "iam:RemoveRoleFromInstanceProfile", "iam:DeleteInstanceProfile"]
      Resource = "arn:${local.partition}:iam::${local.account}:instance-profile/*"
      Condition = {
        StringEquals = { "aws:ResourceTag/kubernetes.io/cluster/${local.cluster}" = "owned", "aws:ResourceTag/topology.kubernetes.io/region" = local.region }
        StringLike   = { "aws:ResourceTag/karpenter.k8s.aws/ec2nodeclass" = "*" }
      }
    },
  ]

  policies = {
    node-lifecycle = {
      Version = "2012-10-17"
      Statement = [
        {
          Sid      = "AllowScopedEC2InstanceAccessActions"
          Effect   = "Allow"
          Action   = ["ec2:RunInstances", "ec2:CreateFleet"]
          Resource = concat([for t in ["image", "snapshot"] : "${local.ec2_arn}::${t}/*"], [for t in ["security-group", "subnet", "capacity-reservation", "placement-group"] : "${local.ec2_arn}:*:${t}/*"])
        },
        {
          Sid      = "AllowScopedEC2LaunchTemplateAccessActions"
          Effect   = "Allow"
          Action   = ["ec2:RunInstances", "ec2:CreateFleet"]
          Resource = "${local.ec2_arn}:*:launch-template/*"
          Condition = {
            StringEquals = { "aws:ResourceTag/kubernetes.io/cluster/${local.cluster}" = "owned" }
            StringLike   = { "aws:ResourceTag/karpenter.sh/nodepool" = "*" }
          }
        },
        {
          Sid      = "AllowScopedEC2InstanceActionsWithTags"
          Effect   = "Allow"
          Action   = ["ec2:RunInstances", "ec2:CreateFleet", "ec2:CreateLaunchTemplate"]
          Resource = [for t in ["fleet", "instance", "volume", "network-interface", "launch-template", "spot-instances-request"] : "${local.ec2_arn}:*:${t}/*"]
          Condition = {
            StringEquals = { (local.owned_tag) = "owned", "aws:RequestTag/eks:eks-cluster-name" = local.cluster }
            StringLike   = { "aws:RequestTag/karpenter.sh/nodepool" = "*" }
          }
        },
        {
          Sid      = "AllowScopedResourceCreationTagging"
          Effect   = "Allow"
          Action   = "ec2:CreateTags"
          Resource = [for t in ["fleet", "instance", "volume", "network-interface", "launch-template", "spot-instances-request"] : "${local.ec2_arn}:*:${t}/*"]
          Condition = {
            StringEquals = { (local.owned_tag) = "owned", "aws:RequestTag/eks:eks-cluster-name" = local.cluster, "ec2:CreateAction" = ["RunInstances", "CreateFleet", "CreateLaunchTemplate"] }
            StringLike   = { "aws:RequestTag/karpenter.sh/nodepool" = "*" }
          }
        },
        {
          Sid      = "AllowScopedResourceTagging"
          Effect   = "Allow"
          Action   = "ec2:CreateTags"
          Resource = "${local.ec2_arn}:*:instance/*"
          Condition = {
            StringEquals                = { "aws:ResourceTag/kubernetes.io/cluster/${local.cluster}" = "owned" }
            StringLike                  = { "aws:ResourceTag/karpenter.sh/nodepool" = "*" }
            StringEqualsIfExists        = { "aws:RequestTag/eks:eks-cluster-name" = local.cluster }
            "ForAllValues:StringEquals" = { "aws:TagKeys" = ["eks:eks-cluster-name", "karpenter.sh/nodeclaim", "Name"] }
          }
        },
        {
          Sid      = "AllowScopedDeletion"
          Effect   = "Allow"
          Action   = ["ec2:TerminateInstances", "ec2:RebootInstances", "ec2:DeleteLaunchTemplate"]
          Resource = ["${local.ec2_arn}:*:instance/*", "${local.ec2_arn}:*:launch-template/*"]
          Condition = {
            StringEquals = { "aws:ResourceTag/kubernetes.io/cluster/${local.cluster}" = "owned" }
            StringLike   = { "aws:ResourceTag/karpenter.sh/nodepool" = "*" }
          }
        },
      ]
    }
    iam-integration = {
      Version = "2012-10-17"
      Statement = concat([
        {
          Sid       = "AllowPassingInstanceRole"
          Effect    = "Allow"
          Action    = "iam:PassRole"
          Resource  = var.node_role_arn
          Condition = { StringEquals = { "iam:PassedToService" = ["ec2.amazonaws.com", "ec2.amazonaws.com.cn"] } }
        },
      ], [for statement in local.profile_writes : statement if var.node_instance_profile_name == null])
    }
    eks-integration = {
      Version = "2012-10-17"
      Statement = [{
        Sid      = "AllowAPIServerEndpointDiscovery"
        Effect   = "Allow"
        Action   = "eks:DescribeCluster"
        Resource = "arn:${local.partition}:eks:${local.region}:${local.account}:cluster/${local.cluster}"
      }]
    }
    interruption = {
      Version   = "2012-10-17"
      Statement = local.interruption_statements
    }
    resource-discovery = {
      Version = "2012-10-17"
      Statement = [
        {
          Sid    = "AllowRegionalReadActions"
          Effect = "Allow"
          Action = ["ec2:DescribeCapacityReservations", "ec2:DescribeImages", "ec2:DescribeInstances", "ec2:DescribeInstanceStatus", "ec2:DescribeInstanceTypeOfferings", "ec2:DescribeInstanceTypes",
          "ec2:DescribeLaunchTemplates", "ec2:DescribePlacementGroups", "ec2:DescribeSecurityGroups", "ec2:DescribeSpotPriceHistory", "ec2:DescribeSubnets"]
          Resource  = "*"
          Condition = { StringEquals = { "aws:RequestedRegion" = local.region } }
        },
        { Sid = "AllowSSMReadActions", Effect = "Allow", Action = "ssm:GetParameter", Resource = "arn:${local.partition}:ssm:${local.region}::parameter/aws/service/*" },
        { Sid = "AllowPricingReadActions", Effect = "Allow", Action = "pricing:GetProducts", Resource = "*" },
        { Sid = "AllowUnscopedInstanceProfileListAction", Effect = "Allow", Action = "iam:ListInstanceProfiles", Resource = "*" },
        { Sid = "AllowInstanceProfileReadActions", Effect = "Allow", Action = "iam:GetInstanceProfile", Resource = "arn:${local.partition}:iam::${local.account}:instance-profile/*" },
      ]
    }
  }

  zonal_shift_policy = {
    Version = "2012-10-17"
    Statement = [{
      Sid       = "AllowZonalShiftStatusReadOnly"
      Effect    = "Allow"
      Action    = "arc-zonal-shift:GetManagedResource"
      Resource  = "*"
      Condition = { StringEquals = { "arc-zonal-shift:ResourceIdentifier" = "arn:${local.partition}:eks:${local.region}:${local.account}:cluster/${local.cluster}" } }
    }]
  }

  all_policies = merge(local.policies, var.enable_zonal_shift ? { zonal-shift = local.zonal_shift_policy } : {})

  interruption_rules = {
    scheduled-change      = { source = "aws.health", detail_type = "AWS Health Event" }
    spot-interruption     = { source = "aws.ec2", detail_type = "EC2 Spot Instance Interruption Warning" }
    rebalance             = { source = "aws.ec2", detail_type = "EC2 Instance Rebalance Recommendation" }
    instance-state-change = { source = "aws.ec2", detail_type = "EC2 Instance State-change Notification" }
    capacity-reservation  = { source = "aws.ec2", detail_type = "EC2 Capacity Reservation Instance Interruption Warning" }
  }
}

resource "aws_iam_instance_profile" "node" {
  for_each = var.node_instance_profile_name == null ? toset([]) : toset([var.node_instance_profile_name])
  name     = each.value
  role     = element(split("/", var.node_role_arn), length(split("/", var.node_role_arn)) - 1)
  tags     = merge(var.tags, { Name = each.value, service = "profile" })
}

resource "aws_sqs_queue" "interruption" {
  name                      = local.names.queue
  message_retention_seconds = 300
  # SQS-managed SSE by default; a customer managed key replaces it. That key's policy
  # must allow events.amazonaws.com kms:GenerateDataKey and kms:Decrypt so EventBridge
  # can deliver interruption events (key policy owned by the KMS root, not here).
  sqs_managed_sse_enabled           = var.queue_kms_key_arn == null ? true : null
  kms_master_key_id                 = var.queue_kms_key_arn
  kms_data_key_reuse_period_seconds = var.queue_kms_key_arn == null ? null : 300
  tags                              = merge(var.tags, { Name = local.names.queue, service = "sqs" })
}

resource "aws_sqs_queue_policy" "interruption" {
  queue_url = aws_sqs_queue.interruption.id
  policy = jsonencode({
    Version = "2012-10-17"
    Id      = "EC2InterruptionPolicy"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.interruption.arn
        Condition = { ArnEquals = { "aws:SourceArn" = sort([for r in aws_cloudwatch_event_rule.interruption : r.arn]) } }
      },
      {
        Sid       = "DenyHTTP"
        Effect    = "Deny"
        Action    = "sqs:*"
        Resource  = aws_sqs_queue.interruption.arn
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
        Principal = "*"
      },
    ]
  })
}

resource "aws_cloudwatch_event_rule" "interruption" {
  for_each      = local.interruption_rules
  name          = "${var.name_prefix}-rule-karpenter-${each.key}"
  event_pattern = jsonencode({ source = [each.value.source], "detail-type" = [each.value.detail_type] })
  tags          = merge(var.tags, { Name = "${var.name_prefix}-rule-karpenter-${each.key}", service = "rule" })
}

resource "aws_cloudwatch_event_target" "interruption" {
  for_each   = local.interruption_rules
  rule       = aws_cloudwatch_event_rule.interruption[each.key].name
  target_id  = "KarpenterInterruptionQueueTarget"
  depends_on = [aws_sqs_queue_policy.interruption]
  arn        = aws_sqs_queue.interruption.arn
}

resource "aws_iam_role" "controller" {
  name = local.names.role
  # Documented EKS Pod Identity trust; the association below binds it to
  # kube-system/karpenter in this cluster only.
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "pods.eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
      Condition = {
        StringEquals = {
          "aws:SourceAccount"                         = local.account
          "aws:RequestTag/kubernetes-namespace"       = var.namespace
          "aws:RequestTag/kubernetes-service-account" = var.service_account
          "aws:RequestTag/eks-cluster-arn"            = "arn:${local.partition}:eks:${local.region}:${local.account}:cluster/${local.cluster}"
        }
        ArnEquals = { "aws:SourceArn" = "arn:${local.partition}:eks:${local.region}:${local.account}:cluster/${local.cluster}" }
      }
    }]
  })
  tags = merge(var.tags, { Name = local.names.role, service = "role" })
}

resource "aws_iam_policy" "controller" {
  for_each = local.all_policies
  name     = "${var.name_prefix}-policy-karpenter-${each.key}"
  policy   = jsonencode(each.value)
  tags     = merge(var.tags, { Name = "${var.name_prefix}-policy-karpenter-${each.key}", service = "policy" })
}

resource "aws_iam_role_policy_attachment" "controller" {
  for_each   = local.all_policies
  role       = aws_iam_role.controller.name
  policy_arn = aws_iam_policy.controller[each.key].arn
}

resource "aws_eks_pod_identity_association" "controller" {
  disable_session_tags = false
  cluster_name         = local.cluster
  namespace            = var.namespace
  service_account      = var.service_account
  role_arn             = aws_iam_role.controller.arn
  tags                 = merge(var.tags, { Name = "${local.cluster}-pod-identity-karpenter", service = "eks" })
  depends_on           = [aws_iam_role_policy_attachment.controller]
}

locals {
  interruption_statements = concat(
    [{
      Sid      = "AllowInterruptionQueueActions"
      Effect   = "Allow"
      Action   = ["sqs:DeleteMessage", "sqs:GetQueueUrl", "sqs:ReceiveMessage"]
      Resource = aws_sqs_queue.interruption.arn
    }],
    var.queue_kms_key_arn == null ? [] : [{
      Sid       = "AllowInterruptionQueueDecrypt"
      Effect    = "Allow"
      Action    = "kms:Decrypt"
      Resource  = var.queue_kms_key_arn
      Condition = { StringEquals = { "kms:ViaService" = "sqs.${local.region}.amazonaws.com" } }
    }]
  )
}
