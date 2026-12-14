# DEV data-warehouse draft

This root composes `redshift_serverless`, `glue_catalog`, `emr_serverless`, `mwaa_environment`, `glue_data_quality`, `opensearch`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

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

`preimpl-ai-search.tf` adds the M2a Closed Draft input `ai_search_collection` beside
the main-owned contract. It defaults to `null` and validation refuses any other value.

| Input | Module | Effective value | Source |
|---|---|---|---|
| `ai_search_collection` | `opensearch_serverless_collection` (purpose `vector`, VECTORSEARCH) | Null; when set: private VPC endpoint, no public access, no dashboards, standby replicas on | Root fixed for the draft; Module Defaults |

The A4 data-search domain (`configuration.opensearch`, module `opensearch`) is
unchanged; the vector collection has its own name, encryption, network and data
access policies. Output `ai_search_collection_candidate` is an empty map.

## Warehouse and processing contracts (B254–B266)

The legacy fixtures remain independently gated. The parameterized Redshift
path and the processing design, stack and prepared children all require null
inputs under M2a. They add no committed service selection. Q3 and O-06 remain
open. The candidate outputs are source metadata only and grant no activation,
data access, DDL, schema publication or job execution authority.

### Private warehouse and SQL clients

The network capacity projection supplies warehouse-tier subnet IDs, CIDRs,
AZ IDs and planned reserves. EVR requires three supported AZs and the configured
warehouse route on the S3 gateway. The two-AZ DEV candidate retains the O-11
REDSHIFT-EVR-OFF-2AZ exception with approval NOT_RECORDED. Two-AZ provider
behavior remains unverified. Static budgets cannot establish live capacity.
No additional AZ or changed environment default is implied.

The namespace role stays local with the supplied permissions boundary. COPY
reads require explicit prefixes on actual raw or processed storage buckets.
Direct legacy module calls omitting read_prefixes retain bucket-wide reads.
UNLOAD writes use a separate prefix. The E069 sink candidate carries one
reviewed read prefix and the actual COPY role. Bucket and endpoint policies
and KMS grants require separate approval. The data key covers the namespace
and data objects. The security key protects the managed admin secret, which
must never be supplied to dbt or MWAA.

Platform base precedes the warehouse boundary and then Platform node egress.
Only the projected EKS node SG is selected for SQL. Clients must use
workgroup.endpoint_address on TCP 5439 with verify-full and the AWS Redshift
CA bundle. B10/B11 must resolve E072 IRSA versus Pod Identity, database
permissions and client credentials. No direct MWAA or EMR SQL path is granted.

### Prepared processing

- Glue external Parquet tables bind ordered column and partition definitions
  to exact S3 prefixes and canonical digests. Quality definitions bind raw
  DQDL digests and separate evaluation identities to actual catalog outputs.
  No evaluation, partition management or Spectrum authorization is implied.
- EMR Serverless uses explicit CPU, memory and disk ceilings and idle auto-stop
  with auto-start disabled. The pinned Spark job, contract and execution role
  must match. Independent review must bind the contract bytes to actual
  read and write locations before any job run.
- MWAA remains private with two private AZs, a separate role and the data CMK.
  The external AES256 bucket owner retains publication controls. Exact plan,
  versioned requirements and startup objects, protected writer policies and
  current independent owner receipt remain mandatory. DAG publication, EKS
  orchestration and package adoption remain blocked.
- Service SGs limit HTTPS to the S3 prefix list and selected interface SGs.
  MWAA self traffic uses 443 and 5432 only. Endpoint ingress, private DNS,
  SQS, logging, monitoring, KMS, Airflow, Glue, STS and private EKS paths still
  require service-specific review. The access identity reference remains
  blocked. B08F/G/B11 own outstanding trust, PassRole, key and bucket policies.
  B09/B10 must establish selection, provenance and phase bindings.

No release, quota, schema semantics, connectivity or runtime outcome has been
verified for these candidates. A4 search and AI remain separate B08E-2 work.

## Independent data and AI search candidates

A4 data search (B267–268) retains the exact legacy fixture. The prepared
domain has separate null gates at root, stack and child. It uses the warehouse
network, compute, key and identity projections. Private AZ placement and
static IPv4 reserves cannot prove live capacity, blue/green headroom or
engine, EBS and instance compatibility. No sizing or release is approved.

EKS reaches the proposed domain through a node SG pair on TCP 443. Only a
selected Spark writer with the matching execution role gets the separate EMR
pair. Platform owns node egress after the warehouse boundary phase. Existing
HTTPS permissions can overlap. TLS, DNS, mesh and workload policy need
independent qualification.

The master role is separate from the application and optional EMR roles.
HTTP grants address literal workload index paths. POST can write. FGAC
mappings and matching identity policies are still required. Global bulk,
metadata and multi-search paths need separate connector review. Candidate
statements do not attach permissions or prove indexing or query access.

AI search (B269–271) defaults to unselected independently of A4. The private
VECTORSEARCH candidate uses its own endpoint SG and separate reviewed reader
and writer roles, literal indexes and no dashboards. It shares no A4 policy,
role or index. B09 must select at most one AI backend, with the existing
Elasticsearch alternative separate. The RAG client, model, dimensions,
mappings, chunking and ingestion remain undefined.

Both prepared AWS paths require the projected data CMK. DEV's AWS-managed
default is unchanged and cannot silently activate either path. Q3, O-06,
effective key mode, service-linked roles, grants, B10 provenance, runtime
access, costs, migration and recovery remain open. These blocked outputs
are unpublished metadata with no operational verification.

## Scoped selection candidate (B09B)

AI vector search follows the AI selection alone. Amazon OpenSearch Serverless and Elastic use distinct paths. Log analytics selects neither path. A4 data domains use an independent explicit assertion. Absent context leaves A4 independent, false rejects a request and true without a candidate needs input. No model, RAG workload or domain migration is inferred.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
