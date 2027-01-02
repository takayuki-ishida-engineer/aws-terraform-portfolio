# gate service-identities.tf var.service_identity_design == null
# gate service-permissions.tf var.service_permission_design == null
# gate workflow-jobs.tf var.workflow_job_design == null
# Offline plan behind the gates. The repository keeps all three gates closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  service_identity_boundary_reference = {
    schema_version       = 1
    status               = "BLOCKED"
    scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
    policy_arn           = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-service"
    policy_version       = "v1"
    policy_sha256        = "0000000000000000000000000000000000000000000000000000000000000000"
    receipt_sha256       = "0000000000000000000000000000000000000000000000000000000000000000"
    activation_permitted = false
  }
  service_identity_design = {
    mwaa_execution    = { resource_name = "project-prod-mwaa" }
    glue_data_quality = { glue_tables = { project_prod_raw = ["orders"] } }
    emr_serverless    = {}
  }
  service_permission_key_ref = {
    keys = {
      data        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }
      logs        = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }
      ops         = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }
      security    = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }
      backup      = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }
      eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" }
    }
  }
  service_permission_design = {
    mwaa_execution = {
      log_group_names = ["airflow-project-prod-mwaa-DAGProcessing", "airflow-project-prod-mwaa-Scheduler", "airflow-project-prod-mwaa-Task", "airflow-project-prod-mwaa-WebServer", "airflow-project-prod-mwaa-Worker"]
      mwaa_queue_arns = ["arn:aws:sqs:ca-central-1:000000000000:airflow-celery-00000000-0000-0000-0000-000000000000"]
    }
  }
  workflow_job_design = {
    quality_ruleset_names  = ["project-prod-orders"]
    warehouse_workgroup_id = "00000000-0000-0000-0000-000000000000"
    spark_application_id   = "00000000000000000000"
    cluster_name           = "project-prod-eks"
  }
}

run "only_the_named_jobs" {
  command = plan
  assert {
    condition     = join(",", sort(output.workflow_job_candidate.statements)) == "ClusterAddress,OwnStatementsOnly,QualityRole,QualityRuns,SparkRole,SparkRuns,WarehouseStatements"
    error_message = "Every job part has its own statement."
  }
  assert {
    condition     = join(",", sort(output.workflow_job_candidate.passed_roles)) == "arn:aws:iam::000000000000:role/project-prod-role-emr-serverless,arn:aws:iam::000000000000:role/project-prod-role-glue-data-quality"
    error_message = "Only the two job roles can be handed over."
  }
  assert {
    condition     = strcontains(aws_iam_role_policy.workflow_jobs["this"].policy, "$${aws:userid}") && !strcontains(aws_iam_role_policy.workflow_jobs["this"].policy, "secretsmanager")
    error_message = "The service reads its own statements and never a secret."
  }
}

run "one_key_for_the_environment" {
  command = plan
  assert {
    condition     = strcontains(aws_iam_role_policy.service_runtime["mwaa_execution"].policy, "key/00000000-0000-0000-0000-000000000002") && !strcontains(aws_iam_role_policy.service_runtime["mwaa_execution"].policy, "key/00000000-0000-0000-0000-000000000003")
    error_message = "The environment and its queue use the same data key (AUD-09)."
  }
}

run "a_role_for_every_table_is_refused" {
  command = plan
  variables {
    service_identity_design = {
      mwaa_execution    = { resource_name = "project-prod-mwaa" }
      glue_data_quality = { glue_tables = { project_prod_raw = ["*"] } }
      emr_serverless    = {}
    }
  }
  expect_failures = [var.service_identity_design]
}

run "a_log_group_outside_the_environment_is_refused" {
  command = plan
  variables {
    service_permission_design = {
      mwaa_execution = {
        log_group_names = ["airflow-project-prod-mwaa-DAGProcessing", "airflow-project-prod-mwaa-Scheduler", "airflow-project-prod-mwaa-Task", "airflow-project-prod-mwaa-WebServer", "/project/prod/other"]
        mwaa_queue_arns = ["arn:aws:sqs:ca-central-1:000000000000:airflow-celery-00000000-0000-0000-0000-000000000000"]
      }
    }
  }
  expect_failures = [var.service_permission_design]
}

run "a_pattern_of_rulesets_is_refused" {
  command = plan
  variables {
    workflow_job_design = {
      quality_ruleset_names  = ["project-prod-*"]
      warehouse_workgroup_id = "00000000-0000-0000-0000-000000000000"
      spark_application_id   = "00000000000000000000"
      cluster_name           = "project-prod-eks"
    }
  }
  expect_failures = [var.workflow_job_design]
}

run "the_boundary_of_another_class_is_refused" {
  command = plan
  variables {
    service_identity_boundary_reference = {
      schema_version       = 1
      status               = "BLOCKED"
      scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      policy_arn           = "arn:aws:iam::000000000000:policy/project-prod-policy-boundary-controller"
      policy_version       = "v1"
      policy_sha256        = "0000000000000000000000000000000000000000000000000000000000000000"
      receipt_sha256       = "0000000000000000000000000000000000000000000000000000000000000000"
      activation_permitted = false
    }
  }
  expect_failures = [var.service_identity_boundary_reference]
}
