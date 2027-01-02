# gate preimpl-redshift-warehouse.tf var.redshift_warehouse == null
# gate warehouse-processing-boundary.tf var.warehouse_processing_design == null
# gate workflow-access.tf var.workflow_cluster_access == null
# gate infra/stacks/data-warehouse/main.tf.json var.prepared_configuration == null
# gate infra/modules/mwaa_environment/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: the workflow environment, its endpoints and its way to the cluster. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }

  warehouse_network_reference = {
    interface_version = 1, scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16"
    subnets = {
      "private/private1" = { tier = "private", subnet_key = "private1", subnet_id = "subnet-00000000000000001", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.16.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "private/private2" = { tier = "private", subnet_key = "private2", subnet_id = "subnet-00000000000000002", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.17.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh1"    = { tier = "warehouse", subnet_key = "wh1", subnet_id = "subnet-00000000000000003", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.30.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh2"    = { tier = "warehouse", subnet_key = "wh2", subnet_id = "subnet-00000000000000004", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.31.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh3"    = { tier = "warehouse", subnet_key = "wh3", subnet_id = "subnet-00000000000000005", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.32.0/24", availability_zone = "ca-central-1d", availability_zone_id = "cac1-az4", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
    }
  }
  warehouse_endpoint_reference = {
    scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }, activation_permitted = false
    connection = {
      interface_version = 1, vpc_id = "vpc-00000000000000001"
      gateway = {
        s3 = {
          endpoint_id                         = "vpce-00000000000000010", service_name = "com.amazonaws.ca-central-1.s3", endpoint_type = "Gateway", prefix_list_id = "pl-00000000000000001"
          configured_warehouse_route_table_id = "rtb-00000000000000009", configured_route_table_ids = ["rtb-00000000000000001", "rtb-00000000000000009"]
          observed_route_table_ids            = [], policy_mode = "structured", configured_policy_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
        }
      }
      interface = {
        kms            = { endpoint_id = "vpce-00000000000000011", service_name = "com.amazonaws.ca-central-1.kms", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
        logs           = { endpoint_id = "vpce-00000000000000012", service_name = "com.amazonaws.ca-central-1.logs", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
        monitoring     = { endpoint_id = "vpce-00000000000000013", service_name = "com.amazonaws.ca-central-1.monitoring", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
        secretsmanager = { endpoint_id = "vpce-00000000000000014", service_name = "com.amazonaws.ca-central-1.secretsmanager", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
        sqs            = { endpoint_id = "vpce-00000000000000015", service_name = "com.amazonaws.ca-central-1.sqs", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
      }
    }
  }
  warehouse_compute_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", cluster_name = "project-b-prod-eks"
    cluster_arn    = "arn:aws:eks:ca-central-1:222222222222:cluster/project-b-prod-eks", node_security_group_id = "sg-00000000000000002"
  }
  warehouse_storage_reference = {
    schema_version        = 1, status = "BLOCKED", scope = { project = "project-b", environment = "prod", partition = "aws", account_id = "222222222222", region = "ca-central-1" }
    buckets               = { data-raw = { bucket_name = "project-b-prod-s3-data-raw", bucket_arn = "arn:aws:s3:::project-b-prod-s3-data-raw" }, data-processed = { bucket_name = "project-b-prod-s3-data-processed", bucket_arn = "arn:aws:s3:::project-b-prod-s3-data-processed" } }
    kms_domain_by_purpose = { data-raw = "data", data-processed = "data" }
  }
  warehouse_key_ref = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-b-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-b-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-b-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-b-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-b-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-b-prod-kms-eks-secrets" } } }
  warehouse_identity_ref = {
    roles                   = { workflow = "arn:aws:iam::222222222222:role/project-b-prod-role-workflow" }
    permission_boundary_arn = "arn:aws:iam::222222222222:policy/project-b-prod-policy-boundary-service"
  }

  redshift_warehouse = {
    vpc_id = "vpc-00000000000000001"
    subnets = {
      wh1 = { id = "subnet-00000000000000003", cidr_block = "10.40.30.0/24", az_id = "cac1-az1" }
      wh2 = { id = "subnet-00000000000000004", cidr_block = "10.40.31.0/24", az_id = "cac1-az2" }
      wh3 = { id = "subnet-00000000000000005", cidr_block = "10.40.32.0/24", az_id = "cac1-az4" }
    }
    supported_az_ids                  = ["cac1-az1", "cac1-az2", "cac1-az4"]
    allowed_source_security_group_ids = { eks-node = "sg-00000000000000002" }
    s3_prefix_list_id                 = "pl-00000000000000001"
    endpoint_security_group_id        = "sg-00000000000000021"
    namespace_kms_key_arn             = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"
    admin_secret_kms_key_arn          = "arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000004"
    read_prefixes                     = { "arn:aws:s3:::project-b-prod-s3-data-raw" = ["streaming/orders/"] }
    sink                              = { purpose = "data-raw", prefix = "streaming/orders/" }
    read_bucket_arns                  = ["arn:aws:s3:::project-b-prod-s3-data-raw"]
    write_bucket_arns                 = ["arn:aws:s3:::project-b-prod-s3-data-processed"]
    bucket_kms_key_arns               = ["arn:aws:kms:ca-central-1:222222222222:key/00000000-0000-0000-0000-000000000002"]
  }
  service_zone_reference  = { region = "ca-central-1", services = { mwaa = ["cac1-az1", "cac1-az2"] }, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
  workflow_cluster_access = { cluster_security_group_id = "sg-00000000000000030" }
  operator_inputs = {
    mwaa_delivery = {
      bucket_arn                             = "arn:aws:s3:::project-b-prod-workflow"
      bucket_owner_account_id                = "222222222222"
      dag_s3_path                            = "dags"
      package_s3_key                         = "dags/warehouse-dbt.package.json"
      startup_script_s3_path                 = "startup/startup.sh"
      startup_script_s3_object_version       = "synthetic-5"
      requirements_s3_path                   = "requirements/requirements.txt"
      requirements_s3_object_version         = "synthetic-6"
      execution_role_arn                     = "arn:aws:iam::222222222222:role/project-b-prod-role-workflow"
      publication_plan_json                  = "{\"bucket_policy\":{\"Statement\":[{\"Action\":\"s3:PutObject\",\"Condition\":{\"ArnNotEquals\":{\"aws:PrincipalArn\":[\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\",\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\"]}},\"Effect\":\"Deny\",\"Principal\":\"*\",\"Resource\":\"arn:aws:s3:::project-b-prod-workflow/dags/*\",\"Sid\":\"RejectUnassignedDagPublisher\"},{\"Action\":[\"s3:DeleteObject\",\"s3:DeleteObjectVersion\",\"s3:ReplicateObject\",\"s3:ReplicateDelete\"],\"Effect\":\"Deny\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/*\",\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"],\"Sid\":\"RejectRemovalAndReplication\"},{\"Action\":\"s3:*\",\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\"}},\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"],\"Principal\":\"*\",\"Sid\":\"RejectCodeWritesOutsideExactObjects\"},{\"Action\":\"s3:PutObject\",\"Condition\":{\"ArnNotEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\"}},\"Effect\":\"Deny\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"],\"Sid\":\"RejectOtherCodePublishers\"},{\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\"}},\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"],\"Sid\":\"CodePutOnly\"},{\"Action\":\"s3:*\",\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\"}},\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"],\"Principal\":\"*\",\"Sid\":\"RejectTrustWritesOutsideExactObjects\"},{\"Action\":\"s3:PutObject\",\"Condition\":{\"ArnNotEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\"}},\"Effect\":\"Deny\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"],\"Sid\":\"RejectOtherTrustPublishers\"},{\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\"}},\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"],\"Sid\":\"TrustPutOnly\"},{\"Action\":\"s3:*\",\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\"}},\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"],\"Principal\":\"*\",\"Sid\":\"RejectPackageWritesOutsideExactObjects\"},{\"Action\":\"s3:PutObject\",\"Condition\":{\"ArnNotEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\"}},\"Effect\":\"Deny\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"],\"Sid\":\"RejectOtherPackagePublishers\"},{\"Condition\":{\"ArnEquals\":{\"aws:PrincipalArn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\"}},\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Principal\":\"*\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"],\"Sid\":\"PackagePutOnly\"}],\"Version\":\"2012-10-17\"},\"code_sha256\":{\"warehouse_dbt.py\":\"60786cec16fa459c1f582acd96706fecb79dcef90a77adf41c7b9f33336794bf\",\"warehouse_dbt_deployment.py\":\"fbd3040f176f17b531498ff45944a5fd8ef63b67a43d049f39475e08547ad3bb\",\"warehouse_dbt_discovery.py\":\"348b0f0e20d8995822bc5b4e480c128e13ea2b241ad17beb4ff88fb23056e1fe\"},\"dag_s3_path\":\"dags\",\"destinations\":{\"Code\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"],\"Package\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"],\"Trust\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"]},\"package_local_path\":\"/usr/local/airflow/dags/warehouse-dbt.package.json\",\"package_s3_key\":\"dags/warehouse-dbt.package.json\",\"schema\":\"warehouse-dbt-publication-plan-v1\",\"scope\":{\"account_id\":\"222222222222\",\"environment\":\"prod\",\"partition\":\"aws\",\"project\":\"project-b\",\"region\":\"ca-central-1\"},\"source_bucket_arn\":\"arn:aws:s3:::project-b-prod-workflow\",\"startup_script_s3_path\":\"startup/startup.sh\",\"writer_identity_policies\":{\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\":{\"Statement\":[{\"Action\":\"s3:PutObject\",\"Effect\":\"Allow\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"]},{\"Action\":\"s3:*\",\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\",\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\"]},{\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Resource\":\"*\"}],\"Version\":\"2012-10-17\"},\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\":{\"Statement\":[{\"Action\":\"s3:PutObject\",\"Effect\":\"Allow\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"]},{\"Action\":\"s3:*\",\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\"]},{\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Resource\":\"*\"}],\"Version\":\"2012-10-17\"},\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\":{\"Statement\":[{\"Action\":\"s3:PutObject\",\"Effect\":\"Allow\",\"Resource\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"]},{\"Action\":\"s3:*\",\"Effect\":\"Deny\",\"NotResource\":[\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\"]},{\"Effect\":\"Deny\",\"NotAction\":\"s3:PutObject\",\"Resource\":\"*\"}],\"Version\":\"2012-10-17\"}},\"writer_roles\":{\"Code\":\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\",\"Package\":\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\",\"Trust\":\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\"}}"
      publication_plan_sha256                = "5d2fd753a6faf3be55637bb56e9cbdfb486b88a6c0ae7d6b3f97c38af095ae91"
      external_owner_receipt_json            = "{\"applied_policy_json\":\"{\\\"Statement\\\":[{\\\"Action\\\":\\\"s3:PutObject\\\",\\\"Condition\\\":{\\\"ArnNotEquals\\\":{\\\"aws:PrincipalArn\\\":[\\\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\\\",\\\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\\\"]}},\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":\\\"arn:aws:s3:::project-b-prod-workflow/dags/*\\\",\\\"Sid\\\":\\\"RejectUnassignedDagPublisher\\\"},{\\\"Action\\\":[\\\"s3:DeleteObject\\\",\\\"s3:DeleteObjectVersion\\\",\\\"s3:ReplicateObject\\\",\\\"s3:ReplicateDelete\\\"],\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/*\\\",\\\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\\\"],\\\"Sid\\\":\\\"RejectRemovalAndReplication\\\"},{\\\"Action\\\":\\\"s3:*\\\",\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotResource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\\\"],\\\"Principal\\\":\\\"*\\\",\\\"Sid\\\":\\\"RejectCodeWritesOutsideExactObjects\\\"},{\\\"Action\\\":\\\"s3:PutObject\\\",\\\"Condition\\\":{\\\"ArnNotEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\\\"],\\\"Sid\\\":\\\"RejectOtherCodePublishers\\\"},{\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotAction\\\":\\\"s3:PutObject\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_discovery.py\\\",\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse_dbt_deployment.py\\\"],\\\"Sid\\\":\\\"CodePutOnly\\\"},{\\\"Action\\\":\\\"s3:*\\\",\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotResource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\\\"],\\\"Principal\\\":\\\"*\\\",\\\"Sid\\\":\\\"RejectTrustWritesOutsideExactObjects\\\"},{\\\"Action\\\":\\\"s3:PutObject\\\",\\\"Condition\\\":{\\\"ArnNotEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\\\"],\\\"Sid\\\":\\\"RejectOtherTrustPublishers\\\"},{\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotAction\\\":\\\"s3:PutObject\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/startup/startup.sh\\\"],\\\"Sid\\\":\\\"TrustPutOnly\\\"},{\\\"Action\\\":\\\"s3:*\\\",\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotResource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\\\"],\\\"Principal\\\":\\\"*\\\",\\\"Sid\\\":\\\"RejectPackageWritesOutsideExactObjects\\\"},{\\\"Action\\\":\\\"s3:PutObject\\\",\\\"Condition\\\":{\\\"ArnNotEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\\\"],\\\"Sid\\\":\\\"RejectOtherPackagePublishers\\\"},{\\\"Condition\\\":{\\\"ArnEquals\\\":{\\\"aws:PrincipalArn\\\":\\\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"NotAction\\\":\\\"s3:PutObject\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow/dags/warehouse-dbt.package.json\\\"],\\\"Sid\\\":\\\"PackagePutOnly\\\"},{\\\"Action\\\":\\\"s3:*\\\",\\\"Condition\\\":{\\\"Bool\\\":{\\\"aws:SecureTransport\\\":\\\"false\\\"}},\\\"Effect\\\":\\\"Deny\\\",\\\"Principal\\\":\\\"*\\\",\\\"Resource\\\":[\\\"arn:aws:s3:::project-b-prod-workflow\\\",\\\"arn:aws:s3:::project-b-prod-workflow/*\\\"],\\\"Sid\\\":\\\"DenyInsecureTransport\\\"}],\\\"Version\\\":\\\"2012-10-17\\\"}\",\"applied_policy_sha256\":\"b9d3f515872485c00b7e82524d3c873c0b152357226d38f63da89f0e9944fbd5\",\"approval_ref\":\"OD-SYNTHETIC-01\",\"checked_at\":\"2020-01-01T00:00:00Z\",\"observed_current_objects\":{\"dags/warehouse-dbt.package.json\":{\"sha256\":\"e0e038fa991956be71c217d9b46be3e6ff31febaf704d9f33d752597d3252e9b\",\"version_id\":\"synthetic-4\"},\"dags/warehouse_dbt.py\":{\"sha256\":\"60786cec16fa459c1f582acd96706fecb79dcef90a77adf41c7b9f33336794bf\",\"version_id\":\"synthetic-1\"},\"dags/warehouse_dbt_deployment.py\":{\"sha256\":\"fbd3040f176f17b531498ff45944a5fd8ef63b67a43d049f39475e08547ad3bb\",\"version_id\":\"synthetic-3\"},\"dags/warehouse_dbt_discovery.py\":{\"sha256\":\"348b0f0e20d8995822bc5b4e480c128e13ea2b241ad17beb4ff88fb23056e1fe\",\"version_id\":\"synthetic-2\"},\"requirements/requirements.txt\":{\"sha256\":\"e6e91a7e9446aa67183dcc4cec73e7a62ef77678668ee922714250ffe2beb23d\",\"version_id\":\"synthetic-6\"},\"startup/startup.sh\":{\"sha256\":\"df7b55e7ad0b82d1d5689eec59e4a552888fb6af9ecd94ac338ef8a84a9a5e0f\",\"version_id\":\"synthetic-5\"}},\"observed_protections\":{\"block_public_acls\":true,\"block_public_policy\":true,\"deletion_protected\":true,\"deny_insecure_transport\":true,\"encryption\":\"AES256\",\"ignore_public_acls\":true,\"object_ownership\":\"BucketOwnerEnforced\",\"restrict_public_buckets\":true,\"versioning\":\"Enabled\"},\"status\":\"APPLIED_APPROVED\",\"subject\":{\"bucket_arn\":\"arn:aws:s3:::project-b-prod-workflow\",\"dag_s3_path\":\"dags\",\"deployment_scope\":{\"account_id\":\"222222222222\",\"environment\":\"prod\",\"partition\":\"aws\",\"project\":\"project-b\",\"region\":\"ca-central-1\"},\"execution_role_arn\":\"arn:aws:iam::222222222222:role/project-b-prod-role-workflow\",\"objects\":{\"dags/warehouse-dbt.package.json\":{\"sha256\":\"e0e038fa991956be71c217d9b46be3e6ff31febaf704d9f33d752597d3252e9b\",\"version_id\":\"synthetic-4\"},\"dags/warehouse_dbt.py\":{\"sha256\":\"60786cec16fa459c1f582acd96706fecb79dcef90a77adf41c7b9f33336794bf\",\"version_id\":\"synthetic-1\"},\"dags/warehouse_dbt_deployment.py\":{\"sha256\":\"fbd3040f176f17b531498ff45944a5fd8ef63b67a43d049f39475e08547ad3bb\",\"version_id\":\"synthetic-3\"},\"dags/warehouse_dbt_discovery.py\":{\"sha256\":\"348b0f0e20d8995822bc5b4e480c128e13ea2b241ad17beb4ff88fb23056e1fe\",\"version_id\":\"synthetic-2\"},\"requirements/requirements.txt\":{\"sha256\":\"e6e91a7e9446aa67183dcc4cec73e7a62ef77678668ee922714250ffe2beb23d\",\"version_id\":\"synthetic-6\"},\"startup/startup.sh\":{\"sha256\":\"df7b55e7ad0b82d1d5689eec59e4a552888fb6af9ecd94ac338ef8a84a9a5e0f\",\"version_id\":\"synthetic-5\"}},\"owner_account_id\":\"222222222222\",\"publication_plan_sha256\":\"5d2fd753a6faf3be55637bb56e9cbdfb486b88a6c0ae7d6b3f97c38af095ae91\",\"required_protections\":{\"block_public_acls\":true,\"block_public_policy\":true,\"deletion_protected\":true,\"deny_insecure_transport\":true,\"encryption\":\"AES256\",\"ignore_public_acls\":true,\"object_ownership\":\"BucketOwnerEnforced\",\"restrict_public_buckets\":true,\"versioning\":\"Enabled\"},\"schema\":\"mwaa-external-bucket-owner-v1\",\"writer_roles\":{\"Code\":\"arn:aws:iam::222222222222:role/project-b-prod-role-dag-writer\",\"Package\":\"arn:aws:iam::222222222222:role/project-b-prod-role-package-writer\",\"Trust\":\"arn:aws:iam::222222222222:role/project-b-prod-role-trust-writer\"}},\"valid_until\":\"2099-01-01T00:00:00Z\"}"
      approved_external_owner_receipt_sha256 = "a8f68a6a3715e8756d62c6dac38d2c9463bab3d01f8f454cfed1a9d7b0b481fb"
      reviewed_objects = {
        "dags/warehouse_dbt.py"            = { version_id = "synthetic-1", sha256 = "60786cec16fa459c1f582acd96706fecb79dcef90a77adf41c7b9f33336794bf" }
        "dags/warehouse_dbt_discovery.py"  = { version_id = "synthetic-2", sha256 = "348b0f0e20d8995822bc5b4e480c128e13ea2b241ad17beb4ff88fb23056e1fe" }
        "dags/warehouse_dbt_deployment.py" = { version_id = "synthetic-3", sha256 = "fbd3040f176f17b531498ff45944a5fd8ef63b67a43d049f39475e08547ad3bb" }
        "dags/warehouse-dbt.package.json"  = { version_id = "synthetic-4", sha256 = "e0e038fa991956be71c217d9b46be3e6ff31febaf704d9f33d752597d3252e9b" }
        "startup/startup.sh"               = { version_id = "synthetic-5", sha256 = "df7b55e7ad0b82d1d5689eec59e4a552888fb6af9ecd94ac338ef8a84a9a5e0f" }
        "requirements/requirements.txt"    = { version_id = "synthetic-6", sha256 = "e6e91a7e9446aa67183dcc4cec73e7a62ef77678668ee922714250ffe2beb23d" }
      }
    }
  }
  warehouse_processing_design = {
    mwaa = {
      name                     = "project-b-prod-workflow"
      approved_airflow_version = "3.3.1"
      environment_class        = "mw1.small"
      subnet_keys              = ["private1", "private2"]
      endpoint_service_keys    = ["kms", "logs", "monitoring", "sqs"]
      execution_role_key       = "workflow"
    }
  }
}

run "the_environment_reaches_the_cluster_and_its_endpoints" {
  command = plan
  assert {
    condition     = output.workflow_access_candidate.cluster_route && join(",", output.workflow_access_candidate.required_endpoints["mwaa"]) == "kms,logs,monitoring,sqs" && !output.workflow_access_candidate.activation_permitted
    error_message = "Every service that the environment needs has an endpoint in this network."
  }
  assert {
    condition     = aws_vpc_security_group_egress_rule.mwaa_cluster["this"].referenced_security_group_id == "sg-00000000000000030" && aws_vpc_security_group_ingress_rule.mwaa_cluster["this"].from_port == 443
    error_message = "The only way to the cluster is its own group on port 443."
  }
}

run "a_zone_without_the_service_is_refused" {
  command = plan
  variables {
    service_zone_reference = { region = "ca-central-1", services = { mwaa = ["cac1-az1", "cac1-az4"] }, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
  }
  expect_failures = [var.service_zone_reference]
}

run "the_group_of_the_nodes_is_refused" {
  command = plan
  variables {
    workflow_cluster_access = { cluster_security_group_id = "sg-00000000000000002" }
  }
  expect_failures = [var.workflow_cluster_access]
}
