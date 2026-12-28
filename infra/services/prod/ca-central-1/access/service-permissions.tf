variable "service_permission_storage_reference" {
  type = object({
    schema_version        = number
    status                = string
    scope                 = object({ project = string, environment = string, partition = string, account_id = string, region = string })
    activation_permitted  = optional(bool)
    buckets               = map(object({ bucket_name = string, bucket_arn = string }))
    kms_domain_by_purpose = map(string)
  })
  default = null

  validation {
    condition = var.service_permission_storage_reference == null ? true : try(
      local.service_scope_valid && var.service_permission_storage_reference.scope == local.service_identity_scope &&
      var.service_permission_storage_reference.schema_version == 1 &&
      var.service_permission_storage_reference.status == "BLOCKED" &&
      var.service_permission_storage_reference.activation_permitted == false &&
      length(var.service_permission_storage_reference.buckets) > 0 &&
      length(distinct([for b in values(var.service_permission_storage_reference.buckets) : b.bucket_name])) == length(var.service_permission_storage_reference.buckets) &&
      alltrue([for purpose, b in var.service_permission_storage_reference.buckets :
        b.bucket_name == "${var.scope.project}-${var.scope.environment}-s3-${purpose}" &&
        b.bucket_arn == "arn:aws:s3:::${b.bucket_name}" &&
        (contains(["data-raw", "data-processed", "data-artifacts", "audit"], purpose) ?
        var.service_permission_storage_reference.kms_domain_by_purpose[purpose] == (purpose == "audit" ? "logs" : "data") : true)
      ]), false
    )
    error_message = "Require scoped storage names, ARNs and corresponding data or audit key domains."
  }
}

variable "service_permission_key_ref" {
  type    = object({ keys = map(object({ key_arn = string, alias_name = string })) })
  default = null

  validation {
    condition = var.service_permission_key_ref == null ? true : try(
      local.service_scope_valid &&
      toset(keys(var.service_permission_key_ref.keys)) == toset(["data", "logs", "ops", "backup", "security", "eks-secrets"]) &&
      length(distinct([for key in values(var.service_permission_key_ref.keys) : key.key_arn])) == 6 &&
      alltrue([for domain, key in var.service_permission_key_ref.keys :
        key.alias_name == "alias/${var.scope.project}-${var.scope.environment}-kms-${domain}" &&
        can(regex("^arn:aws:kms:${local.service_region_account}:key/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", key.key_arn))
      ]), false
    )
    error_message = "Require the six scoped customer keys and domain aliases."
  }
}

variable "service_permission_stream_ref" {
  type    = object({ msk_cluster_arn = string, topics = set(string) })
  default = null

  validation {
    condition = var.service_permission_stream_ref == null ? true : try(
      local.service_scope_valid &&
      can(regex("^arn:aws:kafka:${local.service_region_account}:cluster/[A-Za-z0-9][A-Za-z0-9-]{0,63}/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}-[0-9]+$", var.service_permission_stream_ref.msk_cluster_arn)) &&
      length(var.service_permission_stream_ref.topics) > 0 &&
      alltrue([for topic in var.service_permission_stream_ref.topics : can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", topic))]), false
    )
    error_message = "Require a scoped MSK cluster with full identifier and literal catalog topics."
  }
}

locals {
  service_s3_matrix = {
    msk_connect              = ["data-raw/write", "data-processed/write", "data-artifacts/read"]
    flink_application        = ["data-raw/write", "data-processed/write", "data-artifacts/read"]
    firehose_msk_destination = ["data-raw/write", "data-processed/write"]
    emr_serverless           = ["data-raw/read", "data-processed/read", "data-processed/write", "data-artifacts/read"]
    glue_data_quality        = ["data-raw/read", "data-processed/read"]
  }
  service_mwaa_logs = try(toset([for suffix in ["DAGProcessing", "Scheduler", "Task", "WebServer", "Worker"] :
    "airflow-${local.service_identity_roles.mwaa_execution.resource_name}-${suffix}"
  ]), toset([]))
}

variable "service_permission_design" {
  type = map(object({
    s3               = optional(list(object({ purpose = string, read_prefixes = optional(set(string), []), write_prefixes = optional(set(string), []), versioned_objects = optional(map(string), {}) })), [])
    kafka            = optional(object({ topic_names = set(string), group_names = set(string), connect_internal_topic_names = optional(set(string), []), connect_internal_group_names = optional(set(string), []) }))
    catalog_tables   = optional(map(set(string)), {})
    dq_ruleset_names = optional(set(string), [])
    log_group_names  = optional(set(string), [])
    mwaa_queue_arns  = optional(set(string), [])
    config_inventory = optional(bool, false)
    schema_registry  = optional(bool, false)
  }))
  default = null

  validation {
    # No PROD Helix grant or DEV event bus access until the E1 publisher contract is accepted.
    condition     = var.service_permission_design == null
    error_message = "M2a blocks service runtime grants."
  }

  validation {
    condition = var.service_permission_design == null ? true : try(
      local.service_scope_valid && length(var.service_permission_design) > 0 &&
      alltrue([for k, d in var.service_permission_design :
        contains(keys(local.service_identity_roles), k) &&
        d.config_inventory == (k == "config_recorder") && (!d.schema_registry || k == "flink_application") &&
        (d.kafka != null) == contains(["msk_connect", "flink_application", "firehose_msk_source"], k) &&
        (length(d.s3) > 0) == contains(keys(local.service_s3_matrix), k) &&
        (k == "firehose_msk_destination" ? length(d.s3) == 1 && length(d.s3[0].write_prefixes) == 2 : true) &&
        (!contains(["flink_application", "emr_serverless"], k) || contains(d.s3[*].purpose, "data-artifacts")) &&
        (!contains(["msk_connect", "flink_application", "emr_serverless"], k) || anytrue([for row in d.s3 : length(row.write_prefixes) > 0])) &&
        (k != "emr_serverless" || anytrue([for row in d.s3 : length(row.read_prefixes) > 0])) &&
        (contains(["config_recorder", "firehose_msk_source"], k) ? length(d.log_group_names) == 0 : true) &&
        length(d.log_group_names) <= 16 &&
        alltrue([for name in d.log_group_names : can(regex("^[A-Za-z0-9_./#-]{1,512}$", name))]) &&
        (k == "mwaa_execution" ? (
          d.log_group_names == local.service_mwaa_logs && length(d.mwaa_queue_arns) > 0 &&
          var.service_permission_key_ref.keys.data.key_arn != null &&
          alltrue([for arn in d.mwaa_queue_arns : can(regex("^arn:aws:sqs:${local.service_region_account}:airflow-celery-[A-Za-z0-9_-]{1,65}$", arn))])
        ) : length(d.mwaa_queue_arns) == 0) &&
        (k == "glue_data_quality" ? (
          d.catalog_tables == local.service_identity_roles[k].glue_tables && length(d.dq_ruleset_names) > 0 &&
          alltrue([for name in d.dq_ruleset_names : can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$", name))])
        ) : length(d.dq_ruleset_names) == 0 && (k == "emr_serverless" || length(d.catalog_tables) == 0)) &&
        length(flatten([for tables in values(d.catalog_tables) : tolist(tables)])) <= 64 &&
        alltrue([for db, tables in d.catalog_tables :
          can(regex("^[a-z][a-z0-9_]{0,62}$", db)) && length(tables) > 0 &&
          alltrue([for table in tables : can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$", table))])
        ])
      ]), false
    )
    error_message = "Require selected role-specific sections, exact catalog and logging scope, paired delivery prefixes and scoped MWAA queues."
  }

  validation {
    condition = var.service_permission_design == null ? true : try(alltrue([
      for k, d in var.service_permission_design :
      length(d.s3) <= 3 && length(distinct(d.s3[*].purpose)) == length(d.s3) &&
      length(flatten([for row in d.s3 : concat(tolist(row.read_prefixes), tolist(row.write_prefixes))])) <= 32 &&
      length(flatten([for row in d.s3 : keys(row.versioned_objects)])) <= 32 &&
      alltrue([for row in d.s3 :
        var.service_permission_storage_reference.buckets[row.purpose].bucket_arn != null &&
        var.service_permission_key_ref.keys.data.key_arn != null &&
        (row.purpose == "data-artifacts" ? (
          contains(local.service_s3_matrix[k], "data-artifacts/read") &&
          length(row.versioned_objects) > 0 && length(row.read_prefixes) + length(row.write_prefixes) == 0 &&
          alltrue([for o, version in row.versioned_objects :
            length(o) <= 1024 && can(regex("^[A-Za-z0-9_-][A-Za-z0-9._/-]*$", o)) && !strcontains(o, "//") && !can(regex("(^|/)[.][.]?(/|$)", o)) &&
            length(version) <= 1024 && can(regex("^[!-~]+$", version))
          ])
          ) : (
          length(row.versioned_objects) == 0 && length(row.read_prefixes) + length(row.write_prefixes) > 0 &&
          (length(row.read_prefixes) == 0 || contains(local.service_s3_matrix[k], "${row.purpose}/read")) &&
          (length(row.write_prefixes) == 0 || contains(local.service_s3_matrix[k], "${row.purpose}/write")) &&
          length(setintersection(row.read_prefixes, row.write_prefixes)) == 0 &&
          alltrue([for p in setunion(row.read_prefixes, row.write_prefixes) :
            can(regex("^[a-z0-9][a-z0-9/_=-]{0,199}/$", p)) && !strcontains(p, "//") &&
            alltrue([for q in setunion(row.read_prefixes, row.write_prefixes) : p == q || !startswith(p, q)])
          ])
        ))
      ])
    ]), false)
    error_message = "Require bounded disjoint literal prefixes or version-pinned artifact keys, scoped storage and a data key."
  }

  validation {
    condition = var.service_permission_design == null ? true : try(alltrue([
      for k, d in var.service_permission_design : d.kafka == null ? true : (
        length(d.kafka.topic_names) > 0 && length(setsubtract(d.kafka.topic_names, var.service_permission_stream_ref.topics)) == 0 &&
        (k != "firehose_msk_source" || length(d.kafka.topic_names) == 1) &&
        length(d.kafka.group_names) > 0 && length(d.kafka.group_names) + length(d.kafka.connect_internal_group_names) <= 16 &&
        alltrue([for g in setunion(d.kafka.group_names, d.kafka.connect_internal_group_names) :
          can(regex("^[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}$", g))
        ]) &&
        length(setintersection(d.kafka.topic_names, d.kafka.connect_internal_topic_names)) == 0 &&
        length(setintersection(d.kafka.group_names, d.kafka.connect_internal_group_names)) == 0 &&
        (k == "msk_connect" ? (
          alltrue([for n in d.kafka.connect_internal_topic_names : can(regex("^__amazon_msk_connect_[A-Za-z0-9._-]{1,228}$", n))]) &&
          alltrue([for n in d.kafka.connect_internal_group_names : can(regex("^(__amazon_msk_connect_|connect-).+$", n))])
        ) : length(d.kafka.connect_internal_topic_names) + length(d.kafka.connect_internal_group_names) == 0)
      )
    ]), false)
    error_message = "Require literal reviewed topics and groups, separate Connect internals and one Firehose source topic."
  }
}

locals {
  service_permissions = var.service_permission_design == null ? {} : var.service_permission_design
  service_cluster     = try(var.service_permission_stream_ref.msk_cluster_arn, null)
  service_cluster_id  = try(join("/", slice(split("/", local.service_cluster), 1, 3)), null)
  service_data_key    = try(var.service_permission_key_ref.keys.data.key_arn, null)
  service_s3_rows = { for k, d in local.service_permissions : k => flatten([
    for purpose, row in { for r in d.s3 : r.purpose => r } : [
      for access, prefixes in { read = row.read_prefixes, write = row.write_prefixes } : {
        purpose                      = purpose
        access                       = access
        bucket                       = var.service_permission_storage_reference.buckets[purpose].bucket_arn
        prefixes                     = sort(tolist(prefixes))
        versions                     = row.versioned_objects
      } if length(prefixes) > 0 || (access == "read" && length(row.versioned_objects) > 0)
    ]
  ]) }
  service_s3_permissions = { for k, rows in local.service_s3_rows : k => flatten([
    for i, row in rows : [
      [for j, p in row.prefixes : [
        {
          Sid      = "Location${i}P${j}"
          Action   = ["s3:GetBucketLocation"]
          Resource = [row.bucket]
        },
        {
          Sid       = "List${i}P${j}"
          Action    = ["s3:ListBucket"]
          Resource  = [row.bucket]
          Condition = { StringLike = { "s3:prefix" = [trimsuffix(p, "/"), "${p}*"] } }
        },
        {
          Sid = "Objects${i}P${j}"
          Action = row.access == "read" ? ["s3:GetObject"] : sort(concat(
            ["s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"],
            k == "firehose_msk_destination" ? ["s3:GetObject"] : []
          ))
          Resource = ["${row.bucket}/${p}*"]
        }
      ]],
      [for j, o in keys(row.versions) : {
        Sid       = "Version${i}O${j}"
        Action    = ["s3:GetObjectVersion"]
        Resource  = ["${row.bucket}/${o}"]
        Condition = { StringEquals = { "s3:VersionId" = row.versions[o] } }
      }],
      {
        Sid      = "DataKey${i}"
        Action   = row.access == "read" ? ["kms:Decrypt"] : ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = [local.service_data_key]
        Condition = {
          StringEquals = { "kms:ViaService" = "s3.${var.scope.region}.amazonaws.com" }
          StringLike = { "kms:EncryptionContext:aws:s3:arn" = sort(concat(
            [row.bucket], [for p in row.prefixes : "${row.bucket}/${p}*"], [for o in keys(row.versions) : "${row.bucket}/${o}"]
          )) }
        }
      }
    ]
  ]) }

  service_kafka_permissions = { for k, d in local.service_permissions : k => [
    {
      Sid = "Cluster"
      Action = concat(["kafka-cluster:Connect", "kafka-cluster:DescribeCluster"], k == "firehose_msk_source" ? [
        "kafka:DescribeCluster", "kafka:DescribeClusterV2", "kafka:GetBootstrapBrokers"
      ] : [])
      Resource = [local.service_cluster]
    },
    {
      Sid = "BusinessTopics"
      Action = sort(concat(["kafka-cluster:DescribeTopic", "kafka-cluster:ReadData"],
      k == "firehose_msk_source" ? ["kafka-cluster:DescribeTopicDynamicConfiguration"] : []))
      Resource = [for n in sort(tolist(d.kafka.topic_names)) : "arn:aws:kafka:${local.service_region_account}:topic/${local.service_cluster_id}/${n}"]
    },
    {
      Sid      = "ConsumerGroups"
      Action   = k == "firehose_msk_source" ? ["kafka-cluster:DescribeGroup"] : ["kafka-cluster:AlterGroup", "kafka-cluster:DescribeGroup"]
      Resource = [for n in sort(tolist(d.kafka.group_names)) : "arn:aws:kafka:${local.service_region_account}:group/${local.service_cluster_id}/${n}"]
    },
    {
      Sid      = "InternalTopics"
      Action   = ["kafka-cluster:CreateTopic", "kafka-cluster:DescribeTopic", "kafka-cluster:ReadData", "kafka-cluster:WriteData"]
      Resource = [for n in sort(tolist(d.kafka.connect_internal_topic_names)) : "arn:aws:kafka:${local.service_region_account}:topic/${local.service_cluster_id}/${n}"]
    },
    {
      Sid      = "InternalGroups"
      Action   = ["kafka-cluster:AlterGroup", "kafka-cluster:DescribeGroup"]
      Resource = [for n in sort(tolist(d.kafka.connect_internal_group_names)) : "arn:aws:kafka:${local.service_region_account}:group/${local.service_cluster_id}/${n}"]
    }
  ] if d.kafka != null }

  service_log_arns = { for k, d in local.service_permissions : k => [
    for g in sort(tolist(d.log_group_names)) : "arn:aws:logs:${local.service_region_account}:log-group:${g}"
  ] }
  service_metadata_permissions = { for k, d in local.service_permissions : k => [
    {
      Sid    = "Catalog"
      Action = ["glue:BatchGetPartition", "glue:GetDatabase", "glue:GetPartition", "glue:GetPartitions", "glue:GetTable"]
      Resource = length(d.catalog_tables) == 0 ? [] : sort(concat(
        ["${local.service_glue}:catalog"],
        [for db in keys(d.catalog_tables) : "${local.service_glue}:database/${db}"],
        flatten([for db, tables in d.catalog_tables : [for table in tables : "${local.service_glue}:table/${db}/${table}"]])
      ))
    },
    {
      # These two reads support no resource-level permission.
      Sid      = "Schemas"
      Action   = ["glue:GetSchemaByDefinition", "glue:GetSchemaVersion"]
      Resource = d.schema_registry ? ["*"] : []
    },
    {
      Sid      = "Quality"
      Action   = ["glue:GetDataQualityRuleset", "glue:GetDataQualityRulesetEvaluationRun", "glue:PublishDataQuality"]
      Resource = [for n in sort(tolist(d.dq_ruleset_names)) : "${local.service_glue}:dataQualityRuleset/${n}"]
    },
    {
      Sid      = "LogGroups"
      Action   = k == "mwaa_execution" ? ["logs:CreateLogGroup", "logs:DescribeLogStreams", "logs:GetLogGroupFields", "logs:GetLogRecord", "logs:GetQueryResults"] : ["logs:DescribeLogStreams"]
      Resource = local.service_log_arns[k]
    },
    {
      # The Spark and the Flink runtime look up their log group by name first.
      Sid      = "LogGroupNames"
      Action   = ["logs:DescribeLogGroups"]
      Resource = contains(["emr_serverless", "flink_application"], k) && length(d.log_group_names) > 0 ? ["arn:aws:logs:${local.service_region_account}:log-group:*"] : []
    },
    {
      Sid      = "LogStreams"
      Action   = k == "mwaa_execution" ? ["logs:CreateLogStream", "logs:GetLogEvents", "logs:PutLogEvents"] : ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource = [for arn in local.service_log_arns[k] : "${arn}:log-stream:*"]
    }
  ] }

  service_mwaa_permissions = { for k, d in local.service_permissions : k => [
    {
      Sid      = "Environment"
      Action   = ["airflow:PublishMetrics"]
      Resource = local.service_source_arns.mwaa_execution
    },
    {
      Sid      = "Celery"
      Action   = ["sqs:ChangeMessageVisibility", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:GetQueueUrl", "sqs:ReceiveMessage", "sqs:SendMessage"]
      Resource = sort(tolist(d.mwaa_queue_arns))
    },
    {
      Sid       = "Metrics"
      Action    = ["cloudwatch:PutMetricData"]
      Resource  = ["*"]
      Condition = { StringEquals = { "cloudwatch:namespace" = "AmazonMWAA" } }
    },
    {
      Sid      = "AccountReads"
      Action   = ["logs:DescribeLogGroups", "s3:GetAccountPublicAccessBlock"]
      Resource = ["*"]
    },
    {
      Sid       = "CeleryKey"
      Action    = ["kms:Decrypt", "kms:DescribeKey", "kms:Encrypt", "kms:GenerateDataKey"]
      Resource  = [local.service_data_key]
      Condition = { StringEquals = { "kms:ViaService" = ["s3.${var.scope.region}.amazonaws.com", "sqs.${var.scope.region}.amazonaws.com"] } }
    }
  ] if k == "mwaa_execution" }

  service_statements = { for k in keys(local.service_permissions) : k => {
    for s in concat(local.service_s3_permissions[k], try(local.service_kafka_permissions[k], []),
    local.service_metadata_permissions[k], try(local.service_mwaa_permissions[k], [])) :
    s.Sid => merge({ Effect = "Allow" }, s) if length(s.Resource) > 0
  } }
  service_runtime_json = { for k, statements in local.service_statements : k => jsonencode({
    Version   = "2012-10-17"
    Statement = [for sid in keys(statements) : statements[sid]]
  }) if length(statements) > 0 }
  service_config_policy = "arn:aws:iam::aws:policy/service-role/AWS_ConfigRole"
}

resource "aws_iam_role_policy" "service_runtime" {
  for_each = { for k, d in local.service_permissions : k => d if k != "config_recorder" }
  name     = "${var.scope.project}-${var.scope.environment}-policy-${replace(each.key, "_", "-")}-runtime"
  role     = aws_iam_role.service_execution[each.key].name
  policy   = local.service_runtime_json[each.key]

  lifecycle {
    precondition {
      condition     = try(length(local.service_runtime_json[each.key]) <= 10240, false)
      error_message = "Require a nonempty ASCII runtime policy within the combined role limit."
    }
  }
}

resource "aws_iam_role_policy_attachment" "config_inventory" {
  for_each   = { for k, d in local.service_permissions : k => d if k == "config_recorder" && d.config_inventory }
  role       = aws_iam_role.service_execution[each.key].name
  policy_arn = local.service_config_policy
}

output "service_permission_reference_candidate" {
  precondition {
    condition = try(alltrue([for k in keys(local.service_permissions) :
      contains(keys(local.service_identity_roles), k) &&
      aws_iam_role.service_execution[k].permissions_boundary == var.service_identity_boundary_reference.policy_arn &&
      length(trimspace(var.service_identity_boundary_reference.policy_arn)) > 0 &&
      can(regex("^[a-f0-9]{64}$", var.service_identity_boundary_reference.receipt_sha256))
    ]), false)
    error_message = "Each runtime policy must match its own role and reviewed boundary."
  }
  value = {
    schema_version       = 1
    scope                = local.service_identity_scope
    status               = "BLOCKED"
    activation_permitted = false
    roles = { for k, d in local.service_permissions : k => {
      role_arn                    = aws_iam_role.service_execution[k].arn
      trust_sha256                = sha256(aws_iam_role.service_execution[k].assume_role_policy)
      boundary_sha256             = var.service_identity_boundary_reference.policy_sha256
      policy_sha256               = try(sha256(local.service_runtime_json[k]), null)
      resource_scopes             = { for sid, s in local.service_statements[k] : sid => s.Resource }
      config_inventory_policy_arn = d.config_inventory ? local.service_config_policy : null
    } }
    s3_kms_requirements = flatten([for k, rows in local.service_s3_rows : [for row in rows : {
      role_key   = k
      role_arn   = aws_iam_role.service_execution[k].arn
      purpose    = row.purpose
      access     = row.access
      bucket_arn = row.bucket
      key_arn    = local.service_data_key
    }]])
    blockers = sort([
      "Q3_ACTIVATION_PENDING", "B10_PRODUCER_BINDING_PENDING", "BOUNDARY_AND_PASSROLE_REVIEW_PENDING",
      "CONFIG_VERSION_AND_DELIVERY_PENDING", "MSK_GENERATED_NAMES_PENDING", "FIREHOSE_TRUST_AND_GROUP_PENDING",
      "FLINK_ENI_PENDING", "GLUE_DQ_RESOURCE_SUPPORT_PENDING", "EMR_APPLICATION_AND_SEARCH_PENDING",
      "ARTIFACT_VERSION_FETCH_PENDING", "MWAA_QUEUE_METRICS_AND_RECEIPT_PENDING", "STORAGE_AND_KMS_READBACK_PENDING"
    ])
  }
}
