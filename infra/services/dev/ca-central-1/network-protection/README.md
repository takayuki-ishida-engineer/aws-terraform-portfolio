# DEV network-protection draft

This root composes `dns_firewall`, `network_firewall`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Pre-implementation drafts (local branch)

`network-firewall-rule-group.tf` adds three M2a Closed Draft inputs beside the
main-owned contract. All three default to `null` and validation refuses any other value,
so nothing is created and the activation state is unchanged.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `network_firewall_rule_group` | `network_firewall_rule_group` | Null; when set: rule order `DEFAULT_ACTION_ORDER`, or `STRICT_ORDER` together with the policy | Root fixed for the draft |
| `network_firewall_policy` | `network_firewall_policy` | Null; when set: strict order, `aws:drop_established` + `aws:alert_established`, `REJECT`, 350 s, rule group at priority 10 | Root fixed for the draft; Module Defaults |
| `saas_egress_contract` | Both above | Null. Scoped O-23 projection only | Root fixed for the draft |

Outputs `network_firewall_rule_group_candidate` and `network_firewall_policy_candidate`
are empty maps. The Closed Draft already supports an optional external policy
ARN field but permits only the synthetic fixture and creates no firewall.
There is no actual attachment. Patch 0004 remains unadopted.

## O-23 workload egress

`saas_egress_contract` binds the DEV scope, complete V1 `selection_reference`,
a scoped `network_base` subset of `network_inspection_candidate` and a
nonempty route map. Each stable route ID needs a selected `selection_id`
from this eligible set and a nonempty domain map.

```text
or.apm=datadog
or.apm=dynatrace
or.apm=new_relic
or.apm=splunk_observability_cloud
or.apm=splunk_appdynamics
or.log_analytics=splunk
or.siem=splunk_enterprise_security
or.siem=sumo_logic_cloud_siem
or.siem=datadog_cloud_siem
or.artifact_registry=jfrog_artifactory
and.pagerduty=true
optional.solarwinds_observability=true
optional.bmc_helix=true
```

For every lowercase FQDN require a non-secret official vendor review
`evidence_ref`. Set `suffix_approved` true exactly for leading-dot entries,
which allow the base and all subdomains. Exact names use false and the
module receives an empty reviewed suffix set if none are approved. Null
`o23_reviewed_suffixes` retains the generic rule group. No real vendor domains
or keys are committed because tenant-specific approval and provenance are pending.

Both modules must receive the exact protected private subnet CIDRs across
every requested AZ. Require no direct NAT there, including during endpoint
preparation. Use the deduplicated domain union, TLS_SNI only, whole reviewed
capacity and a single priority-10 strict group. No rule-only downgrade,
CONTINUE, extra domain or managed group is allowed for O-23. A domain pass
can bypass later threat inspection. Generic candidates cannot authorize SaaS.

`saas_egress_candidate` is null when absent. Future non-null output carries
version, scope, V1 selection hash, VPC, sorted AZs, CIDRs, domains, suffixes,
route IDs, route associations, review references, group and policy ARNs,
rule order, target types, actions and stream exception handling. Missing ARNs
remain null. Status stays BLOCKED with explicit blockers and activation false.

1. B09 must establish complete selected VPC routes including OTIS/OTIG,
   hybrid placement, registry, notifications, tenant and control/data planes.
   Exclude external operator calls and AWS-managed Firehose delivery. Block
   missing routes, disabled inspection or incomplete evidence even in DEV.
2. B10 binds base topology before group and policy, then actual firewall,
   verified endpoints and symmetric protected routing before consumers.
   Require strict JSON, duplicate rejection, independent V2 digest, scope,
   selection, producer snapshot and receipt through the existing handoff
   for `egress-allowlist-ref`. V1 hash and typed objects alone cannot prove
   membership or approval. Prevent downgrade while dependencies remain.
3. B08 and B11 must separately address private S3/ECR access, endpoint and
   DNS policies, key permissions, capacity, flow and alert logs, alternate
   paths, ports, QUIC/UDP, TLS certificates, ECH, SNI manipulation and threat
   order. Client-provided SNI cannot prove destination identity. Actual
   cutover, rollback and workload activation need separate authorization.

## Scoped selection candidate (B09B)

Route eligibility uses the complete matching selection and the existing route IDs, source, purpose and domain restrictions. A selected vendor still requires separate approval of its TLS_SNI rules and inspection policy. O23_FIREWALL_READBACK_PENDING remains until effective enforcement is established. No substitute allowlist or NAT fallback is authorized.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
