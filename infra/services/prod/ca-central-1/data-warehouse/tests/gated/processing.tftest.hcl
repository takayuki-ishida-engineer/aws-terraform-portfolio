# gate warehouse-processing-boundary.tf var.warehouse_processing_design == null
# gate infra/stacks/data-warehouse/main.tf.json var.prepared_configuration == null
# gate infra/modules/glue_catalog/main.tf.json var.prepared_configuration == null
# gate infra/modules/emr_serverless/main.tf.json var.prepared_configuration == null
# gate infra/modules/glue_data_quality/main.tf.json var.prepared_configuration == null
# Offline plan behind the gates: the reviewed table, its quality rules and the job that reads it. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }

  warehouse_network_reference = {
    interface_version = 1, scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16"
    subnets = {
      "private/private1" = { tier = "private", subnet_key = "private1", subnet_id = "subnet-00000000000000001", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.16.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "private/private2" = { tier = "private", subnet_key = "private2", subnet_id = "subnet-00000000000000002", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.17.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000001", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh1"    = { tier = "warehouse", subnet_key = "wh1", subnet_id = "subnet-00000000000000003", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.30.0/24", availability_zone = "ca-central-1a", availability_zone_id = "cac1-az1", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh2"    = { tier = "warehouse", subnet_key = "wh2", subnet_id = "subnet-00000000000000004", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.31.0/24", availability_zone = "ca-central-1b", availability_zone_id = "cac1-az2", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
      "warehouse/wh3"    = { tier = "warehouse", subnet_key = "wh3", subnet_id = "subnet-00000000000000005", vpc_id = "vpc-00000000000000001", cidr_block = "10.40.32.0/24", availability_zone = "ca-central-1d", availability_zone_id = "cac1-az4", route_table_id = "rtb-00000000000000009", planning_status = "within_static_ceiling", planned_remaining_ipv4 = 200, required_free_ipv4 = 21 }
    }
  }
  warehouse_endpoint_reference = {
    scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, activation_permitted = false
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
        glue = { endpoint_id = "vpce-00000000000000011", service_name = "com.amazonaws.ca-central-1.glue", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
        logs = { endpoint_id = "vpce-00000000000000012", service_name = "com.amazonaws.ca-central-1.logs", endpoint_type = "Interface", private_dns_enabled = true, security_group_ids = ["sg-00000000000000021"], configured_source_private_subnet_keys = ["private1", "private2"], policy_mode = "service_default", configured_policy_sha256 = null }
      }
    }
  }
  warehouse_compute_reference = {
    schema_version = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, vpc_id = "vpc-00000000000000001", cluster_name = "project-prod-eks"
    cluster_arn    = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", node_security_group_id = "sg-00000000000000002"
  }
  warehouse_storage_reference = {
    schema_version        = 1, status = "BLOCKED", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }
    buckets               = { data-raw = { bucket_name = "project-prod-s3-data-raw", bucket_arn = "arn:aws:s3:::project-prod-s3-data-raw" }, data-processed = { bucket_name = "project-prod-s3-data-processed", bucket_arn = "arn:aws:s3:::project-prod-s3-data-processed" }, data-artifacts = { bucket_name = "project-prod-s3-data-artifacts", bucket_arn = "arn:aws:s3:::project-prod-s3-data-artifacts" } }
    kms_domain_by_purpose = { data-raw = "data", data-processed = "data", data-artifacts = "data" }
  }
  warehouse_key_ref = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  warehouse_identity_ref = {
    roles                   = { emr-execution = "arn:aws:iam::111111111111:role/project-prod-role-emr-execution", quality-evaluation = "arn:aws:iam::111111111111:role/project-prod-role-quality-evaluation" }
    permission_boundary_arn = "arn:aws:iam::111111111111:policy/project-prod-policy-boundary-service"
  }
  spark_job              = { manifest_json = "{\"bucket_arn\":\"arn:aws:s3:::project-prod-s3-data-artifacts\",\"contract_bucket_arn\":\"arn:aws:s3:::project-prod-s3-data-artifacts\",\"contract_filename\":\"orders.json\",\"contract_key\":\"spark/contracts/cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc/orders.json\",\"contract_sha256\":\"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\",\"contract_version_id\":\"synthetic-v1\",\"execution_role_arn\":\"arn:aws:iam::111111111111:role/project-prod-role-emr-execution\",\"key\":\"spark/jobs/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/validate_parquet.py\",\"schema\":\"emr-spark-versioned-job-v1\",\"scope\":{\"account_id\":\"111111111111\",\"environment\":\"prod\",\"partition\":\"aws\",\"project\":\"project\",\"region\":\"ca-central-1\"},\"sha256\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"version_id\":\"synthetic-v1\"}", manifest_sha256 = "fd965fa7b42c22fa764e600727e50593a0dd1ff6a7cf67bd9cb48b888e8f70e4" }
  service_zone_reference = { region = "ca-central-1", services = { emr = ["cac1-az1", "cac1-az2"] }, evidence_sha256 = "0000000000000000000000000000000000000000000000000000000000000000" }
  warehouse_processing_design = {
    catalog = {
      database_name    = "orders"
      database_purpose = "data-processed"
      database_prefix  = "catalog/"
      tables = {
        orders = { purpose = "data-raw", prefix = "streaming/orders/", columns = [{ name = "order_id", type = "string" }, { name = "amount", type = "decimal(12,2)" }], partition_keys = [{ name = "day", type = "date" }], definition_sha256 = "f16a786c7586fbda93fdc0edf3299cf22fe93beacea5bc8dddbec5448f407258" }
      }
    }
    quality = {
      orders = { name = "project-prod-dq-orders", table_key = "orders", ruleset = "Rules = [ IsComplete \"order_id\" ]", ruleset_sha256 = "3b85b47fad5d44d7afc466173924e5b9bdfc548d617290a0c7d3cfa7de91f07a", evaluation_role_key = "quality-evaluation" }
    }
    emr = {
      name                   = "project-prod-emr"
      approved_release_label = "emr-7.12.0"
      subnet_keys            = ["private1", "private2"]
      endpoint_service_keys  = ["glue", "logs"]
      execution_role_key     = "emr-execution"
      cpu_vcpu               = 16
      memory_gb              = 64
      disk_gb                = 200
      idle_timeout_minutes   = 15
      read_locations         = { data-raw = "streaming/orders/" }
      write_locations        = { data-processed = "orders/" }
      catalog_table_keys     = ["orders"]
    }
  }
}

run "the_job_reads_the_reviewed_table" {
  command = plan
  assert {
    condition     = output.warehouse_processing_candidate.resources.catalog.database_name == "orders" && output.warehouse_processing_candidate.resources.emr.release_label == "emr-7.12.0" && !output.warehouse_processing_candidate.resources.emr.auto_start
    error_message = "Catalog and application come from one design, and the application starts nothing by itself."
  }
  assert {
    condition     = output.warehouse_processing_candidate.spark_job.entry_point == "s3://project-prod-s3-data-artifacts/spark/jobs/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/validate_parquet.py" && output.warehouse_processing_candidate.data_locations.read["data-raw"].prefix == "streaming/orders/" && !output.warehouse_processing_candidate.activation_permitted
    error_message = "The job is the reviewed version and reads the location of the table."
  }
}

run "a_table_changed_after_its_review_is_refused" {
  command = plan
  variables {
    warehouse_processing_design = {
      catalog = {
        database_name    = "orders"
        database_purpose = "data-processed"
        database_prefix  = "catalog/"
        tables = {
          orders = { purpose = "data-raw", prefix = "streaming/orders/", columns = [{ name = "order_id", type = "string" }, { name = "amount", type = "decimal(12,2)" }], partition_keys = [{ name = "day", type = "date" }], definition_sha256 = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd" }
        }
      }
      quality = {
        orders = { name = "project-prod-dq-orders", table_key = "orders", ruleset = "Rules = [ IsComplete \"order_id\" ]", ruleset_sha256 = "3b85b47fad5d44d7afc466173924e5b9bdfc548d617290a0c7d3cfa7de91f07a", evaluation_role_key = "quality-evaluation" }
      }
      emr = {
        name                   = "project-prod-emr"
        approved_release_label = "emr-7.12.0"
        subnet_keys            = ["private1", "private2"]
        endpoint_service_keys  = ["glue", "logs"]
        execution_role_key     = "emr-execution"
        cpu_vcpu               = 16
        memory_gb              = 64
        disk_gb                = 200
        idle_timeout_minutes   = 15
        read_locations         = { data-raw = "streaming/orders/" }
        write_locations        = { data-processed = "orders/" }
        catalog_table_keys     = ["orders"]
      }
    }
  }
  expect_failures = [var.warehouse_processing_design]
}

run "writing_into_the_source_is_refused" {
  command = plan
  variables {
    warehouse_processing_design = {
      catalog = {
        database_name    = "orders"
        database_purpose = "data-processed"
        database_prefix  = "catalog/"
        tables = {
          orders = { purpose = "data-raw", prefix = "streaming/orders/", columns = [{ name = "order_id", type = "string" }, { name = "amount", type = "decimal(12,2)" }], partition_keys = [{ name = "day", type = "date" }], definition_sha256 = "f16a786c7586fbda93fdc0edf3299cf22fe93beacea5bc8dddbec5448f407258" }
        }
      }
      quality = {
        orders = { name = "project-prod-dq-orders", table_key = "orders", ruleset = "Rules = [ IsComplete \"order_id\" ]", ruleset_sha256 = "3b85b47fad5d44d7afc466173924e5b9bdfc548d617290a0c7d3cfa7de91f07a", evaluation_role_key = "quality-evaluation" }
      }
      emr = {
        name                   = "project-prod-emr"
        approved_release_label = "emr-7.12.0"
        subnet_keys            = ["private1", "private2"]
        endpoint_service_keys  = ["glue", "logs"]
        execution_role_key     = "emr-execution"
        cpu_vcpu               = 16
        memory_gb              = 64
        disk_gb                = 200
        idle_timeout_minutes   = 15
        read_locations         = { data-raw = "streaming/orders/" }
        write_locations        = { data-raw = "streaming/orders/result/" }
        catalog_table_keys     = ["orders"]
      }
    }
  }
  expect_failures = [var.warehouse_processing_design]
}
