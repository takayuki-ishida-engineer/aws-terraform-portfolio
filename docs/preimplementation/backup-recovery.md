# Backup and recovery design (pre-implementation, pass 8)

Local branch design asset. Nothing here has been applied, backed up or restored, and no
real AWS or EKS environment was contacted. RPO and RTO values are **design targets,
unverified and not guarantees**: no restore has been measured. Retention values are
design decisions that the Owner may change; costs are directional only.

Controlling rules: AGENTS.md (cross-Region replication and disaster recovery
orchestration are out of scope; Secrets Manager approach A; no real AWS) and the
controlling MASTER_POLICY. The Closed Draft `backup` root keeps `configuration = null`;
the new `backup_protection` input stays null (M2a).

## 1. Scope

| Item | Classification |
| --- | --- |
| Same-Region, same-account backups of every stateful in-scope service | IN SCOPE (this document) |
| Restore procedures (runbooks R1-R13) and restore testing automation | IN SCOPE |
| Backup failure monitoring | IN SCOPE |
| Cross-Region copies, cross-account vaults, multi-Region active/passive, DR orchestration | OUT_OF_SCOPE (AGENTS.md); `backup_protection` defines no copy action |
| Logically air-gapped vault | OUT_OF_SCOPE for this pass (cross-account sharing model); input kept only in the Closed Draft `backup_plan` fixture |
| Measured RPO/RTO, restore drills on real AWS | NOT_TESTED (no real AWS; MASTER_POLICY section 15) |

## 2. Implementation map

| Component | Path | What it does |
| --- | --- | --- |
| Backup protection module | `infra/modules/backup_protection` | Vault (CMK, `prevent_destroy`, deletion-deny policy), tier plans and explicit or scoped EBS selections, service role, failure rule + vault notifications to an encrypted topic, delivery alarm; optional Vault Lock, restore testing, Audit Manager framework, OpenSearch snapshot role |
| Root wiring | `infra/services/dev/ca-central-1/backup/preimpl-backup-protection.tf` | DEV/STG/PROD retention matrix; materialized into STG/PROD roots |
| Existing Closed Draft | `infra/modules/backup_plan`, `backup/main.tf.json` | Unchanged Q2R synthetic fixture (periodic-only DEV) |
| PV snapshots | `infra/modules/eks_cluster_addons` `snapshot_controller`; `kubernetes/platform-storage/volumesnapshotclass-ebs.template.yaml` | CSI snapshot controller add-on and a Retain VolumeSnapshotClass |
| PV backup tagging | `kubernetes/platform-storage/storageclass-gp3.template.yaml` | `tagSpecification_N`: backup=standard, env, project on every provisioned volume |
| Elasticsearch (ECK) | `kubernetes/gitops/alternatives/eck/snapshot.template.yaml` | S3 repository and SLM policy definitions, IRSA service account |
| S3 bucket backup tagging (pass 10) | `infra/modules/s3_purpose_buckets` (`backup_tier`), DEV storage root | `backup=standard` on `app-data` and `data-raw`; versioning enforced |
| Redshift Serverless namespace tag (pass 10) | `infra/modules/redshift_serverless_warehouse` (`backup_tier`) | `backup=standard` on the namespace |
| Vault Raft snapshot job (pass 10) | `kubernetes/gitops/vault/raft-snapshot.template.yaml` | Daily native snapshot onto a backup-tagged PVC |
| Artifact bucket version expiry | `docs/preimplementation/ci-patches/0013-artifact-bucket-noncurrent-retention.patch` | Candidate change to the Core `s3_artifact_bucket` (not applied) |

## 3. Environment policy

| Setting | DEV | STG | PROD | Rationale |
| --- | --- | --- | --- | --- |
| Vault | `<p>-dev-backup-vault` | `<p>-stg-backup-vault` | `<p>-prod-backup-vault` | One vault per environment account |
| Daily snapshot (tier standard), 05:00 UTC | 7 days | 14 days | 35 days | DEV short and cheap; PROD covers a monthly close plus slack |
| Monthly snapshot (1st, 06:00 UTC) | none | none | 365 days | Yearly look-back for PROD only |
| Continuous backup, State bucket (tier pitr) | none (versioning) | 14 days | 35 days | S3 point-in-time restore; 35 days is the AWS maximum |
| Recovery point deletion deny | off (cleanup) | on | on | `protect_recovery_points` |
| Vault Lock | none | none | governance recommended | Owner decision (APPROVAL_BLOCKED); compliance mode is irreversible |
| Restore testing | none | recommended weekly (RDS, DynamoDB, EBS, S3) | recommended monthly (RDS, DynamoDB, EBS, S3); Redshift Serverless by runbook R13 (quarterly) | Cost of restored copies; input stays null. Allowed types (guide, 2026-12-12): Aurora, DocumentDB, DynamoDB, EBS, EC2, EFS, FSx, Neptune, RDS, S3. Redshift is excluded by validation (pass 11): Serverless coverage is not stated |
| Audit Manager framework | optional | recommended | recommended | Needs AWS Config recording (security-baseline) |
| RDS automated backup retention | 7 days (module fixed) | 7 days | 7 days (Aurora input) | Native PITR owner, see section 5 |
| DynamoDB PITR | approved input | approved input | approved input | Closed Draft `approved_pitr_days` |
| Secrets Manager recovery window | 30 (module default, 7-30) | 30 | 30 | Accidental deletion is reversible |
| KMS deletion window | 30 days | 30 days | 30 days | Maximum window; rotation on |
| State bucket noncurrent versions | 90 days (module default) | 90 | 90 (up to 365) | Previous State versions are the bad-apply recovery path |
| Snapshot retention, Elasticsearch SLM | 14d | 14d | 35d | `${snapshot_retention}` |

## 4. Targets

RPO/RTO: design targets only (unverified). Costs are relative (storage of recovery
points dominates; restore testing adds temporary resource cost).

| Target | Backup method | Retention | Window | Encryption | IAM | Deletion protection | Recovery method | Dependencies | RPO / RTO target | Cost impact | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RDS PostgreSQL / Aurora | Native automated backups (PITR) + AWS Backup daily snapshot (explicit standard ARN) | 7 days native; daily per section 3 | AWS-chosen backup window; AWS Backup 05:00 UTC, 8 h completion | Storage encrypted (module fixed), verify recovery point key | Backup role; key policy grant | `deletion_protection = true`, final snapshot, `prevent_destroy` | R1: restore to point in time or from snapshot to a new instance, then switch the endpoint/secret reference | KMS, subnet group, security groups, Secrets Manager reference | 5 min / 2 h | Snapshot storage beyond the free allocation | IMPLEMENTED_CANDIDATE (tagging by the database owner is an input) |
| DynamoDB tables | PITR (module) + AWS Backup daily | PITR approved days; daily per section 3 | Continuous; 05:00 UTC | Verify table and recovery point keys separately | Backup role | `deletion_protection_enabled` outside DEV, `prevent_destroy` | R2: restore to a new table, then repoint | KMS | 5 min / 2 h | PITR and backup storage | IMPLEMENTED_CANDIDATE |
| EBS volumes of Kubernetes PVs | AWS Backup daily via StorageClass tags; on-demand CSI VolumeSnapshots | per section 3; manual snapshots Retain | 05:00 UTC | EBS CMK (StorageClass `kmsKeyId`) | EBS CSI role (snapshots), backup role | `reclaimPolicy: Retain` | R3: restore the snapshot to a volume, bind with a pre-provisioned PV or VolumeSnapshotContent | snapshot-controller add-on, EBS CSI driver | 24 h (daily) / 4 h | Snapshot storage | IMPLEMENTED_CANDIDATE (crash-consistent only) |
| S3 purpose buckets `app-data`, `data-raw` | Versioning + AWS Backup daily by explicit bucket ARN | Versions per noncurrent lifecycle; daily per section 3 | 05:00 UTC | Data CMK, verify recovery point key | Backup role (`AWSBackupServiceRolePolicyForS3Backup`); data key policy grant (KMS root input) | `prevent_destroy`, `force_destroy = false`, public access block | R4 (object version) or AWS Backup restore to a new bucket | KMS grant | 24 h for bucket loss, 0 for overwrite / 4 h | Recovery-point storage of two buckets | IMPLEMENTED_CANDIDATE |
| S3 derived buckets (`data-processed`, `data-artifacts`, logs, truststore) | Versioning only; rebuilt from `data-raw`, the release tags or re-delivered by the source service | Noncurrent lifecycle | n/a | Bucket CMK or SSE-S3 (access logs) | n/a | `prevent_destroy` | R4 or rebuild | Source data | 0 for overwrite / rebuild time | Version storage | IMPLEMENTED_CANDIDATE (by design no AWS Backup) |
| S3 artifact and snapshot buckets | Versioning (Core module); noncurrent expiry candidate 0013 | versions kept indefinitely today | n/a | SSE-S3 | n/a | `force_destroy = false`, public access block | R4: restore a previous object version | none | 0 for overwrite or delete / 1 h | Noncurrent version storage grows without 0013 | PARTIAL: lifecycle needs approval of patch 0013 |
| Terraform State buckets | Versioning + noncurrent expiry (tfstate module); AWS Backup continuous in STG/PROD | 90 days versions; 14/35 days PITR | Continuous | SSE-S3 (DEV), State CMK (STG/PROD tfbackend) | Backup role; operators only | `force_destroy = false`; lockfile | R5 | KMS for STG/PROD | 0 for a bad apply / 1 h | Small | IMPLEMENTED_CANDIDATE |
| Kafka on Amazon MSK | No snapshot backup exists for MSK; durability by replication (3 brokers over 3 AZs) and topic retention; recovery by rebuild + replay from producers or an S3 sink connector (msk_connect) | Topic retention (application decision) | n/a | MSK CMK at rest, TLS | n/a | Terraform-managed cluster | R6: recreate cluster from Terraform, recreate topics, replay from source of truth | MSK Connect sink (optional), producers | Data since last replayable source / 4 h | Sink storage if used | EXTERNAL_SPECIFICATION_REQUIRED (which topics are replayable is an application contract) |
| Kafka on Strimzi (ALT) | Replication (RF 3, min ISR 2, rack awareness), `deleteClaim: false`; EBS snapshots via StorageClass tags as a crash-consistent second layer | per section 3 | 05:00 UTC | EBS CMK, TLS | EBS CSI, backup role | PVC retained | R6 | gp3 class, Strimzi operator | as MSK / 4 h | Snapshot storage | IMPLEMENTED_CANDIDATE (limitation recorded) |
| Amazon OpenSearch Service domain | AWS automated snapshots (service-managed); optional manual snapshots to S3 with `search_snapshot` role | Service-managed (automated); manual by policy | Service-managed | Domain CMK, bucket SSE-S3 | `es.amazonaws.com` role limited to one prefix | Domain under Terraform | R7: restore a snapshot to a new or emptied domain | Snapshot bucket, PassRole for registration | 1 h / 4 h | Bucket storage for manual snapshots | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (bucket, registration) |
| OpenSearch Serverless (logs, vector) | No customer snapshot in this design; logs re-ingested from the delivery pipeline, vectors rebuilt from source documents | n/a | n/a | Collection CMK | n/a | Terraform-managed | R7 (rebuild) | Source data, embedding pipeline | Source dependent / 8 h | Re-ingestion compute | IMPLEMENTED_CANDIDATE (rebuild design) |
| Elasticsearch (ECK, ALT) | SLM snapshots to S3 (`snapshot.template.yaml`) | `${snapshot_retention}` | 05:30 UTC | Bucket SSE-S3, TLS | IRSA role (input) | Repository in a versioned bucket | R7 | ECK, S3 bucket, IRSA token mount (NOT_VERIFIED) | 24 h / 4 h | Bucket storage | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED |
| EKS cluster | Rebuild from Terraform (platform root) and GitOps; no cluster-state backup | n/a | n/a | Secrets envelope encryption CMK | Platform admin role | `deletion_protection` (eks_platform) | R8 | network, KMS, IAM roots; registry; Git | Git HEAD / 4 h | none | IMPLEMENTED_CANDIDATE |
| Kubernetes manifests (GitOps) | Git is the source of truth (Argo CD or Flux) | Git history | n/a | n/a | GitOps controller read-only deploy key | Branch protection | R9 | Git host | Last commit / 1 h | none | IMPLEMENTED_CANDIDATE |
| Container images (ECR) | Immutable tags, no lifecycle expiry, digest-pinned locks per environment; promotion copies by digest | Indefinite | n/a | AES256 | Promote role cannot delete | `force_delete` only by teardown switch | R10: re-promote by digest from the lower environment, or rebuild from the tagged source | Image locks, cosign signatures | 0 (digest retained) / 1 h | Image storage | IMPLEMENTED_CANDIDATE |
| Container images (Artifactory, ALT) | Vendor-side backup or replication | Vendor | Vendor | Vendor | Read token secret (approach A) | Vendor | R10 (same digests) | Vendor contract | Vendor | Vendor | EXTERNAL_SPECIFICATION_REQUIRED |
| Application deployment | GitOps revert of the release lock; Helm history 10 (CodeBuild helm mode) | Git history; 10 releases | n/a | n/a | CodeBuild deploy role (View or Edit) | n/a | R11 | Previous digest still in the registry | Previous release / 15 min | none | IMPLEMENTED_CANDIDATE |
| Secrets Manager secrets | Recovery window 30 days; values registered outside Terraform | 30 days after deletion | n/a | Secret CMK | Operators | Recovery window | R12: RestoreSecret within the window; otherwise re-register value from its system of record | KMS | 0 within window / 30 min | none | IMPLEMENTED_CANDIDATE |
| HashiCorp Vault (ALT) | Native Raft snapshot CronJob (`kubernetes/gitops/vault/raft-snapshot.template.yaml`, 04:30 UTC) onto an encrypted gp3 PVC; AWS Backup daily EBS snapshot of that PVC (StorageClass tag `backup=standard`); Enterprise automated snapshots would replace the job | 7 days of files on the volume; recovery points per section 3 | 04:30 UTC job, 05:00 UTC AWS Backup | awskms seal CMK, EBS CMK, TLS with the vault-tls CA | Vault Kubernetes auth role with read on `sys/storage/raft/snapshot` only (projected token, audience `vault`) | KMS key `prevent_destroy`, PVC on a Retain class | R12: `vault operator raft snapshot restore` with a break-glass token | Seal key, Vault-side auth role and policy, NetworkPolicy to 8200 | 24 h / 2 h | Small | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED (Vault-side role and policy; edition) |
| Amazon Redshift Serverless (`redshift_serverless_warehouse`, pass 10) | Native automatic recovery points (service-managed) + AWS Backup daily by explicit namespace ARN; manual snapshots for releases | Native: service default; AWS Backup per section 3 | 05:00 UTC | Namespace CMK, vault CMK | Backup role; namespace CMK key policy grant | Namespace under Terraform, final snapshot by operator | R13: restore the recovery point or snapshot to the namespace or a new namespace, then repoint the workgroup consumers | KMS, workgroup subnets | 24 h (AWS Backup) / 4 h | Snapshot storage | IMPLEMENTED_CANDIDATE (excluded from restore testing; manual runbook R13) |
| Private CA (PKI) | CA under Terraform with `prevent_destroy`; AWS Private CA keeps a deleted CA restorable for its permanent deletion period | AWS default period | n/a | AWS-managed CA keys | PKI admin | `prevent_destroy` | R12: RestoreCertificateAuthority; reissue leaf certificates through cert-manager | ACM PCA | 0 within period / 2 h | none | IMPLEMENTED_CANDIDATE |
| KMS keys | Not backed up (cannot be exported); deletion window 30 days, rotation on | 30-day window | n/a | n/a | Key administrators | `prevent_destroy`, deletion window | R12: CancelKeyDeletion within the window. A deleted key makes its ciphertext and backups unrecoverable | none | 0 within window / 30 min | none | IMPLEMENTED_CANDIDATE |
| Backup failure monitoring | EventBridge job state rule + vault notifications to `<p>-<env>-sns-backup`; delivery alarm; optional Audit Manager controls | n/a | n/a | Topic CMK | events/backup service principals | n/a | Alert triage (R0) | Topic subscriptions (observability) | n/a | Minimal | IMPLEMENTED_CANDIDATE |
| Recovery automation | AWS Backup restore testing plan (optional) | Restored copies deleted after validation | Weekly or monthly | as source | Backup role | n/a | Automatic restore and cleanup | Tagged resources | n/a | Restored resource hours | IMPLEMENTED_CANDIDATE (input null) |

## 5. Ownership and conflicts

- **RDS point-in-time recovery owner: RDS native automated backups.** AWS Backup
  continuous backup for RDS would take over the instance retention setting and drift
  against the Terraform-managed `backup_retention_period`, so the `pitr` tier selects
  only the State bucket (explicit ARN). Periodic RDS and Aurora candidates require explicit standard ARNs.
  Any transfer of native retention management requires an Owner decision.
- **Tag ownership.** The backup root owns plans and selections; the resource owner
  root (database, platform, data-streaming) owns the `backup=<tier>` tag on its
  resources; provider `default_tags` supply `env`. The backup root never tags other
  roots' resources. The State bucket is selected by ARN because the tfstate root is
  applied first and has no backup dependency.
- **Single writer.** Vault, plans and the alert topic are written only by the backup
  root (writer PR-O, as the existing `backup_plan`); the snapshot controller add-on by
  the platform-addons root (PR-C); storage manifests by the GitOps controller.
- **KMS.** The KMS owner reviews actual source, vault, recovery and topic keys separately. Vault encryption varies by resource type. Unknown source keys require evidence.

### Batch 08G-1 offline boundaries

Selection IDs record intent only. B09 resolves technology and CMK selection. B10 must bind actual database, warehouse, bucket and external inventory ARNs. DynamoDB producer evidence and native PITR days remain open. Only EBS volumes in the scoped account and Region may use dynamic selection with project, env and backup=standard together. Verify eligibility, membership, cleanup and prevention of re-backup. Legacy child fixtures retain generic tag behavior. Verify S3 opt-in, versioning, events and resource policies including State. Local State has no remote enrollment.

STG/PROD restore testing requires separate cost and execution decisions. Select exact standard RDS, Aurora, DynamoDB, EBS or S3 sources with compatible recovery keys. Require isolated VPC, subnet group and SG evidence for databases, detached EBS in reviewed placement and fresh unrouted tables or buckets. Exclude State, dynamic volumes and Serverless. R13 requires a new isolated namespace to prevent overwrite. Verify secrets, traffic isolation, negative checks and cleanup. A completed job cannot establish application consistency, encryption or measured RPO/RTO. Validation runner and PutRestoreValidationResult authority remain open.

Vault Lock, air gap, break-glass, managed policy versions, role separation, boundaries, PassRole and key grants require independent approval. Config recorder metadata cannot establish active recording. Framework findings can include unselected resources and DEV deletion protection is off. The Config Object Lock conflict remains unresolved. R7 needs a dedicated external A4 bucket, encryption compatibility, signed registration, FGAC and lifecycle evidence. AOSS rebuild, MSK replay, Vault Raft and ECK recovery remain independent.

Backup and Copy events match detail.state and Restore matches detail.status within the account and Region. FailedInvocations monitors delivery to the target only. An independent operations topic is required. EventBridge SourceArn and encrypted SNS constraints remain unresolved. B08G2/B11 must review the execution role alternative, publisher and topic policies, subscriptions, deduplication and delivery without weakening conditions. No cross-account or cross-Region DR is enabled. B12 test source and later validation remain deferred.

## 6. Runbooks

All runbooks run from the operator workstation under the future Live scope only; none
is authorized now. Every step that writes to AWS needs the Owner's execution decision.

- **R0 Backup failure alert.** Read the job ID from the event; `aws backup
  describe-backup-job`; classify (permissions, KMS, resource state, window expired);
  fix the cause in the owning root; start an on-demand backup job from the plan's vault
  if the window was missed; record the incident.
- **R1 RDS / Aurora.** Choose the restore time or recovery point; restore to a new
  identifier in the same subnet group and security groups with the same KMS key; verify
  schema and row counts; update the consumers' endpoint input and the Secrets Manager
  reference (approach A, value outside Terraform); keep the old instance until accepted;
  import or replace in Terraform through a reviewed change.
- **R2 DynamoDB.** Restore PITR or the AWS Backup recovery point to a new table name;
  verify; switch the consumer configuration; reconcile Terraform (import or rename).
- **R3 Kubernetes PV.** Scale the workload to zero; restore the EBS snapshot to a volume
  in the original AZ; create a PersistentVolume with `volumeHandle` set to the new volume
  (or a VolumeSnapshotContent for a CSI snapshot) and a PVC bound to it; scale up.
- **R4 S3 object.** List object versions; copy the wanted version over the current one
  or delete the delete marker.
- **R5 Terraform State.** Stop all writers of the root (single writer rule); download
  the previous State object version; check its serial and lineage against the bad
  version; restore it as the current version (copy); run the offline review of the
  plan under the future Live scope; for STG/PROD the AWS Backup point-in-time restore
  to a new bucket is the fallback for wider loss. Never edit State by hand.
- **R6 Kafka.** MSK: recreate the cluster from the data-streaming root, recreate topics
  and ACLs from their definitions, repoint clients (bootstrap brokers output), replay
  replayable topics from producers or the S3 sink. Strimzi: keep the retained PVCs;
  if a broker volume is lost, let replication recover it; restore volumes from
  snapshots only when all replicas are lost (crash-consistent; expect truncation).
- **R7 Search.** OpenSearch Service: register the repository (signed `PUT
  _snapshot/<repo>` with `search_snapshot.repository_body`, principal with
  `iam:PassRole` on the role), close or delete conflicting indices, `POST
  _snapshot/<repo>/<snapshot>/_restore`. ECK: apply `repository.json` and
  `slm-daily.json` from the ConfigMap; restore with `_restore`. Serverless: recreate
  the collection from Terraform and re-ingest.
- **R8 EKS rebuild.** Apply network, KMS and IAM dependencies (unchanged), platform root
  (cluster, managed node groups), platform-addons (Pod Identity agent, EBS CSI,
  snapshot controller), Karpenter; bootstrap the GitOps controller; let it reconcile
  platform add-ons and applications; restore PVs (R3) before scaling stateful
  workloads; verify admission, network policy and identity associations.
- **R9 GitOps.** If the controller is lost, reinstall it from the pinned chart and
  re-point it at the repository; if a bad commit was deployed, revert it in Git and let
  the controller reconcile. Argo CD and Flux never manage the same objects (one
  controller per environment, `gitops_controller` selection).
- **R10 Registry.** Lost image: re-run `cicd/promotion/promote.py` from the lower
  environment by digest (cosign verify, copy, verify); if lost everywhere, rebuild from
  the release tag and promote again (the digest changes, so the release locks change
  through review). Lost repository: re-apply the registry root, then re-promote.
- **R11 Application rollback.** GitOps: revert the release lock commit to the previous
  digest (the previous digest is retained: immutable tags, no expiry). Helm mode:
  `helm rollback` to the previous revision (history 10).
- **R13 Redshift Serverless (manual restore and rehearsal, pass 11).** AWS Backup
  restore testing does not cover this warehouse: `backup_protection` refuses a
  `Redshift` selection because the guide does not say Serverless namespaces are
  included. This runbook is the restore path and the rehearsal. It is a future
  operator procedure on an operator workstation. Nobody runs it in the current
  portfolio (MASTER_POLICY §15).
  1. *Declare and freeze.* Record the incident or the rehearsal ID. Suspend the dbt
     CronJob through the release unit (`data-release` / `data-workloads` Flux
     Kustomizations suspended, or the Argo CD application paused), so no model writes
     during the restore.
  2. *Choose the source.* List the native recovery points
     (`aws redshift-serverless list-recovery-points --namespace-name <p>-<env>-redshift-ns`),
     the manual snapshots (`list-snapshots`) and the AWS Backup recovery points of
     the namespace ARN (`aws backup list-recovery-points-by-resource`). Take the newest
     point before the fault, and record its ID and time (the RPO actually achieved).
  3. *Target.*
     - Rehearsal and any corruption case go to a **new** namespace and workgroup:
       `<p>-<env>-redshift-ns-restore` / `-wg-restore`. Create them with the same module
       (`redshift_serverless_warehouse`) in a reviewed change: same CMK, same warehouse
       tier subnets and security group rules, the smallest base RPU and a usage limit.
     - An in-place restore overwrites the live namespace. It needs an explicit Owner
       decision for that incident and is never a rehearsal.
  4. *Restore.*
     - Native point:
       `aws redshift-serverless restore-from-recovery-point --namespace-name <target-ns> --workgroup-name <target-wg> --recovery-point-id <id>`.
     - Snapshot: `restore-from-snapshot ... --snapshot-name <name>`.
     - AWS Backup point: `aws backup start-restore-job` with the backup service role
       and the target namespace and workgroup in its restore metadata.
     - Then wait until the namespace is `AVAILABLE`.
  5. *Verify.*
     - Row counts and checksums of the dbt models' source and mart tables, compared
       with the dbt test results of the last good run.
     - Grants of the dbt role and the consumer roles; `manage_admin_password`
       stays on.
     - The namespace KMS key is the expected CMK; no public access.
     - Record the measured RTO.
  6. *Cut over (incident only).* Point consumers to the new workgroup endpoint
     through the release unit's reviewed `redshift_workgroup_endpoint` setting (dbt)
     and the application settings. A renamed namespace is adopted by Terraform only
     through a reviewed change, never by hand-editing State.
  7. *Clean up.*
     - Rehearsal: delete the restore workgroup and namespace by a reviewed Terraform
       change, after confirming by exact name that they are the `-restore` resources.
       No final snapshot unless the Owner asks for one.
     - Incident: keep the old namespace until the Owner closes the incident.
     - Resume the release unit.
  8. *Record.* The rehearsal ID, the source point, RPO and RTO achieved, the checks
     and their results, cleanup receipts and the cost of the restore resources.

  Suggested cadence once Live work is in scope: quarterly for PROD, at each warehouse
  schema change for STG, none for DEV. The admin password stays Redshift-managed
  (`manage_admin_password`) and is never in Terraform.
- **R12 Secrets, PKI, keys.** Secrets Manager: `restore-secret` within the window, else
  re-register from the system of record. Private CA: restore within the permanent
  deletion period, then reissue certificates. KMS: `cancel-key-deletion` and re-enable;
  never schedule deletion of a key that protects backups.

## 7. Remaining gaps

| Gap | Status | Needed |
| --- | --- | --- |
| Tagging `backup=standard` on RDS, DynamoDB and EC2 resources in their owner roots | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | Owner roots pass the tag through their `tags` inputs at activation |
| Artifact bucket noncurrent expiry | APPROVAL_BLOCKED | Approval of candidate patch 0013 (Core module, pinned contracts) |
| Vault Lock mode and retention bounds | APPROVAL_BLOCKED | Owner decision |
| Restore testing schedule and selections | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | Cost acceptance |
| ECK repository authentication | EXTERNAL_SPECIFICATION_REQUIRED | Stack version check of the IRSA token mount |
| Vault (HashiCorp) snapshot job | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | Job template (pass 10); Vault-side role and read-only snapshot policy in `vault_platform_config.raft_snapshot` (pass 11); remaining: edition decision and the Vault address and CA at activation |
| Redshift Serverless restore rehearsal | IMPLEMENTED_CANDIDATE (manual runbook R13); NOT_TESTED | Excluded from AWS Backup restore testing by `backup_protection` validation; rehearsal needs a future Live scope |
| Backup role decrypt grants (data CMK for S3, namespace CMK for Redshift) | IMPLEMENTED_EXTERNAL_INPUT_REQUIRED | KMS root key policy inputs |
| Kafka replay contract per topic | EXTERNAL_SPECIFICATION_REQUIRED | Application owners |
| Artifactory backup | EXTERNAL_SPECIFICATION_REQUIRED | Vendor contract |
| Measured RPO/RTO | NOT_TESTED | Future Live scope |
| Cross-Region/account DR | OUT_OF_SCOPE | AGENTS.md |
