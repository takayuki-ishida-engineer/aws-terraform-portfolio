resource "aws_iam_role" "this" {
  name                 = var.role_name
  permissions_boundary = var.permissions_boundary_arn
  path                 = "/"
  max_session_duration = 3600
  assume_role_policy   = local.trust_policy
  tags                 = merge(var.role_tags, { Name = replace(var.role_name, ",", "-"), service = "role" })

  lifecycle {
    postcondition {
      condition = !local.scope_is_valid || self.arn == format(
        "arn:%s:iam::%s:role/%s", var.partition, var.account_id, var.role_name
      )
      error_message = "The actual owned role ARN must match expected partition/account/name; root provider account verification remains external."
    }
  }
}

resource "aws_iam_role_policy" "this" {
  name   = var.policy_name
  role   = aws_iam_role.this.name
  policy = local.workload_policy
}
