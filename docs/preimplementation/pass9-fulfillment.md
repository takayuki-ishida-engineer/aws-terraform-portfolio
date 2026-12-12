# Pass 9 implementation fulfillment (design-wide)

Branch `claude/preimpl-option-c-20261211`, pre-implementation only.
- Nothing here was planned, applied, tested, installed or reviewed.
- Every Closed Draft keeps its activation state, and every M2a input added in pass 9 is
  null by validation.
- Formal governance stays MASTER POLICY v18.3 together with the repository controls.

## Design baseline and precedence

Sources were checked against the Pass 9 reference set (`Claude_Pass9_Design_Reference_20261212.zip`;
every SHA-256 matched its `FILE_REGISTER.csv`):

| Rank | Source | Use |
| --- | --- | --- |
| 1 | `Portfolio_Architecture_Complete_20261212.drawio`, page 1 | Target architecture: 324 labeled nodes and 128 edges were parsed and all were reviewed. Pages 2-3 are history; the Kubernetes notes on page 2 were used only where page 1 names the frame |
| 1 | `Technology_Selection_Matrix.csv` (22 rows) | Products and OR / AND / OPTIONAL / CONTEXT selection |
| 1 | `Architecture_Design_Notes_JA.md` | Network, IAM, operations and Kubernetes detail |
| 2 | Relationship / ECR / External retention CSVs, `Drawing_Change_Register.csv` | Relationship and change checks (EX/ER/FR records) |
| 3 | Technical Annex (design specification, task contracts, witness traceability), PDFs | Cross-check |
| 4 | Existing source | Not re-implemented when it already satisfied the design |

Conflicts resolved, preferring the latest design (recorded with reasons):

| Topic | Sources | Decision |
| --- | --- | --- |
| Raw/processed storage, "bucket vs prefix TBD" (page 1) | Page 1 note, A3 contracts | Separate `data-raw` and `data-processed` buckets: different writers and readers. Change condition is in `storage/main.tf` |
| PCA Issuer scope | Page 1 (PCA Issuer -> Private CA), REST private integration (`insecure_skip_verification = false`) | Private CA issues the cluster-internal LBC webhook certificate. The gateway backend certificate stays on its source, because API Gateway verifies backends against public CAs |
| Workloads AppProject kinds | `kubernetes/platform-bootstrap/inventory.json` (ConfigMap, Service, Deployment), sample-api manifests (later design) | AppProject allows the kinds the app actually renders. **The inventory update is a pending contract change (C3, BLOCKED)**; the file is left unchanged |
| DNSSEC | Page 1 (Route 53 DNS only), no explicit DNSSEC | Optional, PROD design default with a `check` block; needs parent-zone DS support |

## Status vocabulary

| Status | Meaning |
| --- | --- |
| IMPLEMENTED | Source exists (module, root wiring, manifest or values) with its connections and settings. Activation stays gated (M2a null or Closed Draft fixture). |
| SELECTION | OR, ALT or OPTIONAL capability: every choice has source; exactly one is active per capability after an approved selection (`technology_selection`). |
| EXTERNAL | Implemented interface; the value or system lives outside the repository (account, domain, SaaS, contract). |
| APPROVAL | Implemented; activation or adoption needs an Owner decision. |
| PROTECTED | Needs a change to a protected file; a candidate patch or an exact description exists. |

## Fulfillment table

### Edge, API and identity

| Design item (page 1) | Implementation | Connection | Status |
| --- | --- | --- | --- |
| Route 53 (DNS only) | `infra/modules/route53_dns` (pass 9), `edge/preimpl-route53-dns.tf` | A/AAAA alias to CloudFront, ACM validation, CAA, query log, DNSSEC | IMPLEMENTED; EXTERNAL (domain delegation) |
| CloudFront, global WAF, ACM us-east-1 | `cloudfront_distribution`, `waf_web_acl`, `certificate_automation`, `infra/stacks/edge` | Edge stack -> REST API origin with mTLS client certificate | IMPLEMENTED (Closed Draft) |
| API Gateway REST, regional WAF, VPC Link, internal NLB TCP443, Target Group IP/TCP8443 | `api_gateway_rest` (+`private_integration`), `private_ingress`, `eks_platform` | REST -> VPC Link -> NLB -> gateway Pod 8443 (MUTUAL TLS, SPKI pin, `caCertCredentialName`) | IMPLEMENTED; VPC Link V2 undecided (design) |
| mTLS truststore (versioned object) | `s3_purpose_buckets` purpose `mtls-truststore` (pass 9) | `consumer_bindings["api.mtls_truststore_uri"]` | IMPLEMENTED |
| Cognito | `cognito_auth` | REST authorizer | IMPLEMENTED (auth flow TBD, design) |
| Serverless HTTP API -> Lambda, Lambda artifacts | `api_gateway_http`, `lambda_workload`, `infra/stacks/serverless-api`, Core `s3_artifact_bucket` | Resource policy and artifact bucket | IMPLEMENTED (Core) |
| Organizations / SCP, IAM Identity Center, IAM roles, STS regional | `org_guardrail_policies`, `iam_access`, `iam_account_policies`, `sts` endpoint | Permission sets; account-scoped roles | IMPLEMENTED; EXTERNAL (Identity Center instance and owner) |

### Network

| Design item | Implementation | Connection | Status |
| --- | --- | --- | --- |
| VPC, public/private/DB subnets, IGW, NAT (B conditional), route tables | `vpc` (routing, inspection), `vpc_database_tier` | Protected route via firewall to the same-AZ NAT | IMPLEMENTED (DB CIDR TBD in design) |
| Firewall subnets, Network Firewall, policy, rule groups | `network_firewall`, `network_firewall_policy`, `network_firewall_rule_group`, network-protection root | Symmetric inspection | IMPLEMENTED (Closed Draft) |
| DNS Firewall | `dns_firewall` | VPC association | IMPLEMENTED (Closed Draft) |
| Interface endpoints: baseline 8 and the candidates | `vpc.interface_endpoints` allowlist (+`redshift-serverless`, pass 9); DEV list; STG/PROD candidates | Per-AZ ENIs, private DNS | IMPLEMENTED |
| S3 and DynamoDB gateway endpoints | `vpc.gateway_endpoints`, `dynamodb_gateway_endpoint` | Route tables | IMPLEMENTED |
| Jump Host (SSM, no public IP), Packer AMI, Ansible | `developer_access`, `packer/`, `ansible/` | Session Manager endpoints | IMPLEMENTED |
| EC2 service ASG and Launch Template | `ec2_asg_service`, ec2-service root | `asg-refresh` runbook (pass 9) | IMPLEMENTED |

### EKS and Kubernetes

| Design item (frame) | Implementation | Connection | Status |
| --- | --- | --- | --- |
| EKS control plane, MNG, Launch Template, access entries | `eks_platform`, `eks_zonal_node_groups` | Platform root | IMPLEMENTED (Core) |
| Karpenter (NodePool, EC2NodeClass) | `karpenter_controller`, `karpenter_prereqs`, `kubernetes/gitops/karpenter` | Flux HelmRelease, `${project}-karpenter-nodes` | IMPLEMENTED; scaling ownership separate from MNG |
| EKS add-ons (VPC CNI, EBS CSI, Pod Identity agent, snapshot controller) | `eks_cluster_addons` | platform-addons root | IMPLEMENTED |
| istio-system / ingress / app (sidecar, gateway, mTLS) | `kubernetes/platform/istio`, `kubernetes/platform/ingress`, `render.py` | Pinned vendored charts | IMPLEMENTED (Core) |
| istio-cni-system | `kubernetes/addons/istio-cni`, namespace template, istiod `cni` / `taint` in `render.py` gated on selection (pass 9) | Chained onto the VPC CNI | IMPLEMENTED; PROTECTED (`install-cni` entry in `kubernetes/images.lock.json`); APPROVAL |
| LBC | `private_ingress` IAM, vendored chart | Target group binding | IMPLEMENTED (Core) |
| cert-manager + AWS PCA Issuer | `kubernetes/addons/{cert-manager,privateca-issuer,approver-policy}`, `platform-bootstrap/security/*` (pass 9), `private_ca`, `platform_addon_identities` (pass 9) | ClusterIssuer -> Private CA. CertificateRequestPolicy. LBC webhook certificate | IMPLEMENTED; APPROVAL (S6 BLOCKED) |
| Admission Security: policy-controller and ClusterImagePolicy | `kubernetes/addons/policy-controller`, `clusterimagepolicy.template.yaml`, Pod Identity ECR read (pass 9) | Keyless Cosign from the image workflow, plus a CycloneDX attestation | IMPLEMENTED; APPROVAL (S8) |
| Identity RBAC (IRSA OR Pod Identity), admission webhook | `workload_identity`, `platform_addon_identities`, IRSA in alternatives | Pod Identity session-tag trust | IMPLEMENTED (Pod Identity selected) |
| Monitoring (Prometheus Operator, Alertmanager, kube-state-metrics, Grafana) | `kubernetes/addons/{prometheus,grafana}`, `amp_ingest_identity` | remote_write to AMP | IMPLEMENTED |
| CloudWatch Observability (CW Agent, Fluent Bit), ADOT | `cloudwatch_observability_addon`, `kubernetes/addons/{cloudwatch-observability,adot}` | Logs, metrics, traces | IMPLEMENTED |
| Storage (gp3, VolumeSnapshotClass) | `kubernetes/platform-storage` | Backup tags | IMPLEMENTED |
| GitOps: AppProject and Application (Argo CD capability); Flux ALT | `argocd_capability`, `argocd/appproject-workloads` (pass 9), Application, Flux sources / kustomizations / notifications | Manual sync only; release lock | IMPLEMENTED; SELECTION |
| Data Workloads (dbt Job/CronJob) | `kubernetes/apps/data-workloads` (pass 9), Pod Identity `dbt`, Flux Kustomization (suspended) | IAM to Redshift Serverless over the VPC endpoint | IMPLEMENTED; SELECTION (EKS or MWAA runtime) |
| Datadog profile (Operator, DatadogAgent CR) | `kubernetes/addons/datadog`, `alternatives/apm/datadog-*` | Firewall plus FQDN allowlist | SELECTION; EXTERNAL (SaaS) |

### Security and governance

| Design item | Implementation | Status |
| --- | --- | --- |
| CloudTrail, Config | `audit_logging`, plus the audit bucket (pass 9, CloudTrail/Config delivery statements) | IMPLEMENTED (Closed Draft) |
| Security Hub, GuardDuty, Inspector, Access Analyzer, Macie | `threat_detection` | IMPLEMENTED (Closed Draft; Macie conditional) |
| Security Lake | `security_lake` (service-created bucket) | IMPLEMENTED (conditional) |
| KMS, Secrets Manager (approach A), Vault ALT | `kms_key`, `secrets_manager`, `vault_*`, `kubernetes/gitops/vault` | IMPLEMENTED; SELECTION |
| Private CA | `private_ca` | IMPLEMENTED (Closed Draft) |

### Operations and recovery

| Design item | Implementation | Status |
| --- | --- | --- |
| EventBridge Archive / Pipes | `eventing` | IMPLEMENTED (Closed Draft) |
| Step Functions, AppConfig | `ops_automation` | IMPLEMENTED (Closed Draft) |
| SSM Automation and Maintenance Windows | `ssm_operations`, `ssm_automation_runbooks` (pass 9, approval gate) | IMPLEMENTED; APPROVAL (execution blocked) |
| DynamoDB ops state (4 tables) | `dynamodb_table` (`ops-findings`, `ops-operations`, `ops-analysis`, `ops-idempotency`) | IMPLEMENTED (Closed Draft) |
| Backup, Vault Lock, air-gap, Restore Testing | `backup_plan`, `backup_protection` | IMPLEMENTED; APPROVAL (Vault Lock and air-gap HOLD) |
| Synthetics, AMP, Managed Grafana ALT | `synthetics_canary`, `amp_workspace`, `managed_grafana` | IMPLEMENTED; SELECTION |
| Budgets, Cost Anomaly Detection | `cost_guardrails` | IMPLEMENTED; EXTERNAL (account-level) |
| Notifications (SNS, CloudWatch alarm, SQS, Scheduler) | `eventing`, `observability_alarms`, `instance_schedule_controller` | IMPLEMENTED |

### Data platform

| Design item | Implementation | Status |
| --- | --- | --- |
| MSK, Glue Schema Registry; self-managed Kafka ALT | `msk_cluster`, `alternatives/strimzi` | IMPLEMENTED; SELECTION |
| MSK Connect, Managed Flink, Firehose | `msk_connect`, `flink_application`, `firehose_stream` | IMPLEMENTED; delivery routes subject to approval |
| EMR Serverless, MWAA, Glue Catalog, Glue Data Quality | `emr_serverless`, `mwaa_environment`, `glue_catalog`, `glue_data_quality`, `data/` | IMPLEMENTED; EXTERNAL (MWAA DAG bucket owner) |
| OpenSearch A4; OpenSearch Serverless TIMESERIES / VECTORSEARCH | `opensearch`, `opensearch_serverless_collection` | IMPLEMENTED; SELECTION |
| Redshift Serverless | `redshift_serverless`, dbt binding (pass 9: Pod Identity, profile) | IMPLEMENTED; EVR 2-AZ gap open (design) |
| S3 bucket inventory (app, truststore, audit, raw/processed, Flink/Spark artifacts) | `s3_purpose_buckets`, `storage` root (pass 9) | IMPLEMENTED |
| RDS OR Aurora PostgreSQL (TLS verify, IAM auth) | `rds_postgres`, `database_access` | IMPLEMENTED; SELECTION (DEV RDS, STG/PROD Aurora) |

### Engineering and supply chain

| Design item | Implementation | Status |
| --- | --- | --- |
| GitHub Actions OIDC, CodeBuild, delivery chain | `delivery_pipeline`, `cicd/` | IMPLEMENTED; PROTECTED (workflow under `.github/`) |
| Renovate, Trivy, Checkov, Cosign, SBOM, Kustomize, SonarQube | `renovate.json`, `cicd/{trivy,checkov}`, workflow candidate, ClusterImagePolicy (pass 9), `kubernetes/apps` | IMPLEMENTED; PROTECTED (workflow) |
| ECR (istio-pilot, istio-proxy, lbc); Artifactory ALT | `ecr_repository`, `artifactory_repositories` | IMPLEMENTED; SELECTION |
| AWS Emulator / credential-free CI | existing workflows | IMPLEMENTED (no change) |

### Technology Selection (22 rows)

Every row has source for each product: `infra/modules/technology_selection`, the
`kubernetes/gitops/alternatives/*` templates, the add-on values and the modules above.
Pass 8 lists the per-product mapping in `option-c-preimplementation.md`,
"Technology Selection per product". Pass 9 adds no new product. It connects
the CONTEXT row (Cosign and Checkov) to admission enforcement (ClusterImagePolicy) and
the AND row (Kustomize) to the AppProject. The OR rows stay one-active-per-capability,
and the selection is an Owner decision.

## Environment mechanism

- `environments.json` materializes the DEV source into STG and PROD; pass 9 adds the
  `storage` root to `apply_order` and `branch_roots`.
- The pass 9 matrices are in source:
  - storage retention and Object Lock;
  - the DNSSEC default;
  - SSM approval and DB kind.
- Each is selected by the environment, with no per-environment copies.
- Environment-specific completion stays deferred, as instructed.

## External dependencies (not implementation gaps)

- Domain registration and delegation, and the DS record for DNSSEC.
- Account IDs, KMS key ARNs, the Private CA ARN, role ARNs for bucket access, the
  Redshift workgroup and endpoint, and the dbt image digest.
- `github_repository` and `ecr_registry` values for the ClusterImagePolicy.
- Identity Center instance, SaaS accounts (Datadog and the other APM/SIEM vendors),
  BMC and PagerDuty endpoints.
- The MWAA DAG bucket owner.

## Approval requests (Owner)

1. Activation of the pass 9 M2a inputs:
   - `s3_inventory`, `route53_dns`, `ssm_runbooks`, `platform_addon_identities`;
   - the Closed Draft roots that consume them.
2. Add-on adoption and selections:
   - S6: cert-manager, aws-privateca-issuer, approver-policy;
   - S8: policy-controller and ClusterImagePolicy enforcement;
   - istio-cni `install`;
   - dbt runtime (EKS or MWAA).
3. Contract updates:
   - the C3 bootstrap inventory, to match the AppProject kinds;
   - the `allowed_workload_namespaces` value.
4. Retention and lock policy:
   - audit 90 / 400 / 2557 days and GOVERNANCE lock (COMPLIANCE needs its own decision);
   - DNSSEC in PROD.
5. Patch 0007 (479 rules) INT registration, together with the earlier patch set
   (0001/0002/0006/0008-0013).

## Protected-file integration waits

| File | Needed change | Form |
| --- | --- | --- |
| `kubernetes/images.lock.json` | `install-cni` 1.32.0 mirror entry; the policy-controller, cert-manager, approver-policy and privateca-issuer image digests | Pin source recorded in `pins.preimplementation.json`; lock entry pending |
| `.github/workflows/*` | Image supply chain workflow (keyless signing that the ClusterImagePolicy verifies) | `cicd/github-actions/image-supply-chain.workflow-candidate.yml` |
| `infra/catalog/ownership.json` and INT test | Writer rules for pass 9 paths | Patch 0007 (applies) |
| `scripts/ci/impact_map.json`, `tests/expected-counts.json` | Mapping and counts for the new modules and tests | CI alignment deferred (not done in this pass, as instructed) |

## Not done in this pass (as instructed)

- Local verification and test runs:
  - `terraform fmt` / `validate` and mock tests for the 4 new modules and the storage
    root;
  - Kustomize and Kubeconform;
  - the istio-cni `render.py` branch with `install = true`.
- CI alignment and CI runs, self or independent review, pull request, merge, deployment.
