# Pre-implementation (local branch asset): DynamoDB gateway VPC endpoint.
#
# Architecture 01 "DynamoDB endpoint if needed" (Ops state tables). Created beside
# the Core vpc module so its addresses and checker stay unchanged. Gateway endpoints
# have no hourly or data processing charge (Amazon VPC pricing), and keep DynamoDB
# traffic off the NAT gateway. Same policy discipline as the Core S3 gateway endpoint:
# Principal "*" narrowed by mandatory aws:PrincipalArn role conditions, explicit
# table ARNs and data-plane actions only.

resource "aws_vpc_endpoint" "this" {
  vpc_id            = var.vpc_id
  vpc_endpoint_type = "Gateway"
  service_name      = "com.amazonaws.${var.expected_scope.region}.dynamodb"
  policy            = var.policy_json
  route_table_ids   = sort(tolist(var.route_table_ids))
  tags              = merge(var.tags, { Name = "${var.name_prefix}-vpce-dynamodb", service = "vpce" })
}
