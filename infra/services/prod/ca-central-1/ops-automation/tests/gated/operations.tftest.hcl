# gate operations-boundary.tf var.operations_design == null
# gate operations-boundary.tf var.helix_dispatch == null
# gate preimpl-ssm-runbooks.tf var.ssm_runbooks == null
# gate infra/modules/ssm_automation_runbooks/variables.tf !var.prepared_mode
# gate infra/stacks/ops-automation/main.tf.json var.prepared_configuration == null
# gate infra/modules/dynamodb_table/main.tf.json var.prepared_configuration == null
# gate infra/modules/eventing/main.tf.json var.prepared_configuration == null
# gate infra/modules/ops_automation/main.tf.json var.prepared_configuration == null
# gate infra/modules/ssm_operations/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: tables, event bus, approval workflow, runbooks and the disabled route of the primary alarm. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = true }, sha256 = "99d0b71f7581164d29939c0ce6ce78e0b999cb0fd2292bc24512eec8e71db202" } }
  selection_receipt_candidate    = { edge = "E101", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "99d0b71f7581164d29939c0ce6ce78e0b999cb0fd2292bc24512eec8e71db202", payload_sha256 = "f54276085ee19bab3ce9248fa690dbb10dc4ec24f28df4de688f0dd98691c7b0", expires_at = "2099-12-31T23:59:59Z" }
  operations_key_ref             = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  operations_identity_ref = {
    roles                   = { ops_helix_bus_forward = "arn:aws:iam::111111111111:role/project-prod-role-ops-helix-bus-forward" }
    permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }
  operations_external_roles = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false
    roles          = { ops_readback = { role_arn = "arn:aws:iam::111111111111:role/project-prod-role-ops-readback", permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service", evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" } }
  }
  operations_schedule_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false, dlq_arn = "arn:aws:sqs:ca-central-1:111111111111:project-prod-sqs-schedule-dlq"
    handoff = {
      schedule_group     = "project-prod-schedule-instance"
      queue_arn          = "arn:aws:sqs:ca-central-1:111111111111:project-prod-sqs-schedule"
      scheduler_role_arn = "arn:aws:iam::111111111111:role/project-prod-role-schedule-instance"
      cron_expressions   = { start = "cron(0 8 ? * MON,TUE,WED,THU,FRI *)", stop = "cron(0 19 ? * MON,TUE,WED,THU,FRI *)" }
      timezone           = "America/Toronto"
      compatible         = true
    }
  }
  operations_design = {
    tables             = { approved_pitr_days = 35 }
    policy_store       = { application_name = "project-prod-ops-policy", environment_name = "prod", profile_name = "project-prod-ops-profile" }
    readback_workflow  = { name = "project-prod-sfn-approval-readback", role_key = "ops_readback", definition_sha256 = "6f1dd4cd96d990fb80fbd5e086565f300b6bc5a07604c34bab119fe680572ea7" }
    events             = { name = "project-prod-eventbus-ops", retention_days = 30, sources = ["aws.cloudwatch", "portfolio.operations"] }
    maintenance        = { window_name = "project-prod-ssm-maintenance", approved_patch_cron = "cron(0 3 ? * SUN *)", duration_hours = 4, cutoff_hours = 1 }
    developer_schedule = true
  }
  helix_dispatch = { composite_alarm_arn = "arn:aws:cloudwatch:ca-central-1:111111111111:alarm:project-prod-primary-composite", events_queue_arn = "arn:aws:sqs:ca-central-1:111111111111:project-prod-sqs-helix" }
  operations_ec2_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, launch_template_id = "lt-00000000000000001", ami_admission_status = "BOUND_OFFLINE", architecture_compatibility_status = "BLOCKED"
    asg_arn        = "arn:aws:autoscaling:ca-central-1:111111111111:autoScalingGroup:00000000-0000-0000-0000-000000000001:autoScalingGroupName/project-prod-asg-service"
  }
  operations_database_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false
    backup_target  = { resource_arn = "arn:aws:rds:ca-central-1:111111111111:cluster:project-prod-aurora", backup_mode = "native" }
  }
  operations_approval_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false, topic_arn = "arn:aws:sns:ca-central-1:111111111111:AutomationApproval-project-prod"
    approver_arns  = ["arn:aws:iam::111111111111:role/project-prod-role-approver"], evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
  }
  ssm_runbooks = {
    asg_refresh_version = { current_version = 3, desired_version = 4, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
    asg_names           = ["project-prod-asg-service"]
    db_identifiers      = ["project-prod-aurora"]
    approver_arns       = ["arn:aws:iam::111111111111:role/project-prod-role-approver"]
    approval_topic      = "arn:aws:sns:ca-central-1:111111111111:AutomationApproval-project-prod"
  }
}

run "operations_exist_and_dispatch_nothing" {
  command = plan
  assert {
    condition     = join(",", sort(keys(output.operations_backup_inventory_candidate.resources))) == "ops-analysis,ops-findings,ops-idempotency,ops-operations" && output.operations_reference_candidate.resources.events.retention_days == 30
    error_message = "The four tables and the event bus with its archive exist."
  }
  assert {
    condition     = length(aws_cloudwatch_event_rule.helix) == 2 && alltrue([for rule in aws_cloudwatch_event_rule.helix : rule.state == "DISABLED"])
    error_message = "Both rules of the alarm route start disabled."
  }
  assert {
    condition     = output.preimpl_ssm_runbooks["ops"].document_names["db-snapshot"] == "project-prod-ssm-db-snapshot" && output.preimpl_ssm_runbooks["ops"].document_names["asg-refresh"] == "project-prod-ssm-asg-refresh"
    error_message = "The runbooks accept the real names of the cluster and of the group."
  }
}

run "another_database_is_refused" {
  command = plan
  variables {
    ssm_runbooks = {
      asg_refresh_version = { current_version = 3, desired_version = 4, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
      asg_names           = ["project-prod-asg-service"]
      db_identifiers      = ["project-prod-other"]
      approver_arns       = ["arn:aws:iam::111111111111:role/project-prod-role-approver"]
      approval_topic      = "arn:aws:sns:ca-central-1:111111111111:AutomationApproval-project-prod"
    }
  }
  expect_failures = [var.ssm_runbooks]
}
