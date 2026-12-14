# DEV ops-automation draft

This root composes `dynamodb_table`, `ops_automation`, `ssm_operations`, `eventing`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

Pass 9 (pre-implementation, unverified): `preimpl-ssm-runbooks.tf` adds custom SSM
Automation runbooks through
[`ssm_automation_runbooks`](../../../../modules/ssm_automation_runbooks/README.md):
- an ASG rolling instance refresh with rollback only for an explicit desired launch template;
- a pre-change RDS or Aurora snapshot;
- an `aws:approve` gate in STG and PROD;
- no direct maintenance tasks in the prepared path.

`ssm_runbooks` must stay null (validation), so this root's Closed Draft activation is
unchanged.

## Batch 08G-2 offline boundaries

All prepared inputs remain null-only. References are offline projections. The existing account-scoped ops-findings, ops-operations, ops-analysis and ops-idempotency tables use the ops CMK and require approved PITR days. Verify account separation and ownership before creation. The actual table ARN inventory requires B10 admission before backup selection. Endpoint selection, observed protection and restore remain independent. There is no TTL. Immutable inserts require attribute_not_exists(PK) with exact composite identity where applicable, transactional idempotency, fencing and independent immutable export.

The hosted AppConfig profile has no approved content, deployment or readback. The fixed ASL reports supplied status only. It cannot consume a claim or authorize dispatch. In every environment the missing trusted O4 executor must bind scope, target, request and deployed policy digests, enforce 1–900 seconds against a trusted clock, consume once in a durable transaction and recheck the lease fence before the first effect. SQLite and native approval cannot provide that authority.

No bus rule dispatches jobs. The optional intake Pipe stays STOPPED. Source ownership, encrypted SNS and backup EventBridge compatibility, subscriptions and separate delivery failure reporting require independent evidence. No alarm route is selected. Toronto maintenance and developer schedules stay disabled. No patch, replay, direct task or command permission is introduced.

B09 resolves selection and CMK compatibility. B10 binds producer lineage and receipts. B11 reviews role trust, PassRole, per-runbook permissions, policy content and artifact provenance. B12 test source remains deferred. O-06, ASG writer authority, billing decisions, Config Object Lock, certificate rotation, dedicated origin CA and backup recovery remain open. No runtime or cost measurements are available.

## Scoped selection candidate (B09B)

PagerDuty and BMC Helix selections describe downstream requirements. Independent operations sources, topics and native approvals retain their owners. No subscriber, adapter, topic or dispatch is created. B10 must establish route ownership and disjoint Alertmanager and SNS paths.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
