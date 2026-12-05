# Target architecture and FU design contracts

> **Historical reference only. Not an executable policy, Writer approval, current security acceptance, or permission to reopen work.** The latest MASTER POLICY governs current decisions. Git main is the source-of-truth for current implementation; this evidence branch must never be merged with main in either direction.

Source: `AWS_Terraform_Portfolio_MASTER_POLICY_20261205_v18_1.pdf`, v18.1 pp. 24–37 = historical v18.0 pp. 13–26; design architecture, 20 roots, safety, 27 FU.

Public-safe extracted text snapshot, not a byte-identical PDF, signed original, or layout-preserving transcription. Page order and identifiers are retained; extraction line breaks/control characters and irrelevant local-time labels are normalized. Statements such as “current”, “approved”, “required” or future dates below describe the historical source date, not a new authorization.

## Source page 24

```text
SECTION 12
Target Architecture・全Root・環境設計
Browser OAuth Code + PKCE S256/OIDC → HTTPS CloudFront + Edge WAF → Origin client mTLS → Regional
API Gateway REST + Custom Domain + inbound mTLS + Regional WAF → Cognito Scopes / selected
Lambda / REST VPC Link V2 → Internal NLB TCP:443 → Istio Ingress STRICT mTLS + AuthZ → EKS EC2
workloads → PostgreSQL TLS。既存HTTP API/Lambdaは独立Root・別契約。これは目標設計であり稼働証拠
ではない。
Browser
OIDC / PKCE S256
→
CloudFront
Edge WAF
→
Regional REST
mTLS / Cognito
→
Internal NLB
Istio STRICT
→
EKS workloads
PostgreSQL TLS
Selected Lambda / REST VPC Link V2 は明示の分岐。独立HTTP API・serverless-apiは別契約。実AWS疎通を示す図ではない。
対象サービス：VPC/SQS/SNS/Lambda/EC2/EKS/RDS/Aurora/S3/IAM/Secrets Manager/KMS/Route53/ACM/
API Gateway/GitHub Actions/Terraform/Ansible/Packer/LB/WAF/CloudFront/Cognito/EventBridge/
CloudWatch/Inspector/GuardDuty/Shield/CloudTrail、Private CA/Network Firewall/DNS Firewall/Macie/
Security Lake/Step Functions/AppConfig/DynamoDB/Backup/MSK/Flink/Firehose/Redshift/EMR/MWAA/
Glue、選択式OpenSearch/AMP/Synthetics。Shield Standard自動提供、Shield Advanced不採用。全サービ
ス・除外Guardの詳細は内包04。
Root 既存契約 Primary FU Backend
tfstate 継承 LR-TFSTATE LOCAL
network 継承 C1 LOCAL / S3
platform 継承 C2 LOCAL / S3
api 継承 C4 LOCAL / S3
serverless-api 継承 LR-SAPI LOCAL / S3
registry 継承 A6 LOCAL / S3
developer-access 継承 LR-DEV LOCAL / S3
kms 追加設計 S1 LOCAL / S3
access 追加設計 S2 LOCAL / S3
security-baseline 追加設計 S3 LOCAL / S3
network-protection 追加設計 S7 LOCAL / S3
edge 追加設計 C4 LOCAL / S3
database 追加設計 C5 LOCAL / S3
observability 追加設計 O1 LOCAL / S3
ops-automation 追加設計 O4 LOCAL / S3
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 22 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 22 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 14 / 39
```

## Source page 25

```text
Root 既存契約 Primary FU Backend
backup 追加設計 O6 LOCAL / S3
data-streaming 追加設計 A1 LOCAL / S3
data-warehouse 追加設計 A3 LOCAL / S3
platform-addons 追加設計 C2 LOCAL / S3
ec2-service 追加設計 A5 LOCAL / S3
DEVはRoot別Local既定（S3任意設計、tfstate自身Localのみ）、STG/PRODは環境別Remote目標。DEV Active
worker 1AZ候補、STG/PROD 2AZ、サービス最低AZ別。NAT/Endpoint・IP/Surge/PDB/HPA/MNG/
Karpenter・RTO/RPO/SLAを証拠なしに確定しない。DEV RDS Single-AZ、STG/PROD Aurora Provisioned。8
Profiles（R1–R6/minimal/serverless-only）維持。環境は合成Fixture/設計、実AWS禁止。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 23 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 23 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 15 / 39
```

## Source page 26

```text
SECTION 13
Module・Root・State・Ownership
Child infra/modules/：機能Resource、Secure Default、Validation、Typed Output、README。Provider/
BackendはRootのみ。Root infra/services/<env>/<region>/<service>/：Account/Region Guard、Backend、
Child、環境差、State、公開Output。infra/stacks/は再利用価値が明確な7機能Stack（security、platform-addons、edge、observability、ops-automation、data-streaming、data-warehouse）と既存serverless-api
の 承認済みStack化を扱う。空Root/Module禁止。
既存7 Root、6 moved blocks、Address/State Key保持。1 State 1 Writer、Resource/Managed Attribute 1
Writer。Backend単位とResource存在を区別。Import/movedは設計とMockに限定、実State操作禁止。
Engine変 更はMigration/Backup/Restoreであり異種Resource moved禁止。
S3 Bootstrap：Versioning、Block Public Access×4、ACL無効、SSE-S3、TLS1.2+、use_lockfile=true、
force_destroy=false、過去Version90日。DynamoDB State Lock不採用（Rotation/Operation lockとは別）。
Backend Override/Backend tfbackendはUntracked。実固有値local.auto.tfvars、秘密値は全tfvars禁止。
Root間連携：Typed Output/承認Manifest/非秘密SSM Parameter、真正性・鮮度・発行元・Scope・権限・秘
匿 性。State全体を無制限公開しない。SSM Parameter定義はTerraform、値Writerは指定Rotation、
ignore_changes。
Naming <project>-<env>-<type>[-<purpose>]、AZ別 <project>-<env>-<az>-<type>[-<purpose>]。Service固
有 制限、予約語、AWS必須名保持。S3無断Suffixなし。Tag project/env/managedはRoot、service/Nameは
Child。
vpcはNetwork/Endpoint SG、eks_platformはCluster/MNG/IAM/SG/Access/CNI configuration_values、
private_ingressはNLB/TG、Pod登録はController。argocd_capabilityはCapability/Access Policy関連付け、
Access Entryを二重管理しない。Cluster-scopeはPlatform Bootstrap。
cognito_authはUser Pool等、RESTはREST Core/Authorizer、HTTP/Lambda独立。S3 BucketとUpload/
Runtime Writerを分離。developer_accessはPrivate SSM EC2のみ。iam_access/account policiesはOrg/
Home/ Workload分離。Secretsメタデータのみ。CloudWatch Logs二重管理禁止。ECR RepositoryとMirror/
Runtime Pull分離。
D-12：serverless-apiの4 Child呼出しをinfra/stacks/serverless-apiへ移行する設計、8 Outputと全Addressの
Zero- diff、既存6 moved blocks保持・新規movedの厳密確認。他の既存6 RootはContext適用と承認済み機能
差分のみ。 network-v1既存Output固定、network-v2は追加Output、既存消費側移行はE2。
X01–04：Scope=project/environment/partition/account_id/region。独立Trusted AdapterでContext/
Anchor/Producer/Freshness/Approval/Ledger、State Presence/Root/Backend/Key/Address Inventory、
Exact Saved Plan/Lineage/Serialを照合。Migration非破壊。X03 create/existing/disabled/service-managed、Physical Identity/Attribute単一Writer、既存Read-only、無断Import/Deleteなし。X04 Key/
Consumer/Service/Operation/Encryption Context/Retention/Exception拘束。GUARD唯一Catalog Writer、
INT-00 read-only。正式実装・検証は対象Gateで行う。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 24 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 24 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 16 / 39
```

## Source page 27

```text
SECTION 14
Security・IAM・Encryption・PKI
Secrets Manager Approach Aのみ。Terraformはメタデータ。サービス生成・保管の値をTerraformが触らない
方 式も可。秘密鍵は1回の呼出しMemory内のみ生成/破棄、Git/State/Plan/CI/Log/Evidence/DynamoDB/SSM
保存 禁止。sensitive/ephemeral/write-onlyを例外根拠にしない。DEV serverless-api Recovery Window
Root7日、 Child30日。
Identity Center Org Management/Delegated Admin/Member/Home Region、MFA/Federation/Session/
Group/ Assignment、管理とWorkload分離。Deployment Account/Region/Resource Guard、
allowed_account_ids、限 定PassRole、Permission Boundary。DeveloperのProtected Route/IAM/KMS操作
拒否は厳密権限表に従う。既存 iam_accessの許可経路は移行/隔離証拠までStrict有効化HOLD。
Baseline aws_managed、strictの対象新規ResourceはCMK必須。Key domain logs/data/ops/security/
backup/ eks-secrets。tfstate SSE-S3、既存3 ECR AES256、ALB logs SSE-S3、Security Lake D-04-EX01のみ型
付き例外。 D-04-EX01対象未確定はBLOCKED。15/16 Key Consumer OPEN、Registry
NEW_PURPOSES_ONLY。既存Key依 存・Snapshot/Event/Recovery保持。
KMS daily admin/read、policy writer、recovery、retirement、grant creator、userを分離。Grant grantee/
operations/constraints/key/context/lifecycleを厳密化。Deletion Window30日設計、実依存0/Inventory完備
まで 停止。Policy bypass禁止、PendingDeletion利用禁止、Cancel後Disabled→Enable別確認。
PCA Root10y/Sub5y/leaf90d/rotate30d設計。security-baselineがPKI/SSM lifecycle、API StageはTerraform唯
一 Writer、4 Secretはk8s_certs。新ARN・数値SSM Version pin、旧Key/Cert参照0/rollback期間/propagation
確認 まで保持。旧Receipt FORMAT1不変。Rotation Successor Journal別、未知結果はreconcile、lease/
fence・ mutation直前再検証。v4候補未採用。
Design Decision 有効な条件（実行許可ではない）
P14-D01 KMS30d、PCA10y/5y/90d/30d、TTL max900s、NFW FLOW/ALERT分離、Approval/
Audit TTLなし、tfstate90d・DEV30/400、DB PITR7/14/35、snapshot30/90/365、
DynamoDB35d候補。厳密行・実操作未承認。
P14-D02 FSBP/CISの選定。版は対象Decisionで固定し、Membership/Config/Region証拠必須。
OD-R6-01 Canada R1–R4 Investigations fail-closed、desired維持。US R5/R6条件付き。E3なしの
Scope変更禁止。
P14-D03 Datadog ADOT direct OTLP HTTP trace-only + DogStatsD、native APM排他、AWS
Native X-Ray排他。Site/Stats/Sampling/SLO/Flow証拠。
P14-D04 11 typed contracts/fixture values、deploy default null、明示入力と証拠。
P14-D05 Glue/Lenses/Flink/Buildxは該当Gate前に選定。Glueの互換候補評価、Connect互換性
維持、完全Classpath/Scan前の上書き禁止。
P14-D06 RB-07厳密総数Cap、durable dedupe/receipt/reconcile、曖昧結果HOLD。
P14-D07 対象別の有限公開Artifact取得/静的調査。実AWS/CI/費用/Registry書込みなし。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 25 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 25 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 17 / 39
```

## Source page 28

```text
SECTION 15
Network・EKS・Runtime安全契約
CIDR非重複、Per-AZ Route、NAT/EIP同AZ、Subnet/AZ ID/SG/IP容量、legacy_shared/per_az互換。F16/F21
既 存9 Interface Endpoints：ec2, ec2messages, ecr.api, ecr.dkr, elasticloadbalancing, logs, ssm,
ssmmessages, sts。Node HTTPS VPC内/S3 prefix list限定、S3 Gateway既定無効（ECR presigned URLと
Principal ARN条件衝 突）。S3 NAT既存経路保持、strictの直接Egress禁止。
DNS Firewall/Network Firewallは選択式・段階有効化(X05別Decision)、Exact FQDN/CNAME/Resolver、AZ
ID・ 対称経路、SNI/IP許可候補、迂回・wildcard・代替NATなし。16 Flow/Route/Endpoint Matrixの厳密行を
対象前 に確定。AmazonProvidedDNS等の制約は実効証拠必須。
EKS Private API/MNG、Internal NLB TCP:443、Istio STRICT mTLS/AuthZ、TGB、IRSA/RBAC、PSA
Restricted/ Fail-closed Admission。NP-1既存default deny、NP-2P Gateway Port。NP-2B/NP-3 PAUSED、
np2b-v6候補 (67/9/17/50)、NP-3 standard承認契約維持。strict startupは別候補。DNS/xDS/Webhook/
System/App flow根 拠、hostNetwork/node/追加Interface、bootstrap実効Enforcement未検証。
F18 Private ECR Mirror設計：skopeo copy --all --preserve-digests、linux/amd64固定、Image Lock、No pull-through、動的Image/acmesolver含む実効閉包。実Mirror/Pull禁止。Karpenter controller MNG固定、
NodePool Taint、settings.isolatedVPC=true、CRD単一Writer。Managed Argo Identity Center/Namespace
Access Policy、 Cluster bootstrap分離。
k8s_certs.py OpenSSL3 Fixture、Repo外0700/0600、最長90日、署名後CA秘密鍵破棄。4 Secret Git/State/CI
禁 止。実登録対象外。
k8s_runtime_input.py / k8s_runtime.py plan/status/receipt verifyはOffline/Fake。C1 contract5：Istio 3
Webhook caBundleはistiod所有、Controller public CA保持。Cluster fingerprint ARN+kube-system UID、
Identity/UID/Receipt/Field Ownership、Write-ahead Journal/Crash/QUARANTINED。無断Adoption/Force/
Quarantine解除禁止。
Runtime Registry の互換契約
Stage Legacy contract 必須条件
namespaces 2 Receipt / Ownership / UID / Label
base 16 15 CRD Established / NamesAccepted、caBundle C1
controller 13 CRD / SA / IRSA / RBAC / Fake Metadata / ECR /
Readiness
istiod 12 Pod / Endpoint / Digest / CA / Injection deferred
gateway 5 Base Validator Serving未確認時手前停止
mesh_security 5 No drift、実通信未実証
admission 4 Type / Deny / Fake Probe A/A′/B
binding_writer 3 SA automount false、Role/Binding/SA、D1権限実証は
別
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 26 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 26 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 18 / 39
```

## Source page 29

```text
Stage Legacy contract 必須条件
ingress 2 D1/F21/D4適用Gate
np1-v5互換設計は62 objects / 9 stages / 17 CRD / 45 non-CRD。np2b-v6は別契約候補、既存FORMAT1を維
持。実際のPlan-bound RegistryはGitの現行定義を正とし、D10不一致時停止。実CLI apply/destroyは禁止。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 27 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 27 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 19 / 39
```

## Source page 30

```text
SECTION 16
Fake-only Destroy・Runtime契約
D19/D3：UID Precondition、Metadata-only GET/LIST/Discovery。レビュー済みPlan/Receipt、3 Runtime
Namespaces、17 CRD plurals、全advertised group/version/Kind/Scope/Storage/Served/LIST Verb/
Canonical Identity。不完全・Forbidden・Full Secret・未知はUNKNOWN/BLOCKED。実API/認証/Force/
Fallback/ Adoption禁止。
G9/D18：4 Secret REGISTERED UID Receipt、所有Label/Manager/UID、初回Cleanup前全4固定、G9 Lock内
再照 合。再開は同一Registrationと正当進捗のみ。毎DELETE前Fingerprint。kube-system削除なし、限定TLS
Secret のみ。
D5/D12：17 CRD保持、完全なcluster-wide LIST limit1空結果のみZERO_INSTANCES。未作成はReceipt/
Intent/ Discoveryの不存在証明。TGB先行、Foreign TGB拒否、Binding先行、Policy前再確認、Istio CR不存
在、 Webhook→Deployment→Namespace最後。未知LB Service拒否。
D6：Namespace UID/D13/G9/D18/Inventory再確認。既知default SA、kube-root-ca.crt/istio-ca-root-cert
CM、 Eventsのみ許容、Owned Child消滅待ち。未知/Secret/Terminating拒否。Fake Atomic Gate単回
Evidenceを DELETE受理時/遅延Cascade直前に原子的再確認。Raw迂回禁止、実API同等原子性を主張しない。
D11：Read/DELETE20s、CRD120s、Deployment/TGB/Child/Namespace600s、Poll5s、LIST page500、最大
100pages、410 restart最大2、Global FakeClock3600s（G9含む）。期限超過停止、Finalizer強制除去禁止。
FORMAT1 Receipt、Lock/Hash/Write-ahead INTENT/fsync、UID/Ownership・独立不存在後RESULT。409等
既知 拒否failed、未知Intent保持、Crash Resume再確認、不要再送拒否。COMPLETE=45 non-CRD不存在、4
G9 Secret不存在、17 CRDゼロ/信頼できる未作成、全Stage完了、未解決Intent/Quarantine/未知/期限超過な
し。実 Apply→Destroy E2Eではない。
Runtime Decisions D2,D3,D5,D6,D7,D8,D9,D10,D11,D12,D13,D16,D17,D18,D19,D23(C1) は既承認Source/
Offline/Fake境界のみ。 D1,D4,D14,D15,D20,D21,D22 OPEN。Live Probe/実権限/Transport/原子性、Pod
Ready/mTLS/CNI/GC/Finalizer/ Target/NLB/Rotationは未実証。実操作有効化は対象外。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 28 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 28 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 20 / 39
```

## Source page 31

```text
SECTION 17
REST・Data・Operations・Recovery
V7-A既存REST Core/Cognito Authorizer、disable_execute_api_endpoint=true。V7-B/C/Dは計画Scope。
P0-01 NLB ARN、P0-02 public CA import、P0-03 ACM新ARNの設計方向は解決済み、実連携未検証。P0-04
Cross-root Output、P1-02 VPC Link Subnet/AZ/IP/SG、Backend HTTPS/SNI/Hostname必須、
insecureSkipVerification/ plaintext禁止。
CloudFront有効時は独自Viewer Domain、ACM us-east-1、TLSv1.2_2021必須（M0-D02/PD-24）。標準
Domain 単独不可。Viewer Client Cert不要。Origin mTLS/Regional truststore versioned S3/Regional ACM/
WAF、 execute-api bypass拒否。Cognito Code+PKCE S256/state/nonce/Callback/Logout/Scope/
Revocation、 Tenant/Owner認可とCert主体認証別。Google IdP実投入・Browser未検証。
DB DEV RDS / STG/PROD Aurora、TLS CA/Hostname、SG/Subnet、Password State禁止、Pool/Failover/
Reconnection/Migration。原Profile continuousを保持。Native PITR＋Backup periodic候補は別Versioned
Contract、Single Writer。RB-09 StartRestoreJob IdempotencyToken、RB-13 native restoreは独立Journal/
describe/reconcile、未知結果無断再送なし。Restoreは新隔離Identity、元資源保持、Cutover別判断。Vault
Lock/airgap実行HOLD。
Private Developer EC2 Public IP/Inboundなし、SSM Port Forwarding、DB5432は最小SG/Session。DEV
Scheduler平日08–19 [local time zone] DST、既定無効、MNG/Karpenter Node対象外。
Scheduler→SQS→Lambda→EC2/DLQ/Watchdog/通知。停止≠撤去、SQL本文Auditを仮定しない。
Delivery：Immutable ZIP/S3 Version/Handler/Provenance、ECR Digest/Private Build/限定Helm/RBAC、
Health/Readiness/Known-good Rollback/Timeout。CIはCredential-free。Packer/Ansible AMI/Patch/
Provenance、Secret混入なし。
Observability：CloudWatch/Prometheus/Grafana/ADOT/Datadogの単一収集責任、Kubernetes Event専用
Fluent Bit input、GuardDuty EKS Runtimeは自動管理Agent、Redaction/Retention/重複防止。Datadog選択
時 のみSite別厳密FQDN経由、Direct OTLP trace-only + DogStatsD、X-Ray排他、無断fallbackなし。
Runbook：Step Functions/SSM/AppConfig/Approval Ledger、EventBridge/SNS/SQS/Pipes、Correlation/
Retry/DLQ/失敗通知。TTL 1–900s、発行/一回消費/最初の副作用は有効期間内、Timeoutと新副作用を分離、
Approval/Audit TTLなし。RB-07厳密総数上限、durable reservation/lease/fence、元message/business
identity、送信確認後削除、曖昧reconcile、近似Queue countゼロを厳密ゼロとしない。
B-05の詳細はPart17の16 encryption/9 retention/17 runbooks/12 route/16 flowの原契約、および本書内包の
Design Annexおよび§25の条件付き原本を参照。KMS/PKI/Backup/Networkの候補値は正式Witnessではな
い。
詳細設計（16 encryption / 9 retention / 17 runbooks / 12 route / 16 flow、SQL migration、DynamoDB、
backup、data platform、telemetry）を内包付録01・04に保持する。厳密行の追加確認は適用Gateに限定し、
候補値をWitness成立としない。
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 29 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 29 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 21 / 39
```

## Source page 32

```text
SECTION 21-S
FU / Root 目的・Module・検証 Blocker
S1 / kms KMS： kms_mode （ aws_managed が baseline の既定、
customer_managed は strict で必須）。CMK を選んだ場合は Domain
別（logs、data、ops、security、backup、eks-secrets）
Module: kms_key
Contract: SEC-01, SCP-01
Tests: AC-05, SC-04, ST-05, ST-08
B-05
S2 / access IAM、Identity Center、F6 / F10（access Root）
Module: iam_access*, iam_account_policies*,
org_guardrail_policies
Contract: SEC-01, IFC-01
Tests: IX-01, KR-07, OP-02, OP-03, Rev6 fixtures: IF-*, NV1-*, NV2-*,
SC-02, SC-03, SC-06
B-02, B-03,
B-05, B-07
S3 / security-baseline audit_logging：CloudTrail、Config
Module: audit_logging
Contract: SEC-01
Tests: IX-01, OP-08, Rev6 fixtures: IF-*, NV1-*, NV2-*, Rev6 fixtures:
OP-*, AP-*, EV-*, RO-*, CX-06〜08, SC-02, SC-04
B-04, B-05
S4 / security-baseline threat_detection：Security Hub CSPM、統合版 Security Hub、
GuardDuty、Inspector、Access Analyzer（外部と未使用）、Macie
（strict）
Module: threat_detection
Contract: SEC-01, OPS-01
Tests: AC-08, IX-01, IX-03, KR-06, OP-04, P6-01, Rev6 fixtures: IF-*,
NV1-*, NV2-*, Rev6 fixtures: IF-*, NV1-*, NV2-*; OP-*, AP-*, EV-*, RO-*,
CX-06〜08, SC-02
B-02, B-03,
B-04, B-07
S5 / security-baseline security_lake ＋ Lake Formation（依存のみ）
Module: security_lake
Contract: SEC-01, DAT-01
Tests: IX-01, IX-04, OP-11, Rev6 fixtures: IF-*, NV1-*, NV2-*, SC-02,
SC-03, SC-04
B-04, B-05
S6 / security-baseline private_ca ＋ certificate_automation（選択式）
Module: private_ca, certificate_automation
Contract: PKI-01, RTC-01
Tests: IX-02, KR-07, OP-01, OP-02, OP-03, SC-03
B-02, B-03,
B-05, B-07
S7 / network-protection dns_firewall、network_firewall（Module）
Module: dns_firewall, network_firewall
Contract: NFW-01, SEC-01
Tests: KR-10, P6-01, Rev6 fixtures: IF-*, NV1-*, NV2-*, SC-02, SC-05,
SC-06, SC-07, SC-08
B-04, B-05,
B-09
S群（旧PR-S）— Functional Unit実装Scope
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 42 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
M2aは§03のDraft Decisionで先行構築・統合。M2bは適用Gate/Exact Files/Writer/Input/Evidenceの正式Decisionに
従う。以下は設計Scope。完全なI/O、Edge、Writer、Test、Witnessは内包02。
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 42 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 22 / 39
```

## Source page 33

```text
FU / Root 目的・Module・検証 Blocker
S8 / platform-addons Supply Chain と Admission：Renovate 設定、Trivy / Checkov の
Policy、Cosign、PSA、ValidatingAdmissionPolicy、policy-controller（strict）
Module: (no Terraform module) security/policies, renovate.json,
policy-controller add-on
Contract: SUP-01, ARG-01
Tests: AC-01, AC-04, AC-05, AC-06, AC-07, AC-13, AC-14, IX-03, KR-05,
KR-06, KR-07, OP-07, OP-13, Rev6 fixtures: OP-*, AP-*, EV-*, RO-*,
CX-06〜08
B-01, B-02,
B-03, B-06,
B-07
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 43 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 43 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 23 / 39
```

## Source page 34

```text
SECTION 21-C
FU / Root 目的・Module・検証 Blocker
C1 / network Network の差分：Endpoint、Endpoint Policy、Network Firewall の
Wire
Module: vpc*
Contract: NFW-01, ADR-01, IFC-01
Tests: KR-10, P6-01, Rev6 fixtures: IF-*, NV1-*, NV2-*, SC-02, SC-03,
SC-05, SC-06, SC-07, SC-08
B-04, B-05,
B-09
C2 / platform, platform-addons
EKS：MNG ベース Node（Label のみ）、Karpenter（NodePool に
Taint、Controller は MNG に固定、 settings.isolatedVPC=true ）、
platform-addons Root（karpenter_prereqs、新規 Controller の IRSA
Role）。metrics-server と CloudWatch Observability は Helm Chart
を Argo CD で導入（Part 27.1）
Module: eks_platform*, karpenter_prereqs
Contract: K8X-01, SUP-01
Tests: AC-02, AC-03, AC-04, IX-03, KR-01, KR-02, KR-04, KR-06, KR-07,
KR-08, KR-10, KR-11, OP-13, SC-04, SC-08, ST-08
B-01, B-02,
B-03, B-05,
B-06, B-07
C3 / platform-addons GitOps：argocd_capability（ aws_eks_capability 、Identity
Center）、Access Policy の関連付け（Namespace スコープ）、
AppProject workloads 、Application。Cluster スコープの Object は
Platform Bootstrap Bundle
Module: argocd_capability
Contract: ARG-01, K8X-01
Tests: AC-04, KR-04, KR-05, KR-06, KR-07, KR-10, KR-12, OP-13
B-01, B-02,
B-03, B-06,
B-07
C4 / api, edge API（V7-B/C/D、Backend mTLS）と Edge（CloudFront、WAF、
Origin mTLS）
Module: api_gateway_rest*, cognito_auth*, waf_web_acl,
cloudfront_distribution, private_ingress* (additive outputs only)
Contract: PKI-01, SCP-01
Tests: IX-02, OP-01, OP-02, OP-03, SC-03, SC-05
B-05
C5 / database rds_postgres（Aurora は選択式）
Module: rds_postgres
Contract: DAT-01, SEC-01
Tests: IX-04, KR-10, OP-11, Rev6 fixtures: PF-*, SC-04, ST-06, ST-08
B-04, B-05
C6 / platform NP-2B（Runtime Contract np2b-v6 の追加 5 Policy。承認済みの利用
者がある Flow だけ）と NP-3（VPC CNI の enableNetworkPolicy 、
standard Mode のみ）
Module: (writes through C2-owned eks_platform with an explicit
cross-FU change record)
Contract: RTR-01
Tests: AC-04, KR-01, KR-02, KR-03, KR-05, KR-06, KR-07, KR-08, KR-10,
OP-03, Rev6 fixtures: RS-*, CX-04, CX-04b, SC-05
B-02, B-03,
B-05, B-07
C群（旧PR-C）— Functional Unit実装Scope
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 44 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
M2aは§03のDraft Decisionで先行構築・統合。M2bは適用Gate/Exact Files/Writer/Input/Evidenceの正式Decisionに
従う。以下は設計Scope。完全なI/O、Edge、Writer、Test、Witnessは内包02。
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 44 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 24 / 39
```

## Source page 35

```text
SECTION 21-O
FU / Root 目的・Module・検証 Blocker
O1 / observability CloudWatch Observability Chart（Container Insights/Container
Log、OTel Mode無効、kube-state-metrics/node-exporterを作らな
い）、kube-prometheus-stack（Prometheus Operator、
Prometheus、Alertmanager、kube-state-metrics唯一Owner、
node-exporter無効）、Grafana、ADOT、Datadog Operator、AMP選
択式、Kubernetes Event Collector（aws-for-fluent-bit）。採用Pinは
適用Gateで固定。
Module: amp_workspace, add-ons: cloudwatch-observability,
metrics-server, k8s-events, prometheus, grafana, adot, datadog
Contract: OBS-01, K8X-01
Tests: AC-04, AC-09, IX-02, IX-03, KR-06, KR-09, SC-05, SC-06, SC-07
B-02, B-03,
B-05, B-06,
B-07, B-09
O2 / observability 検知：observability_alarms（Alarm、Composite Alarm と抑制）、
log_detection（Anomaly Detector、定期クエリと Investigation
Group は awscc）、synthetics_canary（選択式）、Kubernetes
Event の原文（Fluent Bit の kubernetes_events Input → CloudWatch
Logs → Logs Insights と Metric Filter）。kube-state-metrics の Rule
は補助
Module: observability_alarms, log_detection, synthetics_canary,
cloudwatch_logs* (owner of record, no change)
Contract: OBS-01, OPS-01
Tests: AC-09, IX-01, IX-03, OP-04, OP-07, OP-08, Rev6 fixtures: IF-*,
NV1-*, NV2-*, Rev6 fixtures: OP-*, AP-*, EV-*, RO-*, CX-06〜08, SC-02,
SC-03, SC-05
B-04, B-06,
B-07
O3 / ops-automation DynamoDB の運用状態（Part 09）
Module: dynamodb_table
Contract: OPS-01
Tests: IX-04, OP-04, OP-05, OP-08, OP-12, Rev6 fixtures: OP-*, AP-*,
EV-*, RO-*, CX-06〜08, Rev6 fixtures: PF-*, ST-06
B-05
O4 / ops-automation ops_automation：Step Functions、SSM Automation
（aws:approve）、Policy Store（AppConfig）、判断待ち一覧、レ
ポート配信
Module: ops_automation
Contract: OPS-01, RBK-01
Tests: AC-13, OP-04, OP-05, OP-06, OP-07, OP-08, Rev6 fixtures: OP-*,
AP-*, EV-*, RO-*, CX-06〜08, SC-03
B-05, B-06,
B-07
O5 / ops-automation,
ec2-service
ssm_operations：Patch、State、Inventory、Maintenance
Window、EC2 の停止 Schedule
Module: ssm_operations
Contract: RBK-01
Tests: OP-14, SC-03, SC-05
B-05
O群（旧PR-O）— Functional Unit実装Scope
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 45 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
M2aは§03のDraft Decisionで先行構築・統合。M2bは適用Gate/Exact Files/Writer/Input/Evidenceの正式Decisionに
従う。以下は設計Scope。完全なI/O、Edge、Writer、Test、Witnessは内包02。
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 45 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 25 / 39
```

## Source page 36

```text
FU / Root 目的・Module・検証 Blocker
O6 / backup backup_plan：Plan、Vault、Restore Testing、Vault Lock、Logically
Air-gapped Vault（strict）
Module: backup_plan
Contract: DAT-01, SEC-01
Tests: AC-05, IX-04, OP-11, Rev6 fixtures: PF-*, SC-04, ST-05, ST-06,
ST-08
B-05
O7 / ops-automation eventing：運用 Bus、Archive、DLQ、SNS、Pipes
Module: eventing
Contract: OPS-01
Tests: IX-03, OP-04, OP-07, OP-08, Rev6 fixtures: IF-*, NV1-*, NV2-*;
OP-*, AP-*, EV-*, RO-*, CX-06〜08, Rev6 fixtures: OP-*, AP-*, EV-*, RO-
*, CX-06〜08, SC-02, SC-03, SC-09
B-04, B-05
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 46 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 46 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 26 / 39
```

## Source page 37

```text
SECTION 21-A
FU / Root 目的・Module・検証 Blocker
A1 / data-streaming MSK、MSK Connect、Flink、Firehose、Schema Registry
Module: msk_cluster, msk_connect, flink_application,
firehose_stream
Contract: DAT-01, SUP-01
Tests: AC-02, AC-09, AC-11, IX-03, OP-10, SC-03, SC-04, SC-08, SC-09
B-05, B-06,
B-07
A2 / data-warehouse Redshift Serverless、SQL Migration（Schema、COPY JOB、External
Schema、Grant）
Module: redshift_serverless, glue_catalog
Contract: DAT-01
Tests: OP-11, OP-12, SC-03, SC-04, SC-09
B-05, B-06
A3 / data-warehouse MWAA、EMR Serverless、dbt、Glue Data Quality（選択式）
Module: emr_serverless, mwaa_environment, glue_data_quality
Contract: DAT-01, SUP-01
Tests: AC-02, AC-09, AC-11, AC-14, KR-10, OP-13, Rev6 fixtures: IF-*,
NV1-*, NV2-*, SC-02, SC-03, SC-05, SC-08
B-01, B-02,
B-03, B-04,
B-05, B-06,
B-07
A4 / data-warehouse opensearch（選択式）
Module: opensearch
Contract: DAT-01
Tests: IX-04, KR-10, OP-11, SC-03, SC-05
B-05
A5 / ec2-service ec2_asg_service（選択式）、Packer、Ansible
Module: ec2_asg_service
Contract: RBK-01, SUP-01
Tests: AC-12, CI-10, OP-14, SC-03, SC-05
B-05, B-06,
B-07
A6 / registry Container Image（dbt、Flink、Spark、合成アプリ、運用 Lambda）
Module: ecr_repository*
Contract: SUP-01, ADR-01
Tests: AC-01, AC-02, AC-05, AC-06, AC-07, AC-09, AC-12, AC-14, CI-10,
OP-13
B-01, B-02,
B-03, B-06,
B-07
A群（旧PR-A）— Functional Unit実装Scope
EFFECTIVE 2026-12-01
MASTER POLICY | Operational & Design Contract 47 / 71
AWS TERRAFORM PORTFOLIO / MASTER POLICY v16.0
M2aは§03のDraft Decisionで先行構築・統合。M2bは適用Gate/Exact Files/Writer/Input/Evidenceの正式Decisionに
従う。以下は設計Scope。完全なI/O、Edge、Writer、Test、Witnessは内包02。
v17.0 / DESIGN REFERENCE ONLY | Original v16.0 page 47 / 71
Technical design retained. Legacy execution / verification gates superseded by v17.0 sections 01-09.
MASTER POLICY v17.0 | Appendix B / Original design excerpt 27 / 39
```
