# gate streaming-boundary.tf var.streaming_design == null
# gate streaming-boundary.tf var.streaming_schema_design == null
# gate infra/stacks/data-streaming/main.tf.json var.prepared_configuration == null
# gate infra/modules/msk_cluster/main.tf.json var.prepared_configuration == null
# gate infra/modules/msk_cluster/main.tf.json var.schema_configuration == null
# gate infra/modules/firehose_stream/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: brokers in two zones, the reviewed schemas and the private delivery to the bucket. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope                          = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E094", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  operator_inputs                = { topic_catalog = { orders = "routes.d/orders.yaml" } }
  streaming_network_reference = {
    interface_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16"
    subnets = {
      "private/private1" = { tier = "private", subnet_key = "private1", subnet_id = "subnet-00000000000000001", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000001" }
      "private/private2" = { tier = "private", subnet_key = "private2", subnet_id = "subnet-00000000000000002", vpc_id = "vpc-00000000000000001", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000002" }
    }
  }
  streaming_compute_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", cluster_name = "project-prod-eks"
    cluster_arn    = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", node_security_group_id = "sg-00000000000000002"
  }
  streaming_storage_reference = {
    schema_version        = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    buckets               = { data-raw = { bucket_name = "project-prod-s3-data-raw", bucket_arn = "arn:aws:s3:::project-prod-s3-data-raw" } }
    kms_domain_by_purpose = { data-raw = "data" }
  }
  streaming_key_ref = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  streaming_identity_ref = {
    roles                   = { firehose-source = "arn:aws:iam::111111111111:role/project-prod-role-firehose-source", firehose-delivery = "arn:aws:iam::111111111111:role/project-prod-role-firehose-delivery" }
    permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }
  streaming_schema_design = { registry_name = "project-prod-streaming", manifest_json = "{\"registry_name\":\"project-prod-streaming\",\"route_catalog_sha256\":\"1111111111111111111111111111111111111111111111111111111111111111\",\"schema\":\"glue-schema-registry-v1\",\"schemas\":{\"orders\":{\"compatibility\":\"BACKWARD\",\"data_format\":\"AVRO\",\"definition\":\"{\\\"fields\\\":[{\\\"name\\\":\\\"order_id\\\",\\\"type\\\":\\\"string\\\"},{\\\"name\\\":\\\"placed_at\\\",\\\"type\\\":\\\"string\\\"}],\\\"name\\\":\\\"Order\\\",\\\"type\\\":\\\"record\\\"}\",\"definition_sha256\":\"d1786ce9dda0f1e8f1e46f79c8da6bba11db018405cf709b2c1de48a6f423dee\",\"topics\":[\"orders\"]}},\"scope\":{\"account_id\":\"111111111111\",\"environment\":\"prod\",\"partition\":\"aws\",\"project\":\"project\",\"region\":\"ca-central-1\"}}", manifest_sha256 = "31639d60c0eed7c718dce5c72a02be4ba1ebfacffc25814c491ffc5c8195e646" }
  streaming_design = {
    route_catalog_sha256 = "1111111111111111111111111111111111111111111111111111111111111111"
    topics               = ["orders"]
    route_ids            = ["orders"]
    broker_subnet_keys   = ["private1", "private2"]
    client_subnet_keys   = []
    name                 = "project-prod-msk"
    kafka_version        = "3.9.x"
    broker_count         = 2
    instance_type        = "kafka.m7g.large"
    cmk                  = true
    application_client   = true
    firehose             = { name = "project-prod-firehose-orders", source_role_key = "firehose-source", destination_role_key = "firehose-delivery", topic_name = "orders", sink_purpose = "data-raw", sink_prefix = "streaming/orders/", error_prefix = "streaming-errors/orders/" }
  }
}

run "brokers_schemas_and_delivery_belong_together" {
  command = plan
  assert {
    condition     = output.streaming_connection_candidate.backend == "amazon_msk" && output.streaming_connection_candidate.resources.msk_connection.firehose_private_connectivity && output.streaming_connection_candidate.resources.firehose.delivery.prefix == "streaming/orders/"
    error_message = "The delivery reads the private cluster and writes below its own prefix."
  }
  assert {
    condition     = join(",", output.streaming_connection_candidate.resources.schema.schemas["orders"].topics) == "orders" && output.streaming_boundary_reference_candidate.application_node_security_group_id == "sg-00000000000000002" && !output.streaming_connection_candidate.activation_permitted
    error_message = "Every topic has a reviewed schema, and only the nodes of the platform are clients."
  }
}

run "one_role_for_source_and_destination_is_refused" {
  command = plan
  variables {
    streaming_design = {
      route_catalog_sha256 = "1111111111111111111111111111111111111111111111111111111111111111"
      topics               = ["orders"]
      route_ids            = ["orders"]
      broker_subnet_keys   = ["private1", "private2"]
      client_subnet_keys   = []
      name                 = "project-prod-msk"
      kafka_version        = "3.9.x"
      broker_count         = 2
      instance_type        = "kafka.m7g.large"
      cmk                  = true
      application_client   = true
      firehose             = { name = "project-prod-firehose-orders", source_role_key = "firehose-source", destination_role_key = "firehose-source", topic_name = "orders", sink_purpose = "data-raw", sink_prefix = "streaming/orders/", error_prefix = "streaming-errors/orders/" }
    }
  }
  expect_failures = [var.streaming_design]
}
