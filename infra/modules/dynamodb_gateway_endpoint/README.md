# dynamodb_gateway_endpoint (pre-implementation asset)

DynamoDB gateway VPC endpoint (Architecture 01 "DynamoDB endpoint if needed"). Called
by the database Closed Draft root (input `dynamodb_gateway_endpoint`, null by default).
The Core `vpc` module is unchanged. Local-branch asset: offline mock tests only.

| Resource | Name |
| --- | --- |
| `aws_vpc_endpoint.this` | `<prefix>-vpce-dynamodb` |

## Effective configuration

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| Endpoint type | Gateway | Module Fixed | No hourly or data processing charge (Amazon VPC pricing); keeps DynamoDB traffic off NAT |
| `route_table_ids` | explicit private tables | Required input | Public and database tables get no DynamoDB route |
| `policy_json` | validated | Required input | Allow only; `Principal "*"` narrowed by mandatory same-account `aws:PrincipalArn` role conditions; explicit same-account ca-central-1 table/index ARNs; item-level data-plane actions only |

Outputs: `endpoint_id`, `prefix_list_id` (for client security group egress rules).

Production checks: the client roles and tables named in the policy; DynamoDB IAM
policies still apply in addition to the endpoint policy.
