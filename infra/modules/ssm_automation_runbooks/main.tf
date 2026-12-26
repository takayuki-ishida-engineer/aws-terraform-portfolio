# SSM Automation runbooks (design page 1, Operations & Recovery: "SSM Automation /
# Maintenance Windows"; IAM / approval gated). Each runbook can change only the
# resources named in its input; an optional aws:approve step gates every change.

locals {
  account_id = var.expected_scope.account_id
  region     = var.expected_scope.region
  partition  = var.expected_scope.partition
  role_name  = "${var.name_prefix}-role-ssm-automation"
  role_arn   = "arn:${local.partition}:iam::${local.account_id}:role/${local.role_name}"

  # Steps are JSON-encoded one by one and joined, so documents with and without the
  # approval step never need a common Terraform type for heterogeneous step objects.
  approve_step = var.approval == null ? [] : [jsonencode({
    name   = "approve"
    action = "aws:approve"
    inputs = {
      NotificationArn      = var.approval.topic_arn
      Approvers            = sort(tolist(var.approval.approver_arns))
      MinRequiredApprovals = var.approval.minimum_approvals
      Message              = "Approve {{ automation:EXECUTION_ID }} in ${var.name_prefix}"
    }
    timeoutSeconds = var.prepared_mode ? 900 : 3600
    onFailure      = "Abort"
  })]

  asg_header = var.asg_refresh == null ? null : jsonencode({
    schemaVersion = "0.3"
    description   = "Rolling instance refresh of an allowed Auto Scaling group (keeps min healthy percentage, requests rollback only with a pinned desired configuration)."
    assumeRole    = local.role_arn
    parameters = {
      AutoScalingGroupName = {
        type          = "String"
        allowedValues = sort(tolist(var.asg_refresh.asg_names))
      }
    }
  })

  asg_steps = var.asg_refresh == null ? [] : [
    jsonencode({
      name   = "startRefresh"
      action = "aws:executeAwsApi"
      inputs = merge({
        Service              = "autoscaling"
        Api                  = "StartInstanceRefresh"
        AutoScalingGroupName = "{{ AutoScalingGroupName }}"
        Strategy             = "Rolling"
        Preferences = {
          MinHealthyPercentage = var.asg_refresh.min_healthy_percentage
          InstanceWarmup       = var.asg_refresh.instance_warmup
          AutoRollback         = var.asg_refresh.desired_launch_template != null
        }
        }, var.asg_refresh.desired_launch_template == null ? {} : {
        DesiredConfiguration = {
          LaunchTemplate = {
            LaunchTemplateId = var.asg_refresh.desired_launch_template.id
            Version          = tostring(var.asg_refresh.desired_launch_template.desired_version)
          }
        }
      })
      outputs = [{ Name = "RefreshId", Selector = "$.InstanceRefreshId", Type = "String" }]
    }),
    jsonencode({
      name           = "waitRefresh"
      action         = "aws:waitForAwsResourceProperty"
      timeoutSeconds = 7200
      inputs = {
        Service              = "autoscaling"
        Api                  = "DescribeInstanceRefreshes"
        AutoScalingGroupName = "{{ AutoScalingGroupName }}"
        InstanceRefreshIds   = ["{{ startRefresh.RefreshId }}"]
        PropertySelector     = "$.InstanceRefreshes[0].Status"
        DesiredValues        = ["Successful"]
      }
    }),
  ]

  db_cluster = try(var.db_snapshot.kind, "instance") == "cluster"
  db_api = {
    create     = local.db_cluster ? "CreateDBClusterSnapshot" : "CreateDBSnapshot"
    describe   = local.db_cluster ? "DescribeDBClusterSnapshots" : "DescribeDBSnapshots"
    id_param   = local.db_cluster ? "DBClusterIdentifier" : "DBInstanceIdentifier"
    snap_param = local.db_cluster ? "DBClusterSnapshotIdentifier" : "DBSnapshotIdentifier"
    selector   = local.db_cluster ? "$.DBClusterSnapshots[0].Status" : "$.DBSnapshots[0].Status"
  }
  # The name of a cluster snapshot has at most 63 characters, and the execution ID takes 36 of them.
  db_snapshot_mark = local.db_cluster ? "pc" : "pre-change"
  db_snapshot_id   = "{{ Identifier }}-${local.db_snapshot_mark}-{{ automation:EXECUTION_ID }}"

  db_header = var.db_snapshot == null ? null : jsonencode({
    schemaVersion = "0.3"
    description   = "Manual snapshot of an allowed database before a change. Manual snapshot retention is owned by the operator; AWS Backup owns scheduled recovery points."
    assumeRole    = local.role_arn
    parameters = {
      Identifier = {
        type          = "String"
        allowedValues = sort(tolist(var.db_snapshot.identifiers))
      }
    }
  })

  db_steps = var.db_snapshot == null ? [] : [
    jsonencode({
      name   = "createSnapshot"
      action = "aws:executeAwsApi"
      inputs = {
        Service                   = "rds"
        Api                       = local.db_api.create
        (local.db_api.id_param)   = "{{ Identifier }}"
        (local.db_api.snap_param) = local.db_snapshot_id
        Tags                      = [{ Key = "managed", Value = "ssm-automation" }]
      }
    }),
    jsonencode({
      name           = "waitSnapshot"
      action         = "aws:waitForAwsResourceProperty"
      timeoutSeconds = 7200
      inputs = {
        Service                   = "rds"
        Api                       = local.db_api.describe
        (local.db_api.snap_param) = local.db_snapshot_id
        PropertySelector          = local.db_api.selector
        DesiredValues             = ["available"]
      }
    }),
  ]

  # Document JSON: the header object with mainSteps appended (the header is never empty).
  contents = {
    asg-refresh = local.asg_header == null ? null : format("%s,\"mainSteps\":[%s]}", trimsuffix(local.asg_header, "}"), join(",", concat(local.approve_step, local.asg_steps)))
    db-snapshot = local.db_header == null ? null : format("%s,\"mainSteps\":[%s]}", trimsuffix(local.db_header, "}"), join(",", concat(local.approve_step, local.db_steps)))
  }
  documents = { for k, c in local.contents : k => c if c != null }
}

resource "aws_ssm_document" "this" {
  for_each        = local.documents
  name            = "${var.name_prefix}-ssm-${each.key}"
  document_type   = "Automation"
  document_format = "JSON"
  content         = each.value

  tags = {
    Name    = "${var.name_prefix}-ssm-${each.key}"
    service = "ssm"
  }
}

data "aws_iam_policy_document" "trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ssm.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
    condition {
      test     = "ArnLike"
      variable = "aws:SourceArn"
      values   = ["arn:${local.partition}:ssm:${local.region}:${local.account_id}:automation-execution/*"]
    }
  }
}

data "aws_iam_policy_document" "permissions" {
  dynamic "statement" {
    for_each = var.asg_refresh == null ? [] : [1]
    content {
      sid       = "RefreshAllowedGroups"
      actions   = ["autoscaling:StartInstanceRefresh"]
      resources = var.prepared_mode ? [var.asg_refresh.asg_arn] : [for n in sort(tolist(var.asg_refresh.asg_names)) : "arn:${local.partition}:autoscaling:${local.region}:${local.account_id}:autoScalingGroup:*:autoScalingGroupName/${n}"]
    }
  }

  # Describe APIs do not support resource-level permissions.
  dynamic "statement" {
    for_each = var.asg_refresh == null ? [] : [1]
    content {
      sid       = "DescribeRefresh"
      actions   = ["autoscaling:DescribeInstanceRefreshes"]
      resources = ["*"]
      dynamic "condition" {
        for_each = var.prepared_mode ? [1] : []
        content {
          test     = "StringEquals"
          variable = "aws:RequestedRegion"
          values   = [local.region]
        }
      }
    }
  }

  dynamic "statement" {
    for_each = var.db_snapshot == null ? [] : [1]
    content {
      sid     = "SnapshotAllowedDatabases"
      actions = var.db_snapshot.kind == "cluster" ? ["rds:CreateDBClusterSnapshot", "rds:AddTagsToResource"] : ["rds:CreateDBSnapshot", "rds:AddTagsToResource"]
      resources = concat(
        var.prepared_mode ? [var.db_snapshot.resource_arn] : [for i in sort(tolist(var.db_snapshot.identifiers)) : "arn:${local.partition}:rds:${local.region}:${local.account_id}:${var.db_snapshot.kind == "cluster" ? "cluster" : "db"}:${i}"],
        [for i in sort(tolist(var.db_snapshot.identifiers)) : "arn:${local.partition}:rds:${local.region}:${local.account_id}:${var.db_snapshot.kind == "cluster" ? "cluster-snapshot" : "snapshot"}:${i}-${local.db_snapshot_mark}-*"],
      )
    }
  }

  dynamic "statement" {
    for_each = var.db_snapshot == null ? [] : [1]
    content {
      sid       = "DescribeSnapshots"
      actions   = var.db_snapshot.kind == "cluster" ? ["rds:DescribeDBClusterSnapshots"] : ["rds:DescribeDBSnapshots"]
      resources = ["*"]
      dynamic "condition" {
        for_each = var.prepared_mode ? [1] : []
        content {
          test     = "StringEquals"
          variable = "aws:RequestedRegion"
          values   = [local.region]
        }
      }
    }
  }

  dynamic "statement" {
    for_each = var.approval == null ? [] : [1]
    content {
      sid       = "NotifyApprovers"
      actions   = ["sns:Publish"]
      resources = [var.approval.topic_arn]
    }
  }
}

resource "aws_iam_role" "this" {
  count                = length(local.documents) == 0 ? 0 : 1
  name                 = local.role_name
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy   = data.aws_iam_policy_document.trust.json
  max_session_duration = 3600

  tags = {
    Name    = local.role_name
    service = "role"
  }
}

resource "aws_iam_role_policy" "this" {
  count  = length(local.documents) == 0 ? 0 : 1
  name   = "${var.name_prefix}-policy-ssm-automation"
  role   = aws_iam_role.this[0].id
  policy = data.aws_iam_policy_document.permissions.json
}

resource "aws_ssm_maintenance_window_task" "this" {
  for_each         = { for k, t in var.maintenance_window_tasks : k => t if contains(keys(local.documents), t.runbook) }
  name             = "${var.name_prefix}-ssm-${each.key}"
  window_id        = each.value.window_id
  task_type        = "AUTOMATION"
  task_arn         = aws_ssm_document.this[each.value.runbook].name
  service_role_arn = aws_iam_role.this[0].arn
  priority         = each.value.priority

  task_invocation_parameters {
    automation_parameters {
      document_version = "$DEFAULT"
      parameter {
        name   = each.value.runbook == "asg-refresh" ? "AutoScalingGroupName" : "Identifier"
        values = [each.value.target]
      }
    }
  }
}
