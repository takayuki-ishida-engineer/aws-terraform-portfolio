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

The review channel must independently authenticate the data owner, Trust, package pin, release and
bucket-owner observation. Bind the audit and execution identities, exact SQL including statement boundaries,
Glue ruleset, targets and versioned Spark handoff before accepting the job bytes. Keep SQL, role values,
job files and receipts out of Git. A locally computed checksum cannot confer this authority. Startup clears
the old variables first and exports only the independent job digest and private dbt pin settings.
No file and no digest means idle discovery. A partial delivery fails. Even a matching job file cannot
register a DAG during HOLD. The explicit client argument of the operation helper remains an offline test
seam. The legacy Spark helper's `--manifest` argument cannot replace the staged `--contract` and
`--reviewed-sha256` handoff. Keep submission disabled pending a reviewed execution adapter.

The 14 publish denies constrain principals, actions and keys. The proposed read policy lists only the
generation's DAG directory. It allows current-object reads for the seven sealed DAG keys and binds each
versioned read to its reviewed VersionId, including startup and requirements. The owner must retain the TLS deny,
confirm supply isolation and seal the generation against further changes **before** synchronization.
Key permissions alone cannot approve Python bytes. A signed review must bind the exact managed build,
Airflow, Python, provider inventory, constraints, Lock, requirements and a separate B-01 receipt.
The offline comparison of opaque bytes cannot establish patch coverage, dependency completeness or
signer identity. B-01, an independent review, decision 21h and separate execution authority remain open.

MWAA synchronization can expose a partial release. A future authorized cutover must stop existing DAGs,
drain old work, exclude outstanding writes and read back the scheduler and every independently enumerated
worker. All nine objects, dependency versions, DAGs and digests must agree. Keep schedules absent, DAGs
paused and blocked, retries at zero, concurrency at one and active and queued runs at zero. Missing,
expired or inconsistent evidence keeps the fleet stopped. A rollback requires a fresh review of the
entire generation, including current security eligibility. Never restore individual objects.

## Who changes what

- **Database roles**: `data/postgres-bootstrap/render_bootstrap.py` prints the SQL. One operator runs it through
  the port forwarding of the access host (profile `Portfolio-Host-Access`) with the bootstrap secret. Applications sign in with IAM or a Vault role and never read that secret.
- **Application rights**: the input `data_access` of the identity in `platform-addons` names object prefixes, topics, queues
  and notification topics. The output `access` of the messaging module has the same shape. The search domain grants a role in
  its own policy. A NetworkPolicy is added with the component `streaming` of the application.
- **Point-in-time window**: exactly one owner. With `aws_backup` the continuous rule of the backup plan has the same number of
  days as the cluster. Two owners would shorten each other's window.
- **Warehouse changes**: the workflow `migration` applies one version in one transaction and writes the ledger row first. The
  same version with other SQL stops. COPY jobs start switched off.
- **Bucket notification of `data-raw`**: Redshift writes it through the S3 event integration. Terraform never manages it.
- **Search roles**: `data/search-roles/render_roles.py` prints the requests, one operator sends them with the master role.
- **Data quality**: a table is tested by Glue or by dbt, never by both. A run without a result, for another partition or with
  other rules is a failure.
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
