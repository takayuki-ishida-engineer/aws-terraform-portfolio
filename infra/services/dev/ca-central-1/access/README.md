# DEV access draft

This root composes `org_guardrail_policies`, `iam_access`, `iam_account_policies`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Batch 08F-3 — Service execution candidates

All new inputs default to null. M2a rejects both activation designs. References alone create nothing. The following keys describe possible Access ownership. Selection, effective permissions and actual service compatibility remain BLOCKED.

| Role key | Intended scope and outstanding evidence |
|---|---|
| config_recorder | Review the mutable AWS_ConfigRole default version against the boundary and verify recorder/channel delivery. Existing service-principal delivery and STG/PROD Object Lock conflict remain unchanged. |
| msk_connect | Exact consumer and internal names, output prefixes and optional pinned plugin reads. Generated names and plugin access need evidence. |
| flink_application | Approved consumer groups, output and pinned artifacts. VPC ENI permissions and routes remain open. |
| firehose_msk_source | Single topic and exact groups. Verify generated groups, AlterGroup need and private cluster policy. |
| firehose_msk_destination | Separate role for the same stream, two delivery/error prefixes. Verify both trust contexts and multipart listing needs. |
| emr_serverless | Scoped Spark inputs, outputs, pinned artifacts and optional catalog reads. Verify application, job, staging and search FGAC independently. |
| glue_data_quality | Direct evaluation on exact trusted tables. Verify ruleset resource support and external caller authorization. |
| mwaa_execution | Five log groups, exact same-account Celery queues and ops key. Verify service ownership, metrics namespace, network, encryption and external DAG receipt. |

An independent owner must approve and authenticate the actual boundary, default version and effective limits. Hashes and operator strings confer no authority. Human Identity Center, member policies and SCPs remain separate. A4 master, application and vector roles, Security Lake registration and warehouse COPY requests are untrusted metadata only. Access neither adopts nor grants to them. Existing platform, observability, vendor, warehouse publication and service-linked identities retain their owners.

B09/B10 must sequence approved selection and boundary, base identities, KMS and storage policies, actual resources, runtime attachments and finally service creation. Storage direct principals require existing roles. No targeted applies or reverse dependencies. B10 owns trusted identity-ref publication. B11 must verify actual trust context, role names, effective policies, log ownership, route manifests and version-pinned fetches. PassRole requires an independently authorized caller, exact role and verified iam:PassedToService. No wildcard fallback.

S3 policies enforce object scope with Bucket Keys. Native service grants, artifact compatibility, KMS and storage readback, OpenSearch/AOSS permissions and orchestration remain pending. No live actions, certificate rotation writer, origin truststore or O-10 resolution are included.
