# Reusable IPv4 VPC module

This child module implements one VPC with explicit, keyed private subnets and
optional public subnets. Its default posture is private-only, without internet
egress. The [DEV network root](../../services/dev/ca-central-1/network/README.md)
now opts into per-AZ zonal NAT routing; the existing serverless API root remains
independent. Evidence is credential-free mock configuration only, not deployment
or live reachability/authorization.

## Resources and routing

- One `aws_vpc.this`, with DNS support and hostnames enabled.
- `aws_subnet.private` and `aws_route_table_association.private`, keyed by the
  caller's `private_subnets` map. Legacy mode shares `aws_route_table.private[0]`;
  opted-in mode selects the actual AZ table for every subnet and creates no shared
  table.
- Only when `public_subnets` is nonempty: `aws_subnet.public` and its keyed
  associations, one `aws_internet_gateway.this[0]`, and one
  `aws_route_table.public[0]` with an inline `0.0.0.0/0` route to that gateway.

The private table explicitly configures no routes. AWS still supplies its implicit
VPC-local route; **legacy mode** adds no private default internet route or NAT path.
The shared table exists only in legacy mode (finding F8): per-AZ mode never creates
the former unassociated `<prefix>-rtb-private`. A `moved` block keeps an existing
legacy table at its new `aws_route_table.private[0]` address. New AZ tables omit
inline routes; standalone NAT defaults own their routes.
Public subnet classification means association with the IGW-routed table, not
automatic assignment of public IPs or guaranteed reachability for workloads.
Neither private nor public subnets automatically assign public IPv4 or IPv6.

Stable caller map keys identify subnet and association resources. Reordering map
entries or AZ declarations does not change their addresses. Renaming keys or
changing CIDRs/AZs can replace resources: review a real Terraform plan outside
Codex Cloud before changes to managed infrastructure.

## Inputs, defaults, and fixed settings

All five legacy inputs have non-null effective values. Required inputs reject null;
nullable=false defaulted public_subnets/tags use {} when omitted or explicitly
null. Subnet objects require both fields.

| Input | Type | Default | Validation / responsibility |
| --- | --- | --- | --- |
| `name_prefix` | `string` | Required | `<project>-<env>`: 2-63 lowercase letters, digits or `-`; starts with a letter; no trailing `-` |
| `vpc_cidr` | `string` | Required | Canonical IPv4 network CIDR, `/16` through `/28` |
| `private_subnets` | `map(object({ cidr_block = string, availability_zone = string }))` | Required | At least one entry; nonblank keys; canonical IPv4 `/16`-`/28`; explicit AZ name |
| `public_subnets` | Same map/object type | `{}` | Same entry validations; empty map omits all public networking |
| `tags` | `map(string)` | `{}` | Caller tags; module-owned `Name` and `service` win on each taggable resource |

AZ names must match `^[a-z]{2}(-[a-z0-9]+)+-[0-9]+[a-z]$`. Empty, null, or malformed
AZ fields fail validation. This is a syntax check, not discovery or proof that a
zone exists, is enabled, or belongs to the root's provider region/account. AZ IDs
and Wavelength zone names are not supported by this interface.

CIDRs must use network addresses, without host bits. Resource preconditions reject
subnets outside the VPC, subnets broader than the VPC, and overlapping subnets
within or across both maps. Containment compares network bases at the VPC prefix;
overlap compares each pair at the shorter prefix. These use standard Terraform
`cidrhost`, `cidrnetmask`, and numeric prefix operations, without external tools.
Pairwise overlap checking is quadratic in subnet count and intended for ordinary
VPC-sized maps, not a general IP address management system.

| Configuration source | Settings / behavior |
| --- | --- |
| Root Override | The calling root supplies required naming/CIDR/private subnet inputs and may supply public subnets and caller tags |
| Module Default | `public_subnets = {}`, `tags = {}`, `private_routing = {mode="legacy_shared", nat=null}`, `expected_scope = null`, `gateway_endpoints = {}`, `interface_endpoints = null` |
| Module Fixed | DNS support/hostnames enabled; generated IPv6 disabled; subnet public IPv4 and IPv6 assignment disabled; in legacy mode one shared private table without configured routes; interface endpoints with private DNS, optional scoped policies and a shared HTTPS group with legacy or scoped sources (no egress rules); module-owned `Name` and `service` tags |

Public subnets select only the public/IGW path. The structured `private_routing`
selector and explicit endpoint map select genuine optional extensions; public
subnet existence never silently enables private internet egress.

Tag merging is `merge(var.tags, { Name = ..., service = ... })`: arbitrary caller
tags are preserved, but callers cannot replace `Name` or `service`. Names follow the
[naming rules](../../../docs/deployment-configuration.md#4-resource-naming); `<az>`
is the last letter of the Availability Zone and `service` is the type token.

| Resource | `Name` | `service` |
| --- | --- | --- |
| VPC | `<prefix>-vpc` | `vpc` |
| Subnet | `<prefix>-<az>-subnet-<key>`, for example `project-dev-a-subnet-private1` | `subnet` |
| Internet gateway | `<prefix>-igw` | `igw` |
| Shared private route table (legacy mode only) | `<prefix>-rtb-private` | `rtb` |
| Public route table | `<prefix>-rtb-public` | `rtb` |
| Per-AZ private route table | `<prefix>-<az>-rtb-<first private key in that AZ>` | `rtb` |
| NAT gateway / its EIP | `<prefix>-<az>-nat` / `<prefix>-<az>-eip-nat` | `nat` / `eip` |
| S3 gateway endpoint | `<prefix>-vpce`, or `<prefix>-vpce-<key>` when more than one endpoint (gateway or interface) exists | `vpce` |
| Interface endpoint | `<prefix>-vpce-<service with dots as hyphens>`, for example `project-dev-vpce-ecr-api` | `vpce` |
| Interface endpoint security group / its HTTPS rule | `<prefix>-sg-vpce` / `<prefix>-sg-vpce-in-vpc-https` or `<prefix>-sg-vpce-in-<key>-https` | `sg` |

Associations and routes have no tag support. Provider default tags (`project`,
`env`, `managed`) belong to the root; the module defines no provider. Callers must
keep final tag lengths within AWS limits, including long subnet keys.

## Outputs

| Output | Value type | Behavior |
| --- | --- | --- |
| `vpc_id` | `string` | Created VPC ID |
| `vpc_cidr` | `string` | VPC IPv4 CIDR |
| `private_subnet_ids` | Map-shaped object of strings | Private subnet IDs keyed by stable input keys |
| `public_subnet_ids` | Map-shaped object of strings | Public subnet IDs keyed by stable input keys; `{}` when omitted |
| `private_route_table_id` | `string` or `null` | Legacy shared ID; candidate null in per-AZ mode (V1-C01 needs acceptance before merge) |
| `public_route_table_id` | `string` or `null` | Public table ID; null when omitted |
| `internet_gateway_id` | `string` or `null` | IGW ID; null when omitted |

ID values come from resource references, not invented ARNs or IDs. Terraform
outputs infer their types; keyed objects are convertible to maps by callers.

## V2 extension contract — candidate pending independent review

**V1-C01 requires explicit acceptance before this PR merges.** Legacy mode retains
all seven original output meanings and the original 16 native test assertions; the
tests changed only for the naming/tag rules and, with F8, the shared table's
`aws_route_table.private[0]` address (the checker pins their SHA-256). Opted-in
per-AZ mode returns null for `private_route_table_id` and, since F8, creates no
shared table. Consumers must use
the new selected-table maps. This is a candidate exception, not already approved.
The [V1 decision](../../../docs/vpc-extension-decision.md) remains design provenance.

| New input | Type / default | Contract |
| --- | --- | --- |
| private_routing | object({mode=optional(string,"legacy_shared"), nat=optional(object({public_subnet_key_by_nat_az=map(string), nat_az_by_private_az=map(string)}))}); default {} | Mode legacy_shared/per_az. null NAT means no EIP/NAT/default, including per-AZ isolated mode. Non-null maps must both be nonempty |
| expected_scope | nullable object({partition=string, region=string, account_id=string}); default null | Required for per-AZ. Initial extension catalog is aws/ca-central-1; actual VPC ARN/ID must match. Legacy defaults gain no account/Region constraint |
| gateway_endpoints | map(object({private_route_table_azs=set(string), policy_json=optional(string), structured_policy=optional(object(...))})); default {} | Only explicitly requested s3 is implemented; nonempty existing private AZ selection and exactly one legacy read-only or structured policy |
| interface_endpoints | Optional object with services, subnet_keys, ingress_mode, source_private_subnet_keys and policy_bindings, default null | See Interface access and policy inputs below for the per_az contract |

NAT keys are real caller-supplied AZ names, not ordinal indexes. Every NAT AZ must
have an actual private AZ and a distinct same-AZ public subnet key. A private AZ
routes only when explicitly mapped to a declared NAT AZ; unmapped AZs remain
without an internet default. All declared NATs must have a consumer. Multiple
private subnet keys in one AZ share a table/default target. Missing keys, foreign
AZ syntax/Region, duplicated public selection and unused/missing NAT mappings fail.
There is no fallback public subnet, inferred AZ, regional/private NAT or IPv6 mode.
Actual enabled AZs, quotas/IP capacity and account authorization remain external.

Root owns environment differences: DEV uses one public NAT in its one active
workload AZ; any extra-AZ sharing is explicit and separately reviewed for cost and
failure exposure. Future STG/PROD roots must require one NAT per active AZ (nominally two) and
same-AZ routes; they are not implemented. A valid child cross-AZ mapping is not
STG/PROD approval. EKS cluster-subnet requirements are not implemented by this root.

| Resource address template | Sole ownership / dependency |
| --- | --- |
| Existing eight declaration addresses | VPC, keyed subnets, optional IGW/public table, shared private table and keyed associations retain their addresses. No moved declarations |
| aws_route_table.private_by_az[AZ] | Opt-in table per distinct private AZ; no inline route argument |
| aws_eip.nat[AZ] | Module-owned VPC-domain EIP per requested zonal NAT; release after NAT deletion |
| aws_nat_gateway.this[AZ] | Fixed zonal/public; actual EIP allocation and selected public subnet references; explicit IGW/public table/association readiness |
| aws_route.private_nat[private AZ] | Only explicitly mapped non-protected AZ defaults, actual NAT ID through nat_gateway_id; never gateway_id or invented IDs |
| aws_vpc_endpoint.gateway["s3"] | Explicit private AZ and optional warehouse table association set and service/policy; no standalone endpoint association or service-prefix route owner |

There are thirteen resource declaration templates after extension (eight retained,
five new), not thirteen fixed instances. Legacy private-only with n private
subnets has 2+2n resources. With nonempty public subnets, per-AZ resource count is
4+2(n+m)+a+2g+r+e: private/public subnet counts n/m, private AZ count a, NAT count g,
explicit private NAT route count r, selected S3 endpoint count e (0/1).
NAT-disabled per-AZ omits g/r; no-public isolated mode replaces base 4 by 2.

Legacy private route=[] and public inline IGW default remain their sole route
owners. New tables omit inline route management and use standalone NAT defaults.
AWS owns implicit local and endpoint service-prefix routes; the endpoint owns its
inline route_table_ids only. Pinned 6.72.0 filters AWS-managed gateway routes from
route-table state. Optional interface endpoints own one security group with legacy VPC
or scoped private subnet HTTPS ingress; there are no NACL or Kubernetes
NetworkPolicy rules. Routing alone does not enforce isolation.
Omitted inline routes also do not audit arbitrary out-of-band route drift.

### Interface endpoints (finding F16)

Each reviewed service creates one `aws_vpc_endpoint.interface[<service>]`
with private DNS in selected private subnets. Legacy routing, empty lists,
unknown subnet keys and multiple endpoint subnets in one AZ are rejected.
The committed DEV service set uses default policies. Each endpoint is billed per hour per Availability Zone plus per GB, so
DEV places them in the active workload AZ only.

`elasticloadbalancing` (finding F21) is the Elastic Load Balancing API endpoint
for the AWS Load Balancer Controller, whose pods run on nodes with egress limited
to the VPC CIDR. It reuses the same security group, private DNS and default policy
as the other committed DEV services. The module only creates the endpoint: a plan or Terraform
test is not proof that the controller's ELB API calls succeed, and the Emulator
rehearsal does not exercise this endpoint.

In the committed DEV configuration the S3 gateway endpoint is not used for ECR image layers: ECR serves them through
presigned S3 URLs signed by ECR, which the legacy mandatory `aws:PrincipalArn` role
condition below would deny. DEV nodes download layers through the NAT gateway
with egress limited to the S3 managed prefix list (platform root).

S3 Gateway Endpoint policy follows the [AWS gateway Principal contract](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
and [S3 gateway guidance](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html).
In legacy `policy_json` mode every Allow statement requires `Principal = "*"` **and** exactly
`Condition.ArnEquals["aws:PrincipalArn"]`, containing one literal IAM role ARN or a
nonempty list of explicitly approved role ARNs. Every role must match
`expected_scope.account_id`; a list allows any of those approved roles, not every
role in the account. An unconditioned wildcard and the old `Principal.AWS` role
object are rejected. Missing/null/empty conditions or role values, cross-account
roles, STS session/user ARNs, extra operators/keys, ArnLike, negation, IfExists and
set operators are outside the supported contract. AWS supports additional forms;
legacy mode deliberately accepts only this restrictive shape.

[AWS ARN operators](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html)
permit * and ? even with ArnEquals, so the literal role ARN pattern explicitly
rejects both and policy-variable expressions. The
[aws:PrincipalArn context](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html)
contains the IAM role ARN for role requests, not its STS assumed-role session ARN.
Unsigned requests lack that key and cannot satisfy this positive ArnEquals
condition. Role ARN conditions identify names/paths rather than pinning an IAM
principal's unique ID: role deletion/recreation and trust/lifecycle ownership
still require review.

Version 2012-10-17, a nonempty Statement array, supported read actions and scoped
bucket/object ARNs remain mandatory. ListBucket/GetBucketLocation use bucket ARNs;
GetObject/GetObjectVersion use object ARNs, optionally with a trailing prefix *.
No administrative/write/action/bucket wildcard, NotAction, NotResource or extra
policy/statement key is accepted. Never remove Condition to satisfy the mandatory
wildcard Principal. The endpoint policy does not override or replace IAM identity
or S3 bucket/resource policies; actual role/bucket ownership, service availability,
KMS requirements and effective authorization require external evidence. No secret
plaintext is consumed or live policy acceptance claimed.

Synthetic policy fragment (not an approved deployment identity/allocation):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": ["s3:GetObject"],
    "Resource": ["arn:aws:s3:::example-bucket/approved/*"],
    "Condition": {
      "ArnEquals": {
        "aws:PrincipalArn": "arn:aws:iam::000000000000:role/test-network-reader"
      }
    }
  }]
}
```

| Added output | Inferred Terraform shape / meaning |
| --- | --- |
| subnet_azs | object({private=map(string), public=map(string)}), actual resource AZs |
| private_route_table_ids_by_az | map(string), selected active table per AZ; repeated shared ID in legacy |
| private_route_table_ids_by_subnet | map(string), actual association target per stable key |
| nat_gateway_ids_by_az | map(string), actual IDs or {} |
| nat_eips_by_az | map(object({allocation_id=string, public_ip=string})), actual references or {} |
| endpoint_ids | object({gateway=map(string), interface=map(string)}), actual enabled endpoint IDs keyed by service; `{}` when none |
| routing_mode | string, selected mode |
| interface_version | number, candidate 1; not publication authorization |

A table-only association change retains the Terraform address and is expected to
update through ReplaceRouteTableAssociation; its AWS association ID can change.
Key/CIDR/AZ changes and NAT/EIP changes can replace objects. No moved declarations
are needed for the retained layout. Real-user/state inventories, staged authorized
external plans and explicit V1-C01 acceptance are necessary before routing changes;
mock creation plans do not establish real-state migration or zero disruption.
Rollback/removal must reconcile associations/routes/endpoints before dependent
tables/NATs/EIPs/subnets/IGW and inventory the retained compatibility table. Review
actual mixed update/destroy ordering externally; no atomic rollback is promised.

## Offline verification and operational limits

`tests/vpc.tftest.hcl` keeps all original 16 cases (address-only F8 change).
`extension.tftest.hcl` adds 68 cases: 15 positive configurations and 53 intended
rejections, including interface endpoints (active AZ with the S3 gateway, two AZs,
all nine reviewed services, legacy, unknown service, an unreviewed ELB service
name, empty or unknown subnets, two subnets in one AZ). Together: 84 native passes,
18 complete positive plans and 66 rejected partial plans.
`tests/check_network_configuration.py` checks actual generated resource identities,
exact inventories, known critical route/subnet/NAT/endpoint bindings, output
contracts, policy fields and private IP/DNS defaults. Repeated provider schemas
are streamed away; resource plans, diagnostics and terminal evidence are retained.
Unknown provider-derived EC2 instance/ENI metadata is not a configured NAT target;
configured alternate targets and unknown critical IDs/route targets are rejected.

The checker rejects 45 actual-plan semantic mutations (including a shared table in
per-AZ mode and eight interface endpoint and endpoint-rule faults), 22 capture
faults and 14 source reference/dependency/account/backend mutations (four of them
on the DEV root's committed-values test, finding F21). An independent Python policy
validator also rejects 33 matched-invalid-policy mutations per scope: both the
actual plan and input are deliberately poisoned identically, so equality cannot
mask an AWS-invalid or overbroad policy. Rejected-input plans must have their
specific failure diagnostics and exact reviewed partial-resource/output shapes;
they are never counted as complete networks. Source guards supplement actual
plan evidence. All original Terraform/Python/IAM/guardrail checks remain required
in GitHub Actions; no live connectivity, effective IAM or failover is proved.

Affected credential-free commands after init with the reviewed root lock:

```sh
cp ../../services/dev/ca-central-1/network/.terraform.lock.hcl .terraform.lock.hcl
terraform init -backend=false -input=false -no-color -lockfile=readonly
terraform validate -no-color
set -o pipefail
if terraform test -no-color -json -verbose | python3 tests/check_network_configuration.py --compact > /tmp/vpc-tests.jsonl; then
  test_status=0
else
  test_status=$?
fi
python3 tests/check_network_configuration.py --scope child --test-events /tmp/vpc-tests.jsonl --terraform-exit-code "$test_status" --self-test
```

Supply the actual process/pipeline failure code to the checker (CI does so), never
substitute 0 after a failed command. Do not run authenticated plans in Codex Cloud.
The VPC library still permits Terraform >=1.17.0,<2 / AWS >=6.72.0,<7; execution
uses Terraform 1.17.0 and root-locked AWS 6.72.0. NAT hours/data processing,
public IPv4/EIP and cross-AZ charges, S3 traffic costs, quotas, IP/surviving-AZ
capacity, account/state custodians and teardown approval remain OPEN.
G01–G07 remain OPEN; DEV Live requires separate approval, cumulative actual
JPY 10,000 maximum and complete verified cleanup within 72 hours. The 30-day
Secrets Manager recovery blocker remains unresolved. No Live/AWS/state work occurs.

## Example root configurations (not implemented integrations)

These are alternative examples for a root at
`infra/services/dev/ca-central-1/serverless-api/`. Neither call exists in that root.
The root must separately own provider authentication, region, account restrictions,
backend/state, and environment overrides. Never supply AWS credentials in Codex
Cloud. The explicit example AZs are caller choices, not module defaults.

Private-only example:

```hcl
module "network" {
  source      = "../../../../modules/vpc"
  name_prefix = "project-dev"
  vpc_cidr    = "10.40.0.0/16"
  private_subnets = {
    private1 = { cidr_block = "10.40.1.0/24", availability_zone = "ca-central-1a" }
    private2 = { cidr_block = "10.40.2.0/24", availability_zone = "ca-central-1b" }
  }
  tags = { Team = "platform" }
}
```

Public and private example, as an alternative to the previous call:

```hcl
module "network" {
  source      = "../../../../modules/vpc"
  name_prefix = "project-dev"
  vpc_cidr    = "10.40.0.0/16"
  private_subnets = {
    private1 = { cidr_block = "10.40.1.0/24", availability_zone = "ca-central-1a" }
    private2 = { cidr_block = "10.40.2.0/24", availability_zone = "ca-central-1b" }
  }
  public_subnets = {
    public1 = { cidr_block = "10.40.10.0/24", availability_zone = "ca-central-1a" }
    public2 = { cidr_block = "10.40.11.0/24", availability_zone = "ca-central-1b" }
  }
  tags = { Team = "platform" }
}
```

## Versions and verification

The module requires Terraform `>= 1.17.0, < 2.0.0` and declares `hashicorp/aws`
`>= 6.72.0, < 7.0.0`. This is compatible with the existing root's narrower
`~> 1.17.0` / `~> 6.72.0` constraints without pinning this library to a patch.
Tested: Terraform CLI 1.17.0 and HashiCorp-signed AWS Provider 6.72.0, Linux amd64.
Other versions in the allowed ranges have not been tested.

From an isolated shell with no AWS credentials or credential-bearing Terraform
inputs, use the required Terraform CLI:

```sh
cd infra/modules/vpc
terraform version
terraform fmt -check -recursive
terraform init -backend=false -input=false -no-color
terraform validate -no-color
terraform test -no-color
```

Initialization downloads provider schemas; it is not an AWS API call. Local
initialization may generate `.terraform.lock.hcl`; do not commit that child-module
lock file. Dependency locks belong to executing roots; the existing root lock
remains unchanged. Do not commit `.terraform/`, state, or plans.

The retained baseline checks passed. Native `tests/vpc.tftest.hcl` still has
**16 passing runs, zero
failures**. Every run explicitly uses `command = plan` and a mocked AWS provider.
Computed IDs alone are overridden at plan time with distinct test IDs; configured
CIDRs, AZs, routes and associations remain subject to the assertions.

Coverage includes private-only defaults, two-AZ public/private routing and all
associations, stable map-key identities, outputs, fixed IP/DNS settings and tag
precedence; expected failures cover invalid names, malformed/IPv6/oversized VPC
CIDRs, empty private maps, invalid private/public CIDRs, empty/invalid AZs, blank
keys, outside/broader-than-VPC subnets, and cross-map overlapping subnet ranges.

Validation processes excluded inherited AWS credential/profile and Terraform
variable bindings, directed shared AWS config/credential paths to `/dev/null`,
and disabled metadata lookup. No actual AWS `plan`, `apply`, `destroy`, API calls,
credentials, or deployments were used. Mock plan results are not live AWS integration
tests or proof of runtime readiness.

## Limitations and future integration

- No DynamoDB endpoints, interface endpoints outside the reviewed list, Flow Logs, IPv6, Transit Gateway,
  peering, cross-region networking, Route 53 private hosted zone, VPN, Direct
  Connect, Network Firewall, Security Group, custom Network ACL, or remote backend
  resources are implemented.
- Legacy and unmapped isolated private AZs have no internet default. Explicit
  opt-in NAT/S3 routing covers only selected paths, not unrelated service access.
  Public subnets do not automatically assign public IPv4.
- This is not complete production network hardening. AWS-created default security
  groups, default ACLs, and the VPC's main route table are not hardened here.
- AWS CIDR reservations, subnet/IP capacity, quotas, enabled AZs, actual region
  compatibility, routing reachability and provider runtime behavior remain
  unverified against AWS. Offline syntax and range checks cannot replace those
  checks in a future authorized environment outside Codex Cloud.
- Future AWS networking services and features may introduce costs. Review cost,
  routing and security implications before enabling them.
- A Lambda function does not automatically require VPC integration. A Lambda in
  private VPC subnets may need additional connectivity to reach services such as
  Secrets Manager; attaching it here alone does not provide that connectivity.
- The new DEV network root is offline-integrated; the existing serverless root is
  unchanged. Workload integration and changes to actual infrastructure require
  separate authorization, PR review and external authenticated plan review.

## Candidate: Network Firewall inspection tier (patch 0009, not adopted)

The existing null input preserves legacy routing. No patch adoption or live
routing change is authorized.

| Input | Category | Default | Effect |
| --- | --- | --- | --- |
| `inspection` | Module Default | `null` | Requires a firewall subnet and same-AZ NAT per protected AZ. Direct NAT is excluded from the first phase. |
| `interface_endpoints.services` | Module Default (allowlist) | existing nine services | Adds the Architecture 01 candidates `eks`, `eks-auth`, `monitoring`, `xray`, `acm-pca`, `sqs`, `secretsmanager`, `kms`, `aps-workspaces`, `grafana-workspace`, `kinesis-firehose` and (pass 9) `redshift-serverless` for temporary Redshift Serverless IAM credentials from the EKS dbt runtime. `eks-auth` is required for EKS Pod Identity on private nodes. 08A-3 adds optional `grafana` and `oidc-eks`. Each endpoint adds one ENI per selected AZ and hourly cost. |

Outputs: `firewall_subnet_ids_by_az`, `inspection_active_azs`.
The additive `inspection_routing_candidate` reports configured subnet metadata,
requested, endpoint-bound, pending and direct NAT AZs. Status is `NOT_SELECTED`,
`BLOCKED_ENDPOINT_PENDING` or `ENDPOINT_BOUND_CANDIDATE`. Activation remains false.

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

Dedicated database subnets and the DynamoDB gateway endpoint are separate modules
(`vpc_database_tier`, `dynamodb_gateway_endpoint`) and are not part of this candidate.
Open: real firewall CIDRs (Architecture 01 "CIDR TBD").

## Structured S3 gateway candidate (08A-2)

In `per_az`, select nonempty existing `private_route_table_azs` for
`gateway_endpoints.s3` and supply exactly one policy. Legacy JSON passes through
unchanged. Structured mode requires explicit aws/ca-central-1 scope and a
`structured_policy` object with boolean `ecr_layer_download` and a map of
0–32 bindings keyed by `^[a-z][a-z0-9-]{0,62}$`. Only ECR bootstrap can stand
alone with empty bindings. No default grant or arbitrary extra statements exist.

O-SEC-B08A2-01 allows only the true flag to emit an unconditional Principal
`*` for `s3:GetObject` on
`arn:aws:s3:::prod-ca-central-1-starport-layer-bucket/*` for ECR-signed
downloads. Both private DNS interface services `ecr.api` and `ecr.dkr` must
cover each selected AZ via the declared private subnets. False omits this
statement and imposes no ECR dependency. Ordinary bindings exclude Starport.

Each binding declares string fields `purpose`, literal IAM `role_arn`,
general-purpose `bucket_arn` (3–63 lowercase letters, digits or hyphens,
excluding reserved names), `bucket_owner_account`, `bucket_region` and
`object_prefix`. Role and owner must match the expected 12-digit account
and the bucket must be regional. Each ordinary statement restricts Principal
`*` with exact ArnEquals aws:PrincipalArn and StringEquals s3:ResourceAccount.
Use a relative prefix up to 200 ASCII characters matching
`^([A-Za-z0-9][A-Za-z0-9._=-]*/)+$`. Roles cannot span purposes. Within one
bucket prefixes must be disjoint except for separately approved distinct roles
of one purpose sharing an identical prefix. Such roles share data access.

Supply all three string sets explicitly with exact `s3:` action names.
Optional metadata in `bucket_actions` permits only GetBucketLocation.
Separate `list_actions` permits ListBucket and, where indicated, ListBucketVersions,
with StringLike s3:prefix restricted to the slash-terminated prefix plus
`*`. Bare prefixes are denied. Empty metadata/list sets omit those statements.
Required `object_actions` target only the bucket ARN plus slash, prefix and
`*`. The table gives maxima. Multipart means AbortMultipartUpload and
ListMultipartUploadParts, each requiring PutObject alongside it.

| Purpose | Version listing | Required object operations | Optional additions |
|---|---|---|---|
| application_data | yes | One or more of GetObject, GetObjectVersion, PutObject | Multipart |
| eck_snapshot | yes | GetObject and PutObject under `elasticsearch/` | Explicit DeleteObject, multipart |
| kafka_s3_sink | no | PutObject | Multipart |
| redshift_unload | no | PutObject | Multipart |
| redshift_copy | yes | GetObject or GetObjectVersion or both | None |
| security_lake_read | yes | GetObject or GetObjectVersion or both | None |

No ListBucketMultipartUploads, version deletion, cross-account binding or
implicit cleanup. ECK remains blocked pending IAM and actual SDK list/multipart
reconciliation. B08B/B11 must resolve any bare-prefix requests or wider grants
with the owner. The compiler places ECR first, then each sorted binding's
metadata, list and object statements with sorted actions. Generated policies
over 20,480 characters are rejected without truncation.

`endpoint_connection_candidate` exposes separate gateway and interface
maps (empty when absent). Its SHA256 covers exact configured JSON only.
It proves neither installation nor authenticity. Provider state can be unknown
and even available endpoints need reachability evidence. Configured AZ tables
exclude the optional warehouse table shown separately under 08A-3. DB isolation remains unchanged. A table
association affects the table's traffic and cannot isolate individual Pods.

S3 prefix-list routes bypass the firewall/NAT default for matching AWS service
traffic only. O-23 still blocks unapproved SaaS paths and public/NAT fallback.
Review private DNS, SDK Region, workload placement, effective node/Pod HTTPS
egress to the actual S3 prefix list and endpoint SGs before use. The endpoint
filter cannot grant IAM, bucket or KMS permissions. See the
[network root](../../services/dev/ca-central-1/network/README.md) for bootstrap,
handoff and outstanding gates. Earlier test evidence is historical.

### Deferred B12 cases

Cover legacy acceptance/rejection, addresses, output shapes and 08A-1 routing,
both/neither mode, ECR-only and disabled flags, missing services/AZ coverage,
foreign accounts/Regions, invalid ARNs, empty/traversal/wildcard prefixes,
role pairing and purpose reuse, overlap, unsupported operations including
multipart bucket listing and non-ECK delete, separate prefix listing and
object resources, optional metadata with valid object actions, deterministic
order, size cap and candidate-only metadata. No results are asserted here.

## Private connectivity candidate (08A-3)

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

## Subnet identity candidate (08A-4)

The unpublished version 1 `subnet_identity_candidate` groups private, public
and firewall subnets by original key. Each tier reports its subnet ID, VPC
ID, CIDR, AZ name and AZ ID from subnet attributes and the table ID from
the route association. Legacy private subnets retain the shared table.
Absent tiers yield empty maps. Provider values can remain unknown. AZ names
are account-specific, so never infer AZ IDs from letters. Only the root
planning candidate consumes this output. It establishes no free IPv4 count,
reachability or activation approval. Public routing does not assign public
IPs. Address assignment, routing and endpoint dependencies are unchanged.
Previous test evidence is historical.
