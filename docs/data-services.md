# Data services of PROD

This page connects the parts that own data: database, messages, streams, warehouse, search and backups. The values are in
[data-contracts.json](../infra/catalog/data-contracts.json), the checks in `cicd/contracts/data_contracts.py`. Everything
here is Source. Nothing was created, connected or restored.

## Parts and their gate

| Part | Module | PROD file (gate) | First proof after an authorized creation |
| --- | --- | --- | --- |
| Aurora PostgreSQL | `postgres_cluster` | `database/postgres-cluster.tf` | TLS refused without a certificate check, two zones, managed secret |
| Queues, topic, jobs | `application_messaging` | `data-streaming/application-messaging.tf` | One synthetic message per queue, one dead letter sent back by RB-07 |
| EC2 fleet | `ec2_service_fleet` | `ec2-service/service-fleet.tf` | Replacement of one instance, recovery alarm of a standalone host |
| Lake rights | `lake_access` | `data-warehouse/lake-access.tf` | A role without a grant is refused although its IAM policy allows Glue and S3 |
| Isolated backups | `backup_isolation` | `backup/isolation.tf` | First copy in the isolated vault, restore in the isolated network |
| Workflow rights | — | `access/workflow-jobs.tf` | One quality run with a known failure |
| Workflow network | — | `data-warehouse/workflow-access.tf` | Zones and endpoints read back, dbt Pod started once |

## MWAA delivery while B-01 is open

**HOLD.** The existing v1 call in [mwaa_delivery_policy.py](../data/dags/mwaa_delivery_policy.py) keeps
the three dbt Python files, three writers, 11 publication rules and frozen tests. The
[v2 selector](../data/dags/mwaa_delivery_policy_v2.py) takes one explicit schema and one complete input.
It refuses mixed inputs and never converts a v2 document to v1. The [PROD Root](../infra/services/prod/ca-central-1/data-warehouse/README.md),
stack and [module](../infra/modules/mwaa_environment/README.md) keep v2 null. Review documents cannot select a
runtime or create an environment. The artifact inventory keeps the release hashes unset.

One v2 review covers nine exact keys with current S3 VersionIds and SHA-256 values. Each generation gets
its own prefix. Only the first seven objects are under `releases/<generation>/dags/`.

| Writer or supplier | Reviewed objects |
| --- | --- |
| Code | `warehouse_dbt.py`, `warehouse_dbt_discovery.py`, `warehouse_dbt_deployment.py`, `data_jobs.py`, `data_operations.py` |
| Package | `warehouse-dbt.package.json` with the blocked dbt deployment and current E071/E072 binding |
| JobConfig | `data_jobs.json` generated in quality, migration, Spark order from the data owner's independently pinned rows |
| Trust | `trust/<generation>/startup.sh` from the [separate renderer](../data/dags/render_mwaa_startup_v2.py) |
| Independent supply | `supply/<generation>/requirements.txt` outside all four write sets |

### Independent review and the generation freeze

Keep real SQL, role values, job files, staged exports and signed records outside Git. The reviewer
must authenticate the issuers and supply the pins independently of the candidate, bucket and writers.
The offline builder needs the reviewed imports from `data/dags`, `data/redshift-migrations`, `data/spark`
and `cicd/contracts`. Those build dependencies add no files to the MWAA prefix.

1. Bind the reviewed runtime and all nine object bodies to one PROD scope and generation.
   `mwaa-job-authority-v2` supplies the exact rows, migration phases and Spark manifest.
   A separate `mwaa-warehouse-targets-v2` pins the selected artifact bucket, execution role, application,
   original manifest bytes and SHA-256, migration statement digest and selected network. Its digest
   travels in the plan. Trust binds the authority, job digest, runtime and private dbt pin.
2. Keep all 14 publish denies, the four distinct, key-limited writer policies and the TLS deny.
   The proposed owner policy adds `FreezePublishedGeneration`. It denies every principal all object
   operations except `GetObject` and `GetObjectVersion` under the generation's `releases`, `trust` and
   `supply` prefixes, including new keys and replacements. This deny grants no read rights. The
   execution policy lists only the DAG prefix, reads only its seven current keys and pins each of
   the nine versioned reads. No writer supplies requirements.
3. Before synchronization, compare the owner's exact applied policy, protections and inventory with
   an independent `mwaa-seal-observation-v2` from the audit role. Bind the seal digest separately and
   inside `mwaa-release-review-v2`. Require the same owner and plan digests, scope, account, bucket,
   generation, nine versions and hashes, seven current versions and hashes, mutation deny, four empty
   effective write sets and no pending uploads, delete markers or changed keys. `sealed=true` alone fails.
   Require package issuance, freeze, owner observation and auditor observation in that order.
   Both observations must cover the release through expiry. Any policy change or loss of observation invalidates the review.

The comparison cannot prove that AWS applied a policy, an issuer signed it or a bucket administrator
cannot replace it. A future independent review needs actual policy and object readbacks, all effective
access paths, lifecycle and replication controls, and evidence that the freeze persists across the update.

### Job boundaries

- **Migration.** The independently pinned warehouse record also requires `migration_design`
  (the renderer inputs, including the version, target schema, role matrix and pinned initial
  association) and `migration_plan_sha256`. The private review host supplies only references
  to secrets. Never deliver role matrices, bootstrap inputs or observations in the DAG prefix.
  [Re-render DAT-01](../data/redshift-migrations/render_migration.py) at review time. Require
  the same four phases and seven statements in the candidate, receipt and job, in order.
  Refuse an old unbound record. Pin the canonical `migration-split-review-v1` from
  [the review helper](../data/dags/mwaa_delivery_policy_v2.py) independently. Preserve the full
  checksum. A split hash carried by the same unreviewed job is insufficient.

  **Transaction.** Only the first six statements belong in the DDL projection. Recompute
  the ordered array checksum for that subset. In the [offline adapter](../data/dags/data_operations.py),
  lock the ledger, claim the version and process only transaction-compatible SQL in one
  [TRANSACTION batch](https://docs.aws.amazon.com/redshift/latest/mgmt/data-api.html).
  Keep the 38-statement bound, duplicate-claim abort and exact one-row readback. Keep
  `migration-ledger-v2`, the NUL separator and compact UTF-8 JSON array. Reconcile old,
  ambiguous, multi-line or conflicting rows against the original SQL. Only a matching single-line
  legacy digest for one statement can be recognized automatically. Do not rewrite the ledger.
  Treat APPLIED and ALREADY_APPLIED as DDL observations only. Confirm DDL compatibility,
  privileges, concurrency, snapshot timing and rollback separately before any operational use.

  **Separate observation.** [COPY JOB CREATE](https://docs.aws.amazon.com/redshift/latest/dg/r_COPY-JOB.html)
  cannot run inside that transaction, even with AUTO OFF. Keep the exact terminal statement
  as an unexecuted intent. Reject mixed submissions. No AUTO_COMMIT fallback, direct job dispatch,
  create, drop or retry is enabled. Compare each separately pinned `migration-observation-v1`
  with the reviewed plan, generation, database, workgroup, version, DDL ledger and
  [restore planner](../data/redshift-migrations/operation_contract.py). Obtain a fresh, independent
  association and job readback before and after any separately authorized external step.
  With no DDL claim stop at DDL_PENDING. A DDL claim alone can leave DDL_OBSERVED_COPY_PENDING.
  After failure, timeout or an unclear acknowledgement, reconcile the statement ID, ledger and job
  first. Missing or inconsistent evidence stops progress. Never infer absence from an unreadable
  response. An unchanged matching job and DDL row give BOTH_OBSERVED with status HOLD, no authority
  and no resend. A different definition, duplicate, stale pin or unknown ledger requires investigation.
  The SQLite bootstrap journal remains an offline fixture. The review host must authenticate snapshots,
  including freshness and exclusivity. These checks do not demonstrate live database behavior.
- **Spark.** Match [the PROD selection](../infra/services/prod/ca-central-1/data-warehouse/warehouse-processing-boundary.tf)
  and its `warehouse_processing_candidate.spark_job`. Both files must use the independently selected
  `warehouse_storage_reference.buckets["data-artifacts"]` and the job must use the selected EMR role.
  Compare both full keys, VersionIds and SHA-256 values with the job and the reviewed manifest.
  The legacy field `manifest_uri` names the version-bound contract location. It is never a Spark
  command-line option. [The staging verifier](../data/spark/verify_staged_handoff.py) uses
  `--manifest` to check both local exports. The handoff to [validate_parquet.py](../data/spark/validate_parquet.py)
  uses `--contract <staged-filename> --reviewed-sha256 <contract-digest>`. Keep the exports
  outside the nine MWAA objects. No version downloader or live submitter is authorized. Submission
  stays closed until a separately reviewed adapter can preserve both versions through execution.
- **Glue.** The approved job fixes the ruleset name, text digest and exact rule names. Match the
  start and poll RunId, role, one ruleset and one result ID. Match the result back to that ID, run
  and ruleset. Compare database, table and partition on both records. Every expected rule must pass
  exactly once. Reject extras, contradictory scores or counts and partial results.
  [The existing package check](../data/dags/warehouse_dbt_deployment.py) remains responsible for
  the pinned quality projection, scope, generation, time window and dbt binding. The plan also
  matches the reviewed ruleset digest and rule set to the Glue job. Service doubles provide no run receipt.

The response fields and batch mode follow the published botocore 1.43.56
[Glue](https://github.com/boto/botocore/blob/1.43.56/botocore/data/glue/2017-03-31/service-2.json) and
[Redshift Data API](https://github.com/boto/botocore/blob/1.43.56/botocore/data/redshift-data/2019-12-20/service-2.json)
models. Confirm the actual managed SDK before use.

### Stopped fleet and recovery

Startup clears old variables before exporting the job digest and private dbt pin settings. No file and
no digest means idle discovery. A partial delivery fails. Even a matching job file cannot register a
data DAG. DAG-10 models four stopped descriptions with `basis=SYNTHETIC` and `registered_data_dags=[]`.
It establishes no real import, DAG registration, scheduler state or worker state. DAG-14 uses matching
controls and separate runtime substitutions at the Root, stack, module and delivery boundaries.

For a future authorized update, keep schedules absent, DAGs paused and blocked, catchup off,
concurrency at one, retries at zero and active and queued runs at zero. Stop and drain the old
generation first. An independent `mwaa-fleet-inventory-v2` must cover the scheduler and every worker
by name and boot ID before synchronization and again at the final check. Require each synchronization
to fall between those observations. Compare the full release, runtime, object versions and job digest.
Re-evaluate package, quality, pin, Trust, owner, seal and release at the end. Expiry is exclusive.

On expiry during an update, restart, replacement, partial sync, mixed generation or missing readback,
keep every instance stopped. Invalidate the old observations, reconcile queued work, obtain a fresh
whole-generation review and reissue the affected records. Use a new generation for changed bytes.
Resynchronize the entire fleet and repeat both inventories. A rollback needs the same review including
current security eligibility. Never extend a deadline in place or restore single keys. Even a matching
comparison ends at **HOLD**.

### Managed runtime and network prerequisites

The [published package inventory](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/6408e9488a816f8ff03ce24599df49700b6c648e/Phase03-03/P0303-B01-EV-01/20261227/delivery/public/packages.csv) and
[CVE evidence](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/6408e9488a816f8ff03ce24599df49700b6c648e/Phase03-03/P0303-B01-EV-01/20261227/delivery/public/CVE_by_package.csv) are version comparisons. PM's independent breakdown
of the 34 Critical/High items is 26 matching the public AWS BOM, one differing across AWS sources
and seven limited to the upstream comparison. For CVE-2026-86467 the guide's Amazon provider 9.34.0
falls below 9.38.0. The AWS public constraints and BOM list 9.38.0, outside that range. Neither
identifies the installed package or an AWS backport. The public 3.4.1 image remains a comparison only.

The dbt DAG imports `airflow.providers.cncf.kubernetes.operators.pod.KubernetesPodOperator`.
The Kubernetes provider at 10.21.0 appears in the 3.3.1 constraints and matches the published range
for CVE-2026-120353. The public BOM has no corresponding entry. Require the target Region, environment
and managed build, Python and Airflow versions, official constraints, requirements, complete resolved
Lock and actual installed inventory. Compare their digests and the independently reviewed
`mwaa-runtime-inventory-v2` projection, including matching Airflow core, Amazon and Kubernetes
providers and operator path. Later confirm resolution, import compatibility and the actual installed
versions under separate authorization. A matching projection alone cannot establish these facts.

Reuse [workflow_network](../cicd/contracts/data_contracts.py) with the selected MWAA interface
endpoints in [the catalog](../infra/catalog/data-contracts.json). In addition to `kms`, `logs`,
`monitoring` and `sqs`, require `glue` for quality, `redshift-data` and `sts` for migration,
`emr-serverless` for Spark and `eks` and `sts` for dbt. Require the S3 gateway and the private
Kubernetes API on 443. Later match the selected subnet routes, private DNS, endpoint security groups,
service zones and cluster access against [the Root](../infra/services/prod/ca-central-1/data-warehouse/workflow-access.tf).
The common Terraform endpoint list alone cannot establish job reachability.

Unknown catalog constraints retain `AIRFLOW_CONSTRAINTS_NOT_CONFIRMED`. Keep B-01 and 21h on HOLD
pending the original AUD-90 list and applicability review, AWS support and patch evidence for the
specific build, the actual Lock, supply-chain and license evidence, separately authorized checks,
independent review and the applicable Owner decisions. No review pin authorizes activation.

## Who changes what

- **Database roles**: `data/postgres-bootstrap/render_bootstrap.py` prints the SQL. Running it is on hold: the access host
  reaches port 443 only and the database admits port 5432 from the cluster nodes only, so no reviewed route for the operator
  exists yet. Once it does, one operator runs the SQL with the bootstrap secret. Applications sign in with IAM or a Vault role
  and never read that secret.
- **Application rights**: the input `data_access` of the identity in `platform-addons` names object prefixes, topics, queues
  and notification topics. The output `access` of the messaging module has the same shape. The search domain grants a role in
  its own policy. A NetworkPolicy is added with the component `streaming` of the application.
- **Point-in-time window**: exactly one owner. With `aws_backup` the continuous rule of the backup plan has the same number of
  days as the cluster. Two owners would shorten each other's window.
- **Warehouse changes** use the reviewed, serialized migration above. COPY jobs start switched off.
- **Bucket notification of `data-raw`**: Redshift writes it through the S3 event integration. Terraform never manages it.
- **Search roles**: `data/search-roles/render_roles.py` prints the requests, one operator sends them with the master role.
- **Data quality** has one owner per table. Glue and dbt must have disjoint ownership.
- **dbt**: `data/dbt/check_models.py` checks the text offline. `dbt parse` in the pinned image belongs to the technical
  verification. Results in Redshift need the real environment.

## Streams

- Flink delivers at least once. Readers remove duplicates by `event_id`. Exactly once is not claimed.
- A later version starts from the latest snapshot. State that cannot be restored stops the start. Dropping state needs its own
  decision.
- Topics for Firehose carry plain JSON. Topics with the schema registry format are read by Flink only.
- A Firehose stream cannot change its topic. A new topic is a new stream; the old one is removed after its last file is read.

## Vector search

`data/vector-search/vector_client.py` stores and finds passages in the OpenSearch collection or in Elasticsearch. No model
provider is chosen, so the application passes the embedding function. Rules:

- One index belongs to one model and one vector length. Another model gets a new index.
- Every document has an audience. The audience of a question comes from the verified token.
- Passages are text of others. A program that gives them to a model puts them into the data part, gives that request no tool and
  no right, and shows the source. A passage can never start an action.

## Backups

| Resource | Point in time | Periodic | Isolated copy | Restore test |
| --- | --- | --- | --- | --- |
| Aurora | cluster or AWS Backup, one owner | AWS Backup | yes | isolated network |
| DynamoDB | PITR of the table | AWS Backup, needs the advanced features of the Region | yes | new table name |
| S3 (selected buckets) | AWS Backup continuous | AWS Backup | yes | new bucket |
| EBS | — | AWS Backup | yes | new volume |
| Redshift Serverless | service recovery points | service snapshots | no, not supported by the isolated vault | new namespace |
| OpenSearch | automated snapshots | manual snapshots | no | new index name |
| MSK | no backup, retention of the topic | — | no | replay from the source |

The lock of the main vault is reversible (governance). The irreversible compliance mode is decision D-13 of the Owner and is no
input of the module.

## Stop conditions

Stop and report when a zone, an endpoint, a role or a key differs from the readback, when a restore would write over an existing
object, when a migration version has another checksum, or when an isolated copy fails twice. Never repeat a job on a guess.
