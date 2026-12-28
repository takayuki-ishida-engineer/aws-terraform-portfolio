# Read access of Grafana to the warehouse through the Redshift Data API. The role gets
# temporary credentials of its own database user, whose rights are only SELECT
# (data/redshift-migrations, principal readonly). No password exists.
# Evidence: Service Authorization Reference for the Amazon Redshift Data API.

variable "redshift_source" {
  description = "Workgroup that Grafana may query. Null grants nothing."
  type        = object({ workgroup_arn = string })
  default     = null
  validation {
    condition     = var.redshift_source == null ? true : can(regex("^arn:aws:redshift-serverless:${var.expected_scope.region}:${var.expected_scope.account_id}:workgroup/[0-9a-f-]{36}$", var.redshift_source.workgroup_arn))
    error_message = "redshift_source needs one workgroup of the same account and Region."
  }
}

resource "aws_iam_role_policy" "redshift" {
  for_each = var.redshift_source == null ? {} : { this = var.redshift_source }
  name     = "${local.name_prefix}-policy-grafana-redshift"
  role     = aws_iam_role.query.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Sid = "QueryOneWorkgroup", Effect = "Allow", Action = ["redshift-data:DescribeTable", "redshift-data:ExecuteStatement", "redshift-data:ListDatabases", "redshift-data:ListSchemas", "redshift-data:ListTables", "redshift-serverless:GetCredentials"], Resource = each.value.workgroup_arn },
      { Sid = "OwnStatementsOnly", Effect = "Allow", Action = ["redshift-data:CancelStatement", "redshift-data:DescribeStatement", "redshift-data:GetStatementResult"], Resource = "*", Condition = { StringEquals = { "redshift-data:statement-owner-iam-userid" = "$${aws:userid}" } } },
    ]
  })
}
