# DEV security-baseline draft

This root composes `audit_logging`, `threat_detection`, `security_lake`, `private_ca`, `certificate_automation`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Security Lake candidate (CF-37)

Both root and stack still reject every non-null configuration. The nullable
`configuration.security_lake` contract below describes child fixtures only.
All fields are optional. No sources or subscriber are selected by default.

| Field | Fixture contract |
|---|---|
| `mode`, `existing_ref` | Strings. Only `create` can declare resources. `existing` and `disabled` remain read-only with no sources or subscriber. |
| `key_arn`, `registration_role_arn`, `org_trail_arn`, `retention_days` | Create retains the exact synthetic CMK, registration role and Organization Trail strings, null existing reference and numeric 30-day retention. |
| `native_source_names` | Empty string set by default. Only CLOUD_TRAIL_MGMT, VPC_FLOW, ROUTE53 and SH_FINDINGS at source version 2.0. |
| `subscriber` | Null or one object. Required strings are `vendor` (elastic_security or splunk_enterprise_security), `subscriber_account_id` (explicit fixture 000000000000) and `external_id` (explicit fixture fixture-security-lake-subscriber). Required `source_names` is a nonempty string set contained in the enabled sources. |

PR-S retains ownership in this root and state. The dependency order is
authorized KMS, registration role and service prerequisites → data lake →
native sources → S3 subscriber → service-managed SQS notification. Each
source name has one writer for the scoped account and region only. CloudTrail
management events require an existing multi-region Organization Trail with
read and write management events. This module creates no organization,
trail or service role.

`candidate_resources.security_lake` exposes `data_lake_arn`,
`native_sources_candidate` and `subscriber_candidate`. The notification
resource supplies the scoped SQS ARN and URL. These outputs cannot establish
SIEM connectivity, ingestion or readiness. Never adopt an HTTPS subscriber
into this state. Datadog and Sumo HTTPS flows and vendor ingestion remain
unimplemented here.

Batch 09 resolves one SIEM through `technology_selection` without fanout.
Batch 10 binds verified interfaces through the existing Handoff. Keep direct
CloudWatch Logs and CloudTrail delivery disjoint from Security Lake coverage.
AWS native security remains independent. Real account scope, source availability,
service permissions, SQS access, vendor reader and normalization remain open.

O-02／O-13-B06B-01 covers only the four protected CF-37 files and expires on
successful push or starting baseline mismatch. It grants no permanent writer
change, organization management, activation, migration, deletion or execution.

## Audit and native detection source contracts

The audit_threat_design, security stack and prepared child inputs remain
null-only. The nine service modes have no effective default. Only create
requests supply resource settings. Existing mode carries opaque references
and independently pinned evidence digests for offline review, without
adoption or mutation. Disabled mode supplies neither. Security Lake remains
separately owned. B09 must resolve effective modes and CMK selection. B10
must establish provenance and independently read back effective policies.

CloudTrail uses a deterministic account trail ARN in both storage and logs
key source lists. The prepared trail covers read and write management events
with global events and log file validation. Logging stays false. It cannot
satisfy Security Lake CLOUD_TRAIL_MGMT, which requires a verified organization
trail. Config uses the scoped service source, the same logs key, an empty S3
prefix and an explicit global resource choice. Recording stays false. Neither
setting authorizes stopping existing services. Only DEV without default
Object Lock retention can prepare the current Config destination. Locked
destinations report CONFIG_DESTINATION_OBJECT_LOCK_DEFAULT_RETENTION_UNSUPPORTED.
STG and PROD need a separate protected destination decision.

The identity owner must supply the recorder role. A customer role needs
reviewed recording permissions, Config service trust with scoped SourceAccount
and SourceArn, exact PassRole, bucket ACL and list access, ACL-constrained
writes under AWSLogs/<account>/Config/ and logs key Decrypt and GenerateDataKey.
The service-linked role needs independent confirmation. Boundary metadata
does not establish applicability to that role. No new IAM grants are made.

CSPM requires Config coverage and explicit standards. Unified Security Hub
uses a separate API. GuardDuty EKS audit logs require an explicit feature
choice independent of control-plane log delivery. Inspector targets EC2 and
ECR. Access Analyzer retains account and unused-access analyzers. Findings
integration, SH_FINDINGS readiness and actual coverage remain unverified.

Macie account mode and automatic discovery settings require separate review.
Creating the optional ONE_TIME job can immediately scan the entire app-data
bucket at the supplied sampling percentage. Data-owner consent, cost review
and execution approval are mandatory before creation. No scan, delivery,
operational adoption or native integration is authorized by these candidates.

## Batch 08F-2 — Workload PKI and backend certificate metadata

Q3 remains closed at the root, stack and children. Prepared inputs default to null and reject activation. Operator inputs only cross-check names, lifetimes and the scoped path. The separate synthetic fixtures retain one unsigned subordinate and one SSM placeholder respectively.

Under future approved CA administration in the same account and ca-central-1, private_ca would self-sign and install the root from its native CSR, then sign the existing subordinate's CSR with SubordinateCACertificate_PathLen0/V1 and install its certificate and chain. Only the subordinate serves workload issuance. Platform workloads cannot sign CAs. Native resources retain public certificates. Candidate certificate references expose ARNs and public PEM digests without exporting private keys, CSRs or PEM. Installation dependencies and matching hashes cannot establish trust or ACTIVE status.

Destruction is guarded. Replacement, migration, renewal and deletion require separate approval. Input day bounds establish no operating period. Actual root expiry must accommodate the subordinate and renewal overlap. CRL/OCSP selection, accessibility and policy remain open. No cost or live availability has been verified. B10 must authenticate and publish the installed hierarchy before platform binding and eventual issuance. Both legacy pki-ref and certificate-ref remain BLOCKED with null values.

Terraform only initializes the String at `/<project>/<env>/<region>/pki/backend-client-certificate-arn` to `UNINITIALIZED`, protects it from destruction and ignores value updates. The certificate workflow alone owns future updates. No live rotation writer is provided here. Owner approval and runtime readback of value and version remain pending. The ACM candidate ARN stays null and no leaf is issued.

CloudFront to API Gateway requires an independent dedicated origin-client CA, verified certificate and CA digests, versioned truststore, revocation, transport and Cognito evidence. Neither workload CA belongs in that truststore. The SSM path concerns only backend client metadata. API Gateway Stage compatibility and backend TLS through NLB to Istio remain open under O-10. Istio owns mesh mTLS and edge/API own viewer and regional ACM certificates. Routes remain blocked without independent trust evidence.

## Scoped selection candidate (B09B)

External subscriber purposes must match their selected SIEM vendor and delivery context. Native Security Lake, CloudTrail, audit, PKI and Config controls remain independent. SolarWinds needs explicit Config create/existing context with the required inputs. A disabled or absent context remains blocked. B11 owns effective vendor IAM and placement. No CSPM or hybrid activation is implied.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
