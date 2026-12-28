# VPC Flow Logs and Resolver query logs of the workload VPC.
#
# Flow records go to the network-logs bucket (versioned, long retention, nobody may delete
# an object). Query logs go to one KMS-encrypted log group, because name hunting and
# metric filters need them within minutes. Security Lake collects its own copy of both
# sources from the service side, so this module adds no second delivery to a SIEM.
#
# Evidence: Amazon VPC User Guide "Flow log records" (best-effort delivery, about ten
# minutes to S3); Route 53 Developer Guide "Resolver query logging"; provider
# documentation hashicorp/aws 6.72.0.

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  fields = [
    "version", "account-id", "interface-id", "srcaddr", "dstaddr", "srcport", "dstport", "protocol", "packets", "bytes",
    "start", "end", "action", "log-status", "vpc-id", "subnet-id", "instance-id", "tcp-flags", "type", "pkt-srcaddr",
    "pkt-dstaddr", "az-id", "pkt-src-aws-service", "pkt-dst-aws-service", "flow-direction", "traffic-path",
  ]
}

resource "aws_flow_log" "this" {
  vpc_id                   = var.vpc_id
  traffic_type             = "ALL"
  log_destination_type     = "s3"
  log_destination          = "${var.flow_log_bucket_arn}/vpc"
  max_aggregation_interval = 60
  log_format               = join(" ", [for f in local.fields : "$${${f}}"])

  destination_options {
    file_format                = "parquet"
    hive_compatible_partitions = true
    per_hour_partition         = true
  }

  tags = { Name = "${local.prefix}-flowlog", service = "flowlog" }
}

module "queries" {
  source = "../cloudwatch_logs"

  name              = "/${var.scope.project}/${var.scope.environment}/r53/queries"
  service           = "r53"
  retention_in_days = var.query_logs.retention_in_days
  kms_key_arn       = var.query_logs.kms_key_arn
}

resource "aws_route53_resolver_query_log_config" "this" {
  name            = "${local.prefix}-r53-queries"
  destination_arn = module.queries.log_group_arn
  tags            = { Name = "${local.prefix}-r53-queries", service = "r53" }
}

resource "aws_route53_resolver_query_log_config_association" "this" {
  resolver_query_log_config_id = aws_route53_resolver_query_log_config.this.id
  resource_id                  = var.vpc_id
}
