# Pre-implementation native test (mock provider only, synthetic account
# 000000000000). No real AWS call. Counting and CI registration:
# docs/preimplementation/ci-change-candidates.md.
mock_provider "aws" {}

variables {
  expected_scope                   = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix                      = "test-dev"
  cluster_name                     = "test-dev-eks"
  pod_identity_agent_addon_version = "v1.3.10-eksbuild.2"
}

run "agent_only_by_default" {
  command = plan

  assert {
    condition     = aws_eks_addon.pod_identity_agent.addon_name == "eks-pod-identity-agent" && aws_eks_addon.pod_identity_agent.resolve_conflicts_on_create == "NONE" && aws_eks_addon.pod_identity_agent.preserve == false
    error_message = "The agent add-on must not overwrite an existing installation and must not be preserved on delete."
  }
  assert {
    condition     = length(aws_eks_addon.ebs_csi) == 0 && length(aws_iam_role.ebs_csi) == 0 && length(aws_iam_role_policy.ebs_csi_kms) == 0
    error_message = "EBS CSI resources must be absent when ebs_csi_driver is null."
  }
  assert {
    condition     = output.ebs_csi_driver == null
    error_message = "The EBS CSI output must be null by default."
  }
}

run "ebs_csi_with_customer_managed_key" {
  command = plan

  variables {
    ebs_csi_driver = {
      addon_version = "v1.50.1-eksbuild.1"
      kms_key_arn   = "arn:aws:kms:ca-central-1:000000000000:key/11111111-2222-3333-4444-555555555555"
    }
  }

  assert {
    condition     = aws_iam_role.ebs_csi[0].name == "test-dev-role-ebs-csi" && one(aws_eks_addon.ebs_csi[0].pod_identity_association).service_account == "ebs-csi-controller-sa"
    error_message = "The EBS CSI controller must use its Pod Identity role and service account."
  }
  assert {
    condition     = jsondecode(aws_iam_role.ebs_csi[0].assume_role_policy).Statement[0].Principal.Service == "pods.eks.amazonaws.com" && jsondecode(aws_iam_role.ebs_csi[0].assume_role_policy).Statement[0].Condition.StringEquals["aws:SourceAccount"] == "000000000000" && jsondecode(aws_iam_role.ebs_csi[0].assume_role_policy).Statement[0].Condition.ArnEquals["aws:SourceArn"] == "arn:aws:eks:ca-central-1:000000000000:cluster/test-dev-eks"
    error_message = "The trust must be the Pod Identity service, scoped to this account and cluster."
  }
  assert {
    condition     = aws_iam_role_policy_attachment.ebs_csi[0].policy_arn == "arn:aws:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicyV2"
    error_message = "The AWS managed EBS CSI policy V2 must be attached."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.ebs_csi_kms[0].policy).Statement[0].Condition.Bool["kms:GrantIsForAWSResource"] == "true" && jsondecode(aws_iam_role_policy.ebs_csi_kms[0].policy).Statement[1].Condition.StringEquals["kms:ViaService"] == "ec2.ca-central-1.amazonaws.com"
    error_message = "KMS grants must be limited to AWS resources and key use to EC2 in the Region."
  }
  assert {
    condition     = alltrue([for s in jsondecode(aws_iam_role_policy.ebs_csi_kms[0].policy).Statement : s.Resource == "arn:aws:kms:ca-central-1:000000000000:key/11111111-2222-3333-4444-555555555555"])
    error_message = "KMS statements must name the exact key."
  }
}

run "ebs_csi_without_customer_key" {
  command = plan

  variables {
    ebs_csi_driver = { addon_version = "v1.50.1-eksbuild.1" }
  }

  assert {
    condition     = length(aws_eks_addon.ebs_csi) == 1 && length(aws_iam_role_policy.ebs_csi_kms) == 0
    error_message = "Without a customer managed key no KMS policy is created."
  }
}

run "rejects_unverified_version" {
  command = plan

  variables {
    pod_identity_agent_addon_version = "latest"
  }

  expect_failures = [var.pod_identity_agent_addon_version]
}

run "rejects_foreign_kms_key" {
  command = plan

  variables {
    ebs_csi_driver = {
      addon_version = "v1.50.1-eksbuild.1"
      kms_key_arn   = "arn:aws:kms:ca-central-1:111111111111:key/11111111-2222-3333-4444-555555555555"
    }
  }

  expect_failures = [var.ebs_csi_driver]
}

run "snapshot_controller_with_ebs_csi" {
  command = plan
  variables {
    ebs_csi_driver      = { addon_version = "v1.50.0-eksbuild.1" }
    snapshot_controller = { addon_version = "v8.3.0-eksbuild.1" }
  }
  assert {
    condition     = aws_eks_addon.snapshot_controller[0].addon_name == "snapshot-controller" && aws_eks_addon.snapshot_controller[0].resolve_conflicts_on_create == "NONE"
    error_message = "The snapshot controller add-on follows the same conflict rules."
  }
}

run "rejects_snapshot_controller_without_ebs_csi" {
  command = plan
  variables {
    snapshot_controller = { addon_version = "v8.3.0-eksbuild.1" }
  }
  expect_failures = [var.snapshot_controller]
}
