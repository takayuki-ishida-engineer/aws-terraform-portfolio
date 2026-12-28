# Rights of one application on the shared data services: object prefixes, topics and
# consumer groups, queues and notification topics. Every entry names exact resources of
# the own account and environment. Null gives no right and leaves older plans unchanged.
#
# A search domain grants the role in its own domain policy (module opensearch) and names its
# indexes in the role mapping (data/search-roles), so no search right stands here. The
# operations tables stay closed for applications.
#
# Evidence: Amazon MSK Developer Guide "Semantics of IAM authorization policy actions"
# (WriteDataIdempotently is a right on the cluster); Service Authorization Reference for AWS
# Glue (the two schema reads support no resource-level permission); Amazon SQS and Amazon SNS
# Developer Guides "Key management" (a publisher generates and decrypts a data key, a
# consumer decrypts it); Amazon S3 User Guide "S3 Bucket Keys" (encryption context).

variable "data_access" {
  description = "Data services of the application. objects: prefix of the app-data bucket with read, write or read_write. stream: exact topics and groups of one MSK cluster. queues and topics have the shape of the output access of application_messaging."
  type = object({
    objects = optional(map(object({ bucket_arn = string, prefix = string, access = string, kms_key_arn = string })), {})
    stream = optional(object({
      cluster_arn  = string
      write_topics = optional(set(string), [])
      read_topics  = optional(set(string), [])
      group_names  = optional(set(string), [])
      schemas      = optional(bool, false)
    }))
    queues = optional(map(object({ arn = string, kms_key_arn = string })), {})
    topics = optional(map(object({ arn = string, kms_key_arn = string })), {})
  })
  default = null

  validation {
    condition = var.data_access == null ? true : (
      var.identity_kind == "application" &&
      length(var.data_access.objects) + length(var.data_access.queues) + length(var.data_access.topics) + (var.data_access.stream == null ? 0 : 1) > 0
    )
    error_message = "data_access belongs to an application and names at least one data service."
  }
  validation {
    condition = var.data_access == null ? true : alltrue([for o in values(var.data_access.objects) :
      o.bucket_arn == "arn:aws:s3:::${var.name_prefix}-s3-app-data" && contains(["read", "write", "read_write"], o.access) &&
      can(regex("^[a-z0-9][a-z0-9/_=-]{0,199}/$", o.prefix)) && !strcontains(o.prefix, "//")
    ])
    error_message = "objects names the app-data bucket of this environment, one literal prefix with a closing slash, and read, write or read_write."
  }
  validation {
    condition = try(var.data_access.stream, null) == null ? true : (
      can(regex("^arn:aws:kafka:${var.expected_scope.region}:${var.expected_scope.account_id}:cluster/[A-Za-z0-9][A-Za-z0-9-]{0,63}/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}-[0-9]+$", var.data_access.stream.cluster_arn)) &&
      length(var.data_access.stream.write_topics) + length(var.data_access.stream.read_topics) > 0 &&
      alltrue([for t in setunion(var.data_access.stream.write_topics, var.data_access.stream.read_topics) : can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", t))]) &&
      (length(var.data_access.stream.read_topics) == 0) == (length(var.data_access.stream.group_names) == 0) &&
      alltrue([for g in var.data_access.stream.group_names : can(regex("^${var.application}(-[a-z0-9]+)*$", g))])
    )
    error_message = "stream names one cluster of this account and literal topics. A reader has its own consumer groups, whose names start with the application."
  }
  validation {
    condition = var.data_access == null ? true : alltrue(concat(
      [for q in values(var.data_access.queues) : can(regex("^arn:aws:sqs:${var.expected_scope.region}:${var.expected_scope.account_id}:${var.name_prefix}-sqs-[a-z0-9-]+$", q.arn)) && !endswith(q.arn, "-dlq")],
      [for t in values(var.data_access.topics) : can(regex("^arn:aws:sns:${var.expected_scope.region}:${var.expected_scope.account_id}:${var.name_prefix}-sns-[a-z0-9-]+$", t.arn))],
    ))
    error_message = "queues and topics are exact ARNs of this environment. A dead letter queue is emptied only by the approved runbook."
  }
  validation {
    condition = var.data_access == null ? true : alltrue([
      for key in concat(values(var.data_access.objects)[*].kms_key_arn, values(var.data_access.queues)[*].kms_key_arn, values(var.data_access.topics)[*].kms_key_arn) :
      can(regex("^arn:aws:kms:${var.expected_scope.region}:${var.expected_scope.account_id}:key/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", key))
    ])
    error_message = "Every key is an exact key ARN of this account and Region."
  }
}

locals {
  access_objects = try([for k in sort(keys(var.data_access.objects)) : var.data_access.objects[k]], [])
  access_queues  = try(values(var.data_access.queues), [])
  access_topics  = try(values(var.data_access.topics), [])
  access_stream  = try(var.data_access.stream, null)
  access_kafka   = "arn:aws:kafka:${local.region}:${local.account}"
  access_cluster = try(split(":cluster/", local.access_stream.cluster_arn)[1], "none")

  # A statement without a resource is left out.
  data_statements = [for statement in flatten([
    [for i, o in local.access_objects : [
      {
        Sid       = "ListObjects${i + 1}"
        Effect    = "Allow"
        Action    = ["s3:ListBucket"]
        Resource  = o.access == "write" ? [] : [o.bucket_arn]
        Condition = { StringLike = { "s3:prefix" = ["${o.prefix}*"] } }
      },
      {
        Sid      = "UseObjects${i + 1}"
        Effect   = "Allow"
        Action   = concat(o.access == "read" ? [] : ["s3:AbortMultipartUpload", "s3:PutObject"], o.access == "write" ? [] : ["s3:GetObject"])
        Resource = ["${o.bucket_arn}/${o.prefix}*"]
      },
      {
        Sid      = "ObjectKey${i + 1}"
        Effect   = "Allow"
        Action   = concat(["kms:Decrypt"], o.access == "read" ? [] : ["kms:GenerateDataKey"])
        Resource = [o.kms_key_arn]
        Condition = {
          StringEquals = { "kms:ViaService" = "s3.${local.region}.amazonaws.com" }
          StringLike   = { "kms:EncryptionContext:aws:s3:arn" = [o.bucket_arn, "${o.bucket_arn}/${o.prefix}*"] }
        }
      },
    ]],
    [for s in [local.access_stream] : [
      {
        Sid      = "ConnectToCluster"
        Effect   = "Allow"
        Action   = concat(["kafka-cluster:Connect"], length(s.write_topics) == 0 ? [] : ["kafka-cluster:WriteDataIdempotently"])
        Resource = [s.cluster_arn]
      },
      {
        Sid      = "WriteTopics"
        Effect   = "Allow"
        Action   = ["kafka-cluster:DescribeTopic", "kafka-cluster:WriteData"]
        Resource = [for t in sort(tolist(s.write_topics)) : "${local.access_kafka}:topic/${local.access_cluster}/${t}"]
      },
      {
        Sid      = "ReadTopics"
        Effect   = "Allow"
        Action   = ["kafka-cluster:DescribeTopic", "kafka-cluster:ReadData"]
        Resource = [for t in sort(tolist(s.read_topics)) : "${local.access_kafka}:topic/${local.access_cluster}/${t}"]
      },
      {
        Sid      = "OwnConsumerGroups"
        Effect   = "Allow"
        Action   = ["kafka-cluster:AlterGroup", "kafka-cluster:DescribeGroup"]
        Resource = [for g in sort(tolist(s.group_names)) : "${local.access_kafka}:group/${local.access_cluster}/${g}"]
      },
      {
        Sid      = "ReadSchemas"
        Effect   = "Allow"
        Action   = ["glue:GetSchemaByDefinition", "glue:GetSchemaVersion"]
        Resource = s.schemas ? ["*"] : []
      },
    ] if s != null],
    [
      {
        Sid      = "ReadOwnQueues"
        Effect   = "Allow"
        Action   = ["sqs:ChangeMessageVisibility", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:GetQueueUrl", "sqs:ReceiveMessage"]
        Resource = sort(local.access_queues[*].arn)
      },
      {
        Sid       = "QueueKeys"
        Effect    = "Allow"
        Action    = ["kms:Decrypt"]
        Resource  = sort(distinct(local.access_queues[*].kms_key_arn))
        Condition = { StringEquals = { "kms:ViaService" = "sqs.${local.region}.amazonaws.com" } }
      },
      {
        Sid      = "PublishToTopics"
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = sort(local.access_topics[*].arn)
      },
      {
        Sid       = "TopicKeys"
        Effect    = "Allow"
        Action    = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource  = sort(distinct(local.access_topics[*].kms_key_arn))
        Condition = { StringEquals = { "kms:ViaService" = "sns.${local.region}.amazonaws.com" } }
      },
    ],
  ]) : statement if length(statement.Resource) > 0]
}
