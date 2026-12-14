# DEV network foundation — candidate V2

This is a usable Terraform root with required deployment inputs and credential-free
mock evidence. It has not been deployed or approved for AWS/Live execution. It does
not connect the independent serverless-api root or implement EKS/STG/PROD.
**V1-C01 acceptance is still required before this PR merges.**

## Input values (Step 1 item 3)

Values follow the [deployment configuration](../../../../../docs/deployment-configuration.md#1-where-values-live). The committed
`terraform.tfvars` holds every required input; environment-specific inputs there
are documented placeholders. Copy `local.auto.tfvars.example` to the untracked
`local.auto.tfvars` and set the real values: `project` and `aws_account_id`. The
[local workflow](../../../../../scripts/local-workflow/README.md) preflight refuses a plan or apply while any of them is
missing locally or still a placeholder. Full CI plans this root with the committed
values under mocks. Never put a credential or secret value in any tfvars file.
State is local by default; for the optional S3 backend copy
`backend_override.tf.example` and `backend.s3.tfbackend.example` (both stay
untracked once copied) and run `run.py <root> migrate-state`.

| Committed value | Setting |
| --- | --- |
| VPC | `10.40.0.0/16`, `per_az` routing, active workload AZ `ca-central-1a` |
| Private subnets | `private1` `10.40.1.0/24` (a), `private2` `10.40.2.0/24` (b) |
| Public subnets | `public1` `10.40.10.0/24` (a), `public2` `10.40.11.0/24` (b) |
| NAT | One NAT gateway in `ca-central-1a` (`public1`) serving the active AZ |
| S3 gateway endpoint | Not enabled (`gateway_endpoints` omitted; Module Default). ECR image layers use presigned S3 URLs that the module's legacy mandatory role-ARN endpoint policy would deny, so nodes reach S3 through the NAT gateway |
| Interface endpoints | `ec2`, `ecr.api`, `ecr.dkr`, `logs`, `sts` for EKS nodes (finding F16), `elasticloadbalancing` for the AWS Load Balancer Controller (finding F21) and `ssm`, `ssmmessages`, `ec2messages` for Session Manager on the developer access host (item 5): nine endpoints in `private1` (active AZ only), private DNS, AWS default endpoint policy, security group `<project>-dev-sg-vpce` allowing only TCP 443 from `10.40.0.0/16`; billed per endpoint-hour plus per GB |
| Shared private route table | Not created in `per_az` routing (finding F8) |

## Ownership and configuration

Root owns the fixed ca-central-1 AWS provider, allowed_account_ids guard, local
backend, environment selection and the committed dependency lock. It calls exactly
one coherent [VPC child](../../../../modules/vpc/README.md), module.network; it owns
no additional resource outside that child. One network state/custodian/writer must
be approved externally before deployment. No resources may be double-managed or
imported without separate state/ownership approval. STG/PROD remote backends remain
OPEN and unimplemented.

| Input | Type / default | Requirement |
| --- | --- | --- |
| aws_account_id | string, required | Exactly 12 digits; separately approve a dedicated non-management workload account. Syntax/account guard is not evidence that an account exists or is authorized |
| project | string, required | Project token for names and the `project` tag; placeholder `project`. 1–10 lowercase letters, digits or `-`, starts with a letter, no `aws`, `amazon` or `cognito`. Names use `<project>-dev` |
| vpc_cidr | string, required | Approved canonical IPv4 /16–/28; no allocation chosen in production source |
| private_subnets | map(object({cidr_block=string, availability_zone=string})), required | Nonempty; keys `private1`, `private2`, ... (the tier number in names); validated contained/nonoverlapping subnets |
| public_subnets | Same object map, required nonempty | Keys `public1`, `public2`, ...; explicit NAT hosting public subnet allocation; automatic public IP assignment stays false |
| active_workload_az | string, required | One configured private ca-central-1 AZ; real enabled AZ/quota support must be verified externally |
| nat | object({public_subnet_key_by_nat_az=map(string), nat_az_by_private_az=map(string)}), required | Exactly one NAT in the active workload AZ and an explicit same-AZ route for it; every additional cross-AZ consumer is visible in the map |
| gateway_endpoints | Child S3 map/object contract, default {} | Only actual reviewed S3 traffic, selected private AZ tables and explicit legacy read-only or structured endpoint policy; no enabled endpoint by default |
| interface_endpoints | Optional object with services, subnet_keys, ingress_mode, source_private_subnet_keys and policy_bindings, default null | See Interface access and policy inputs below for the per_az contract |
| tags | map(string), default {} | Optional extra tags; must not set `project`, `env`, `service`, `managed` or `Name`, which provider `default_tags` and the child own |

| Effective configuration source | Values |
| --- | --- |
| Root Override | per_az mode; `name_prefix = <project>-dev`; required account/subnet/AZ/NAT inputs; committed `interface_endpoints` with the nine reviewed services in `private1` (child default `null`); expected_scope aws/ca-central-1/required account; provider `default_tags` project=`<project>`, env=dev, managed=terraform; child `tags` = caller extra tags only |
| Module Default | No S3 endpoint when gateway_endpoints is omitted; caller tags empty |
| Module Fixed | DNS support/hostnames true, IPv6/automatic public IPs false; interface endpoints with private DNS, optional scoped policies and shared HTTPS ingress (VPC by default or selected private subnets); no shared private table in per_az routing (finding F8), per-AZ selected tables, zonal/public NAT, explicit NAT-only private defaults and IGW public default |
| Root Fixed | Local backend, Terraform ~>1.17.0, AWS ~>6.72.0, lock selects 6.72.0; no provider credential or assume-role configuration |

Input values follow the [deployment configuration](../../../../../docs/deployment-configuration.md#1-where-values-live):
a committed `terraform.tfvars` with placeholders and an untracked
`local.auto.tfvars` for real environment values (see [Input values](#input-values-step-1-item-3)). Names
and tags follow sections 4 and 5 of that document. Never put credentials or secret
values in any tfvars file. Synthetic complete fixtures in
[tests](tests/network.tftest.hcl) are mock-only, not approved deployment allocation.

The legacy S3 Gateway policy requires `Principal="*"` with mandatory
`Condition.ArnEquals["aws:PrincipalArn"]` selecting literal approved IAM role ARNs
in the expected account (one string or a nonempty list). The child rejects an
unconditioned wildcard, Principal.AWS objects, empty conditions/roles, foreign or
wildcard roles, unsupported operators/keys and malformed policies. Read-only action,
bucket/object scope and action/resource checks remain enforced. See the
[full child contract](../../../../modules/vpc/README.md#v2-extension-contract--candidate-pending-independent-review)
and [official gateway requirements](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html).
ArnEquals itself supports wildcards in AWS; the module bans them in role values.
Role sessions match their IAM role ARN, not the STS session ARN. This endpoint
filter does not replace identity/bucket policies or prove effective authorization.

## Routing and actual resource inventory

Every private subnet selects its actual AZ table. Multiple keys in an AZ share
that table. Unmapped extra AZs have no NAT default; every egress-requiring platform
flow must be reviewed explicitly. Additional DEV cross-AZ sharing needs recorded
cost/failure approval; its presence in an input map does not grant that approval.
Future STG/PROD roots must enforce same-AZ NAT per active workload AZ and sufficient
surviving capacity; the child intentionally does not infer environment policy.

With n private subnets, m public subnets, a distinct private AZs, r explicitly
mapped private AZs, e selected S3 endpoint (0/1) and i interface endpoints, this root
has **5+2(n+m)+a+r+e** managed resources, plus **2+i** for legacy interface endpoints
or **1+i+s** for scoped endpoints with s source subnets:

| Child address template (module.network prefix) | Count / ownership |
| --- | --- |
| aws_vpc.this | 1 |
| aws_subnet.private[key] / aws_subnet.public[key] | n / m |
| aws_internet_gateway.this[0] | 1 |
| aws_route_table.private[0] | 0 in per_az routing (finding F8) |
| aws_route_table.public[0] | 1, inline IGW IPv4 default |
| aws_route_table_association.private[key] / public[key] | n / m; actual selected subnet/table IDs |
| aws_route_table.private_by_az[AZ] | a; no inline route owner |
| aws_eip.nat[active AZ] / aws_nat_gateway.this[active AZ] | 1 each; actual allocation/subnet references; fixed zonal/public |
| aws_route.private_nat[private AZ] | r; actual NAT target, explicit IPv4 default |
| aws_vpc_endpoint.gateway["s3"] | e; exclusive explicit table associations and reviewed policy |
| aws_security_group.endpoints[0] / aws_vpc_security_group_ingress_rule.endpoints_https[0] | 1 shared group when selected, 1 VPC HTTPS rule in legacy mode only |
| aws_vpc_security_group_ingress_rule.endpoints_https_scoped[key] | 1 HTTPS rule per source subnet in scoped mode only |
| aws_vpc_endpoint.interface[service] | i; selected private subnets, the endpoint group, private DNS, AWS default policy |

Mock fixtures observe 16 resources for the two-private/two-public-AZ foundation,
17 with an explicit second-AZ shared NAT route, 17 with the selected S3 endpoint,
and 27 with the committed values (the foundation plus the endpoint group, its rule
and nine interface endpoints, finding F21). These are fixture inventories, not
fixed deployed sizing. Apart from the endpoint group, no security groups, custom NACL, NetworkPolicy, NLB, EKS or application resources exist
in this root. Workload isolation and real reachability need separately approved
controls/evidence. EKS control-plane subnets still need AWS multi-AZ/IP requirements
before any future platform work, regardless of the single active DEV worker AZ.

## Candidate output interface

The `network` output is a non-secret object of actual resource-backed fields:

- interface_version=1, routing_mode=per_az and root scope
  (environment/partition/Region/account expectation; not authentication).
- vpc_id, vpc_cidr, private_subnet_ids, public_subnet_ids, subnet_azs.
- private_route_table_ids_by_az, private_route_table_ids_by_subnet,
  public_route_table_id, internet_gateway_id.
- nat_gateway_ids_by_az, nat_eips_by_az (allocation_id/public_ip), endpoint_ids.gateway.
- private_route_table_id=null — **candidate V1-C01**, not automatic acceptance.

Actual VPC ARN/ID has a child postcondition matching expected account/Region.
Legacy callers retain the old singular ID and all original resource addresses.
No current serverless root interfaces or R1/R2 moves change. No real state migration
is verified. Existing users need an authorized external plan and reviewed routing
cutover before opting in; creation mocks do not prove no replacement/disruption.

Pre-implementation additions (local branch, unverified; committed values keep them
off):

| Input | Effective value | Source | Output |
| --- | --- | --- | --- |
| `inspection` | Null keeps the existing routing layout. Protection excludes private direct NAT before endpoint binding. | Root Override (null) | `network_inspection`, `network_inspection_candidate` |
| `database_tier` | null. When set: dedicated DB subnets in two or more AZs, local-route-only route table | Root Override (null) | `network_data_tier` |
| `dynamodb_gateway_endpoint` | null. When set: gateway endpoint on the private route tables (all, or the AZs in `route_table_azs`), validated same-account policy | Root Override (null) | `network_data_tier` |
| `interface_endpoints` | the vpc module accepts the extended service list (eks, eks-auth, monitoring, xray, acm-pca, sqs, secretsmanager, kms, aps-workspaces, grafana-workspace, kinesis-firehose, redshift-serverless, grafana, oidc-eks) | Module Default list; root value unchanged | `network.endpoint_ids` |

The extra outputs are additive; `network` and `network_v2` keep their shape.

Output publication/access/freshness/versioning/custodian decisions stay OPEN.
This root does not publish a manifest, create a configuration service or consume
terraform_remote_state. Giving a consumer state access can expose the whole
snapshot, not merely outputs. Protect local state/plans/identity metadata; never
commit them or use a shared state writer.

## Offline checks and future operational boundary

After init with the committed readonly lock, run fmt/validate and the native suite:
15 passes (six complete positive integration plans, including
`tests/committed.tftest.hcl`, which plans the committed `terraform.tfvars` without
setting any variable, and nine intentional input rejections), plus seven independently failed missing-required-input processes and seven
Root-to-child security-input rejection processes (NAT AZ/Region, broad S3 actions,
unconditioned wildcard, old Principal object, foreign role and IfExists condition).
The shared [actual-plan checker](../../../../modules/vpc/tests/check_network_configuration.py)
verifies complete resources, bindings, policy, outputs and fixed security settings;
84 semantic mutations (42 of them on the committed plan: private DNS, region,
subnet and security group for each of the nine interface endpoints, the endpoint
rule source, and the `elasticloadbalancing` endpoint's VPC, tags, presence and
record drift), 22 capture
faults and 14 source/reference/account/backend and committed-test mutations
must be detected. Independent policy-structure validation also detects 33 cases
where plan and fixture contain the same invalid policy. The fourth positive case substitutes distinct computed IDs to
verify real resource/output references. Required-input failures and partial rejected plans are not
successful network topologies. Test identity/CIDR/IP fixtures are synthetic.

GitHub Actions initializes this root plus the existing root and eight children:
ten configurations sharing one locked AWS binary. Full existing Terraform/Python/
IAM/guardrail regressions remain mandatory; aggregate native expectation is 560
(491 baseline - 16 old VPC + 75 VPC + 10 network). The existing 153 Python toolkit
tests are unchanged; mutations and the fourteen rejected-input processes are separate.
Counts describe the reviewed test contract; completed exact-HEAD CI is reviewed
independently and is not claimed here.

Future deployment still needs real account/identity, IP/AZ/service/quota allocation,
state protection/backups/writer ownership, approved S3 policy/traffic, NAT/EIP/
cross-AZ pricing and workload capacity, input-file review and authenticated external
plan review. No AWS credentials or authenticated AWS plan/state/deployment is allowed
in Codex Cloud. Public-path readiness dependencies order NAT creation; associations
wait for routes/endpoint lists. Real cutover/rollback and complete teardown ordering
must still be reviewed externally. NAT must delete before EIP release; inventory
routes, endpoint routes/ENIs and the retained shared table, not just billed NATs.

All G01–G07 remain OPEN. DEV Live requires separate authorization, maximum cumulative
actual JPY 10,000, complete testing and verified cleanup within 72 hours and no
retained charge-generating exercise resources. Secret 30-day recovery remains an
unresolved full-teardown blocker. This PR creates no AWS resource or Live evidence.

## Protected egress staging

`network_inspection` retains its four fields. `network_inspection_candidate`
adds the root scope and interface version 1 to the module's routing intent.
It identifies protected subnets and distinguishes pending from endpoint-bound
AZs. This local candidate cannot authorize activation or replace a registered
interface or trusted V2 receipt. Base topology precedes firewall endpoints
to avoid a circular dependency. Patch 0009 remains unadopted.

| Inspection intent | Protected AZs | Bound endpoints | Direct NAT in protected AZs | Firewall default and public return |
| --- | --- | --- | --- | --- |
| Null | None | None | Existing layout unchanged | None |
| Preparation | a, b | None | None | None |
| Partial | a, b | a | None | a only |
| Complete candidate | a, b | a, b | None | Same-AZ paths in both |
| Endpoint b withdrawn | a, b | a | None | Only a retains the path |
| Mixed | a | a or none | None | a only when bound. Explicit non-protected routes remain unchanged |

Every private subnet sharing a protected AZ table is affected. Requesting
inspection removes its direct NAT default even while the endpoint is pending.
Only a bound AZ gets a firewall default and a public return route per private
subnet. The firewall subnet uses same-AZ NAT. Supplied endpoint IDs describe
intent only. Local routes and service endpoints need separate controls.

A retained NAT gateway cannot ensure reachability. DEV ECR image layers
currently depend on presigned S3 downloads through NAT. These and other
dependencies can fail during preparation, replacement or endpoint withdrawal.
Resolve private S3 access separately. Never widen the allowlist or restore
direct NAT as an automatic fallback.

Before any separately approved cutover, quiesce affected workloads and plan
rollback. Stage the network and inspection subnets, attach the strict policy
to the intended firewall, independently verify subnet, endpoint, policy and
logging readiness, then reconcile route ownership and symmetric paths before
authorizing consumers. Replacement and deletion can disrupt traffic. No
atomic cutover or failover is guaranteed. B09/B10 must reject null inspection
or downgrade while protected routes are selected or consumers remain active.
Source inputs cannot detect prior state or out-of-band drift.

## Private S3 connectivity candidate (08A-2)

Committed DEV still uses NAT for ECR-signed S3 layers. The commented examples
in `local.auto.tfvars.example` illustrate the
[child policy contract](../../../../modules/vpc/README.md#structured-s3-gateway-candidate-08a-2).
They provide no allocations or usable identities. Never provision a role or
bucket from fixture values. The existing root forwards the selected input
unchanged to the VPC module, which owns validation and the existing gateway.

1. Network Base can express ECR-only bootstrap with empty bindings and
   `ecr_layer_download = true`. O-SEC-B08A2-01 confines unconditional
   Principal access to GetObject on the ca-central-1 Starport layer bucket.
   Both private DNS ECR API and DKR endpoints must cover every selected AZ.
2. Storage and Identity producers supply actual role, owner, bucket, Region,
   prefix and reviewed action subsets. Only structured bindings can request
   scoped writes and only ECK can request deletion. B08B must establish bucket
   ownership, TLS, encryption, bucket policy, IAM and KMS authorization.
3. B09 projects required services and routes from existing Technology Selection.
   B08A and B09/B10 must establish actual workload AZ/table coverage, private DNS,
   SDK paths and Region, service availability, repository binding, node/Pod
   HTTPS SG access to the actual S3 prefix list, interface policies, least
   privilege SGs and subnet/three-AZ layout. Reject uncovered workloads and
   unsafe removal of gateway or inspection inputs.
4. B10 must reject duplicate keys and unknown fields before Terraform object
   conversion can discard them. Bind scope, selection anchor, commit/tree,
   generation, producer snapshots, route coverage and configured policy digest
   through the existing catalog and trusted handoff to this same root and writer.
   No alternate state, orchestrator or repeated-apply workaround is authorized.
5. Deployment order, transition and rollback require separate approval after
   security, operational and test gates. Endpoint creation can interrupt S3
   connections and policy updates cannot guarantee uninterrupted access.

`network_endpoint_connection_candidate` wraps scope and connection with
activation disabled. It leaves `network` and `network_v2` unchanged and is
unpublished. The configured digest is neither a V2 signature nor evidence of
installed policy. Available state alone cannot establish readiness. The private
AZ table map excludes the separately reported inline warehouse table. DB isolation remains intact.

O-23 and 08A-1 remain in force. Matching S3 prefix-list traffic avoids the
firewall/NAT default. This AWS service path grants no SaaS bypass, public
fallback or change to non-protected NAT routing. Assess AWS-managed delivery
paths such as Firehose separately from VPC workloads. B11 requires signed,
versioned, approved pre-mirrored private ECR artifacts including applicable
foreign layers. Initial pull-through cache fetches may need external access.

ECK snapshot compatibility remains blocked on bare-prefix and bucket-wide
multipart listing behavior and existing IAM (B08B/B11). Kafka Connect plugins,
Pod Identity, sink and Redshift UNLOAD overwrite needs and actual client routes
remain open for B08D/E, B09 and B11. Same-account Security Lake reads leave
cross-account subscribers to B08F/B11. Vault retains volume snapshots.
Prior evidence is historical. B12 tests and live verification remain deferred.

## Network root private connectivity (08A-3)

The root forwards the entire interface object to the VPC module. The
committed nine-service legacy configuration is unchanged. The commented
example is synthetic and grants no activation. The separate
`warehouse_s3_association_candidate` reports the requested relationship
and owner with activation disabled. It has no downstream module dependency.

### Interface access and policy inputs

`interface_endpoints` defaults to null. In per_az mode, supply nonempty
`services` and `subnet_keys` sets with at most one private endpoint subnet
per AZ. The allowed services are ec2, ecr.api, ecr.dkr, elasticloadbalancing,
logs, sts, ssm, ssmmessages, ec2messages, eks, eks-auth, monitoring, xray,
acm-pca, sqs, secretsmanager, kms, aps-workspaces, grafana-workspace,
kinesis-firehose, redshift-serverless and the two new opt-ins grafana and
oidc-eks. Regional and AZ availability still need evidence.

The two-field form keeps `ingress_mode = "legacy"`, empty
`source_private_subnet_keys` and empty `policy_bindings`. The shared SG
retains its original description and has no egress rules. Legacy uses
`aws_vpc_security_group_ingress_rule.endpoints_https[0]` for VPC TCP/443.
With `ingress_mode = "scoped"`, that instance is omitted and
`aws_vpc_security_group_ingress_rule.endpoints_https_scoped[key]` permits
TCP/443 from each selected private subnet's distinct CIDR. At least one
source is required. Every source can reach every selected endpoint subject
to other controls. Sources need not host endpoint ENIs. Review cross-AZ
availability and cost. Switching rules can interrupt access. B10/B11 must
include actual consumers such as nodes, Grafana ENIs and operators.
Developer and public subnet clients may lose access without an exception.

Only the selected services below accept `policy_bindings[service][id]`.
Use 1–32 bindings per configured service with stable IDs matching
`^[a-z][a-z0-9-]{0,62}$`. Each declares a string `purpose`, literal IAM
`role_arn`, 1–32 exact `resource_arns` and nonempty `actions` as string sets.
Use trusted producer metadata in the same aws/ca-central-1 account. Missing
service entries use provider defaults on creation. Empty configured maps
are rejected. Removing a policy does not guarantee rollback. B10/B11 must
require exact bindings and independently establish effective policy.

| Service | Purpose and resources | Actions |
|---|---|---|
| ecr.api and ecr.dkr | Identical ecr_pull maps for exact repository ARNs | ecr:GetAuthorizationToken alone on *, ecr:BatchGetImage and ecr:GetDownloadUrlForLayer on repositories, optional ecr:BatchCheckLayerAvailability |
| aps-workspaces | amp_ingest on one workspace | aps:RemoteWrite only |
| aps-workspaces | amp_query or amp_managed_query on the same workspace | Requested subset of aps:QueryMetrics, aps:GetSeries, aps:GetLabels, aps:GetMetricMetadata |
| secretsmanager | secret_read on full Secret ARNs including the six-character suffix | secretsmanager:GetSecretValue and/or secretsmanager:DescribeSecret |

Each statement uses the exact role principal. Policies are capped at 20,480
characters. Keep all three AMP purposes on distinct roles. B09/B10 must
bind selected identities and complete query permissions to the same workspace.
B11 must establish API and credential compatibility. Pull-only grants can
block build, mirror push and administration. Secret ARNs are input metadata
only. Candidate outputs expose binding IDs, policy mode and configured
digest without ARNs or policy bodies. Neither endpoint state nor the digest
establishes readiness. B08A-4 covers ENI capacity and AZ evidence.

### Private DNS and service dependencies

Review regional service DNS names, VPC DNS support and hostnames, Route 53
Resolver, CoreDNS, NetworkPolicy, SG TCP/443 and resolver UDP/TCP 53.
B08F/B09/B10/B11 require approved DNS policy and actual resolver and
endpoint evidence including CNAME chains. DNS Firewall remains a Closed
Draft. No public DNS, public endpoint, NAT fallback or custom zone is added.
O-23 fail-closed SaaS routing remains independent of AWS private paths.

Regional STS supports IRSA and AMP signing and is required for AMP bindings.
Keep its default policy for unsigned web identity exchange. Anonymous
oidc-eks discovery/JWKS cannot replace STS. EKS Pod Identity requires
eks-auth and IAM controls. The eks API cannot replace the private Kubernetes
API. ECR pulls still need the 08A-2 Starport path and node S3 prefix-list
egress. First pull-through-cache downloads and Windows foreign layers
require separate supply-chain evidence.

aps-workspaces covers the data plane only. The aps management path for
DescribeWorkspace remains open. grafana-workspace uses SGs, workspace
network access controls, Grafana authentication and role association without
a custom endpoint policy. The separate grafana management API uses the
service default. Restrictive management, SQS and KMS policies and
service-specific SGs remain open.

### Warehouse S3 association ownership

The base VPC ID and CIDR feed the warehouse tier. Its route table feeds
`warehouse_s3_route_table_id` only when both warehouse and S3 are selected.
The input defaults to null and must come from a reviewed same-VPC producer.
The existing `aws_vpc_endpoint.gateway["s3"].route_table_ids` owns the
selected private AZ tables plus that optional table inline. No endpoint
output feeds the warehouse module. Neither isolated tier gains a default
route or standalone association. The database stays isolated.

The private AZ map stays separate from the configured warehouse ID.
Compare the full configured and provider-observed table lists in a later
authorized phase. Routing alone grants no COPY/UNLOAD access. B09/B10 must
bind redshift_copy or redshift_unload as needed, with compatible reviewed
legacy access limited to reads. Removing a previous standalone instance
may detach the live association despite inline intent. Activation requires
State inventory, an Owner-approved non-destructive transfer and rollback
evidence. No transfer or graph verification has occurred. Earlier fixture
counts and tests are historical. B12 covers graph and ownership cases.

## Five-tier subnet planning (08A-4)

The unpublished version 1 `network_subnet_capacity_candidate` groups private,
public, firewall, database and warehouse records by `tier/key`. Preserve the
full case-sensitive key after the first slash, including embedded slashes.
Base CIDRs and VPC IDs come from subnet attributes. Isolated tiers mark
`cidr_source = "configured"` and `vpc_id_source = "configured_same_root"`.
Subnet, route table and AZ IDs can remain unknown until provider resolution.
Require distinct subnet IDs and consistent one-to-one mapping of AZ names
to actual IDs across tiers. Never infer IDs from account-specific letters.
Isolated tiers stay outside network_v2 private subnet IDs.

DEV keeps one active worker AZ and one NAT there. In the committed example,
private1 hosts workers and nine interface services. The cluster also uses
private2 for control plane placement without a NAT default there. Public
means IGW routing without automatic public IPs. Database and warehouse
have no default internet route. Only the existing inline S3 gateway can
serve the warehouse. Dedicated inspection preserves O-23 fail-closed routing.
STG/PROD require at least two worker AZs and same-AZ NAT. No extra AZ,
environment or service is allocated. VPC-local routes cannot prove access.

### Static IPv4 budget

Omit `subnet_capacity_plan` or use null for `unassessed`. A supplied map
must cover every configured tier/key exactly once without extra keys.
Each entry requires two nonnegative integers. Explicit zero cannot prove
absence of a consumer. Missing entries yield `missing_budget` and fail
the output guard. A network baseline above the usable ceiling is
`insufficient` even without a plan. With a plan, negative remaining space
or a reserve shortfall also fails. Only `within_static_ceiling` satisfies
the supplied budget guard. There is no automatic resizing.

For ordinary IPv4 subnets subtract five AWS reservations from 2^(32 − prefix
length). Reserve one primary address per interface service in each selected
private subnet, one per configured NAT in its public subnet and one per
planned firewall endpoint in each firewall subnet. Gateway endpoints consume
no interface ENI budget. Subtract this baseline and
`planned_non_network_peak_ipv4` from the ceiling and compare the result with
`required_free_ipv4`, the additional unallocated headroom.

Include concurrent control plane, node, Pod, CNI warm IP and prefix demand,
ingress and other ENIs, database, warehouse, Grafana, rolling upgrades,
replacement overlap, NAT secondaries and extra firewall addresses in the
non-baseline peak. Count shared addresses once. Node maxima alone cannot
establish demand or contiguous prefix availability.

The commented example illustrates arithmetic only. A /24 has 256 addresses
and a 251-address usable ceiling. Nine private1 endpoint ENIs leave 242,
then a peak of 100 leaves 142. One public1 NAT leaves 250 before other
demand. A zero baseline in private2 and public2 says nothing about other
consumers. A /28 has 11 usable addresses, below Grafana's 15-free-address
requirement even before other demand. No AWS calls supply these estimates.
`observed_available_ipv4` stays null and activation remains blocked.

### Placement requirements for selected consumers

B09 retains canonical selection. This matrix does not select any service.

| Consumer | Tier and placement | Evidence or blocker |
|---|---|---|
| EKS control plane | Private, at least two supported AZ IDs | At least 6 free IPs per subnet for EKS, preferably 16, plus nodes, Pods and upgrade ENIs |
| EKS workers | Private, DEV one active AZ, STG/PROD at least two with same-AZ NAT | Node max and surge, instance ENI limits, CNI mode, warm targets, Pods, prefix fragmentation and ASG placement. B08C must design separate zonal groups beyond the current single MNG |
| ECR and other interface endpoints | One selected private subnet per AZ | ENIs, scoped SG, private DNS and 08A-2 API/DKR/S3 coverage |
| NAT | Public, matching AZ for protected routes | Explicit mappings and secondary address evidence beyond the primary |
| Network Firewall | Dedicated firewall subnet in protected route AZ | Endpoint reserve only. O-23 readiness blocked |
| RDS/Aurora | Database, at least two supported AZ IDs | DB subnet group, maintenance and failover capacity |
| Redshift Serverless | Warehouse, two supported AZs minimum without EVR, three with EVR | RPU sizing below, inline S3 association, IAM/KMS. Never disable EVR to evade requirements |
| Amazon MSK | Standard in two or three supported private AZs | Even broker distribution. Closed Draft pending B08D. Express requires three AZs and remains outside selection |
| Strimzi B07C5 | Three worker AZs with topology-bound storage | Actual three-broker/controller placement. DEV is incompatible. No quorum reduction |
| Managed Grafana | 2–6 private subnets across at least two supported AZ IDs | 15 available IPv4 each, SG and workspace bindings. Distinguish egress ENIs from workspace endpoint |
| ECK and other stateful workloads | Private workers with topology-bound volumes | HA, encrypted storage, Pod distribution and CNI/ENI capacity |
| NLB/ALB, private API, VPN and developer host | Existing applicable tier | B08C/B11 service-specific AZ, SG and path evidence. No new ingress or public access |

### Redshift Serverless creation constraints

Without enhanced VPC routing (EVR), require three free IPs per subnet.
With EVR use the following creation minima in each supported subnet.

| Base RPU | Free IPv4 | Minimum subnet size |
|---|---|---|
| 4 | 9 | /27 |
| 8 | 9 | /27 |
| 16 | 13 | /27 |
| 32 | 13 | /27 |
| 64 | 21 | /27 |
| 128 | 37 | /26 |
| 256 | 69 | /25 |
| 512 | 133 | /24 |
| 1024 | 261 | /23 |

Scale-up has separate requirements. Never interpolate unlisted sizes.
The documented 1024 base RPU regions exclude ca-central-1. B08E/B11 must
establish current supported sizes and AZ IDs independently of input acceptance.

### Remaining evidence

B10 must bind scope, exact identities, tier, selected placement, supported
AZ IDs, quotas and headroom to fresh timestamped independent evidence such
as DescribeSubnets AvailableIpAddressCount. Separate allocated from pending
consumption. Compare incremental demand and headroom against measured free
IPs without subtracting existing ENIs or AWS reservations again. B11 covers
service scaling, CNI, ENIs, HA, endpoint security, connectivity, artifacts
and IAM/KMS. B08B–B08G and B12 test work remain pending. Earlier fixtures
are historical. Static arithmetic establishes neither availability, HA,
throughput, cost nor deployment permission.

### Design references

- [AWS subnet sizing](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html)
- [EKS network requirements](https://docs.aws.amazon.com/eks/latest/userguide/network-reqs.html), [IP optimization](https://docs.aws.amazon.com/eks/latest/best-practices/ip-opt.html) and [prefix allocation](https://docs.aws.amazon.com/eks/latest/userguide/cni-increase-ip-addresses-procedure.html)
- [MSK placement](https://docs.aws.amazon.com/msk/latest/developerguide/msk-create-cluster.html)
- [Managed Grafana VPC requirements](https://docs.aws.amazon.com/grafana/latest/userguide/AMG-configure-vpc.html)
- [Redshift Serverless sizing](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-usage-considerations.html)
- [Interface endpoint placement](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)

## Scoped selection candidate (B09B)

External application registry, APM, log/SIEM and PagerDuty, BMC or SolarWinds requirements describe potential traffic. Managed delivery such as Firehose implies no workload NAT route. An inspection request is BOUND_OFFLINE at most. External VPC traffic still needs independent O23 route, allowlist and firewall readback. Native inspection remains independent even without SaaS.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
