# gate main.tf.json var.prepared_search_configuration == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
  prepared_search_configuration = {
    name                    = "project-b-prod-data-search"
    engine_version          = "OpenSearch_2.19"
    instance_type           = "r7g.large.search"
    instance_count          = 3
    volume_size             = 100
    subnet_ids              = ["subnet-00000000000000001", "subnet-00000000000000002", "subnet-00000000000000003"]
    security_group_ids      = ["sg-00000000000000001"]
    key_arn                 = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001"
    log_key_arn             = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
    master_role_arn         = "arn:aws:iam::222222222222:role/project-b-prod-role-search-admin"
    application_role_arn    = "arn:aws:iam::222222222222:role/project-b-prod-role-search-app"
    emr_writer_role_arn     = "arn:aws:iam::222222222222:role/project-b-prod-role-emr"
    application_index_names = ["orders", "orders-vector"]
    emr_index_names         = ["orders"]
  }
}

override_resource {
  target          = aws_cloudwatch_log_group.search
  override_during = plan
  values          = { arn = "arn:aws:logs:ca-central-1:111111111111:log-group:/aws/opensearch/synthetic" }
}

run "domain_is_private_audited_and_updated" {
  command = plan
  assert {
    condition     = aws_opensearch_domain.this["candidate"].domain_endpoint_options[0].tls_security_policy == "Policy-Min-TLS-1-2-PFS-2023-10" && aws_opensearch_domain.this["candidate"].advanced_security_options[0].internal_user_database_enabled == false
    error_message = "The domain is private, has its own masters in three zones, publishes four logs and takes service updates."
  }
  assert {
    condition     = aws_opensearch_domain.this["candidate"].cluster_config[0].dedicated_master_enabled && aws_opensearch_domain.this["candidate"].cluster_config[0].dedicated_master_count == 3 && aws_opensearch_domain.this["candidate"].cluster_config[0].zone_awareness_config[0].availability_zone_count == 3
    error_message = "The domain is private, has its own masters in three zones, publishes four logs and takes service updates."
  }
  assert {
    condition     = length(aws_opensearch_domain.this["candidate"].log_publishing_options) == 4 && aws_cloudwatch_log_group.search["AUDIT_LOGS"].name == "/aws/opensearch/project-b-prod-data-search/audit" && aws_opensearch_domain.this["candidate"].software_update_options[0].auto_software_update_enabled
    error_message = "The domain is private, has its own masters in three zones, publishes four logs and takes service updates."
  }
}
