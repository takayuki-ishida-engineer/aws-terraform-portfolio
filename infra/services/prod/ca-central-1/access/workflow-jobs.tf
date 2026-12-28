# Rights of the workflow service (MWAA) to start and follow the data jobs of data/dags/data_operations.py. The service
# itself works with the runtime policy of service-permissions.tf. This policy adds only the jobs.
#
#   Glue data quality   start and read runs of the named rulesets, hand over only the evaluation role
#   Redshift            run statements in one workgroup with temporary credentials, read only own statements
#   EMR Serverless      start, read and cancel runs of one application, hand over only the job role
#   EKS                 read the address of one cluster; rights in the cluster come from infra/catalog/cluster-access.json
#
# It never holds the bootstrap secret of the warehouse. Evidence: Service Authorization Reference for the Redshift Data
# API (statement owner condition), AWS Glue, EMR Serverless and IAM.

variable "workflow_job_design" {
  description = "Jobs that the workflow service may start. An absent part grants nothing."
  type = object({
    quality_ruleset_names  = optional(set(string), [])
    warehouse_workgroup_id = optional(string)
    spark_application_id   = optional(string)
    cluster_name           = optional(string)
  })
  default = null

  validation {
    condition     = var.workflow_job_design == null
    error_message = "M2a draft only. workflow_job_design must remain null pending authorization."
  }
  validation {
    condition = var.workflow_job_design == null ? true : try(
      local.service_scope_valid && contains(keys(local.service_identity_roles), "mwaa_execution") &&
      (length(var.workflow_job_design.quality_ruleset_names) == 0 || contains(keys(local.service_identity_roles), "glue_data_quality")) &&
      (var.workflow_job_design.spark_application_id == null || contains(keys(local.service_identity_roles), "emr_serverless")) &&
      alltrue([for name in var.workflow_job_design.quality_ruleset_names : can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$", name))]) &&
      (var.workflow_job_design.warehouse_workgroup_id == null || can(regex("^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.workflow_job_design.warehouse_workgroup_id))) &&
      (var.workflow_job_design.spark_application_id == null || can(regex("^[0-9a-z]{16,32}$", var.workflow_job_design.spark_application_id))) &&
      (var.workflow_job_design.cluster_name == null || can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$", var.workflow_job_design.cluster_name))), false
    )
    error_message = "Name the workflow role, the job roles and exact identifiers of the rulesets, the workgroup, the application and the cluster."
  }
}

locals {
  workflow_spark     = try("arn:aws:emr-serverless:${local.service_region_account}:/applications/${var.workflow_job_design.spark_application_id}", null)
  workflow_workgroup = try("arn:aws:redshift-serverless:${local.service_region_account}:workgroup/${var.workflow_job_design.warehouse_workgroup_id}", null)
  workflow_cluster   = try("arn:aws:eks:${local.service_region_account}:cluster/${var.workflow_job_design.cluster_name}", null)
  workflow_role_arns = { for k, name in local.service_names : k => "arn:aws:iam::${var.scope.account_id}:role/${name}" }
  workflow_quality   = try(sort(tolist(var.workflow_job_design.quality_ruleset_names)), [])
  workflow_statements = [for s in [
    {
      Sid       = "QualityRuns"
      Action    = ["glue:CancelDataQualityRulesetEvaluationRun", "glue:GetDataQualityResult", "glue:GetDataQualityRuleset", "glue:GetDataQualityRulesetEvaluationRun", "glue:StartDataQualityRulesetEvaluationRun"]
      Resource  = [for name in local.workflow_quality : "${local.service_glue}:dataQualityRuleset/${name}"]
      Condition = {}
    },
    {
      Sid       = "QualityRole"
      Action    = ["iam:PassRole"]
      Resource  = length(local.workflow_quality) == 0 ? [] : [local.workflow_role_arns.glue_data_quality]
      Condition = { StringEquals = { "iam:PassedToService" = "glue.amazonaws.com" } }
    },
    {
      Sid       = "WarehouseStatements"
      Action    = ["redshift-data:BatchExecuteStatement", "redshift-data:ExecuteStatement", "redshift-serverless:GetCredentials"]
      Resource  = local.workflow_workgroup == null ? [] : [local.workflow_workgroup]
      Condition = {}
    },
    {
      Sid       = "OwnStatementsOnly"
      Action    = ["redshift-data:CancelStatement", "redshift-data:DescribeStatement", "redshift-data:GetStatementResult"]
      Resource  = local.workflow_workgroup == null ? [] : ["*"]
      Condition = { StringEquals = { "redshift-data:statement-owner-iam-userid" = "$${aws:userid}" } }
    },
    {
      Sid       = "SparkRuns"
      Action    = ["emr-serverless:CancelJobRun", "emr-serverless:GetApplication", "emr-serverless:GetJobRun", "emr-serverless:StartJobRun"]
      Resource  = local.workflow_spark == null ? [] : [local.workflow_spark, "${local.workflow_spark}/jobruns/*"]
      Condition = {}
    },
    {
      Sid       = "SparkRole"
      Action    = ["iam:PassRole"]
      Resource  = local.workflow_spark == null ? [] : [local.workflow_role_arns.emr_serverless]
      Condition = { StringEquals = { "iam:PassedToService" = "emr-serverless.amazonaws.com" } }
    },
    {
      Sid       = "ClusterAddress"
      Action    = ["eks:DescribeCluster"]
      Resource  = local.workflow_cluster == null ? [] : [local.workflow_cluster]
      Condition = {}
    },
  ] : { for name, value in merge({ Effect = "Allow" }, s) : name => value if name != "Condition" || length(s.Condition) > 0 } if length(s.Resource) > 0]
}

resource "aws_iam_role_policy" "workflow_jobs" {
  for_each = var.workflow_job_design == null ? {} : { this = var.workflow_job_design }
  name     = "${var.scope.project}-${var.scope.environment}-policy-mwaa-jobs"
  role     = aws_iam_role.service_execution["mwaa_execution"].name
  policy   = jsonencode({ Version = "2012-10-17", Statement = local.workflow_statements })

  lifecycle {
    precondition {
      condition     = length(local.workflow_statements) > 0
      error_message = "A design without a job creates no policy. Leave it null."
    }
  }
}

output "workflow_job_candidate" {
  description = "Configured rights of the workflow service. No job was started."
  value = var.workflow_job_design == null ? null : {
    status               = "BLOCKED"
    activation_permitted = false
    statements           = [for s in local.workflow_statements : s.Sid]
    passed_roles         = distinct(flatten([for s in local.workflow_statements : s.Resource if s.Action[0] == "iam:PassRole"]))
    blockers             = ["BOUNDARY_ALLOWS_PASSROLE_REVIEW_PENDING", "FIRST_RUN_READBACK_PENDING"]
  }
}
