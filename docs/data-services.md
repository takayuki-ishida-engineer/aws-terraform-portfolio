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

The delivery list of the workflow service holds exactly three files (`mwaa_delivery_policy.py`), and a protected test counts
them. `data_jobs.py`, `data_operations.py` and `data_jobs.json` join the list only with an approved change of that test. Until
then the data jobs exist as Source and cannot be published.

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
