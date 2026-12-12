# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000. Counting and CI registration: docs/preimplementation/ci-change-candidates.
mock_provider "aws" {
  override_data {
    target = data.aws_partition.current
    values = { partition = "aws" }
  }
}

variables {
  expected_scope = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix    = "test-dev"
  cluster_name   = "test-dev-eks"
  node_role_arn  = "arn:aws:iam::000000000000:role/test-dev-role-eks-node"
}

run "default_controller_identity" {
  command = plan

  assert {
    condition     = aws_iam_role.controller.name == "test-dev-role-karpenter" && aws_sqs_queue.interruption.name == "test-dev-sqs-karpenter"
    error_message = "Role and queue names must follow <prefix>-<type>-karpenter."
  }
  assert {
    condition     = length(aws_iam_policy.controller) == 5 && !contains(keys(aws_iam_policy.controller), "zonal-shift")
    error_message = "Zonal shift policy must be absent by default; five controller policies are expected."
  }
  assert {
    condition     = length(aws_cloudwatch_event_rule.interruption) == 5
    error_message = "All five documented interruption rules are required."
  }
  assert {
    condition     = aws_sqs_queue.interruption.message_retention_seconds == 300 && aws_sqs_queue.interruption.sqs_managed_sse_enabled == true
    error_message = "Interruption queue must keep the documented retention and managed SSE."
  }
  assert {
    condition     = aws_eks_pod_identity_association.controller.namespace == "kube-system" && aws_eks_pod_identity_association.controller.service_account == "karpenter"
    error_message = "Pod Identity must bind kube-system/karpenter."
  }
  assert {
    condition     = jsondecode(aws_iam_role.controller.assume_role_policy).Statement[0].Principal.Service == "pods.eks.amazonaws.com"
    error_message = "Controller trust must be the EKS Pod Identity service principal only."
  }
}

run "zonal_shift_adds_one_policy" {
  command = plan
  variables {
    enable_zonal_shift = true
  }
  assert {
    condition     = length(aws_iam_policy.controller) == 6 && contains(keys(aws_iam_policy.controller), "zonal-shift")
    error_message = "enable_zonal_shift must add exactly the zonal-shift policy."
  }
}

run "rejects_foreign_node_role" {
  command = plan
  variables {
    node_role_arn = "arn:aws:iam::111111111111:role/other"
  }
  expect_failures = [var.node_role_arn]
}

run "rejects_unexpected_region" {
  command = plan
  variables {
    expected_scope = { environment = "dev", partition = "aws", region = "us-east-1", account_id = "000000000000" }
  }
  expect_failures = [var.expected_scope]
}

run "customer_managed_queue_key" {
  command = plan
  # The controller policy embeds the queue ARN; give it a plan-time value.
  override_resource {
    target          = aws_sqs_queue.interruption
    override_during = plan
    values = {
      arn = "arn:aws:sqs:ca-central-1:000000000000:test-dev-sqs-karpenter"
    }
  }
  variables {
    queue_kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005"
  }
  assert {
    condition     = aws_sqs_queue.interruption.kms_master_key_id == "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005"
    error_message = "The customer managed key must encrypt the queue."
  }
  assert {
    condition     = length(jsondecode(aws_iam_policy.controller["interruption"].policy).Statement) == 2
    error_message = "The controller needs kms:Decrypt through SQS for the encrypted queue."
  }
}

run "rejects_foreign_queue_key" {
  command = plan
  variables {
    queue_kms_key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005"
  }
  expect_failures = [var.queue_kms_key_arn]
}
