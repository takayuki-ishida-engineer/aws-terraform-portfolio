# Offline plan of the rights on data services with synthetic values and a mock provider.
mock_provider "aws" {
  override_data {
    target = data.aws_partition.current
    values = { partition = "aws" }
  }
}

variables {
  expected_scope  = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix     = "project-prod"
  application     = "orders"
  cluster_name    = "project-prod-eks"
  namespace       = "project-app"
  service_account = "project-orders"
  data_access = {
    objects = {
      uploads = { bucket_arn = "arn:aws:s3:::project-prod-s3-app-data", prefix = "orders/uploads/", access = "read_write", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" }
    }
    stream = {
      cluster_arn  = "arn:aws:kafka:ca-central-1:000000000000:cluster/project-prod-msk/00000000-0000-0000-0000-000000000000-1"
      write_topics = ["orders-created"]
      read_topics  = ["payments-settled"]
      group_names  = ["orders-settlement"]
      schemas      = true
    }
    queues = { orders = { arn = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-orders", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" } }
    topics = { events = { arn = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-orders", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" } }
  }
}

run "exact_resources_only" {
  command = plan
  assert {
    condition     = join(",", [for s in jsondecode(aws_iam_role_policy.workload.policy).Statement : s.Sid]) == "ListObjects1,UseObjects1,ObjectKey1,ConnectToCluster,WriteTopics,ReadTopics,OwnConsumerGroups,ReadSchemas,ReadOwnQueues,QueueKeys,PublishToTopics,TopicKeys"
    error_message = "One statement per right and none for an unused service."
  }
  assert {
    condition     = join(",", flatten([for s in jsondecode(aws_iam_role_policy.workload.policy).Statement : s.Resource if contains(["WriteTopics", "ReadTopics", "OwnConsumerGroups"], s.Sid)])) == "arn:aws:kafka:ca-central-1:000000000000:topic/project-prod-msk/00000000-0000-0000-0000-000000000000-1/orders-created,arn:aws:kafka:ca-central-1:000000000000:topic/project-prod-msk/00000000-0000-0000-0000-000000000000-1/payments-settled,arn:aws:kafka:ca-central-1:000000000000:group/project-prod-msk/00000000-0000-0000-0000-000000000000-1/orders-settlement"
    error_message = "Topics and groups are exact names of the one cluster."
  }
  assert {
    condition     = join(",", [for s in jsondecode(aws_iam_role_policy.workload.policy).Statement : s.Sid if contains(s.Resource, "*")]) == "ReadSchemas"
    error_message = "Only the schema reads, which support no resource, name all resources."
  }
}

run "a_reader_cannot_write" {
  command = plan
  variables {
    data_access = {
      objects = { reports = { bucket_arn = "arn:aws:s3:::project-prod-s3-app-data", prefix = "reports/", access = "read", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" } }
    }
  }
  assert {
    condition     = join(",", flatten([for s in jsondecode(aws_iam_role_policy.workload.policy).Statement : s.Action])) == "s3:ListBucket,s3:GetObject,kms:Decrypt"
    error_message = "Read access holds no write and no key generation."
  }
}

run "another_bucket_is_refused" {
  command = plan
  variables {
    data_access = {
      objects = { audit = { bucket_arn = "arn:aws:s3:::project-prod-s3-audit", prefix = "logs/", access = "read", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001" } }
    }
  }
  expect_failures = [var.data_access]
}

run "a_foreign_consumer_group_is_refused" {
  command = plan
  variables {
    data_access = {
      stream = {
        cluster_arn = "arn:aws:kafka:ca-central-1:000000000000:cluster/project-prod-msk/00000000-0000-0000-0000-000000000000-1"
        read_topics = ["payments-settled"]
        group_names = ["billing"]
      }
    }
  }
  expect_failures = [var.data_access]
}

run "a_dead_letter_queue_is_refused" {
  command = plan
  variables {
    data_access = {
      queues = { orders = { arn = "arn:aws:sqs:ca-central-1:000000000000:project-prod-sqs-orders-dlq", kms_key_arn = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002" } }
    }
  }
  expect_failures = [var.data_access]
}
