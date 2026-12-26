# gate main.tf.json var.prepared_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_configuration = {
    name                   = "project-b-prod-spark"
    approved_release_label = "emr-spark-8.2.0"
    subnet_ids             = ["subnet-00000000000000001", "subnet-00000000000000002"]
    security_group_ids     = ["sg-00000000000000001"]
    cpu_vcpu               = 16
    memory_gb              = 64
    disk_gb                = 200
    idle_timeout_minutes   = 15
    execution_role_arn     = "arn:aws:iam::222222222222:role/project-b-prod-role-emr"
    log_key_arn            = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
  }
}

run "application_is_bounded_and_logged" {
  command = plan
  assert {
    condition     = aws_emrserverless_application.this["candidate"].maximum_capacity[0].cpu == "16 vCPU" && aws_emrserverless_application.this["candidate"].auto_start_configuration[0].enabled == false && aws_emrserverless_application.this["candidate"].auto_stop_configuration[0].idle_timeout_minutes == 15
    error_message = "The application has a capacity ceiling, never starts by itself and keeps its logs in this account."
  }
  assert {
    condition     = aws_emrserverless_application.this["candidate"].monitoring_configuration[0].cloudwatch_logging_configuration[0].log_group_name == "/aws/emr-serverless/project-b-prod-spark" && aws_emrserverless_application.this["candidate"].monitoring_configuration[0].managed_persistence_monitoring_configuration[0].enabled == false
    error_message = "The application has a capacity ceiling, never starts by itself and keeps its logs in this account."
  }
}
