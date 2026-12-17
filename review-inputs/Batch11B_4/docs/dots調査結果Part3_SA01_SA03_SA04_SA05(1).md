# Research Round 3 — R3-01 / SA01

## 1. Execution Status

- 調査日：2026-12-16
- 実行区分：Read-only Targeted Research
- 担当調査状態：`RESEARCH_COMPLETED_WITH_LIMITATIONS`
- 対象：Architecture and Environment Contract Delta
- 固定Source：指定Commitおよび対応Treeを取得、関連Sourceを静的参照。
- Source変更、ファイル作成、実行検証、State取得、実環境参照、権限変更：未実施。
- Phase 02、`SOURCE_INCOMPLETE`、`RUNTIME_NOT_VERIFIED`、Implementation Authority / Governance Authority `CLOSED`を維持。

## 2. Assigned Scope

R5第1ページのSTG／PROD目標構成を基準に、共通Terraform Module、DEV Root、将来環境候補、Kubernetes Base／Overlay／Renderer、Security、Monitoring、Vendor、CI/CDのBatch 11B関連差分を調査した。

Network Firewall／NAT／Routeの具体的管理方式、Primary Alarm SNS／KMS契約、Elastic Evidence v2、実装経路、31候補全体のFile競合は担当外。該当箇所は必要なインターフェースと依存条件のみ記載する。

## 3. Reference Documents and Source Access

| Evidence ID | 資料・取得区分 | 参照位置・限界 |
|---|---|---|
| A01 | 取得済み・独立確認：`Pasted text(5).txt` | MASTER INSTRUCTION DOTS v1.2 §§0–9、15–19。最新Owner Decision、Phase、担当境界、分類の正本 |
| A02 | 取得済み・独立確認：`AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf` | v19.1、全11ページ。工程、選択式構成、O-07/08/16/18/22/23/24/25、NEW-01、環境共通化 |
| A03 | 取得済み・独立確認：`Portfolio_Architecture_Complete_20261212_R5.drawio` | 第1ページXML L3–1199。L1197には複数セルが同一行に含まれるため、以下ではセルIDも指定 |
| A04 | 所在確認・原文取得不可：`AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip` | Library上の11,980,313 bytesのZIP。内部ファイル本文を直接取得できなかった。展開・Decoder・ファイル作成は行っていない |
| A05 | 取得済み・関連箇所確認：`Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md` | §0、Part Iの関連項目、保持されたPart IIのGovernance。指定SHA-256は§4記載 |
| A06 | 既存報告再利用：`dots調査結果.md`、`Pasted text(1).txt` | Round 1 T01–T06、統合監査・I08、OD-R候補。X01–X10の境界 |
| A07 | 取得済み・再利用：`Pasted text(2).txt` | Round 2 v1.3、Part B §§5–7、Part C §§1–10。前回Codex結果、OD-R01–09と付随条件 |
| A08 | 取得済み・再利用：`dots調査結果Part2.md`、`Pasted text(3).txt` | RC01–RC06、Round 2統合監査、従前の採用・保留条件 |
| A09 | 既存判断の再利用：`Pasted text(4).txt` | §§1–3。R5単体と管理ZIP内原本の一致、設計資料の確認結果、環境差分の既存評価。ZIP内部の独立再確認とは区別 |

A04の未取得対象は`01_DESIGN/`配下の以下の原文。

- `Architecture_01_Production_Target(1).pdf`：Production参照注記・条件。
- `Architecture_02_EKS_Platform_Reference.pdf`：Core／補助MNGのより詳細な位置付け。
- `Architecture_Design_Notes_JA.md`：AZ別配置・例外・DB条件。
- `Relationship_Matrix_Option_A.csv`：Relationship IDと個別成立条件。
- `External_Relationship_Retention.csv`：外部連携の維持対象・条件。
- `ECR_Relationship_Retention.csv`：ECR関連保持対象・条件。
- `Option_A_Functional_Flows.pdf`：個別フローの原文。
- `Technology_Selection_Matrix.csv`：全22行の原文・選択条件。
- `Portfolio_Architecture_Complete_20261212_R5.drawio`：ZIP内コピー。単体原本A03は取得済み。

A09と固定Sourceの参照記述は再利用したが、この制約によりCSVの全行照合、PDF固有の追記、ZIP内部の同一性の独立証明は未確認。取得済みA03の判断を、過去の別Revisionで置き換えていない。

## 4. Fixed Commit Verification

- Repository：`takayuki-ishida-engineer/aws-terraform-portfolio`
- 指定Branch：`claude/preimpl-option-c-20261211`
- Commit：[53b654884e472e1f8029566f771d23cb9a6ff5fb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- Git Tree：`ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`
- 再帰Tree：2,138 entries、`truncated=false`。
- Commit日時：2026-12-15T20:06:43Z。
- 固定SourceはすべてCommit指定。Branch HEADの再取得・代用は行っていない。
- 前回仕様の指定Content SHA-256：`857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。A01/A07の記録と一致。バイト単位の再計算は実施していない。

主要Base Blob SHA（Git Tree取得値）：

| Path | Git Blob SHA |
|---|---|
| `infra/modules/eks_platform/compute.tf` | `a262bd9545c6bf6b16007116e564ac17bc7da368` |
| `infra/modules/rds_postgres/main.tf.json` | `5cd76cd5881fbfc2bb45266ecb3cc4f8214b4548` |
| `infra/modules/delivery_pipeline/variables.tf` | `1a8cc71c022234c371760f9afdd5035b4a050b40` |
| `infra/modules/event_integration_adapter/variables.tf` | `8b510ba669f45f7f576eabf70622d8789b4aac03` |
| `kubernetes/tools/render.py` | `2109cc0797b6180c0f98f397de042146d1d3cf1c` |
| `kubernetes/tools/validate.py` | `9b0184102433feeed308ce3131b3e41c08c4fdf3` |
| `cicd/promotion/selection_contract.py` | `1a1a8a9204a18bfd679e033daf893b87057776cb` |
| `docs/preimplementation/environments/environments.json` | `2125e2aa24f1e593a06f9e17b39cc99ef5b40515` |

Commit SHA、Tree SHA、Blob SHA、前回仕様のContent SHA-256は別識別子である。

## 5. Reused Previous Evidence

| 既存ID | 再利用した事実 | 今回の差分 |
|---|---|---|
| T01／RC01、X01 | Authority、独立Reader、承認消費、Writer単一性 | 環境縮小で緩和しない。STG／PRODへのDEV Authority流用不可 |
| T02／RC02、X09・X10 | 同一Digest昇格、Registry排他、Argo Destination、署名・Attestation条件 | 上位環境の共通ComparatorとJFrog受渡し能力を追加照合 |
| T03／RC03、X03・X04 | Security Lake、KMS、IAM、Pipes、Network Evidence | 6 Domain、個別Scope、送信元・宛先分離を維持。具体的Key Policyは再調査しない |
| T04／RC04、X02 | Helix独立認証・Baseline・時刻・処理予算 | 共通ModuleのDEV限定条件と環境名生成を追加照合 |
| T05／RC01、X05–X07 | Splunk／Sumo／DatadogのOwnership、Subscriber条件 | Security Lake側の実際のVendor集合・単一Subscriber投影と区別 |
| T06／RC06、X08 | ECK、Evidence Class、独立Reader、導入・検証未成立 | 環境間Cluster共有不可。Schema詳細は担当外 |
| RC05-A01/A02・N06、CR06/07/16 | DEVのNAT制約、共通VPCのAZ別能力、O-23、Route所有競合 | DEV制約を上位環境に一般化しない。方式選定はSA02 |
| AP-04/05、OD-R01–09 | 31候補・11 ACG暫定採用、7候補・2 ACG保留 | 正式件数・ID変更なし。OD-N01を確定済みとせずOD-N02を維持 |

A07 §B7の前回実行結果は`PUSHED_PARTIAL_SOURCE_EXHAUSTED`、既存15ファイル変更、権限終了。以前の実装権限を今回の調査へ転用していない。

## 6. Newly Investigated Delta

1. **MNGの能力と実際の構成を分離した。** 既存のAZ別MNG Moduleは利用可能だが、STG／PROD候補のCore MNGは二つのAZを跨ぐ単一Group。AZ別補助Groupを足してもCore自体はAZ別にならない。
2. **IngressのMulti-AZ未成立箇所を特定した。** NLB側の複数Subnet能力に対し、共通Kubernetes RendererおよびValidatorはLBC、Istiod、Gatewayを単一AZ・単一Replicaに限定する。アプリOverlayだけでは解消しない。
3. **R5の8 Endpointと固定設定を区別した。** DEVは9サービス×1 AZ、STG／PROD候補は20サービス×2 AZ。8は基準セットであり、追加サービスを無条件に削除する根拠ではない。
4. **S3 Gateway Endpointは共通機能がある一方、DEVおよび将来Network候補に有効な指定がない。** ECRレイヤー取得の目標経路は環境契約で明示する必要がある。
5. **AuroraにResource宣言は存在するが、共通Moduleのfixture限定条件がRDS以外を拒否する。** Root入力だけでAuroraの実効的なSource分岐を成立させることはできない。
6. **STG／PROD候補の監査BucketとAWS Configに具体的衝突がある。** Object Lock既定Retention付きの共用BucketはConfig Delivery Channelと両立しない。共通ModuleもConfigをDEVに限定する。
7. **環境生成候補の`apply_order`は25 Rootで、現行26 Rootの`external-services`を欠く。** 上位環境未作成という事実とは別の契約差分。
8. **DEV限定の実行Guardと、共通設計として不足する環境対応を区別した。** Promotion、JFrog、Helix、監視・監査の共通契約に上位環境制約が残る。Guard解除による解決は不可。

## 7. Evidence Register

以下では固定Source URLを[G](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)とし、全S番号は同Commit、GitHub Sourceの独立再確認。Path略記は`M=infra/modules`、`D=infra/services/dev/ca-central-1`、`S=infra/stacks`、`K=kubernetes`、`P=docs/preimplementation`。単一ファイルはGの`tree`を`blob`に置き換え、記載Pathと行番号で特定できる。

| ID | Source / Path / Function・位置 | 証明可能事項／限界・既存関連 |
|---|---|---|
| S01 | `scripts/local-workflow/root_catalog.json` L6–325、`infra/services/{stg,prod}/.gitkeep`、`P/environments/environments.json` L62–95、`tools/materialize.py` L110–169 | 26 DEV Rootと25件の環境生成候補、`external-services`欠落。環境実在・Stateは証明しない。O-16/25 |
| S02 | `M/technology_selection/main.tf` L9–126、187–265、`outputs.tf` L1–72、`README.md` L11–47、`M/technology_selection_binding/main.tf` L10–101、`D/technology-selection/main.tf` L89–181 | 11 OR、6 AND、3 OPTIONAL、2 CONTEXTのSource表現、Scope・Hash・Blocker。CSV原文一致・実効採用は別。全ACG |
| S03 | `D/network/{main.tf:1–28,variables.tf:121–192,terraform.tfvars:9–39,inspection.tf:1–29,outputs.tf:1–41,91–141,199–246}`、`M/vpc/inspection.tf`冒頭 | 対象AZ、NAT、Inspection未選択、IP予算投影。Route管理確定・実経路は別。ACG-12 |
| S04 | `M/vpc/{main.tf:27–30,80–94,variables.tf:129–153,254–305,endpoints.tf:64–75,99–103,166–176,outputs.tf:83–128}`、`P/environments/network.{stg,prod}.tfvars.candidate` L21–94 | Endpointの共有Subnet集合、S3／ECR制約、将来候補。実対応サービス・実IP空きは別。ACG-06/08/12 |
| S05 | `M/eks_platform/{cluster.tf:1–44,compute.tf:18–58,variables.tf:83–106,outputs.tf:1–18,addons.tf:32}`、`D/platform/{main.tf:1–31,variables.tf:100–111,terraform.tfvars:35–74,outputs.tf:20–49}` | 1 Cluster、単一Core MNG、Private API、単一AZ出力。可用性未証明。ACG-07/12 |
| S06 | `M/eks_zonal_node_groups/{main.tf:1–16,43–109,variables.tf:71–83,outputs.tf:1–21}`、`D/platform-addons/preimpl-eks-addons.tf` L1–15、140–231、`P/environment-candidates.md` L12–15、30–34、`P/environments/platform.{stg,prod}.tfvars.candidate` L49–74 | AZ別補助Group能力、Core別契約、M2a。作成済みではない。ACG-07/12 |
| S07 | `M/private_ingress/{main.tf:1–48,variables.tf:27–54,outputs.tf:1–32,iam.tf:1–18}`、`D/platform/{ingress.tf:1–14,ingress_variables.tf:1–26}` | 複数Subnet、NLB/TG、IRSA、cross-zone設定。全AZ配置の証明なし。ACG-07/12 |
| S08 | `D/api/preimpl-rest-private-integration.tf` L67–98、148–161、178–236、`M/api_gateway_rest_private/{variables.tf:36–52,main.tf:1–17,63–68,105–144,216–245}`、`M/cognito_auth/main.tf` L58–69、`S/edge/main.tf.json` L20–31 | VPC Link 2 AZ以上、REST認証・TLS・WAF構成。Client証明書相互運用、実PKCE・アプリ認可は未証明 |
| S09 | `K/tools/{common.py:60–125,render.py:25–39,70,96,144,validate.py:148–159}`、`K/platform/aws-load-balancer-controller/values.yaml` L7、`K/README.md` L406 | 全環境Lock対応と単一AZ/Replica制約の併存。実Render・実Pod未確認。ACG-07/12 |
| S10 | `K/apps/sample-api/base/{deployment.yaml:36–45,hpa.yaml:12–13,pdb.yaml:7}`、`overlays/{dev,stg,prod}/kustomization.yaml`、`K/gitops/karpenter/{application-pool.parameters.json:1–38,render_application_pool.py:48–88,m2a-selection.json:3–4}` | 容量、Topology候補と非活性。Kustomize=falseで適用済みではない。ACG-07 |
| S11 | `D/network/data-tier.tf` L6–28、84–135、`M/vpc_database_tier/{variables.tf:63,main.tf:19–44}`、`M/database_access/{main.tf:19–72,outputs.tf:1–40}` | DB隔離、2 AZ以上、SG・TLS。クライアント実接続は別 |
| S12 | `D/database/{main.tf.json:16–39,65–69,database-access.tf:104–126,159–180,197–215,features.auto.tfvars:1–2}`、`M/rds_postgres/main.tf.json` L16–20、27–99、103–139 | Root Aurora候補とModuleの到達不能分岐。実Writer／Reader配置は未確認。X03 |
| S13 | `D/platform-addons/preimpl-identities.tf` L41–117、169–237、319–335、`M/workload_identity/main.tf` L71–146、`D/access/{service-identities.tf:149–207,service-permissions.tf:346–380}`、`M/kms_key/main.tf.json` L20–21、`D/registry/purpose_candidates.tf` L89–105 | Scoped IAM、Pod Identity、6 Domain、M2a。実Grant・鍵・権限は別。ACG-08/09 |
| S14 | `D/storage/main.tf` L96–150、227–245、279–301、`M/s3_purpose_buckets/main.tf` L34–41、94–100、414–459、`D/security-baseline/audit-threat-boundary.tf` L38–45、188–209、229–245、268–290、`M/audit_logging/main.tf.json` L32、102–103 | Config同一Bucket、既定Retention制約、DEV限定。実際のConfig配置未確認。X03/04 |
| S15 | `D/security-baseline/main.tf.json` L15–20、47–49、`S/security/main.tf.json` L54–79、`M/security_lake/main.tf.json` L16–25、56–98、`M/security_lake_subscriber/{variables.tf:24–37,main.tf:1–45}`、`D/security-baseline/audit-threat-boundary.tf` L325–365 | 単一S3 Subscriber候補、2 Vendorに限定、SQS通知。外部Writerや実通知の代替不可。ACG-04/08/13 |
| S16 | `D/external-services/main.tf` L12、92–508、603–894、`D/observability/{preimpl-observability.tf:17–219,246–250,321–412,417–516,preimpl-log-analytics.tf:26–49}`、`S/observability/main.tf.json` L32–58、`M/{amp_workspace,observability_alarms}/main.tf.json` L19–33 | Vendor分岐・AMP・Managed Grafana制約・監視非活性。各Tenant API成立は別。ACG-01–04/08–11/13 |
| S17 | `D/ops-automation/operations-boundary.tf` L357–400、`D/access/{service-identities.tf:38,107,service-permissions.tf:334}`、`D/observability/preimpl-event-integration.tf` L44–86、`M/event_integration_adapter/{variables.tf:198–221,main.tf:148,203}`、`M/eventing/main.tf.json` L36–37 | DEV限定のHelix Scope・名前、経路分離。Timestamp等の詳細は再評価外。ACG-10/11 |
| S18 | `D/registry/{main.tf:11–22,outputs.tf:1–43,delivery.tf:70–135,purpose_candidates.tf:1–21}`、`K/images.lock.json` L13、37、61、`M/delivery_pipeline/{variables.tf:170–205,promotion.tf:12–53}`、`M/jfrog_platform_oidc/main.tf` L34–78、152–188、`D/artifactory/main.tf` L89–118 | MirrorとアプリRegistry排他、ECR昇格とJFrog経路差。実署名・Registry権限は未証明。ACG-05/06 |
| S19 | `cicd/promotion/{promote.py:33,114–196,selection_contract.py:263–266,806–811,1007–1033,release_lock.py:407–416,498,699,953}`、`scripts/ci/draft_interface_binding.py` L471、1594–1622、4482–4484、`scripts/local-workflow/handoff.py` L502、1577、1655 | 対象環境制約と認可拒否。非DEV実行を許可しない。ACG-01/03/05–07/10–12 |
| S20 | `D/data-warehouse/{preimpl-redshift-warehouse.tf:14–18,53–88,135–198,preimpl-ai-search.tf:59–100,search-boundary.tf:95–149}`、`D/data-streaming/{preimpl-kafka.tf:32–104,streaming-boundary.tf:182–352}`、`D/backup/{backup-boundary.tf:329,preimpl-backup-protection.tf:53,168–187}` | Data・Recoveryの条件別候補。全A1–A4処理の完全性は担当外 |
| S21 | `AGENTS.md` L3–34、59–98、111–147、`infra/catalog/ownership.json` L11–24、172–192、413–561、595–776、800–951、1126–1164、3565、4428–4478 | 設計上のOwner、EXCLUSIVE、実権限なし。Catalog未登録の新規経路へWriterを推測しない |

追加公式一次資料。R5と固定Sourceの具体的差異のみ再確認した。AWSの継続更新版Documentationであり採用Providerの実行検証ではない。

- F01：[AWS Interface VPC endpoint](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)、冒頭・Create an interface endpoint §Subnets。指定Subnet当たり1 ENI、同一EndpointでAZ当たり1 Subnet。R5 `rev-net-2`／S04。実作成数は証明しない。
- F02：[AWS Systems Manager VPC endpoints](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-create-vpc.html)、Creating VPC endpoints for Systems Manager。SSM Agent 3.3.40.0以降の`ssmmessages`優先と`ec2messages`の関係。対象AMIで削除可能とは証明しない。
- F03：[AWS Network Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/introduction.html)、Availability Zones・Target分散、[Cross-zone load balancing](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/edit-load-balancer-attributes.html)。cross-zone無効時のAZ局所性。R5 `imp-flow-0`／S07–09。実Target Healthは証明しない。
- F04：[AWS Config Delivery Channel](https://docs.aws.amazon.com/config/latest/developerguide/manage-delivery-channel.html)、S3 Bucket制約。Object Lockと既定Retentionが有効な宛先は非対応。S14。既存環境の設定は証明しない。

## 8. Technical Findings

### 8.1 Architecture Requirement Matrix／STG・PROD Target vs DEV Scaled Matrix

以下の番号は§14分類明細への参照。環境別数値は承認済み実値ではなく、目標条件または固定Sourceの候補値。

| 要求・Evidence | STG／PROD目標 | DEV縮小・現在のSource | 必要層／明細 |
|---|---|---|---|
| AZ／Network：A03 `rev-az2-note`, `rev-net-0/1`, `rev-fw-note`、S03 | 1環境内でA/Bの同等構成。保護対象AZごとの同一AZ NAT、専用Firewall Subnet、対称経路、迂回禁止 | Private/Public各2 Subnet。稼働Worker AZはa、NAT 1。`inspection=null`で現時点の保護有効化は0。承認方針の1保護AZと区別 | 共通能力＋将来Root。002/023、ACG-12依存 |
| Endpoint：`rev-net-2/3`, `imp-vpc-associations`、S04/F01–02 | 基準8サービス×2 AZ=16 ENI。選択サービスに応じて追加 | 9×1=9 ENI相当。DEVは`ec2messages`を追加。STG/PROD候補は20×2=40 ENI相当 | Root選択・容量。003/023 |
| S3／ECR：A03 L59、83、`imp-flow-1/3`、S04/18 | S3 Gateway経由のECRレイヤー・指定S3アクセス。Owner・Policy・Route Table関連付け分離 | `gateway_endpoints={}`既定。DEVコメントはS3 Prefix List＋NAT。将来候補もS3 Gateway明示なし | Rootのみで機能選択可能。003/023 |
| EKS：L214、690–754、`rev-az2-note`、S05/06 | 1 Cluster、AZ別に独立MNG／ASG、Karpenter動的Workerは別 | Cluster Subnet 2、Core MNG 1、Worker AZ 1、1/1/2。Zonal追加はnull | 共通能力あり、Coreの将来構成判断。004/011 |
| NLB／REST：L184–206、298–304、1176–1194、`dec9-api`、S07/08 | 内部NLB 1台を複数AZで有効化、AZごとのNode、443→IP 8443。VPC Link V2に対応Private App Subnet 2 AZ以上 | NLBはprivate1、cross-zone=false。VPC Link候補はDEVでも2 AZ以上必須、M2a null | NLB配置はRoot。Gateway実装は別。005/012/024 |
| Gateway／LBC／Istiod：L453、553–592、`imp-flow-0`、S09/F03 | 複数有効AZのTarget可用性、機密・TLS・Admission契約 | 3 Deploymentが単一Replicaかつ`active_workload_az`固定 | 共通Renderer／Validatorと環境入力。012 |
| App／Karpenter：L465–497、646–658、S10 | STG HPA 2–6、PROD 3–12の候補、zone spread。Karpenter各2 AZ候補 | HPA 1–3、初期1、Karpenter 1 AZ候補。未適用 | 既存Overlay・設定、非活性維持。009/025 |
| Database：`rev-db-note`, `dec9-data`, `imp-flow-1`、S11/12 | Aurora PostgreSQL候補。隔離DB Subnet Group 2 AZ以上。Readerは条件付き、具体的Writer placement/class/count未確定 | RDS PostgreSQL単一DB候補。Subnet Groupを1 AZに削減不可。DB現在null | 共通アクセス能力あり、Aurora分岐に共通不足。006/013 |
| Security：`rev-sec-*`, `fin-role-note-*`、S13–15 | 環境別IAM・監査・脅威対策・鍵、必要機能は選択と条件で導入 | 数量縮小を理由に無効化しない。監査／ConfigのSTG/PROD宛先衝突あり | 共通Securityと環境別契約。008/014/020 |
| Monitoring：L822–846、902–986、`rev-ops-amp`, `rev-selectn1`、S02/16 | STG Datadog＋self-managed Prometheus、PROD Datadog＋AMPがSource既定。Grafanaは独立選択 | CloudWatch Application Signals＋self-managed Prometheus既定 | 共通選択＋非活性契約。007/017/019/026 |
| Security Lake／Vendor：`rev-sec-sl`, `rev-selectn0`, `imp-flow-2`、S15/16 | 条件付きSecurity Lake主経路、必要時のみ補完。SIEMの機能単位排他 | SIEM=`unselected`。利用中であると扱わない | 外部契約と環境別依存。020/028 |
| CI/CD：L139–179、235、334、855–891、`dec9-images/release`、S18/19 | DEV同一DigestをSTG→PRODへ昇格。ECR OR JFrog、Argo OR Flux、署名・承認・Admission維持 | DEVでBuild。Mirror既存3 Purpose、アプリ向け別管理。非活性 | 比較契約と上位環境対応を分離。015/016/018/021 |
| Data／Recovery：`rev-warehouse-note`, `imp-flow-1/2`, `dec9-backup`、S20 | Warehouse EVR有効時3対応AZ以上、2 AZ EVR無効は例外承認。復旧保持条件は別管理 | DB/アプリAZ削減をWarehouseに転用不可。Data/Backupは閉鎖候補 | 既存条件、将来環境設定。010/026 |

### 8.2 Shared Module Capability Register

- **成立済みの能力**：`vpc`の複数Subnet・AZ別参照・共通Endpoint集合、`eks_platform`のPrivate Cluster、`eks_zonal_node_groups`のAZ別Group、`private_ingress`の複数AZ選択、`api_gateway_rest_private`のVPC Link V2入力、`vpc_database_tier`／`database_access`の2 AZ隔離とTLS、`technology_selection`の環境別既定値・型付き選択。S02–08、S11。
- **Root設定で対応可能**：CIDR、Subnet、AZごとの配置、選択されたInterface Endpoint集合とAZ集合、S3 Gateway Policy・関連付け、既存対応範囲の容量、NLB追加Subnet、環境別Registry名、Karpenter既存環境パラメータ。実値・有効化は未承認。
- **共通変更または正式な別契約が必要**：単一AZに固定されたGateway系描画・検査、RDS限定fixtureによるAurora分岐、ConfigのDEV限定と監査Bucket同一性、JFrog上位環境入力、非DEVのSelection/Binder対応、Helix対応範囲。S09/12/14/17–19。
- **既存の非活性状態**：M2a null-only、Q3、Kustomize=false、`install=false`、`activation_permitted=false`、workflow-candidate。これらは実装欠落の証拠ではなく、変更禁止条件。
- **全体成立を証明できない能力**：各候補が単体で存在しても、Producer・Consumer・Reader・Writer・環境別認証・実経路の成立は別Acceptance。

### 8.3 Hard-coded DEV Restriction Register

| 明細 | 固定条件 | 評価・変更層 |
|---|---|---|
| 011 | `M/eks_platform/compute.tf:37–58`で`aws_eks_node_group.this`が単一。`D/platform/variables.tf:104–111`の非DEV分岐はその単一Groupに2 AZ以上を要求 | Primary Groupの設計とR5の独立MNGを整理。既存Zonal Moduleの再利用を先に評価。Core Address変更を前提にしない |
| 012 | `K/tools/render.py:39,70,96`、`K/tools/validate.py:157–158`、LBC values L7 | 明確な共通単一AZ固定。上位環境向け配置・Replica・検査の一体契約不足。アプリOverlay変更では解決不能 |
| 013 | `M/rds_postgres/main.tf.json:19,138–139`の`environment=dev`、fixture ID、`engine=rds`、`aurora=null` | fixture制限自体を維持。Auroraの非活性契約不足をRootだけで解消できない |
| 014 | `M/audit_logging/main.tf.json:32`のConfig DEV限定、TrailとConfigの同一Bucket／Key要求 | 共通Prepared契約と監査Storage入力の差分。既存GuardとAWS制約を残す |
| 015 | `M/delivery_pipeline/variables.tf:174–176,200–202`のJFrog=`dev`かつ`-dev`、`promotion=null` | JFrog用非DEV CodeBuild読取りと、ECR専用昇格Roleを混同しない。共通JFrog選択経路は不足 |
| 016 | `selection_contract.py:807,1010–1012`、`draft_interface_binding.py:471,1621,4483`のDEV限定 | 認可境界としては正しい。上位環境の合法的な比較を行う共通契約は未成立。現在解除不可 |
| 017 | `M/event_integration_adapter/variables.tf:201`、`main.tf:203`の`trimsuffix(...,"-dev")`、`M/eventing/main.tf.json:36`、`M/observability_alarms/main.tf.json:32` | DEV専用の成立条件と命名が共通部に混在。上位環境を許可するときはScope生成と検証を原子的に整合させる必要 |
| 031 | `M/eks_platform/cluster.tf:3`の保持30日、`compute.tf:58`のNode Repair=false、`M/rds_postgres/main.tf.json:42`のRDS保持7日 | 固定値は確認。ただし上位環境の同一対象に別値を要求する承認原文が未確認。現段階で違反と断定しない |

`M/amp_workspace`、`M/security_lake`、`M/argocd_capability`、`M/karpenter_prereqs`等のDEV synthetic fixture限定は、実環境のDEV専用仕様と同一視しない。fixtureを通すためにScopeや資源名を偽装してはならない。

### 8.4 Root-only Future Change Register

| 対象 | Phase 09の環境固有項目 | 前提 |
|---|---|---|
| Network | Account別AZ ID、CIDR非重複、Subnet、Endpoint集合、S3 Gateway対象、IP予算 | S03/04。SA02の保護経路契約を満たすこと |
| Platform | Instance type、容量、対応AZと追加Ingress Subnet、削除保護、承認済みKMS参照 | S05–07。011/012の共通条件が先 |
| API／Edge | HTTPS Callback、Domain、証明書参照、WAF、Throttle、Retention | S08。既存候補rate/burstはDEV 50/100、STG 200/400、PROD 1000/2000。実Quota未確認 |
| Database | Subnet、選択Engine、Class、Instance配置、保持、許可SG | S11/12。Aurora共通分岐不足を除外しない |
| App／Karpenter | CPU・Memory上限、Replica/HPA/PDB、配置パラメータ | S10。Kustomize=false、非活性のまま |
| Monitoring | APM、Metrics、Grafana、Log/AI/SIEM選択、用途別保持と容量 | S02/16。未対応組合せを拒否 |
| Registry／GitOps | Environment Repository名、同一Digest、対象Cluster、限定Namespace | S18/19。Signer、Verifier、Reader、Promotion共通契約は別 |
| Backend | 環境別Account・Bucket・Region・Root Key、Writer境界 | S01/21。全26 Rootとの照合、実値なし。`terraform_remote_state`による広範なState共有を前提にしない |

## 9. Architecture and Policy Consistency

### 9.1 共通化・縮小可能範囲

DEVで縮小できるものは、稼働Worker AZ数、NATと保護対象AZ数、Node台数とInstance容量、アプリReplica、Karpenter上限、選択されない追加Endpoint、DB計算容量、承認された保持・スループットである。

縮小してはならない条件：

- EKS Private API、Cluster配置用の2 AZ以上、DB利用時の隔離2 AZ以上、VPC Link選択時の対応AZ ID条件。
- 各保護経路の対称性、Firewall、承認FQDN、迂回禁止、未選択Vendor向け通信拒否。
- Least Privilege、独立Account・State、6 KMS Domain、Encryption、TLS／CA／Hostname／SPKI、Secret非保存、監査。
- 独立Reader、Writer単一性、Approval、Evidence Identity・Generation・鮮度、失効、再使用防止、Fail-closed。
- 同一Digest昇格、既存署名互換、Registry分離、Admission、GitOps所有排他、非活性Workflow。
- `Kustomize=false`、M2a、Q3、既存Activation Guard。低コスト化はこれらの例外理由にならない。

### 9.2 Phase 02／Phase 09 Boundary Register

| 区分 | 判定 |
|---|---|
| Phase 02の明確な共通能力差分 | Gateway系単一AZ固定、Aurora非活性分岐、Config宛先と共通検証の衝突、JFrog非DEV共通入力、環境別の共通選択比較、Helix上位環境共通契約 |
| Phase 02の設計判断 | Core MNGの役割とAZ別Groupの分担。既存Resource Identity、State Address、Core checkerを維持できる組成の判断 |
| Phase 09の項目 | STG／PROD Root作成・環境別Backend・Account・CIDR・AZ・Domain・Capacity・Retention・設定選択。現在の`.gitkeep`のみをPhase 02欠落とはしない |
| 将来環境資料の不整合 | 25 Root生成候補、S3 Gateway未指定、空の追加Ingress集合を許す上位環境条件。生成結果をそのまま完成仕様と扱わない |
| 外部契約 | Vendor Principal、Tenant、正式Writer、通知、対応Version、信頼されたReader等。設定値のみで代替不可 |
| Runtime | 実リソース、実経路、Health、TLS、権限、監査Delivery、同一Digest、実Recovery。今回のSource判断から推認不可 |

## 10. Exact Source Contract

### 10.1 Technology Selection

`D/technology-selection/main.tf`の`module.technology_selection`は`M/technology_selection`を参照する。11 ORのnullは環境既定へ解決し、ANDとOPTIONALは独立したbool。CONTEXTのCosign／Checkov、GitHub Actions OIDC／private CodeBuildは別Selectorを増設しない。

`selection_reference_candidate`は`selection_scope=null`ならnull。非nullの場合は`cloud_provider`、`scope`、`selection`。Scopeはproject/environment/partition/account_id/region、Selectionはinterface_version、environment、or、and、optional、sha256。`M/technology_selection_binding`は期待Scope、v1、Hash、再解決結果の一致を検査する。`selection_projection_candidate`は`status=BLOCKED`、`activation_permitted=false`。

既定値と成立条件は別である。

- PROD AMP既定でも現行BindingではPrometheus Collectorが必要。
- Managed Grafanaとself-managed Prometheusの組合せは既存Blocker対象。
- Legacy Observability ProfileはCloudWatch／Datadogに限定。
- `kustomize=false`では`SAMPLE_APP_KUSTOMIZE_REQUIRED`を除去しない。
- APM、SIEM、Log Analytics、AI SearchをVendor全体で排他にしない。

### 10.2 Network／Endpoint

`interface_endpoints.services:set(string)`、`subnet_keys:set(string)`。選択サービスごとに`aws_vpc_endpoint.interface`を1資源とし、共通Subnet集合を渡す。異なるAZに限定するため、要求ENI数は選択サービス数×選択Subnet数。AWS仕様F01と一致。

R5の8サービスは`ec2,ecr.api,ecr.dkr,elasticloadbalancing,logs,ssm,ssmmessages,sts`。固定DEVはこれに`ec2messages`を追加。STG／PROD候補はさらに`eks,eks-auth,monitoring,xray,secretsmanager,kms,sqs,aps-workspaces,kinesis-firehose,acm-pca,redshift-serverless`を含む。20サービス全採用は未承認。`eks-auth`はPrivate Node上のPod Identity選択時に必要なR5条件。`ec2messages`削除可否は対象SSM Agentと権限確認を要する。

共通Subnet集合で要件を満たす限りModule変更不要。サービス別に異なるAZ集合を要求する正式根拠は未確認。

`gateway_endpoints`は既定空map。`s3`は`private_route_table_azs`と`policy_json`または`structured_policy`の排他指定。構造化ECR利用時は`ecr_layer_download`、ECR API/DKR両方、全対象AZのInterface配置が必要。S3 GatewayはInterface ENI数に加算しない。DynamoDB Gatewayは`network/data-tier.tf`の別候補。

### 10.3 EKS／Ingress

- `M/eks_platform`：`cluster_subnet_keys`は2 AZ以上。`node_group`は単一object、`subnet_keys:set(string)`、`min_size≤desired_size≤max_size`、整数かつmin≥1。`aws_eks_node_group.this`は単一Address。`node_group_arn`も単一。
- `M/eks_zonal_node_groups`：`subnet_ids_by_az`のAZキーごとに`aws_eks_node_group.this[az]`。Outputは`node_group_arns_by_az`、`node_group_names_by_az`、`autoscaling_group_names_by_az`、`subnet_ids_by_az`。呼出側は`zonal_node_groups`をPurpose別に反復するが、現行M2aはnullのみ。
- Coreの単一Groupと追加Zonal Groupは別物。STG候補のCore 2/2/4、PROD候補の2/2/6はGroup全体。補助`sys`候補のSTG 1/1/2、PROD 1/2/3はAZ当たり。これらを自動合算して本番必須台数としない。
- `private_ingress.subnet_keys`は`setunion([ingress_subnet_key],ingress_additional_subnet_keys)`。ModuleはAZ重複を拒否。DEVは追加集合空、上位環境側は`alltrue`のみで空集合を排除していない。将来RootのAcceptanceでは対象AZ集合とNLB有効AZ集合の一致を要求する。
- `aws_lb.this`はinternal、Target GroupはIP/TCP、Listenerは443。`cross_zone_enabled=false`を固定Rootから渡す。Target GroupはLB設定に追従する。F03上、同一AZ Targetを必要とする設計でGateway 1個の別AZ固定は整合しない。
- `controller_identity`には`active_workload_az`が一つだけ。`K/tools/common.py:121`は厳密なField集合を検査するため、未承認の新Field追加だけでは成立しない。RendererとValidatorの同時対応、既存Version・Consumer互換性が必要。
- `rest_private_integration.vpc_link_subnet_keys`は2以上、Subnet IDおよび対応AZ IDの重複不可。固定Sourceの`ca-central-1`許容IDは`cac1-az1`,`cac1-az2`。AZ文字をアカウント横断の同一IDとみなさない。実サービス互換性未確認。

### 10.4 Database

`D/database/database-access.tf:162–171`はAuroraで`multi_az=false`、非空かつ重複のないInstance名、`instance_azs`の正確なキー集合、DB Subnet AZとの一致、非DEVでは2 AZ以上、保持1–35日を要求する。ここでの`multi_az=false`はAuroraの複数Instance配置を否定する条件ではない。

一方、`M/rds_postgres/main.tf.json:19,138`の許容非null構成は固定DEV synthetic RDSのみ。`local.fixture_configuration`を経由する`aws_rds_cluster.aurora`と`aws_rds_cluster_instance.aurora`はその条件では選択できない。宣言済みと実効分岐済みを区別する。

`M/database_access`の`rds.force_ssl=1`、`client_tls_contract`の5432／`verify-full`、同一VPCの許可SG、`data`と`security`鍵参照、IAM DB認証、Master SecretとApplication認証の分離は保持する。Reader台数と優先順位、Writer固定AZはR5で未確定。既存Rootの2 AZ要求と、図のReader条件付き表記の整合は§17の判断対象。

### 10.5 Audit／Security Lake

`D/storage/main.tf:107–109`はDEV監査BucketのObject Lockなし、STG GOVERNANCE 30日、PROD GOVERNANCE 365日の候補。Bucket Lifecycleの90／400／2557日とは別。L244–245ではCloudTrailとConfigが同一監査Bucketを参照し、L301は`object_lock==null`のみConfig互換とする。

`D/security-baseline/audit-threat-boundary.tf:193–209`はConfig作成にDEV、既定Retentionなし、Scope・Source ARN・logs Key一致を要求する。`M/audit_logging/main.tf.json:32`はさらに両方作成時の同一Bucket／Keyを要求する。したがって上位環境でConfigを作成する場合、単純な環境名置換も、別Bucket値の指定だけも不十分。F04に反する互換性判定の緩和は禁止。既存監査Retentionの削減を解決策としない。

`security_lake_reference_candidate`は現在単一候補Subscriberのみ投影。`security_lake_subscriber`は`elastic_security`または`splunk_enterprise_security`、S3アクセス、SQS通知、Source Version 2.0。四つのSIEM選択肢を全て同じTerraform Subscriberで管理する契約ではない。DatadogはOD-R08の既存Writer、SumoはOD-R07の専用経路、Splunkの別方式はOD-R05/06の権利・所有境界を維持。

### 10.6 CI/CD／Helix

`delivery_pipeline`の`application_registry=jfrog_artifactory`経路は`expected_scope.environment=dev`、`name_prefix`末尾`-dev`を要求。`promotion.tf`のAWS昇格Roleは上位環境ECR用。`jfrog_platform_oidc`は別に`stg←dev,prod←stg`の下位Repository権限候補がある。JFrog対応をECR Promotion Roleの流用で実装済みと判定できない。

`promote.py`は環境順序を持つが、`selection_contract.inspect_operation`は非DEVをProfile必要状態に戻し、`_operation_bundle`とBinderの複数箇所もDEV限定。RC02-S03の比較厳格化が成立しても、上位環境の両側比較成功を意味しない。`require_trusted_selection`の最終拒否は保持。

Helixでは`event_integration_adapter`のDEV限定、`trimsuffix(var.name_prefix,"-dev")`によるproject導出、`eventing`、Access、Ops、Observabilityの名前・Scope制限が連鎖する。条件を1箇所だけ緩和すると上位環境名に環境suffixが残る等の不整合を招く。実効環境範囲、発行者・読取者・配送・承認・証跡のScope一貫性が必要。ACG-09およびTimestamp等の詳細契約は担当外。

## 11. Producer / Consumer / Caller Mapping

| Producer / Output | Consumer / Caller | 成立条件・Owner境界 |
|---|---|---|
| `technology-selection` → `selection_reference_candidate` | `technology_selection_binding` → 各Rootの`selection_functions`／Legacy投影 | 同一Scope・Version・Hash、非選択排除。O-25。選択の独立複製禁止 |
| `network` → `network` v1、`network_v2`、`network_subnet_capacity_candidate` | Platform、Platform Addons、API、Database、Network Protection | v1とv2を混同しない。AZ Name/ID、VPC、Subnet、容量の同一性。PR-C／PR-S |
| `network_endpoint_connection_candidate` | ECR、SSM、Pod Identity、監視・S3等の選択Consumer | サービス、対象Subnet、Policy、SG、Private DNS、用途の一致。実到達は別 |
| `platform` → `compute_reference_candidate` | `platform-addons.preimpl-eks-addons` → `zonal_node_groups_candidate` | Cluster、Role、SG、Node Version、AZ別Subnet、KMS参照。Coreと補助を重複所有しない。PR-C |
| `private_ingress` → `private_ingress`、`controller_identity` | APIの`rest_private_integration`とKubernetes runtime | Target Group、VPC、Port、Role、Cluster一致。TerraformはLB/TG、LBCは限定Target登録。PR-C／RT-01 |
| `network_data_tier`／Capacity、Platform SG、Key参照 | `database_access` → `rds_postgres` → `database_connection_candidate` | DB Subnet Group、SG、Parameter Group、IAM resource ID、Backup対象を同一境界で渡す。PR-C／PR-S |
| `storage.audit_delivery_reference_candidate`＋Key参照 | `security-baseline.audit_threat_reference_candidate` → `audit_logging` | Config互換、Bucket/Key/Source一致。実Writer／Reader別。PR-SとStorageの正確なWriter境界は別確認 |
| `security_lake_reference_candidate` | 選択Vendor経路／ECK Identity／外部Writer | Subscriber、Source、Account、通知、独立Readback。PR-Sと既存Vendor Writerを混同しない |
| `observability_units_candidate`, `telemetry_reference_candidate`, `signal_reference_candidate` | Monitoring、`operations_helix_transport_candidate`、外部設定 | 単一選択、Private経路、環境・監査・失効条件。PR-O／PR-S。ACG-08–11 |
| `registry`／`artifact_reference_candidate`、Artifactory OIDC | `delivery_pipeline`、`promote.py`、`release_lock.py`、GitOps | 同一Digest、上下Scope分離、Purpose、署名者、Verifier、単一Writer。PR-A／既存I06 |

## 12. Shared Source and Ownership

S21のOwnership Catalogは`SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY`であり、設計上のOwnerと実装許可は別。

- PR-C：既存VPC、EKS Platform、Private Ingress、Network／Platform／API／Database／Platform Addons等の該当Catalog範囲。
- PR-S：既存KMS、IAM、Security Lake、Security Baseline、Network Protection等。
- PR-O：既存AMP、Alarm、Eventing、Observability、Ops Automation、Backup等。
- PR-A：既存Registry、Data Streaming／Warehouse等。
- RT-01：`kubernetes/tools/common.py`、`render.py`、`validate.py`等。Ingress対策をTerraform側変更だけで完了扱いにしない。
- GUARD-01：`scripts/local-workflow/handoff.py`、`root_catalog.json`等。既存Consumer登録・Writer境界を維持。
- CI-INTおよび既存I05/I06等の個別権限は前回契約から無断拡大しない。

A03の外部Vendorの論理選択、`external-services`、新規候補ModuleやOverlayに、近接PathのCatalog Ownerを自動継承させない。`AGENTS.md`の過去v18.0表示や歴史的Root数を最新Owner方針の置換根拠にせず、保護規則は維持する。Protected Source、Writer／Ownership変更にはO-02、O-13／O-21等の個別判断が必要。

## 13. Dependency and Conflict Register

| Conflict ID | Related Task / Source | Shared Interface・衝突 | Required Main Astra Decision |
|---|---|---|---|
| C-R3-01-A | R3-02、S03/04/05/06 | 共通Multi-AZ能力とDEV 1 NAT。将来候補のInspectionコメントと固定Sourceの未結合時Fail-closedの差 | 保護AZ定義と対象Subnetの完全集合を維持。Route方式はSA02結果に基づき判断 |
| C-R3-01-B | R3-02/06、S05–09 | NLB複数AZ・cross-zone=falseに対しGatewayは1 AZ。`active_workload_az`が複数の役割を兼ねる | 既存Versionを壊さない環境別配置契約と責任範囲。NLB属性変更だけで隠蔽しない |
| C-R3-01-C | R3-06、S05/06 | R5独立Groupに対しCore跨AZ＋別Zonal Group | Coreの例外的役割を明確化するか、既存Addressを維持した組成とするか |
| C-R3-01-D | R3-03/06、S13/14 | Config互換Bucketと監査Retention、同一Bucket／Key要求 | 環境分離・Retention・6 Domainを弱めず、Config配置方式と既存Storage契約への影響を判断 |
| C-R3-01-E | R3-03/06、S16/17 | Helix環境別名称、Alarm・Key・Transport・Reader Scope | 共通Identity生成とDEV限定受入れを分離。Primary Alarm詳細はSA03 |
| C-R3-01-F | R3-04/06、S15/16 | 4 SIEM選択肢と単一Terraform Subscriber。ECKの環境別権限分離 | 選択別Owner、識別子、外部契約と実受入れの境界。Elastic v2はSA04 |
| C-R3-01-G | R3-06、S18/19 | Promotionは上位環境を対象とするが、比較BinderはDEV限定。JFrog読取もDEV限定 | RC02-S03の現行拒否契約と将来上位環境対応を別Scopeとして管理 |
| C-R3-01-H | R3-06、S01/02/16 | 25 Root候補に`external-services`なし。O-16は既存環境単位Rootを維持 | 新規Root追加ではなく既存26 Rootとの対応を将来契約で回復。非承認Writer導入不可 |

### Existing ACG Impact Register

| 既存ACG・Source ID | 今回の対応・差分 |
|---|---|
| ACG-01 RC01-S01/S05 | 001/019。AppDynamicsのOTIS直接経路はDEV期限付き。STG/PRODへ拡張せず、OTIG外部契約を別管理。REFINED |
| ACG-02 RC01-S02 | 001/019。SonarQubeは選択条件・Server別権限を維持。CONFIRMED |
| ACG-03 RC01-S04 | 008/019。Approval、Expiry、独立性を全環境で維持。CONFIRMED |
| ACG-04 RC01-S03/S06/S07/S08/S09/N01 | 020/028。Datadog外部Writer二段階とTerraform Subscriberを区別。REFINED |
| ACG-05 RC02-S01 | 015/021。JFrog応答検証の採用と上位環境Delivery対応は別。REFINED |
| ACG-06 RC02-S02/S03 | 016/018/021/029。DEV限定比較と上位環境の同一Digest昇格を分離。REFINED |
| ACG-07 RC02-S04/N01 | 009/012/024/029。正確なCluster ARN・登録・Namespace。Overlay対応のみで環境成立としない。CONFIRMED |
| ACG-08 RC03-S01/S02/S04/S05/S06/S07 | 008/014/017/020。KMS、Config、Subscriber、Transportの環境Scope差分。REFINED |
| ACG-09 RC03-S03 | 017。現在保留。具体的成立条件はR3-03依存。DEFERRED |
| ACG-10 RC04-S01–S05 | 017/019/028。Helix API契約と共通DEV制限を区別。REFINED |
| ACG-11 RC04-S06/N01/N02 | 017/028。時刻・処理予算を環境縮小で緩和しない。CONFIRMED |
| ACG-12 RC05-N01/N02 | 002/003/023/027。対象AZ・Endpoint・IP予算・保護要件。REFINED |
| ACG-13 RC06-S01–S06 | 020/028。環境別ECK隔離、独立Evidence。現在保留。DEFERRED |

既存38候補の正式分類を変更していない。上表は依存関係の対応であり、新たな採用件数ではない。

## 14. Classification Ledger

以下の`001`等はそれぞれ`R3-01-001`等の完全IDを表す。1行1明細、集約展開なし。SA01調査上の分類IDであり、新規Source候補の正式採番ではない。

| 明細 | 主要分類 | 差分 | 判定対象・Evidence |
|---|---|---|---|
| 001 | ALREADY_SATISFIED | CONFIRMED | 22項目のSource上の選択構造、Scope／Hash検査。S02 |
| 002 | ALREADY_SATISFIED | REFINED | DEV制約と共通VPCのAZ別入力能力の区別。S03。Route完全性は含まない |
| 003 | ALREADY_SATISFIED | REFINED | Interface複数AZ、S3 Gateway、ECRの共通入力能力。S04 |
| 004 | ALREADY_SATISFIED | REFINED | Private Clusterと既存Zonal MNG Moduleの能力。S05/06 |
| 005 | ALREADY_SATISFIED | REFINED | NLB複数AZ、VPC Link対応AZ集合の能力。S07/08 |
| 006 | ALREADY_SATISFIED | CONFIRMED | DB隔離、Subnet Group、SG、TLS出力能力。S11 |
| 007 | ALREADY_SATISFIED | REFINED | 環境別監視既定と組合せBlocker。S02/16 |
| 008 | ALREADY_SATISFIED | CONFIRMED | 6 Domain集合、Scoped Identity候補、既存認可Guard。S13 |
| 009 | ALREADY_SATISFIED | REFINED | App Overlay・Karpenter環境候補の存在と非活性。S10 |
| 010 | ALREADY_SATISFIED | CONFIRMED | Data、Warehouse、Recoveryの条件分離。S20 |
| 011 | OWNER_DECISION_REQUIRED | NEW | Core MNGとAZ独立Groupの目標Identity。S05/06 |
| 012 | OWNER_DECISION_REQUIRED | NEW | Renderer・Validator単一AZ固定、共通配置契約。S07/09/F03 |
| 013 | OWNER_DECISION_REQUIRED | NEW | Aurora非活性分岐とReader／配置条件。S11/12 |
| 014 | OWNER_DECISION_REQUIRED | NEW | Configと監査Bucketの両立方式。S14/F04 |
| 015 | OWNER_DECISION_REQUIRED | NEW | JFrog上位環境の共通Delivery範囲。S18 |
| 016 | OWNER_DECISION_REQUIRED | REFINED | 非DEV比較の将来共通契約と現行拒否境界。S19 |
| 017 | OWNER_DECISION_REQUIRED | REFINED | Helix等の環境別Scopeと明示的なDEV限定。S16/17 |
| 018 | SOURCE_READY | CONFIRMED | RC02-S03に存在する非DEV拒否の維持・比較結果の厳格化。`REJECTION_ONLY`、`CONDITIONAL_SOURCE_SCOPE`。A08/S19 |
| 019 | EXTERNAL_CONTRACT_REQUIRED | CONFIRMED | Authority、Vendor Tenant、実Credential発行者・独立Reader・Writer・FQDN契約。A06–08/S16 |
| 020 | EXTERNAL_CONTRACT_REQUIRED | REFINED | Security Lake選択別Subscriber、通知、外部契約、データ形式・非重複。S15/16 |
| 021 | EXTERNAL_CONTRACT_REQUIRED | CONFIRMED | 署名・Attestation、Registry互換、独立Verifier、Argo登録主体。A07/08/S18 |
| 022 | ENVIRONMENT_CHECK_REQUIRED | NEW | 将来環境候補25件とDEV Catalog 26件の照合。S01 |
| 023 | ENVIRONMENT_CHECK_REQUIRED | REFINED | AZ、CIDR、選択Endpoint、S3、IP予算、対象SSM Agent。S03/04 |
| 024 | ENVIRONMENT_CHECK_REQUIRED | NEW | 上位環境のNLB・VPC Link・Gateway対象AZ一致。S07–09 |
| 025 | ENVIRONMENT_CHECK_REQUIRED | REFINED | Replica、Karpenter、HPA/PDB、配置容量。S06/10 |
| 026 | ENVIRONMENT_CHECK_REQUIRED | REFINED | 環境別DB・監視・Backup・Warehouse・保持条件。S11/12/16/20 |
| 027 | RUNTIME_EVIDENCE_REQUIRED | REFINED | 対称経路、Private DNS、実Target Health、TLS、DB接続、AZ分散。S03–12 |
| 028 | RUNTIME_EVIDENCE_REQUIRED | CONFIRMED | IAM、KMS、監査Delivery、Security Lake、Vendor通知・読取・隔離。S13–17 |
| 029 | RUNTIME_EVIDENCE_REQUIRED | CONFIRMED | 同一Digest、署名・Admission、実GitOps登録、全環境のScope分離。S18/19 |
| 030 | UNVERIFIED | BLOCKED | ZIP内部原文の独立照合、Relationship ID・追加条件。A04/09 |
| 031 | UNVERIFIED | REFINED | EKS保持30日、Core Repair無効、RDS保持7日に対する上位環境の厳密な承認値。S05/12、A04 |

件数：ALREADY_SATISFIED 10、SOURCE_READY 1、OWNER_DECISION_REQUIRED 7、EXTERNAL_CONTRACT_REQUIRED 3、ENVIRONMENT_CHECK_REQUIRED 5、RUNTIME_EVIDENCE_REQUIRED 3、UNVERIFIED 2。計31明細。

この31明細はArchitecture調査の独立した分類数であり、AP-05の暫定採用31 Source候補と同一ではない。

## 15. Implementation-ready Scope

018のみ、既存RC02-S03のArchitecture関連受入れ条件を再確認した。

- 対象：`cicd/promotion/promote.py:inspect_promotion`。Caller／ComparatorはS19。
- Scope：`REJECTION_ONLY`、`CONDITIONAL_SOURCE_SCOPE`。
- DEV→STG、STG→PRODの環境順序を維持。非DEV側を実際に現在のComparatorが認証・比較可能と仮定しない。
- 対象Scope、Version、Operation、App、Purpose、Bundle、`activation_permitted=false`等の既存受入れ条件を満たさない側は非成立。独立に取得済みのBlockerを落とさない。
- `require_trusted_selection`の最終拒否、Writer、CLI実行可否を変更しない。

RC02-S03自体の全Function仕様・競合監査はSA06の担当。上記は新規Source候補ではない。

003/005/006/009の既存能力を理由に共通Moduleを重複実装しない。011–017は現状では新規の`ATOMIC_GROUP_READY`とは判定しない。

## 16. Deferred / External / Environment / Runtime Scope

### 外部契約

- 019：各Vendor管理者、Security／Host／Approval OwnerからのScope付きPrincipal、Tenant、正式Endpoint、独立Reader、利用権、失効・Writer排他の契約。実Secret値不要。
- 020：AWS／Vendorの役割別Subscriber、Security Lakeの対応Source、S3／SQS／HTTPS／Lake Formation別契約、実Notification取得者、補完配送の非重複条件。既存Subscriberの無断Adopt不可。
- 021：Registry Owner、Verifier、GitOps管理主体による署名・Attestationの保存互換性、上下環境の独立証明、登録済みCluster識別条件。

### 環境確認

022–026は将来環境の設計・入力照合事項。現時点でSTG／PROD Rootを作成・生成・変更する許可はない。候補ファイルのPlaceholderを実値や承認値としない。既存実行用Guardを外さない。

### Runtime

027–029は実環境の独立Evidenceが必要。設定値、Terraform Output、Provider Documentation、Candidate JSON、固定SourceのHashだけで実在・到達・稼働・安全性を証明しない。

ACG-09とACG-13は従前の保留を維持。SA03/04の個別結果を推測して変更しない。

## 17. Owner Decisions Required

新規判断候補は以下の7明細。正式承認と採番はメインAstraの統合後に行う。既存OD-R01–09の全面再審議は不要。

1. **011：Core MNGの位置付け。** R5の独立MNGを各AZの常設Poolに要求し、Core跨AZ Groupを例外として別のBootstrap用途に残すのか、CoreもAZ独立要件に含めるのか。既存`eks_zonal_node_groups`を優先再利用し、Address移行を伴う変更は別承認。
2. **012：Ingressの環境別可用性契約。** STG／PRODではcross-zone=falseの有効AZすべてにGateway Targetを配置可能とする。共通Runtime入力、Renderer、Validator、対象DeploymentのReplicaと配置を同時に扱う。DEVの既存1 AZ／1 Replica条件は維持する。
3. **013：Auroraの非活性共通契約。** 現行fixtureを維持しつつ、別の承認済み非活性入力からAurora分岐を表現できる範囲を定める。STG／PRODの2 AZ Instance条件とR5の条件付きReaderの適用関係を明示し、台数・Writer固定配置は推測しない。
4. **014：Config Deliveryの宛先方式。** 既定Retention付き監査Bucketを維持するなら、Config向けに互換性のある別宛先・既存参照経路等を判断する。別宛先には共通Moduleの同一Bucket制約、Storage、IAM、KMS、Ownershipの整合が必要。既定Retention無効化を無断採用しない。
5. **015：JFrog上位環境への配送責任。** 既存JFrog OIDC下位Repository権限とCodeBuild読取の接続範囲、上位環境の正式なReader／Promotion境界を定める。ECR用AWS Promotion Roleへの置換は不可。
6. **016：非DEV用共通比較契約の設計範囲。** 既存のDEV認可拒否を維持しつつ、上位環境の比較契約・Registry・Handoff・EvidenceをどこまでPhase 02の非活性共通能力として持つかを定める。実際の上位環境登録とAuthorityは別工程。
7. **017：Helixの共通Scope化。** 上位環境選択時に、既存の認可主体・時刻・Baseline・Transportを弱めず、環境別project/name/ARNの生成と検査を共通化する対象を確定する。Primary Alarmの契約をSA01で確定しない。

## 18. Acceptance Criteria Evaluation

| 基準 | 評価 |
|---|---|
| R5側の要求・選択条件を特定 | 取得済み第1ページの対象セルについて成立。ZIP原文照合は030 |
| 固定SourceのModule／Root／Variable／Caller／Output対応 | 主要差分について成立。§7、§10、§11 |
| DEV縮小と共通能力不足の区別 | 成立。§8.2–8.4 |
| Phase 02とPhase 09の区別 | 成立。§9.2 |
| 描画省略から欠落を推定しない | 成立。AZ2は`rev-az2-note`を根拠に判断 |
| 既存ACG・X・Owner判断の維持 | 成立。§5、§13。正式再分類なし |
| 外部契約・環境・Runtimeの分離 | 成立。§14–16 |
| 全Relationship／Technology Selection Matrix原文の独立確認 | 未成立。A04/030。代替資料の見解と原文確認を区別 |
| 実装・実環境・権限変更なし | 維持 |

## 19. Errors, Limitations and Unverified Items

- A04の管理ZIPについてLibrary読取りは`File content could not be retrieved for the requested mode.`。内部ファイルの文字検索も本文を返さなかった。原文未取得部分は030に集約した。
- 固定Sourceの対象ファイルはCommit指定で取得。環境候補の`tools`ディレクトリ自体に対する取得はディレクトリ応答のため本文なし。対象`tools/materialize.py`は個別ファイルの原文を取得した。実行はしていない。
- A05のContent SHA-256は指定値・既存記録の照合のみ。再計算なし。
- 前回Codex実行結果はA07 §B7、固定Commit、既存統合報告を再利用。実行ログ全文・実State・導入済みVersionを新規取得していない。
- 実際のAZ ID、Free IP、対応Endpoint、Node・DB配置、SaaS、IAM、KMS、Security Lake、証明書、Registry、GitOpsの状態は未確認。
- S05の固定保持値等は031。認可された上位環境の値を仮定していない。
- 既存Catalogの完全なFile単位競合・実装主体判定、Route管理方式、Primary Alarm、Elastic Evidence v2は担当外であり、他担当の判断を代行していない。

## 20. Final Research Status

`RESEARCH_COMPLETED_WITH_LIMITATIONS`

R3-01担当範囲の主要Architecture差分を、既存共通能力、共通契約不足、将来Root／Overlay、既存の意図的非活性、外部契約、環境確認、Runtime Evidence、未確認に分類した。

未取得の管理ZIP内部原文と未確定の環境別要求値を残す。全設計のSource充足、実装完了、実行許可、Runtime検証、本番適格性は判定していない。

`SOURCE_INCOMPLETE`  
`RUNTIME_NOT_VERIFIED`  
`IMPLEMENTATION_AUTHORITY_CLOSED`  
`GOVERNANCE_AUTHORITY_CLOSED`

# Research Round 3 — R3-03 / SA03

## 1. Execution Status

- 調査状態：RESEARCH_COMPLETED
- 担当：ACG-09／RC03-S03 Primary Alarm SNS and KMS Source Closure
- 調査方式：Read-only Targeted Research
- 固定Commit：`53b654884e472e1f8029566f771d23cb9a6ff5fb`
- Phase 02：SOURCE_INCOMPLETE
- Runtime：RUNTIME_NOT_VERIFIED
- Implementation Authority／Governance Authority：CLOSED

固定Source、既存承認資料、前回調査報告、採用Providerの公式Source、AWS公式資料を読み取り専用で確認した。Source・Test変更、ファイル作成、コード実行、Terraform操作、実AWS操作、Approval消費、Git書き込みは実施していない。

## 2. Assigned Scope

RC03-S03の条件付き保留理由である以下の6点を対象とした。

1. `primary_alarm_name`の供給契約
2. 実際のAlarm Publisher
3. KMS RootとModuleの整合
4. Binderとの一体的変更
5. M2a非活性状態との整合
6. FixtureとNon-fixtureの差異

Primary SNS、Helix障害通知4経路、KMS Domain、E033／E035／E065／E067／E138および直接関連するEvidenceのみを評価した。Pipes、AMP、DynamoDB、SQSの独立調査、Network設計、他担当の実装評価は対象外とした。

## 3. Reference Documents and Source Access

| ID | 資料 | 取得区分・参照位置 |
|---|---|---|
| D01 | MASTER INSTRUCTION — DOTS v1.2、`Pasted text(5).txt` | 原文取得。§0–8、§11、§15–19 |
| D02 | `AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf` | 独立確認。抽出L187–195、248–265。M2a、既存Writer、O-25、型付きHandoff |
| D03 | `Portfolio_Architecture_Complete_20261212_R5.drawio` | 原文取得。非圧縮XML L114、117のSNS／CloudWatch Alarm表現を独立確認 |
| D04 | `AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip` | 所在確認。許可された直接読み取りでは内容取得不可 |
| D05 | `Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md` | 原文取得。L9、52、86–93、168、284–294、1074、1223–1229、1992–2016、2085、2100付近 |
| D06 | `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_2_20261215_v1_0.md` | 原文部分確認。L305–309、1086–1096、1119以降。D05による継承範囲を適用 |
| D07 | `Portfolio_Batch11B_Internal_KMS_Evidence_Resolution_20261215.md` | 原文取得。L17、27–28。SNSとKMS条件の証明境界 |
| D08 | `Portfolio_Codex_Preimplementation_Confirmed_Fixes_Batch11B_20261214_Internal_Resource_Transport_Readback_Contract.md` | 原文取得。§1–4、L19–21、65、109 |
| D09 | 同日`Internal_Compiler_Binder_Contract.md` | 原文取得。L591–615。Projection、独立Reader、Companion |
| D10 | `dots調査結果(1).md` | 過去Evidence再利用。SA03 L3502–3545、3669以降 |
| D11 | `Pasted text(2).txt` | Round 2実行指示書。L886–1097の既決OD、L1217、1261、2384以降 |
| D12 | `dots調査結果Part2.md` | 過去Evidence再利用。RC03 L3117–3148、3351–3422、3549–3586、Evidence Register |
| D13 | `Pasted text(3).txt` | Round 2統合監査該当原文。L321–341、821–853。条件付き保留理由・共有依存 |

D04内の以下8資料は、独立した原文として今回取得できなかった。

- `Architecture_01_Production_Target(1).pdf`
- `Architecture_02_EKS_Platform_Reference.pdf`
- `Architecture_Design_Notes_JA.md`
- `Relationship_Matrix_Option_A.csv`
- `External_Relationship_Retention.csv`
- `ECR_Relationship_Retention.csv`
- `Option_A_Functional_Flows.pdf`
- `Technology_Selection_Matrix.csv`

9番目のdrawioはD03として取得した。Relationship MatrixのB194／B195／B198に関する記述はD05 L1223–1225から再利用し、CSV原文の独立確認とはしていない。

Batch 11B-3 Codex実行報告、Round 1統合監査の独立全文は今回の取得資料から一意に確認できなかった。固定Commitの実装とD11・D13に収録された評価を使用した。承認済みOD-R01〜09は変更しない。

## 4. Fixed Commit Verification

[固定Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)のGit Commitオブジェクトを取得した。

| 項目 | 確認値 |
|---|---|
| Repository | `takayuki-ishida-engineer/aws-terraform-portfolio` |
| 指定Branch | `claude/preimpl-option-c-20261211` |
| Commit SHA | `53b654884e472e1f8029566f771d23cb9a6ff5fb` |
| Tree SHA | `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6` |
| Parent Commit SHA | `3851c3f6b6ff63f216780f6247ea702ced2748ae` |
| Commit Message | `Implement Batch 11B-3 remaining source contracts` |
| Source取得 | 固定Commit指定。Branch HEAD不使用 |
| Terraform | Module要求`= 1.17.0` |
| AWS Provider | Module要求`= 6.72.0`、Observability Lock `6.72.0` |

D05に指定されたContent SHA-256は`857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。指定値を記録したが、コード実行禁止のため独立再計算していない。Git Blob SHAとは区別する。

## 5. Reused Previous Evidence

| 既存ID | 再利用内容 | 今回の差分 |
|---|---|---|
| SA03-A03 | Primaryと障害用SNS Resource Policyの分離 | CONFIRMED |
| SA03-S03→RC03-S03 | Primary追加IntentとWriter／Binder差分 | REFINED。実供給・Policy採用を分離 |
| RC03-S01 | 六Domain単位で全Statementを比較 | CONFIRMED。ACG-08共有 |
| RC03-S07 | 完全なInventory・独立取得 | CONFIRMED。ACG-08共有 |
| D1-F01 | E033／E035は部分Policyでなく完全な同一Domain Policyを比較 | CONFIRMED |
| D1-01 | CloudWatch Alarm用の厳格な条件付きCMK候補 | CONFIRMED。技術的実効性未証明 |
| X03／X31 | 実効権限・独立Reader | DEFERRED |
| X32 | 認証済みInventoryとNotification Intent供給 | REFINED |
| X34 | KMS要求の実Principal・Condition | DEFERRED |
| R32 | Alarm／SNS／CMK実効関連付け | DEFERRED |
| CR05／CR16、I03-A/B/C、B11B-T02/T03 | Owner・Domain・Publisher・Atomic変更 | REFINED |

Round 2の`SOURCE_READY`という表現は、局所比較処理・型設計の成立を示す範囲で再利用する。D13による条件付き保留を優先し、ACG-09全体の採用済み判定には使用しない。

## 6. Newly Investigated Delta

今回、保留理由に直接関係する以下を追加確認した。

1. KMS Rootの受信Interfaceは現行Source上でE080であり、ObservabilityからのAlarm名を受信するEdgeではない。
2. E033はKMS→Observabilityの`comparison_only`、E035はKMS→Opsの`operations_key_ref`。どちらもAlarm設計をKMSへ返送する契約ではない。
3. `notification_routes`と`notification_key_plan`はProfile v2側の契約であり、Technology Selectionの`bmc_helix`とは別の判定入力である。
4. BinderにはPrimary ARNの期待値生成が存在するが、Terraform KMS WriterにはPrimary Bindingが存在しない。
5. `sns-topic-v1`の`policy`は必須Fieldだが、現在のSNS分岐でPolicy内容そのものを完全比較していない。
6. `GetTopicAttributes`には完全なPublisher一覧を返す属性がない。`publishers`は独立した取得・承認・集約契約を要する。
7. RootのTopic名・Signal名許容範囲と、E065・E067の実際のBinder許容範囲が一致しない。
8. D05の`signal_contracts_v1`登録指示に対し、固定`interfaces/contracts.json`に同一Registryを確認できない。IDの文字列固定と登録契約は別である。
9. 採用ProviderのComposite Suppressor出力型とE067正規化型は異なる。独立した型変換が必要である。

## 7. Evidence Register

以下の固定Sourceは全て対象Commit版。固定URLの共通基点：

[Repository 固定Commit Tree](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)

`R=infra/services/dev/ca-central-1`、`M=infra/modules`、`S=infra/stacks`。各PathのURLは共通基点の`tree`を`blob`に置き換えて指定Pathと行番号を付したもの。Blob列はGit Blob SHA。

| ID | Source Type／Path・位置 | Blob SHA | 証明事項／非証明事項 |
|---|---|---|---|
| K1 | FIXED_SOURCE [R/kms/main.tf.json L10–15,32–41,65–105](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/kms/main.tf.json#L32-L105) | `cb6e17de619abe03761e944402b2dc8cd97122ff` | Root型・M2a・Module引渡し・key-ref。実供給なし |
| K2 | FIXED_SOURCE [M/kms_key/main.tf.json L15–26,51–61,95–168](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/kms_key/main.tf.json#L51-L168) | `f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f` | 4 Intent・Policy合成・Fixture。Primary対応なし |
| O1 | FIXED_SOURCE [R/observability/preimpl-observability.tf L15,417–518](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/observability/preimpl-observability.tf#L417-L518) | `7747d8c39bd5c93e2ec007188f67b6962ce54983` | Design・SNS・Metric／Composite接続。実存在未証明 |
| O2 | FIXED_SOURCE `R/observability/main.tf.json` L40–44、54–145 | `5878446e2ceceb3823f3f0232eb740dcdb421d7f` | Composition・Consumer境界 |
| O3 | FIXED_SOURCE `S/observability/main.tf.json` L15–33、44–48、65 | `8a2f39cc0cc60d720cd9f8def3c4e2c3e67e3f7d` | prepared_configuration伝播・null |
| O4 | FIXED_SOURCE [M/observability_alarms/main.tf.json L15–93](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/observability_alarms/main.tf.json#L15-L93) | `ef5fb20f5cace8746215d86f5200eaeaa897232f` | Alarm名・Action・Suppressor・Fixture。実通知なし |
| O5 | FIXED_SOURCE `R/observability/technology-selection-input.tf` L152–165 | `d57f1ca27f9a14773b4cca05eb15e0aa9265d50a` | HelixのSignal一致・SNS非流入 |
| H1 | FIXED_SOURCE `R/observability/preimpl-event-integration.tf` L8–87 | `4a9241e6d8e2c590a5acc846951e0eea8f6d46aa` | Adapter呼出・alarm_names。実ARN一覧なし |
| H2 | FIXED_SOURCE [M/event_integration_adapter/main.tf L10–24,305–356](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/event_integration_adapter/main.tf#L305-L356) | `4704e7cec8c9a1617d44fe8fba67f743207c2510` | 4障害Alarmの実Resource定義 |
| H3 | FIXED_SOURCE `M/event_integration_adapter/variables.tf` L34–38、167–170、190–219 | `8b510ba669f45f7f576eabf70622d8789b4aac03` | 専用Topic、Helix route、M2a |
| H4 | FIXED_SOURCE `M/event_integration_adapter/outputs.tf` L29–31 | `f4a8f080b8c32603135440b5a892a9443ee84ddf` | Alarm名のみの出力 |
| E1 | FIXED_SOURCE [R/ops-automation/operations-boundary.tf L3–18,103–151,256–280,348–407](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf#L348-L407) | `77bf68ef084fea52bc4e811545128af2f8110164` | Ops Key・events・helix_dispatch、無効Rule |
| E2 | FIXED_SOURCE `R/ops-automation/main.tf.json` L40–44、54–120 | `99861b20a05b8cc271001b3906129a033c4ce630` | Ops Composition・Interface |
| E3 | FIXED_SOURCE `S/ops-automation/main.tf.json` L23–42、65–69、86 | `d26cccaee393d801555504bc87ced6d412cc5daa` | Eventingへのprepared設定 |
| E4 | FIXED_SOURCE [M/eventing/main.tf.json L16–36,75–84,108–128](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/eventing/main.tf.json#L75-L128) | `fcf4538f758d0bb0d416ace176696792168bf37a` | Fault Topic・Policy・Fixture。実効権限未証明 |
| B1 | FIXED_SOURCE [scripts/ci/draft_interface_binding.py L1395–1483,1498–1590,1643–1699](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L1498-L1590) | `48786dbf77ed726cef88a743c07655ed88720d88` | Profile・Inventory・Purpose |
| B2 | 同B1 L2945–2973、2993–3009、3032–3040、3225–3268、3285–3307、3448–3513 | 同B1 | Edge、Snapshot、Document認証 |
| B3 | 同B1 [L3552–3700](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L3552-L3700) | 同B1 | Publisher期待集合、完全Policy候補、unavailable |
| B4 | 同B1 L3736–3818、3868–3999、4010–4099 | 同B1 | E065／067／138・Key Authority停止 |
| B5 | 同B1 L510–520、671–726、4165–4251、4368–4392、4460–4474、4477–4638、5467–5475 | 同B1 | Caller、Handoff境界、共有Policy |
| C1 | FIXED_SOURCE [infra/catalog/interfaces/contracts.json L1566–1589,4360–4405,4427–4458,7301–7333,7653–7685,8159–8169](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L4360-L4405) | `5f38760998952b373f42203e9913be0371cf1a4e` | 現行Schema・Edge・Topic長。提案Registry未確認 |
| C2 | FIXED_SOURCE `infra/catalog/profiles/contracts.json` L3228–3320 | `5114ee4814bd319986ae0600bc93563539e2656f` | Profile v2通知計画。Alarm名Fieldなし |
| C3 | FIXED_SOURCE `infra/catalog/dependencies.json` L663–720、1302–1355、2729–2787 | `5ead0cb4374a5d46083f4a4efb60b4f4bdf69072` | Edge方向、同一Scope、欠落時BLOCK |
| C4 | FIXED_SOURCE `infra/catalog/ownership.json` L26–35、76–85、408–416、518–526、794–802、874–920 | `6699e321f6fa61de519726fad7dc782f547cbba2` | Exclusive Writer候補。実装許可ではない |
| C5 | FIXED_SOURCE `scripts/local-workflow/handoff.py` L1379–1426、1459–1469 | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` | `_dependent_prepare`が既存許可Pathに限定 |
| C6 | FIXED_SOURCE `cicd/promotion/selection_contract.py` L806–846、918 | `1a1a8a9204a18bfd679e033daf893b87057776cb` | `_operation_bundle`の実Caller。Notification Writerではない |
| V1 | FIXED_SOURCE `R/observability/.terraform.lock.hcl` L4–6 | `8ec623b3780c4dda5764511fa1d06aea96eba3c2` | 採用AWS Provider 6.72.0 |

公式Evidence：

| ID | Source Type／Version・参照位置 | 証明事項／限界 |
|---|---|---|
| F01 | AWS公式 [SNS Key Management](https://docs.aws.amazon.com/sns/latest/dg/sns-key-management.html)、latest、Publisher permissions／AWS service event sources | CloudWatch Principal、CMK、暗号操作、条件推奨。個別KMS要求の実伝播は未証明 |
| F02 | AWS公式 [CloudWatch Alarm Notifications](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Notify_Users_Alarm_Changes.html)、latest、Confused deputy prevention | SNSへのAlarm SourceArn、SourceAccount。CMK側には転用不可 |
| F03 | AWS公式 [SNS Topic Encryption](https://docs.aws.amazon.com/sns/latest/dg/sns-enable-encryption-for-topic.html)、latest、Additional information | SNSサービス主体とTopic Encryption Contextの別例。対象経路への追加根拠ではない |
| F04 | AWS公式 [KMS Key Policy](https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-overview.html)、latest、Resource | Key Policyの`*`が当該Keyを指すこと |
| F05 | AWS公式 [ARN Condition](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html)、[複数条件](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-logic-multiple-context-keys-or-values.html) | ArnEqualsもWildcardを解釈し得ること、異なる条件はAND、同一Keyの通常複数値はOR |
| F06 | AWS公式 [GetTopicAttributes](https://docs.aws.amazon.com/sns/latest/api/API_GetTopicAttributes.html)、[ListSubscriptionsByTopic](https://docs.aws.amazon.com/sns/latest/api/API_ListSubscriptionsByTopic.html) | Topic・Key ID・Policy・Subscriptionの取得可能範囲。完全なPublisher一覧なし |
| F07 | AWS公式 [DescribeAlarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DescribeAlarms.html)、[CompositeAlarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_CompositeAlarm.html)、[MetricAlarm](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_MetricAlarm.html) | Alarm種別・Action・Suppressor・Reader可視性。実実行未確認 |
| F08 | AWS公式 [GetKeyPolicy](https://docs.aws.amazon.com/kms/latest/APIReference/API_GetKeyPolicy.html)、[GenerateDataKey記録](https://docs.aws.amazon.com/kms/latest/developerguide/ct-generatedatakey.html)、[Decrypt記録](https://docs.aws.amazon.com/kms/latest/developerguide/ct-decrypt.html) | Policy／観測データの取得契約。全IAM条件値が必ず記録される証明ではない |
| F09 | HashiCorp公式 [Composite Alarm v6.72.0](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/cloudwatch/composite_alarm.go#L46-L80)、[Metric Alarm v6.72.0](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/cloudwatch/metric_alarm.go#L60-L72) | ActionsEnabled既定true、Suppressorは最大1要素のList、ActionはSet |
| F10 | HashiCorp公式 [SNS Topic v6.72.0](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sns/topic.go#L118-L124)、[SNS Policy](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sns/topic_policy.go#L60-L70)、[KMS Key](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/kms/key.go#L755-L775) | KMS属性・Policy正規化。Terraform表示と独立実効観測は別 |
| F11 | HashiCorp公式 [Terraform型制約](https://developer.hashicorp.com/terraform/language/expressions/type-constraints)、[Terraform v1.17.0 named_values.go](https://github.com/hashicorp/terraform/blob/v1.17.0/internal/configs/named_values.go#L300-L322) | optional属性・null・余剰属性破棄、採用版の型処理入口 |

主要関連IDはRC03-S03／ACG-09、共有KMS部分はRC03-S01・S07／ACG-08、外部契約はX03・X31・X32・X34、実効確認はR32。

## 8. Technical Findings

### 8.1 ACG-09 Closure Matrix

| 判定対象 | 判定 | 成立範囲・残存条件 |
|---|---|---|
| 比較処理だけの確定 | SOURCE_READY | 既存認証済み入力から期待Identityを再導出し、不一致・余剰・欠落を拒否。成功権限は付与しない |
| Producer契約の確定 | SOURCE_READY／PRODUCER_CONTRACT | 意味上の正式ProducerはObservabilityの承認済みSignal Design。設計値の型と導出は確定可能 |
| Producerの実供給 | EXTERNAL_CONTRACT_REQUIRED | KMS Root向けの独立認証済み入力供給経路は未成立 |
| Consumer契約の確定 | SOURCE_READY／CONSUMER_CONTRACT | `primary_alarm_name`の最小拡張、型、null、適用条件、拒否条件のみ |
| 非活性接続 | SOURCE_READY／NON_ACTIVATED_BINDING | KMS Root→Module既存引渡しと比較用期待値に限定。Root間実供給は含まない |
| Policy変更の確定 | EXTERNAL_CONTRACT_REQUIRED | D1-01の厳格候補は存在するがX31／X32／X34未解消。現時点の実装採用不可 |
| 実Publisher確認 | RUNTIME_EVIDENCE_REQUIRED | Primary Compositeと障害用4 Metricの実名、ARN、Action、Topic、実権限の確認が必要 |
| Runtime Evidence | RUNTIME_EVIDENCE_REQUIRED | CloudWatch→SNS→KMSの実要求経路、条件、実効認可が必要 |

表は判定ビューであり、§14の分類件数へ加算しない。

### 8.2 Publisherの選択とIdentity

記号：

- `A`：承認済み12桁Account ID。具体値未取得。
- `R`：現行DEVでは`ca-central-1`。
- `P`：`project + "-" + environment`。現行DEVは`project-dev`。
- `N`：承認済み`observability_signal_design.name`。
- `T`：承認済み`telemetry_sources.alarm_topic_design.topic_name`。
- `Kops`：同一Scopeの実`keys.ops.key_arn`。
- `S`：認証済みProfileの`notification_routes`が`sns`を含む。
- `E`：`operations_design.events != null`。
- `H`：Helix選択、専用Adapter、必要な既存依存、dispatch、EventBridge経路が整合する。

| Identity | Primary | Helix障害 |
|---|---|---|
| Purpose | `obs.alarm-topic` | `ops.notification-topic` |
| Resource Owner | observability | ops-automation／eventing |
| Alarm Owner | observability O2 | observabilityの専用Adapter |
| Domain | ops | ops |
| Topic ARN | `arn:aws:sns:R:A:T` | `arn:aws:sns:R:A:P-eventbus-ops` |
| Key | Kops | Kops |
| Alarm ARN | `arn:aws:cloudwatch:R:A:alarm:N-composite` | `arn:aws:cloudwatch:R:A:alarm:P-alarm-helix-{dlq,backlog,errors,permanent}` |
| Principal | `cloudwatch.amazonaws.com` | 同左 |
| SNS Action | `sns:Publish` | 同左 |
| SNS Condition | 正確なComposite ARN、A | 正確な4 Alarm ARN、A |
| Evidence | E033、E065、E067、独立Observation | E035、E138、Adapter出力、独立Observation |

`Kops`は実Key ARNにより照合する。Alias名、Topic名、Hashのみで代用しない。

### 8.3 4つの障害通知経路

H2 L305–356の実定義：

| Key | Metric | 統計 | 閾値 | Dimension |
|---|---|---|---:|---|
| dlq | AWS/SQS `ApproximateNumberOfMessagesVisible` | Maximum | 0 | DLQ QueueName |
| backlog | AWS/SQS `ApproximateAgeOfOldestMessage` | Maximum | 900 | Events QueueName |
| errors | AWS/Lambda `Errors` | Sum | 0 | Forwarder FunctionName |
| permanent | `P/event-integration/helix`の`PermanentFailure` | Sum | 0 | 空 |

4件ともPeriod 300、EvaluationPeriods 1、`GreaterThanThreshold`、`notBreaching`。ALARMおよびOKは同じ障害用Topic。

`actions_enabled`の明示設定がなく、F09のProvider既定値はtrue。Primaryのfalseとは異なる。M2aにより現時点で実リソース生成が許可されないことと、生成後の属性は別である。この差を隠す変更や暗黙の有効化を認めない。

### 8.4 選択別のPublisher集合

| S | E | H | Primary Topic | Fault Topic | KopsのAlarm候補数 |
|---|---|---|---|---|---:|
| false | false | false | なし | なし | 0 |
| true | false | false | Composite 1 | なし | 1 |
| false | true | false | なし | 存在、許可Publisherなし | 0 |
| true | true | false | Composite 1 | 存在、許可Publisherなし | 1 |
| false | true | true | なし | 障害4 | 4 |
| true | true | true | Composite 1 | 障害4 | 5 |

H=trueかつE=falseは不成立。上表はAlarm追加権限に関する条件表であり、E067のCompanion等を含む全体実行可能性を示す表ではない。

HなしでもE=trueなら`ops.notification-topic`はResource Inventoryに存在する。一方、Alarm暗号化Statementのための追加Bindingとして同Purposeを採用できるのはH成立時だけである。

### 8.5 SNS／KMS Responsibility Matrix

| 対象 | 責任 | 確定範囲 |
|---|---|---|
| Metric Alarm | 評価元 | Primaryへの直接SNS通知を追加しない |
| Composite Alarm | Primary Publisher | N-compositeのみ。ALARM／OK選択、Insufficientなし、Actions無効 |
| 障害Metric Alarm | Fault Publisher | H時の4件。Primaryと混在させない |
| SNS Topic | SSE設定 | 正確なKopsを`kms_master_key_id`に関連付け |
| SNS Topic Policy | Publish制御 | 対象Topic、CloudWatch Principal、SourceAccount、正確なAlarm SourceArn、既存Transport Deny |
| KMS Key Policy | 暗号操作の認可 | D1-01の厳格候補。SNSのPolicyから実Condition伝播を推論しない |
| 独立Reader | Authority・構成・世代・実効経路の証明 | X31／X32／X34。Writer自己申告不可 |
| Binder | 比較・拒否 | 実Principalの付与、実Root変数供給、Activation権限なし |

F01ではCloudWatchとCloudWatch Eventsを別主体として扱う。EventBridgeから暗号化SNSへ直接Publishする際のCondition制約を、CloudWatch Alarmに機械的に適用しない。

F03にはSNSサービス主体とTopic Encryption Contextを使用する一般例がある。しかしD1-01のCloudWatch Publisher契約と別の例であり、当該Portfolioの実呼出経路が必要とする追加権限を証明するものではない。追加Principal・Action・Condition変更は提案しない。

## 9. Architecture and Policy Consistency

STG／PRODを目標Architectureとし、DEVはその縮小構成として扱う。

- 1つの図面アイコンからSNS Topic数、Alarm数、CMK数を決定しない。
- Primaryと障害通知はOwner・Publisher・選択条件が異なる。共通CMKを使用してもTopicを統合しない。
- SNSとEventBridgeはProfile上の独立選択が可能。Helix選択時はEventBridge経路を必要とするがPrimary SNS選択を必須化しない。
- 共通Moduleの将来契約はScopeと環境別Prefixに基づける。固定Sourceで明示された現行DEV制約を今回変更する根拠にはしない。
- STG／PRODで許可するSignal数、Region、実Account、監視Metricは原文確認なしに補完しない。
- 26-root、6 KMS Domain、既存Resource Address、State、M2a、Q3、Kustomize=false、既存Writer、Approval境界を維持する。

D02の「Gate保持」と「Gate背後の実装欠落解消」は両立する。意図的nullを解除することは欠落解消の条件ではない。

## 10. Exact Source Contract

### 10.1 Primary Producer

正式な設計値の所在はO1の`var.observability_signal_design.name`である。

`N`はMetric Alarmの基底名であり、Composite名でもTopic名でもない。Composite名はO4で`N + "-composite"`として生成する。`signal_id`は`cloudwatch.composite.primary`。

`primary_alarm_name`という既存Terraform Field、正式なRoot間出力、KMS向けの承認済み供給Edgeは、今回確認した固定契約には存在しない。

したがって以下を分離する。

- 意味上のProducer：Observability Rootの承認済みSignal Design。
- 比較用Producer：認証済みInventoryのObservability Projection。
- 実供給Producer：未確定。既存独立取得・承認経路でX32を解消する必要がある。

### 10.2 Required Field and Type Register

| 層 | Field | 型・条件 |
|---|---|---|
| Observability | `observability_signal_design` | object、default null、M2a必須null |
| 同上 | `name,namespace,metric_name,suppressor_arn` | string、選択時非null |
| 同上 | `dimensions` | map(string)、最大30、既存制約維持 |
| 同上 | `threshold` | Terraform number。固定Binderは厳格intのみ |
| Telemetry | `telemetry_sources` | object、default null、M2a必須null |
| 同上 | `platform` | optional(string) |
| 同上 | `serverless` | optional(list(string))、存在時2件 |
| 同上 | `notification_routes` | list(string)、昇順一意、`sns`／`eventbridge`のみ |
| 同上 | `alarm_topic_design` | optional(object({topic_name=string,ops_key_arn=string}))、S時のみ非null |
| Profile v2 | `notification_key_plan` | `notification_routes,key_consumers`の閉じたobject |
| Inventory | `alarm_topic_design` | `topic_name,signal_id,configuration_sha256`。Terraformの同名入力とは異なるProjection |
| Inventory | `observability_signal_design` | 上記Signal設計6 Field＋`configuration_sha256` |
| KMS | `notification_key_policy_design` | 既存object、default null、M2a必須null |
| 同上 | `schema_version` | number、1 |
| 同上 | `scope` | project、environment、partition、account_id、regionの5 string |
| 同上 | `selection_payload_sha256,profile_binding_sha256,inventory_sha256` | string、各64桁小文字hex。独立した正本との一致が必要 |
| 同上 | `bindings` | map(object)、PurposeをKey |
| Binding | `domain,resource_type,resource_arn,source_owner,configuration_sha256` | 各string、非null |
| Binding | `principal_arns` | set(string)、本件は空集合 |
| Binding | `primary_alarm_name` | **追加候補**`optional(string)`、既定null。Primary Bindingだけ非null必須 |

`primary_alarm_name`は現行Fieldではない。新しい任意Alarm ARN一覧、Principal一覧、自由入力の追加Statementは不要。

### 10.3 最小型拡張のAcceptance

K1とK2の双方で`notification_key_policy_design.bindings`の同一型を保つことを条件とする。

1. S時だけ`obs.alarm-topic`を正確に1件要求。
2. 非S時は同Binding禁止。Signal自体はEventBridge経路のため存在し得る。
3. `domain=ops`、`resource_type=sns-topic`、`source_owner=observability`、`principal_arns`空集合。
4. `resource_arn`は独立して承認されたTから構築した期待Topic ARNと一致。
5. `primary_alarm_name=N`。Topic名・Composite名・任意ARNからの逆推定禁止。
6. 他Bindingでは同属性の非null値を拒否。
7. Primary Topicと`P-eventbus-ops`の同名禁止。Metric、Composite、Suppressor、障害4 AlarmのIdentity衝突を拒否。
8. Primaryの`configuration_sha256`は当該Topic構成の認証済みDigest。Signal構成Digestは別にInventoryおよびE067と照合。
9. `inventory_sha256`は完全なInventoryのCanonical Digest。Root別`source_inventory_sha256=digest(row)`とは区別する。
10. Terraformへの型変換前に未知Field、不正型、重複、未選択値を拒否する。F11による余剰属性破棄を検証成功としない。

既存4 IntentのうちBus／Archiveの対、Helix LogsとFaultの関連は維持する。Writer用Intent集合を全Resource Inventoryと同一視しない。対象Intentなしの場合はnull。現行M2aでは選択の有無にかかわらず実Terraform入力はnullである。

### 10.4 新規確認した長さ・型の差異

**Topic名**

O1 L463は`P-`以降を`[A-Za-z0-9_-]{1,220}`とする。一方C1 L4388–4398のE065はTopic名全体が`[A-Za-z0-9_-]{1,80}`である。

両者の共通許容範囲は、既存Prefix、許可文字に加え、**Topic名全体80文字以下**。Round 2のSuffix 220文字という条件だけでは不十分。

**Signal名**

O1 L429は同様のSuffix制約を持つ。B2 `_source_limits`はPayload文字列に最大255文字を課す。E067で出力されるComposite ARN全体が255文字以下でなければならない。

固定`aws`・`ca-central-1`・12桁AccountではAlarm ARN Prefixが51文字、`-composite`が10文字なので、N全体は最大194文字。これは当該Binderの現行許容上限であり、AWS一般のAlarm名上限ではない。

**Threshold**

O1はnumber、B1 L1546は厳格なint、B1 L316–329は浮動小数トークンを拒否する。現行比較で安全に一致するのは整数値として表現された閾値だけである。小数閾値の切捨て、丸め、無断型拡張は禁止。

**Suppressor**

O4 L88の`actions_suppressor`はF09により最大1要素のList。E067 L3782–3783はARN文字列、WaitとExtensionの独立整数を要求する。承認済み単一要素の`alarm`、`wait_period`、`extension_period`から対応付け、独立Suppressorの`owner_receipt_sha256`も必要。Terraform出力をそのままE067 detailsとみなしてはならない。

### 10.5 Policy候補の境界

D1-01で承認された候補と固定B3の期待値は以下。

- Sid：`B11BNotificationAlarmTopicCrypto`
- Effect：Allow
- Service Principal：`cloudwatch.amazonaws.com`
- Action：`kms:Decrypt`、`kms:GenerateDataKey*`
- Resource：当該ops CMK自身のKey Policy内`*`
- StringEquals `aws:SourceAccount`：A
- ArnEquals `aws:SourceArn`：選択済みAlarm ARNの昇順一意集合

0件ならSidなし、非空なら1件のみ。重複を排除する前に不正なIdentity衝突を拒否する。

これは**既存承認候補の比較契約**であり、今回のPolicy拡張承認ではない。F05によりArnEqualsでもWildcardを解釈し得るため、値自体の`*`・`?`等を許容しない。

固定K2のWriterはFault Bindingから4件だけを生成する。Primary非選択時の既存機能を保ったまま、Primary選択時のPolicy変更はX31／X32／X34解消前には採用しない。

## 11. Producer / Consumer / Caller Mapping

### 11.1 Primary Alarm実Caller

| 順序 | Source | 契約 |
|---|---|---|
| 1 | O1 L417–469 | Signal DesignとTelemetry。承認済みN・T・Kops |
| 2 | O1 L471–486 | `aws_sns_topic.primary["candidate"]`と`local.alarm_destination` |
| 3 | O1 L475–478 | `local.prepared_signal`に選択時のみ単一のTopic ARN |
| 4 | O2 L40–44 | `module.composition.prepared_configuration` |
| 5 | O3 L44–48 | `module.observability_alarms.prepared_configuration` |
| 6 | O4 L39–76 | Metric N、Composite N-composite。両方`actions_enabled=false` |
| 7 | O4 L87–93→O1 L478 | Resource属性から`signal_configuration_candidate` |
| 8 | O1 L488–497 | Primary Topic Policyが実Composite ARNを参照 |
| 9 | O1 L499–518 | E065用Telemetry、E067用Signal Projection |
| 10 | B4 | 設計・出力・独立details・Companion整合性比較 |

Primary MetricはPeriod 60、EvaluationPeriods 3、GreaterThanThreshold、Sum、missing。Composite Ruleは`ALARM(実Metric ARN)`。Suppressorは別AlarmでWait／Extension各60。SNS選択時のみALARMとOKに同一Topic、Insufficientは空。

### 11.2 Helix障害用実Caller

E1 `operations_key_ref.keys.ops.key_arn`→`local.operations_key`→`operations_prepared.eventing`→E2／E3→E4 `aws_sns_topic.this["candidate"]`。

E4のSNS Policy条件は`prepared_configuration.helix`で決まる。元のProducerはE1 L272の`var.helix_dispatch != null`。単なる`optional.bmc_helix=true`ではない。

H1の`event_integration_adapter["helix"]`からH2へ`alarm_topic_arn`を渡し、H2の4 Metric Alarmが同一Fault Topicを参照する。

H3の`helix_route.alarm_arns`はPrimary Composite 1件を対象とするEventBridge経路であり、障害通知4件とは別。O5はHelixへのSNS直接流入を拒否し、正しいCompositeと異なるFault Topicを要求する。E1の転送Ruleは`DISABLED`。

### 11.3 KMSとInterfaceの方向

| Edge | Producer→Consumer | 契約 |
|---|---|---|
| E033 | kms:base→observability:base | key-ref v1、`comparison_only` |
| E035 | kms:base→ops-automation:base | key-ref v1、`operations_key_ref` |
| E065 | observability:base→observability:signals | telemetry-ref-v2、`comparison_only` |
| E067 | observability:signals→ops-automation:dispatch | signal-ref v1、`comparison_only` |
| E138 | ops-automation:base→observability:base | operations-helix-transport-ref、`comparison_only` |
| E136／E137 | 選択されたログOwner→Observability | E065の非空ログ集合 |
| E066／E139／E140 | 既存Operations・Adapter・Egress | H時等の既存Companion |

K1 `notification_key_policy_design`→K2同名入力→`local.notification_intent`→`local.notification_statements.ops`→`aws_kms_key.domain["ops"].policy`→`key_ref`→E033／E035。

KMSから下流へのKey供給は存在するが、**NをKMSに供給する逆方向のEdgeはない**。E067の実出力をKMS Key作成前の入力に戻すと、既存Producer順序との循環を生じ得る。新規Edge、新規Authority、暗黙のremote-state参照では解決しない。

実接続には実リソース生成より前に承認済み設計意図を独立取得し、生成後の実Alarm・Topic・CMK観測を別途比較する境界が必要。既存ProfileをそのままKMS用tfvarsへ自動変換する権限は存在しない。

### 11.4 Binder実Caller

- `bind_selection_profile`→`_notification_inventory`→`_dispositions`
- `bind_edge`／`bind_root`→`_dependent_source_edge`→`_source_leaf`
- `_source_leaf`→`_notification_documents`→`_notification_keys`
- E065／067／138等は`_notification_source_input`
- 全必須Leaf成立後に`_source_records`→`_source_consistency`
- `bind_handoff_bundle`→`_bind_bundle`→`bind_root`→`_bundle_projection`
- C5 `_dependent_prepare`とC6 `_operation_bundle`が既存Bundle Caller

B5の`HANDOFF_PATHS`にはE035が存在するが、E033／065／067をKMS Rootへ投影するPathはない。C5は対象外Edgeを材料化対象から除いている。これを維持する。

### 11.5 Evidence参照と比較

B1／B2／B4に基づく現行の最小契約：

- Profile v2、Inventory v1。
- `notification_inventory_bytes`、`notification_inventory_raw_sha256`。RawとCanonicalを区別する。
- Inventoryは`schema_version,scope,selection_payload_sha256,consumer_commit,consumer_tree,notification_routes,roots`。
- 各Rootは`root_id,source_commit,source_tree,configuration_projection,configuration_projection_sha256,resource_purposes,producer_state_identity`。
- E033／E035の追加Rawは`key_consumer_readback_bytes`と`key_consumer_readback_raw_sha256`。
- 既存必須`consumer_input_bytes`、`consumer_input_raw_sha256`、`source_readback_bytes`、`source_readback_raw_sha256`を保持する。
- `producer_generation_sha256`は当該ProducerのCommit、Tree、State Identity、Payload Digestから導出。
- Bindingは`resource_arn,key_domain,key_arn,resource_document,policy_document,key_metadata_document,permission_document,grants_document`。
- Documentの参照は`kind,raw_sha256,evidence_ref,document`。Owner、Scope、Commit、Tree、State、観測時点、有効期限、Evidence CatalogのDigestまで一致。
- `sns-topic-v1`は`topic_arn,kms_key_arn,policy,subscriptions,publishers`。
- `kms-policy-v1`は`key_arn,base_policy,expected_policy,actual_policy,statement_digests`。

E033／035のSnapshotはB2 L3243–3248の狭いNamed Projectionを使用する。K1が出す`authority`や外側の`consumed`を含むRoot出力全体は、そのままSnapshotとして有効ではない。D05 L1994も狭い投影のみを要求する。正規化前の原文と投影の独立対応が必要である。

E065の`configuration_sha256`は現状Evidence Catalog内のHash一致を確認するが、Topic構成との同一性をHashの存在だけで証明できない。E067ではSignal構成Hashとの一致を要求する。E065の構成HashとTopic構成Hashを同一値と仮定せず、正式な対象構成の定義と照合する。

E065だけではPrimary Publisherの実動作を証明できない。E067が比較対象にならない選択でも、KMS Policy採用には対象AlarmとTopicの独立関連付けが必要である。

## 12. Shared Source and Ownership

| 対象 | 既存Writer／区分 | ACG-09の境界 |
|---|---|---|
| K1／K2 | PR-S、S1、EXCLUSIVE | 型・null・Intent・Statement。別Writer禁止 |
| B1–B5 | CI-INT、EXCLUSIVE | Inventory、比較、拒否、共有Evidence |
| C1 | INT、EXCLUSIVE | Registry承認・既存Interface維持。自動変更不可 |
| O1／O2 | PR-O、O1／O2 | 正式Producer。既存SNS Policy Writer維持 |
| O4 | PR-O、O2 | Metric／Composite Resource Writer |
| E1／E2 | PR-O、O4と既存関連FU | Ops Design・Key受領 |
| E4 | PR-O、O7 | Fault Topic・Resource Policy |
| H1–H4 | 既存Adapter経路 | Alarm実Caller参照のみ。Rootの所有権からModule編集許可を推定しない |

Ownership Catalogは候補所有境界であり、今回の書き込み許可ではない。

## 13. Dependency and Conflict Register

### ACG-08 Shared Source Conflict Register

| Conflict ID | Related Task／Source | Shared Interface／競合 | Required Main Astra Decision |
|---|---|---|---|
| R3-03-C01 | R3-06、ACG-08 RC03-S01／B3・K2 | ops CMK全体の唯一の追加Statement集合。ACG-08の比較変更とACG-09のAlarm候補が重複 | Domain集約の単一責任を指定。Alarm Sid二重生成禁止 |
| R3-03-C02 | R3-06、ACG-08 RC03-S07／B1・B2 | InventoryのResource PurposeとWriter Bindingは異なる。E=true、H=falseでFault Topicは存在する | Resource一覧と権限追加集合を分離したまま共有 |
| R3-03-C03 | R3-06、ACG-08／B3・B4・B5 | SNS Policy比較の欠落、`unavailable`と後段Consistency停止 | 比較強化を先行させてもKey Authority不足を解除しない |
| R3-03-C04 | R3-06、I08／C1・B2・O1 | D05の`signal_contracts_v1`登録指示と固定Sourceの差異 | 後述R3-03-001の扱い、既存変更許可範囲、INT Writerを判断 |
| R3-03-C05 | R3-06、I08／K1・K2・B5・C5 | KMS向けAlarm Intent供給Pathがない。E035逆用・汎用Handoff追加は不適合 | X32の既存承認基盤上の正式取得契約を判断 |
| R3-03-C06 | R3-01・R3-06／O1・C1・B1・B4 | Topic名80文字、Composite ARN255文字、整数ThresholdとRoot型の差異 | 共通許容範囲での拒否を採用するか、正式なSchema再評価を別途行うか判断 |

C01–C06は競合管理用参照であり、Source候補の追加件数ではない。

## 14. Classification Ledger

RC03-S03を以下の独立Acceptance単位に分解した。展開前は既存Source候補1件。展開後は既存候補関連15明細と、新規ローカル候補1明細の計16明細。既存の38候補・13 ACG総数には加算していない。

| 明細ID | 既存ID／対応 | 主要分類 | 追加属性／差分 |
|---|---|---|---|
| A01 | SA03-A03／RC03-S03 | ALREADY_SATISFIED | Primaryの専用Topic・Composite分離／CONFIRMED |
| A02 | SA03-A03／RC03-S03 | ALREADY_SATISFIED | 障害4 AlarmとFault TopicのSource分離／CONFIRMED |
| A03 | RC03-S03／M2a | ALREADY_SATISFIED | 既存null、Fixture隔離、Activation Guard／CONFIRMED |
| S01 | RC03-S03／CR05 | SOURCE_READY | LOCAL_LOGIC：Publisher・Topic・Domain期待集合／REFINED |
| S02 | RC03-S03／CR16 | SOURCE_READY | REJECTION_ONLY：Policy、Scope、長さ、衝突、余剰・欠落比較／REFINED |
| S03 | RC03-S03／X32 | SOURCE_READY | PRODUCER_CONTRACT：NとTの承認済みProjectionからの導出規則／REFINED |
| S04 | RC03-S03 | SOURCE_READY | CONSUMER_CONTRACT：`optional(string)`と適用条件／REFINED |
| S05 | RC03-S03 | SOURCE_READY | NON_ACTIVATED_BINDING：既存KMS Root→Module型整合、M2a保持／REFINED |
| S06 | RC03-S03／I02-A | SOURCE_READY | CONDITIONAL_SOURCE_SCOPE：E067 Suppressor等の型対応・現行共通許容範囲／NEW |
| R3-03-001 | I02-A／D05 L1225 | OWNER_DECISION_REQUIRED | `signal_contracts_v1`登録差異を独立候補にするか既存契約へ含めるか／NEW |
| X31 | X03／X31 | EXTERNAL_CONTRACT_REQUIRED | 独立Reader・CMK Base・実効権限／DEFERRED |
| X32 | X03／X32 | EXTERNAL_CONTRACT_REQUIRED | KMS向け実供給・Raw入力・完全な実Inventory／REFINED |
| X34 | X03／X34 | EXTERNAL_CONTRACT_REQUIRED | 実Publisher別KMS要求条件とPolicy採用根拠／DEFERRED |
| ENV01 | X31／R32 | ENVIRONMENT_CHECK_REQUIRED | 既存Readerの対象Alarm種別・全ページ・同一世代の観測可否／REFINED |
| R32 | R32 | RUNTIME_EVIDENCE_REQUIRED | Primaryと障害4経路の独立した実効証明／DEFERRED |
| U01 | D04／Architecture | UNVERIFIED | ZIP内原文と独立したArchitecture詳細／BLOCKED |

| 分類 | 件数 |
|---|---:|
| ALREADY_SATISFIED | 3 |
| SOURCE_READY | 6 |
| OWNER_DECISION_REQUIRED | 1 |
| EXTERNAL_CONTRACT_REQUIRED | 3 |
| ENVIRONMENT_CHECK_REQUIRED | 1 |
| RUNTIME_EVIDENCE_REQUIRED | 1 |
| UNVERIFIED | 1 |
| 合計 | 16 |

`ATOMIC_GROUP_READY`は0件。SOURCE_READY 6件はRC03-S03の内部Acceptanceであり、6つの新規正式Source候補を意味しない。

## 15. Implementation-ready Scope

以下は技術的に契約を記述可能な範囲であり、実装権限の付与ではない。

### 15.1 独立した比較・拒否処理

- B1で認証済みProfile、Selection、InventoryからS・E・Hを導出。
- SとTopic Designの存在一致、N、T、Signal ID、Scope、必要な構成Hashを確認。
- Topic名全体80文字以下、Composite ARN全体255文字以下、現行厳格整数Threshold等の共通許容範囲を比較。
- H成立前提が不整合なら障害Publisherの部分許可を行わず拒否。
- B3のPurpose別期待Publisher、SNS Topic、CMK、Resource Policy、Subscriptionの不一致を拒否。
- 空集合、Primaryのみ、障害のみ、両方の許可集合を再導出し、余剰・重複・欠落を拒否。
- B3の`unavailable`、B4の`notification-effective-key-authority-required`を維持。
- E033／E035の共有Policy、Key、Grantの世代比較をACG-08の単一契約に従わせる。

この範囲ではKMS Policy Writerを変更せず、未知の実Publisherを仮定する必要もない。

### 15.2 条件付きの非活性契約

K1・K2の同一型拡張と既存引渡し、Primary限定の非null条件、非Primaryへの余剰値拒否は設計可能。

ただし次の境界を要求する。

- 実Terraform入力はnullのまま。
- 現行FixtureとNon-fixtureを混合しない。
- 既存KMS Resource Policyに新しいAllowを反映しない。
- 供給の真正性がないBindingから成功判定を作らない。
- 比較のみの実装と、将来のWriter変更に必要な入力契約を区別する。
- KMS側で`resource_arn`を自己参照して期待値を生成する検証を採用しない。

独立供給未成立のまま`primary_alarm_name`を受け取る型だけを追加しても、Producer-to-Consumerの完成とは認定できない。

## 16. Deferred / External / Environment / Runtime Scope

### 16.1 Fixture／Non-fixture Difference

| 層 | Fixture | Non-fixture | 判定 |
|---|---|---|---|
| KMS Root K1 | configuration含めM2a null | 同じくnull | 意図的Gate |
| KMS Module K2 | configuration非null時はゼロAccount、六Domain CMK等 | notification design側は非ゼロAccount・CMKを要求 | 現行同時成立不可。意図的隔離を保持 |
| Alarm Module O4 | ゼロAccount、action_arns空、既存Fixture条件 | prepared_configurationは非ゼロAccountだがnull Gate | 意図的Gate。Fixtureを実証明に使わない |
| Eventing E4 | 固定合成設定、専用Fixture | prepared構成・非ゼロAccount、M2a | 意図的Gate |
| Binder B1 | ゼロ・既存禁止Account等を拒否 | 承認済み実Scope・Evidenceを必要とする | 意図的な証明境界 |
| KMS Primary Intent | 定義なし | 定義なし | **GateではなくSource欠落** |
| KMS向け認証済みProducer | 正式経路なし | 正式経路なし | **供給契約不足** |

K2 L20とL60は、同一ScopeでNon-fixture通知設定と既存configurationを同時に成立させない。M2aだけを外しても実効接続は完成しない。逆に、両者を同じFixture Accountに揃える変更は安全境界を破壊するため不可。

### 16.2 X31：独立ReaderとBaseline

取得元：AWS Resource／KMS／IAM Security Ownerが承認した既存独立Reader。

必要な契約：

- Reader、Approver、Writerの独立性と対象Scope。
- 6 Domainの既存Base Policy、Deny、Storage、共有Grant、Key世代。
- 実効権限、組織・Boundary・Session・Endpoint等の制約。
- 原文Digest、Canonical Digest、有効期限、失効・完全性確認。
- SNSサービス主体に別途必要な構成が存在するかを含む、既存実効Policyの個別確認。

これを解消するために新しいAuthorityや広い許可を追加してはならない。

### 16.3 X32：正式なProducerと供給契約

取得元：Observability Owner、Ops Owner、KMS Owner、既存承認基盤Owner。

必要な正式契約：

1. 承認済みN・T・Signal ID・構成Hashの原文と有効世代。
2. 認証済みProfile v2、完全Inventory、Root別State Identityの対応。
3. 同じ設計意図から、観測前のKMS用最小Bindingを誰が、どの承認境界で供給するか。
4. Terraform型変換前のRaw入力と独立期待Projectionの一致確認方法。
5. Writer用BindingとE033／E035のResource証明を別の構造として結合する方法。
6. 未供給・未選択・失効・異なる世代・未知Fieldの拒否。
7. 実出力生成後のAlarm／Topic／Keyの照合。事前に実ARNを捏造しないこと。

既存E033／E035、`HANDOFF_PATHS`、`comparison_only`からこのAuthorityを推定しない。

### 16.4 X34：PublisherごとのKMS Condition

取得元：AWS Security／KMS Ownerと独立監査Reader。対象はPrimary Compositeと4つの障害Metric Alarm。

必要な証明：

- 実際のCloudWatch Publisherと対象Topic。
- 対象CMK、暗号操作、実際の呼出主体。
- `aws:SourceArn`に到達する値、`aws:SourceAccount`の利用可否と値。
- 使用されたEncryption Context、適用Policy世代、適用された独立認可経路。
- 同一Topic／Key／Account／Regionとの相関。
- 既存Base Policyや別のAllowが成功原因ではないこと。
- 不足する要求情報が取得できない場合の、承認済み代替証明契約。

AWS公式資料の一般例、SNS側の条件付きAllow、単一の成功イベントのみでは、KMS条件の実効性を確定しない。F01によりSNSはデータキーを再利用するため、通知1件ごとに必ず1組のKMSイベントが発生するという取得前提も置けない。

### 16.5 ENV01／R32

既存Readerが、Compositeを明示的に含むCloudWatch Alarmの完全な参照、Topic Policy、全Subscriptionページ、Key Policy、必要な監査情報を取得できるかは未確認。

F07では`DescribeAlarms`のAlarm種別省略時はMetricのみであり、Compositeの参照にはサービス固有の可視性条件がある。現行Readerの不足を新しい権限付与の根拠にしない。

`GetTopicAttributes`の`KmsMasterKeyId`はKey ID等の表現を取り得るため、独立して実Key ARNへ正規化し、Kopsと一致させる。`publishers`はAPIの直接属性ではなく、Alarm設定、Topic Policy、既存権限・許可された実経路の独立した完全性確認を必要とする。

現行PrimaryはActions無効であるため、Source上の設定が存在しても実配信成功を認定できない。実通知試験・有効化は今回の対象外。

## 17. Owner Decisions Required

既存OD-R01〜OD-R09の再審議は不要。

今回新たにMain Astraの扱い判断を必要とするローカル候補は次の1件。

**R3-03-001：Primary Signal Registryの契約差異**

D05 L1225が指定する`signal_contracts_v1`の閉じた登録と、固定C1の現状が一致しない。

- 意味ID：`cloudwatch.composite.primary`
- Owner：observability
- Phase：observability:signals
- FU：O2
- Kind：cloudwatch-composite
- Metric Resource：`module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]`
- Composite Resource：`module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]`
- D05記載のR5参照：B194／B195／B198

O1とB1／B4の文字列固定は存在するが、C1の正式Registryは確認できない。既存I02-Aの未完了部分として扱うか、新規Source候補として扱うかをMain Astraが判断する。

登録を行う場合でも、既存E067 v1、140 Edge、55 Interface、26 Rootを変更せず、Alarmの実稼働を示す承認記録に置き換えない。INT Writerの正式な変更許可なしでは実施不可。

## 18. Acceptance Criteria Evaluation

### 18.1 全面採用

現時点では成立しない。

成立条件：

- X31・X32・X34が解消される。
- Primaryの実Publisher、Topic、KMS Key、Alarm構成に関する承認済み取得契約が成立する。
- K1・K2・B1–B5の同一契約とACG-08の共有Domain比較が揃う。
- Registry差異の正式な扱いが確定する。
- Fixture／Non-fixture分離とM2aを保持したまま、承認後に接続可能な供給経路を説明できる。
- D1-01の正確な条件を維持し、追加Principalや広い権限を必要としない。

実効性の最終認定には別途R32を必要とする。

### 18.2 限定採用

技術的に成立する。

成立範囲は§15.1の局所比較・拒否処理。§15.2のProducer／Consumer型と非活性接続を含める場合は、未供給状態の成功判定禁止、Policy変更禁止、共有Writer整合、既存Permitの範囲確認が条件となる。

特に、Topic Policyの内容比較、Publisher集合、長さ・型の不一致、独立Identityの衝突、Primary／Faultの誤接続を拒否する処理は、実効KMS権限を拡張せずに契約化できる。

ただし比較強化だけでACG-09全体を採用済みに変更しない。

### 18.3 一体保留

技術的に成立する。

Atomic GroupのAcceptanceを「実供給可能なPrimary Intent、Writer、Binder、条件付きPolicyの一体完成」とする場合、X32・X34未解消のため保留維持が整合する。

この場合もACG-08の独立可能なDomain比較・不足証明の拒否を停止する技術的理由はない。ACG-08側でPrimaryの不足を既存4 Alarmへの置換、Publisher削除、通知経路の非選択扱いによって回避してはならない。

## 19. Errors, Limitations and Unverified Items

1. D04管理ZIPは直接読み取りで本文を取得できなかった。展開、Decoder起動、コード実行は行っていない。図面関係IDの原文、STG／PRODの追加Signal要件は未確認。
2. Batch 11B-3 Codex実行報告およびRound 1統合監査の独立全文は今回未取得。固定Commitから対象差分を独立確認した。
3. Terraform v1.17.0の型制約文書をGitHubの指定文書Pathから取得する試みは404。公式公開言語Documentationと採用版`internal/configs/named_values.go`を別途確認した。
4. `signal_contracts_v1`は固定C1で確認できない。存在を想定せずR3-03-001とした。
5. 既存Evidenceの独立署名、実Approval、実Reader、Account、Key、Publisher、Grant、実CloudTrail、Policy伝播、実通知結果は未取得。
6. 既存の`authority`、`status`、`configuration_sha256`、`effective_allowance_receipts`等の形式的存在から真正性を認定していない。
7. 既存Source中のCallerと型を静的に追跡した結果であり、Terraformの評価結果、Provider実動作、AWSの適用結果、Runtime互換性は確認していない。

## 20. Final Research Status

**RESEARCH_COMPLETED — R3-03／SA03の限定調査完了。**

RC03-S03のPrimary Publisher、専用Topic、障害通知4経路、KMS Domain、既存Binderの比較経路を固定Source上で特定した。

`primary_alarm_name`の意味上のProducerと最小Consumer型は確定可能だが、KMS Rootへの正式な認証済み供給契約は未成立。現行M2aとFixture隔離は意図的Gateであり、Primary Intent欠落とは区別する。

比較・拒否・非活性型契約の限定採用は技術的に成立する。実際のKMS Policy拡張を含む全面採用はX31／X32／X34未解消のため成立しない。一体保留も成立する。

SOURCE_IMPLEMENTED、SOURCE_COMPLETE、RUNTIME_VERIFIED、PRODUCTION_QUALIFIEDのいずれも認定しない。実装権限およびGovernance権限はCLOSEDのままである。

# Research Round 3 — R3-04 / SA04

## 1. Execution Status

- 調査日：2026-12-16 UTC
- 実行状態：RESEARCH_COMPLETED
- 実行方式：Read-only Targeted Research
- 対象：ACG-13、RC06-S01〜S06、X08、I07-A、B11B-V02
- Source変更、ファイル作成、コード実行、実環境操作、Decoder起動、Approval消費：なし
- Source実装・Governance権限：CLOSED

## 2. Assigned Scope

Elastic Integration 2.10.1、Security Lake Source Version 2.0／OCSF 1.1.0、7 Dataset、Analyst Role、3 Detection Rule、ILM、KQL、Asset Identity、Evidence v2、E113、Binder、TrustedHandoffHost、Glue／Parquet／Indexed Recordの相関、Population、Decoder Qualification、Independent Witnessを対象とした。

他Vendor、Network設計、KMS Policy、実装経路の能力評価は対象外とし、必要な接続条件だけを記録した。

## 3. Reference Documents and Source Access

| ID | 資料 | 取得状態・対象 |
|---|---|---|
| M01 | AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf | 原文取得、pp.1・6、O-07／08／18 |
| M02 | Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md | 原文取得、§0.1、U10、Appendix C／F、Part II §5 |
| M03 | dots調査結果(1).md | 第1回SA06関連箇所再利用 |
| M04 | 第1回統合監査、Pasted text(1).txt | §4.6、CR13／14、OD-R09関連箇所取得 |
| M05 | 第2回実行指示書、Pasted text(2).txt | C10、RC06関連箇所取得 |
| M06 | dots調査結果Part2.md | RC06報告L1100以降、§1–20取得 |
| M07 | 第2回統合監査、Pasted text(3).txt | §2.7、I08、ACG-13、X08、U05取得 |
| M08 | MASTER INSTRUCTION — DOTS v1.2 | §0–8、12、15–19取得 |
| M09 | Portfolio_Architecture_Complete_20261212_R5.drawio | XML抽出部分取得。L831のLog Analytics選択肢を確認 |
| M10 | AWS_Terraform_Kubernetes_Portfolio_CURRENT_20261212_R5(1).zip | 所在確認、内部資料の原文取得不可 |

M02指定SHA-256は`857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。ファイル内容の独立再計算は未実施。

旧Batch 11B-2仕様の対象記載は参照したが、U10により置換された単一Stream、旧KQL、旧Enabledの記述は採用していない。Batch 11B-3 Codex実行結果は固定Sourceと既存監査を通じて参照し、実行報告全文の独立取得は未確認。

## 4. Fixed Commit Verification

- Repository：`takayuki-ishida-engineer/aws-terraform-portfolio`
- 指定Branch：`claude/preimpl-option-c-20261211`
- [固定Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)：`53b654884e472e1f8029566f771d23cb9a6ff5fb`
- Git Tree SHA：`ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`
- Recursive Tree：truncated=false
- 下記P1–P7のBlob SHAは固定Commitから独立取得し、第2回報告と一致。

| ID | Repository Path | Git Blob SHA |
|---|---|---|
| P1 | `infra/modules/elastic_security_lake_fleet/outputs.tf` | `9978494925c9f7e729a84c08b52fdadac51644ce` |
| P2 | `infra/modules/elastic_stack_config/variables.tf` | `e17ab3c6309db354ae6ecce9891fca0d97857387` |
| P3 | `infra/modules/elastic_stack_config/main.tf` | `0823a75211aa2a6c294c8cd6cdd9b647fca77da4` |
| P4 | `infra/modules/elastic_stack_config/outputs.tf` | `5e9bb6582f1aac9e5f4a8a0491c87bc92c275d2a` |
| P5 | `infra/services/dev/ca-central-1/external-services/main.tf` | `d2898b2d6238d7371c1f3e0fe81ceff8ec75ce0d` |
| P6 | `scripts/ci/draft_interface_binding.py` | `48786dbf77ed726cef88a743c07655ed88720d88` |
| P7 | `scripts/local-workflow/handoff.py` | `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a` |

固定Commit以外のPortfolio Sourceによる置換なし。Branch HEAD、実Checkout、State、CI状態は今回の確認対象外。

## 5. Reused Previous Evidence

M03–M07から以下を再利用した。

- 入口1件と保存先7件の分離、Role対象7件、Rule別3／2／2、ILM 1＋6。
- Canonical KQLの固定部品、順序、UTF-8 Digest契約。
- Terraform Composite ID、Kibana Object ID、Rule ID、Spaceの分離。
- `_MISSING ≠ None`、Group内0起点、Object共有可能・Row再利用不可。
- OD-R09のSOURCE／LIVE／OFFLINE／EMULATOR分類。
- E113 v1はOFFLINE Transport限定。
- Qualified Single Decoder方式、F1–F6の隔離・IPC・適格性条件。
- PyArrow対象Wheelの公開Metadata、GitHub Release署名Asset登録。

既存調査で確認された機能を、実環境の観測済み事実として扱っていない。

## 6. Newly Investigated Delta

**D01：Template確認権限の限定訂正。** Elasticsearch v8.19公式Guideとv8.16.5／8.19.0／9.0.0公式Sourceでは、既存Cluster `monitor`がIndex／Component Template GETを含む。現行v9 API Referenceの`manage_index_templates`記載だけから管理権限必須とは断定できない。既存認可済み独立Readerが該当権限を有する場合の取得経路候補がある。ただし実Build・実効権限・認可は未確認。Analyst Roleへの`monitor`追加は禁止。E04参照。

**D02：共通ModuleへのDEV固定を排除。** 第2回§7.2の「対象環境dev」は今回の実装対象Root・Binder Scopeに限定する。共通Moduleの既存`dev/stg/prod`対応を削減しない。S01–S03参照。

**D03：未定義Fieldと否定条件。** Kibana v8.19.0参考SourceはData View内にFieldが見つからなくても入力名をそのまま下流へ送る経路を持つ。未定義Fieldが常にコンパイルエラーになるという前提は採用不可。特に`not event.kind:"pipeline_error"`、Recipientの`not ...:*`は未定義を正常な不存在と誤認し得る。E03参照。

**D04：Glue取得原文、Parquet Physical Schema、元Row、Indexed RepresentationのDigest境界を分離。** C.3に独立したGlue原文Digest Fieldは存在しない。LakeObjectV2に無断追加できない。A01、S04参照。

**D05：PyPI Provenance。** 対象WheelのPyPI Files行に`Without provenance`を確認。GitHubの署名Asset登録とは別制度である。実Artifactの署名検証、Build Provenance、SBOMの代替にならない。D06参照。

## 7. Evidence Register

固定SourceのURL基準は[固定Commit Tree](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。P1–P7は§4の完全Pathと組み合わせる。

| ID | Source Type・Version・参照位置 | 証明可能／証明不可・関連契約 |
|---|---|---|
| S01 | FIXED_SOURCE、[Fleet main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/elastic_security_lake_fleet/main.tf#L1-L68)、同variables.tf L1–19、P1 L1–43 | 入口event、Package、Scope、Parser、単数Output。実導入不可。S01 |
| S02 | FIXED_SOURCE、P2 L11–17,105–126,144–161、[P3 L105–183](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/elastic_stack_config/main.tf#L105-L183)、P4 L20–35,57–64 | 環境対応、現行単一Index、External時false、旧ID。実State不可。S01–05 |
| S03 | FIXED_SOURCE、[P5 L714–788](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/external-services/main.tf#L714-L788)、L11–33,325–327,846–856、同versions.tf L2,36–39 | DEV、M2a、旧KQL、Provider制約。実選択不可。S01–05 |
| S04 | FIXED_SOURCE、[P6 L5154–5390](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L5154-L5390)、L37–43,287,303–382,1799–1823,2082–2217,4407–4638,4662–4690 | 現行v1、未接続Join、Digest、上限、E113、Bundle。独立Authority不可。S06、X01–04 |
| S05 | FIXED_SOURCE、[P7 L638–780](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L638-L780)、L1186–1197 | Reader注入、Claim時再確認、Session制約。認証実体不可。X01 |
| S06 | FIXED_SOURCE、[contracts.json L4794–4957](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L4794-L4957)、M06 S09 | Approval／Evidence共通Schema、4 Class。独立Issuerの認証不可。I07-F19–22 |
| S07 | FIXED_SOURCE、[ECK elastic.template.yaml](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/kubernetes/gitops/alternatives/eck/elastic.template.yaml#L9-L91)、同fleet-server.template.yaml／security-lake-agent.template.yaml L15–16、resolve_elastic.py L49–86 | Stack Versionは入力、入口単数維持。実Version不可。X02 |
| E01 | OFFICIAL_SOURCE、[Elastic Integration 2.10.1](https://github.com/elastic/integrations/tree/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream)、event/routing_rules.yml L1–32、[default.yml](https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/elasticsearch/ingest_pipeline/default.yml) L110–142,319–346,404–406,502–504 | Routing、OCSF変換。実Recipient意味不可。S01／04 |
| E02 | OFFICIAL_SOURCE、E01配下event／iam／application_activityのfields、base-fields.yml L4–8、api-fields.yml L8–9,143–144、metadata-fields.yml L82–103、actor-fields系L1624–25、fields.ymlのclass_uid／unmapped | 定義型、Dynamic対象。実Mapping不可。X02–04 |
| E03 | OFFICIAL_SOURCE／DOC、[Kibana v8.19.0 is.ts](https://github.com/elastic/kibana/blob/v8.19.0/src/platform/packages/shared/kbn-es-query/src/kuery/functions/is.ts#L63-L218)、[KQL](https://www.elastic.co/docs/reference/query-languages/kql)、[Field Caps](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)、[_source](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) | 未定義、引用、exists、配列変形。実Query成立不可。S04／X03 |
| E04 | OFFICIAL_DOC／SOURCE、[8.19 Index GET](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-template.html)、[Component GET](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/getting-component-templates.html)、[8.19.0 ClusterPrivilegeResolver.java](https://github.com/elastic/elasticsearch/blob/v8.19.0/x-pack/plugin/core/src/main/java/org/elasticsearch/xpack/core/security/authz/privilege/ClusterPrivilegeResolver.java#L97-L102) L97–102,231、同v8.16.5 L97–102,225、v9.0.0 L97–102,231、[v9 Index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template)／[Component](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template) Required privileges | Version別monitor経路と一般API記載差。実Reader権限不可。X05 |
| E05 | OFFICIAL_PROVIDER、[v0.17.0 Rule schema.go](https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/schema.go) L59–90,125–138,687、models_common_rule_fields.go L105–147、M06 P01–05再利用 | Index List、個別Identity、ILM Merge。未知Field保持・実適用不可。S02／03／05 |
| A01 | AWS API、[GetTable](https://docs.aws.amazon.com/glue/latest/webapi/API_GetTable.html)、[GetTableVersion](https://docs.aws.amazon.com/glue/latest/webapi/API_GetTableVersion.html)、[GetPartitions](https://docs.aws.amazon.com/glue/latest/webapi/API_GetPartitions.html) Response Syntax／VersionId／NextToken | Catalog原文、Version、Partition。単一Snapshot・独自Digest不可。X03／04 |
| A02 | AWS API、[CloudTrail Event](https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_Event.html)、[Record Contents](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html)、M06 A01–04再利用 | Lookup表現、RecipientとActor、S3取得条件。OCSF変換の普遍的意味不可。X03／04 |
| D06 | OFFICIAL_METADATA、[PyPI 26.0.1 Files](https://pypi.org/project/pyarrow/26.0.1/#files) L224,706–717、[Integrity API](https://docs.pypi.org/api/integrity/)、[Apache Release](https://github.com/apache/arrow/releases/tag/apache-arrow-26.0.1)はM06 D06–08再利用 | 公開Provenance表示、署名Asset登録。実署名・SBOM・実行資格不可。X06／U01 |

## 8. Technical Findings

### 8.1 ACG-13 Atomicity Evaluation

| 判定対象 | 結果 | 根拠 |
|---|---|---|
| ACG-13全体のSource実装 | DEFERRED | U10の正の比較契約、認証済みReader、Version別Asset、Population、原Record供給が未確定 |
| 非活性で完全なSource契約 | BLOCKED | 非活性は不足したKind／Nested Schema／Authority接続を補わない |
| セキュリティを弱めない独立変更 | 局所契約のみ成立 | 型・拒否・境界比較を定義可能。ただしU10及びM07の一体保留を解除しない |
| 6候補一体保留 | 継続 | Analyst先行拡張、旧v1代替、部分的な成功結果を排除 |

### 8.2 現行Sourceの具体的不足

P6 `_elastic_sample_join`は各InventoryのField集合、Record ID、Sample ID、参照、基本的なEvent相関を検査するが、`bind_elastic_detection`から呼ばれない。

さらに現行の`row_index < row_count`はGroup内位置を検証しない。`position`にVersion／承認済みMutable Acquisitionが含まれず、ClassとCategoryの固定対応、原文Scalar性、ScopeとManagementの肯定条件、Population全件性、Reader真正性も単独では成立しない。

P7 `_check()`はClaim済みの場合だけ`_approve()`を再確認する。非消費Readにそのまま使用した場合、失効を再照会した証明にならない。

P3は1 Roleの1個の`indices`ブロックに単数Stream名を渡している。承認済みの「7 Rule」は7つの正確なアクセス対象を意味し、Detection Ruleを7件作成する意味ではない。権限集合が同一のため、既存1ブロックの`names`を7件に限定する局所契約を維持する。

## 9. Architecture and Policy Consistency

- STG／PROD：環境単位の専用ECK Clusterを基準にし、同一環境内でもLogs、AI、Securityのデータと権限を分離する。
- DEV：同じ選択契約を縮小構成で使用する。7 Dataset、Recipient、Encryption、Reader独立性、Approval、Evidence、監査性を縮小しない。
- 共通Moduleの環境識別は既存`var.environment`／`var.scope.environment`を使用。`dev`の固定はP5と現行DEV限定比較Scopeに留める。
- Security Lake主経路、CloudTrail無条件二重配送禁止、Vendor別SIEM選択、既存KMS Domain、M2a、Q3、Kustomize=false、26-root、非活性を維持する。
- Template名はNamespaceを含まない。環境間共有ClusterでNamespaceだけを分けてもILMの隔離は証明できない。
- M09のLog Analytics OR選択をSIEM選択の必須条件に読み替えない。図面アイコン数からRoot、Stream、Clusterの実数を推定しない。

## 10. Exact Source Contract

### 10.1 7 Dataset／KQL／Role／ILM Mapping

`B=project+"-"+environment`、`N=B`の`-`を`_`に置換、`D(k)="amazon_security_lake."+k`、`T(k)="logs-"+D(k)`、`L(k)=T(k)+"-"+N`。

| Key | Routing | Analyst | root_usage | trail_tamper | kms_deletion | ILM |
|---|---|---|---|---|---|---|
| event | 入口・非Reroute | 対象 | 3001/3002/6003 | 6003 | 6003 | 既存 |
| application_activity | Category 6 | 対象 | 6003 | 6003 | 6003 | 追加 |
| iam | Category 3 | 対象 | 3001/3002 | 対象外 | 対象外 | 追加 |
| system_activity | Category 1 | 対象 | 対象外 | 対象外 | 対象外 | 追加 |
| findings | Category 2 | 対象 | 対象外 | 対象外 | 対象外 | 追加 |
| network_activity | Category 4 | 対象 | 対象外 | 対象外 | 対象外 | 追加 |
| discovery | Category 5 | 対象 | 対象外 | 対象外 | 対象外 | 追加 |

- 入口は`amazon_security_lake-aws-s3`の`amazon_security_lake.event`のみ。追加6 Inputを作らない。
- P1追加候補`security_streams`、P2追加候補`security_external_streams`は`map(object({data_stream_name=string,index_template_name=string}))`。後者は非選択時null。旧単数とeventが完全一致し、Key集合は固定7件。片側欠落、未知Key、重複、Wildcard、default、別Namespace、Logs／AIとの衝突は拒否。
- P3 `security_analyst[0]`は全7件のL(k)昇順、`read,view_index_metadata`のみ。既存Internal動作を維持。
- Rule Indexはroot_usage=`[event,iam,application_activity]`、他2件=`[event,application_activity]`の各L(k)記載順。
- 既存`security_external[0]`を維持。追加候補`security_external_routed`はevent以外の固定6 Key。`index_template=T(k)`、`lifecycle_name=既存security[0].name`。許容差分は該当`@custom`のNested `index.lifecycle.name`のみ。既存Componentの保持不能Field、Flat/Nested衝突、別Writer、Shadowing、無断Adopt／Replacementは拒否。
- 未選択時は追加Attachmentなし。外部選択時Detectionは`enabled=false`。選択誤りをInternalへFallbackしない。M2aの`var.elastic == null`は不変。

### 10.2 Canonical KQL

M06 §7.4の文字列を維持。Aは承認済み12桁ASCII Account文字列、Rは現行`ca-central-1`、Nは前記Namespace。以下の各右辺は1行。`{N}`、`{R}`、`{A}`だけを検証済み値に置換する。

```text
C = data_stream.namespace:"{N}" and ocsf.metadata.product.name:"CloudTrail" and ocsf.metadata.product.vendor_name:"AWS" and ocsf.metadata.product.feature.name:"Management" and not event.kind:"pipeline_error" and cloud.region:"{R}" and (cloud.account.id:"{A}" or ocsf.unmapped.recipientAccountId:"{A}") and (not cloud.account.id:* or cloud.account.id:"{A}") and (not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:"{A}")
I = (ocsf.class_uid:("3001" or "3002") and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.iam"))
P = (ocsf.class_uid:"6003" and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.application_activity"))
U = ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"
T = ocsf.api.service.name:"cloudtrail.amazonaws.com" and ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")
K = ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"
```

連結規則：

```text
root_usage   = C + " and (" + I + " or " + P + ") and " + U
trail_tamper = C + " and " + P + " and " + T
kms_deletion = C + " and " + P + " and " + K
```

ASCII空白、引用符、大小文字、括弧を固定。HCL Source上の`\"`は最終文字列の`"`。動的値は許可文字集合に限定し、任意KQL、引用符、Backslashの入力を拒否する。最終UTF-8にBOM、TAB、CR、LF、末尾空白、JSON外側引用符を含めない。Terraform `sha256(r.query)`とBinderの最終文字列UTF-8 SHA-256を比較する。実値なしのDigestは発行しない。

対象VersionはPackage 2.10.1、互換Kibana `^8.16.5 || ^9.0.0`。Kibana 8.19.0は参考実装であって採用済みBuildではない。

| Field | 固定Packageまたは公式仕様 | 成立条件 |
|---|---|---|
| `data_stream.dataset,namespace` | constant_keyword | 正確なD(k)、N、実Stream一致 |
| `ocsf.class_uid,category_uid` | keyword、Pipeline文字列化 | 3001/3002→3、6003→6 |
| `ocsf.actor.user.type,ocsf.api.operation,ocsf.api.service.name` | keyword | 実Backingごとの検索可能性・保持 |
| `ocsf.metadata.product.name,vendor_name` | keyword | CloudTrail／AWS完全一致 |
| `ocsf.metadata.product.feature.name` | `feature.*`のDynamic対象 | 実Field生成・Management確認必須 |
| `ocsf.unmapped.recipientAccountId` | 親flattened | Subkey実在、Scalar、検索可能、元Recipient一致 |
| `cloud.account.id,cloud.region,event.id,event.kind` | Pipeline Copy／Set | ECS実Mapping、型、検索、元データとの一致 |

Data View／Saved Queryは追加しない。`_field_caps`は対象全Backingを含め、未定義、非検索可能、型競合、欠落Index、未確認Alias／Runtime Fieldを正常としない。Field Capsだけで元Scalar、正しい意味、実効Queryを証明しない。

Primaryだけ、Fallbackだけ、両方一致は各原文の意味を独立証明できる場合のみ成立。両方欠落、不一致、配列、同値重複配列、明示nullによる代替、Actor／Subscriber／Bucket Owner代替は拒否。Fallback未観測時は独立したPrimary全件性証明を要求し、Fallback利用可能とは認定しない。

### 10.3 Evidence v2 Field-level Schema Matrix

記法：S=厳密な非空文字列、A=ASCII数字12桁文字列、H=小文字64桁SHA-256・Placeholder不可、G=小文字40桁Git SHA、I=厳密な整数、B=厳密Boolean、T=実暦UTC秒精度、J=Version固定の完全Document、`[]`=配列、`?`=Field必須・契約上null可能。

以下は明記を除き全Fieldが1回必須、非null。各RecordのField集合完全一致、重複Key・型変換・未知Field・非有限数・不正UTF-8・誤ったScopeは拒否。IにBoolean／Floatを許容しない。C.3明記型を確定契約、既存Sourceから導く比較条件を局所契約、未確定部分をX番号で区別する。

**共通Scope／Manifest**

| Document | Field・型・多重度 | Equality／拒否 |
|---|---|---|
| Scope | project:S, environment:S, partition:S, account_id:A, region:S | 現行dev／aws／ca-central-1。ProjectはRootとCatalogの積集合、2〜10文字、既存禁止語・Placeholder拒否 |
| ElasticEvidenceBatchManifestV2 | schema_version:I=2, kind:S, lane:S, scope:Scope, acquisition_id:S, acquisition_environment_id:S, reader_principal_id:S, observed_at:T, records:Record[] | 9 Lane各1 Manifest、空不可。Kind Literal、異なる取得主体の分割形式はX01／02／04 |
| ElasticEvidenceRecordV2 | record_id:H, record_kind:S, asset_id:S, raw_sha256:H, canonical_sha256:H, raw_byte_length:I | 原文1件へ一意結合、長さ1〜4,000,000。record_kind列挙、非Assetのasset_id表現はX02 |
| MappingSampleV2 | sample_id:H, cloudtrail_record_id:H, lake_object_record_id:H, lake_record_id:H, indexed_record_id:H | 1〜256件。4 Record参照が存在し、指定ObjectとRowが一致 |

**三段階相関のRecord**

| Document | 正確なField／型 | Equality／拒否 |
|---|---|---|
| CloudTrailRecordV2 | record_id:H, acquisition_id:S, observed_at:T, original_event_sha256:H, lookup_event_id:S, event_version:S, event_id:S, event_time:T, recipient_account_id:A?, actor_account_id:A?, actor_type:S, event_category:S?, event_name:S, event_source:S, aws_region:S | Lookup ID＝原Event ID。肯定時Recipient＝Scope、Management、Region、Service、Operation必須。Actor別照合 |
| LakeObjectV2 | record_id:H, acquisition_id:S, observed_at:T, bucket_arn:S, bucket_owner_account_id:A, object_key:S, version_id:S?, etag:S, content_length:I, last_modified:T, object_sha256:H, source_name:S, source_version:S, catalog_id:A, database_name:S, table_name:S, table_location:S, encryption_algorithm:S, kms_key_arn:S?, bucket_key_enabled:B?, parquet_schema_sha256:H, row_group_count:I, row_count:I | CLOUD_TRAIL_MGMT／2.0、実Glue、認可済みBucket／KMS／Version一致。暗号化モード不明不可 |
| LakeRecordV2 | record_id:H, object_record_id:H, row_group_index:I, row_index:I, source_record_sha256:H, event_id:S, schema_version:S, product_name:S, product_vendor:S, product_feature:S?, class_uid:S, category_uid:S, cloud_account_id:A?, unmapped_recipient_account_id:A?, actor_account_id:A?, actor_type:S?, operation:S?, service_name:S?, region:S | schema_version=`"1.1.0"`。ObjectとLane取得記録に結合。取得時刻等を無断追加しない |
| IndexedRecordV2 | record_id:H, acquisition_id:S, observed_at:T, cluster_uuid:S, data_stream_name:S, backing_index_name:S, backing_index_uuid:S, document_id:S, source_record_sha256:H, event_id:S, event_kind:S?, dataset:S, namespace:S, source_schema_version:S, product_name:S, product_vendor:S, product_feature:S?, class_uid:S, category_uid:S, cloud_account_id:A?, unmapped_recipient_account_id:A?, actor_account_id:A?, actor_type:S?, operation:S?, service_name:S?, region:S | source_schema_version=`"1.1.0"`、L(k)、D(k)、N、実Backing UUID、Class／Category一致。pipeline_error、Origin不明拒否 |

`?`は独立した原観測で正当な欠落が証明されたProjectionの表現に限る。Originにおける明示null・配列・欠損・変換失敗を同一視しない。肯定条件に必要なFieldはnullable宣言でも値を要求する。

**Asset／Template／Rule**

| Document | C.3 Field集合と比較型 | 成立条件 |
|---|---|---|
| IndexTemplateRecordV2 | template_name:S, index_patterns:S[], priority:I, version:I?, composed_of:S[], ignore_missing_component_templates:S[], data_stream_document:J, settings_sha256:H, mappings_sha256:H, aliases_sha256:H, metadata_sha256:H | 名前T(k)、Pattern、順序、Priority、Shadowing、実効Settings。省略表現X02 |
| ComponentTemplateRecordV2 | component_name:S, version:I?, settings_sha256:H, mappings_sha256:H, aliases_sha256:H, lifecycle_sha256:H, metadata_sha256:H | 参照先全件、所有権、許容差分のみ。Version省略／nullの意味X02 |
| ExpectedAssetBaselineV2 | schema_version:I, kind:S, stack_identity:J, package_identity:J, generator_configuration:J, reference_environment_identity:J, source_commit:G, source_tree:G, generated_at:T, pipeline_records:[], index_template_records:[], component_template_records:[], shared_asset_records:[], baseline_manifest_sha256:H | v2比較対象。Nested SchemaとKind、Reference Inventory PreimageはX02 |
| ExpectedAssetRecordV2 | asset_type:S, asset_id:S, ownership:J, document_sha256:H, document:J | 正式なtype/id＋環境・Scope・所有者。文書全体を比較。Nested契約X02 |
| DetectionRuleRecordV2 | record_id:H, acquisition_id:S, observed_at:T, terraform_resource_id:S, kibana_resource_id:S, rule_id:S, space_id:S, rule_owner_sha256:H, revision:I, name:S, description:S, type:S, language:S, enabled:B, index:S[], query_sha256:H, interval:S, from:S, to:S, max_signals:I, severity:S, risk_score:I, version:I, author:S[], tags:S[], filters:[], exceptions_list:[], actions:[], response_actions:[], risk_score_mapping:[], severity_mapping:[], data_view_id:S?, saved_id:S?, alert_suppression:J?, timestamp_override:S?, timestamp_override_fallback_disabled:B?, rule_name_override:S?, building_block_type:S?, output_index:S?, immutable:B, rule_source:J | 既存3件、§10.2のQuery原文・Index・設定全件。Optional原文状態・rule_source内部型はX02 |

Detection固定値は`query/kuery/false/5m/now-15m/now/100`。root_usage=high/73、trail_tamper=critical/99、kms_deletion=high/73。Name、Description、Author、TagsはP5 L762–788及びP3 L164–183を維持する。

Filter、Exception、Action、Response Action、Risk／Severity Mapping、Data View、Suppression、Timestamp等の追加を禁止。省略・空配列・nullを強制変換しない。`immutable=false`、内部Rule、`version=1`等はC.4のVersion別候補であり、対象Build未確定のため製品共通値にはしない。

**Mapping／Detection／Approval Binding**

| Document | Field契約 | 未確定部分 |
|---|---|---|
| MappingObservationV2 | schema_version:I=2, kind:`elastic-cloudtrail-mapping-observation-v2`, scope:Scope, lake_binding_sha256:H, package_version:`2.10.1`, source_schema_version:`1.1.0`, source_population_document:J, field_caps_document:J, pipeline_document:J, mapping_samples:MappingSampleV2[], coverage_review_document:J, management_feature_field:`ocsf.metadata.product.feature.name`, management_feature_value:`Management`, recipient_field:`cloud.account.id`, recipient_fallback_field:`ocsf.unmapped.recipientAccountId` | Population／全Backing Caps／Pipeline参照集合／Coverageの拡張Nested契約X02–04 |
| Detection原文 | 現行scope, consumer_commit, consumer_tree, selection_payload_sha256, profile_binding_sha256, lake_binding_sha256, tenant, package, transport, stream, mapping, rule_setを照合対象として維持 | v2独立Kind・Version、bundle_sha256直接格納、複数Inventory参照表現はC.3未列挙。X01／02 |
| ElasticDetectionSubjectV2 | kind=`elastic-security-detection-offline-v2`, scope:Scope, consumer_commit:G, consumer_tree:G, bundle_sha256:H, selection_payload_sha256:H, profile_binding_sha256:H, lake_binding_sha256:H、各9 Laneの`<lane>_manifest_sha256:H`、mapping_raw_sha256:H, mapping_sha256:H, detection_raw_sha256:H, detection_sha256:H | 既存C.3 Field集合。Approval自身・署名・自身のSubjectはDigestに再帰挿入しない |
| Approval | status:APPROVED／REVOKED／PENDING, scope, subject, expires_at:T | 正の比較はAPPROVEDのみ。Issuer、署名者、失効、Generationの実体X01 |
| Evidence | class:SOURCE／OFFLINE／EMULATOR／LIVE, status:VERIFIED／REVOKED／PENDING, scope, subject, expires_at:T, sha256:H, verifier:S（共通SchemaではOptional） | VERIFIEDのみ。独立Verifierの真正性は必須。共通SchemaにIssuer等を捏造しない |
| ElasticObservationRequestV2 | purpose=`elastic-security-detection-offline-v2`, scope, root_phases:map(list(S)), consumer_commit:G, consumer_tree:G | Host生成。最大26 Root、合計135 Phase、順序・非重複、external-services:lake-bound必須 |
| ElasticHostObservationV2 | bundle_observation:既存型, now:UTC aware datetime, detection_bytes:Bytes, mapping_bytes:Bytes, evidence_manifests:集合, evidence_documents:集合, approval_ref:S, evidence_refs:S[] | 8項目。Manifest／Documentの正式Wire構造、認証済みProvider接続はX01／02 |

### 10.4 Kind and Nested Identity Matrix

以下は比較に必要なIdentity情報であり、未承認のJSON Field名を新設する指定ではない。

| Lane／対象Kind | 必要なIdentity | Class・Producer→Consumer |
|---|---|---|
| 公式Package | Name、Version、配布元、Archive Digest、署名鍵 | SOURCE、公式配布・独立Verifier→Baseline生成 |
| Reference観測 | 実環境、Cluster、Build、Space、Reader、取得ID、時刻 | LIVE、Reference Reader→独立Evaluator |
| expected_asset | Stack、Package、Installer設定、Reference原文Inventory、生成元Git、Asset type/id、所有者 | OFFLINE、独立Evaluator→Asset比較 |
| observed_asset | Target Cluster UUID、Deployment、Origin/TLS、Space、Build、Asset type/id、取得主体 | LIVE、Target Reader→Asset比較 |
| cloudtrail | Account、Region、Event ID、原文Digest、取得ID | LIVE、AWS Reader→Sample |
| lake_object | Owner、Bucket、Key、Version／承認済み取得、Object Digest | LIVE、AWS Reader→Row／Coverage |
| lake_record | Object Record ID、Group、Row、元Record Digest | 実取得来歴に結合、Reader＋Qualified Decoder→Sample |
| indexed_record | Cluster UUID、Backing UUID、Document ID、Stream、元表現Digest | LIVE、Elastic Reader→Sample |
| reader_authority | Reader、Issuer、Verifier、Approver、Session、Generation、資格・失効・期限 | 実観測と独立評価を分離、既存認証Authority→全Lane |
| coverage_review | 承認済み母集団、Snapshot、全Object走査、Negative、遅延境界 | OFFLINE、独立Reviewer→Mapping |
| detection_rule | Space、Kibana UUID、Rule ID、Terraform ID、Owner、Revision | LIVE、Target Reader→Rule比較 |

9 Laneは`expected_asset, observed_asset, cloudtrail, lake_object, lake_record, indexed_record, reader_authority, coverage_review, detection_rule`。9件のManifest DigestをSubjectへ個別結合する。

C.3はManifest `kind`、各`record_kind`の全Literal、非Asset Recordにおける`asset_id`の正式表現、取得分割、発行者ReceiptのNested Schemaを規定していない。これらは製品公式APIから自動的には決定できない。

**設計提案・未承認：** ManifestをLane別に管理し、Descriptorを`(lane,record_id)`で一意参照、原文DocumentのIdentityとDescriptor自身のIdentityを別々に再計算する。実Assetは既存type/idにScopeを併用し、非Assetは上表の型付き複合Identityを独立Producer契約で表現する。未確定Literal、任意文字列埋め、同じDigestだけによる結合は拒否する。正式Wire契約までは肯定経路に使用しない。

### 10.5 Canonical Encoding and Digest Matrix

| 対象 | Preimage・比較契約 | 状態 |
|---|---|---|
| 共通型付きRecord | P6 `digest`：ensure_ascii=false、sort_keys=true、separators=`(",",":")`、allow_nan=falseのJSON UTF-8 | 既存 |
| Record／Sample ID | 自身の`record_id`／`sample_id`だけを除いた型検査済みRecord | 確定 |
| Manifest Descriptor ID | Descriptorから自身のIDだけを除く。本文Record IDとはPreimageが異なる | 局所比較可、正式相互参照X02 |
| Raw Evidence | 受領した非機密Documentの正確なbytes全体、Lengthとも一致 | 確定 |
| Canonical Evidence | 正式型に従う完全Document。配列順序保持。未知Field・重複Key拒否 | 通常型確定、Asset型X02 |
| Asset | C.5候補：Object Keyのみ整列、Integer／Decimal Lexeme、Boolean、null、欠落を区別。100と100.0を同一にしない | 型タグの正式Encoding未確定 |
| Glue Original | 実取得GetTable等の原文を取得主体・Version・Catalog・Tableと結合。Projection、Location文字列、Parquet Schemaとは別 | X03。C.3に独立Fieldなし |
| Object | S3 EOFまでの実bytes全体SHA-256。ETag代替不可 | 確定 |
| Parquet Schema | Physical／Logical Type、順序、Nested Path、Nullabilityを含む承認済みEncoding | X03。`str(schema)`不可 |
| CloudTrail Original | Readerが観測した原Eventの正式Preimage。Lookup外側応答、JSON文字列のエスケープ、再シリアライズを区別 | X03 |
| Lake source_record_sha256 | 元Rowの独立した正式Preimage。F3 Projection、Object Digest、位置だけでは不可 | X03 |
| Indexed source_record_sha256 | 正式に取得したIndexed Representation。Hit外側、`_source`、Synthetic再構成、Projectionを区別 | X03 |
| KQL | 最終QueryのUTF-8 bytesそのもの | 確定 |
| Bundle | 既存`_bind_bundle`が生成するbodyのDigest。戻り値全体の再Hashではない | 確定 |
| Lake Binding | `digest(bundle["edges"]["E113"])` | 確定 |
| Subject | 同一Bundle／Selection／Profile／Lake、9 Manifest、Mapping及びDetectionのRaw／Canonical | Field集合確定、外部供給未成立 |

全SHA-256は小文字Hex。異なる取得環境・Principal・Acquisition・Referenceが独立認証された場合に限り、Expected／Observedの同一内容Digestを許容する。同じ原文の使い回しは禁止。

`baseline_manifest_sha256`は自己を含むManifestへの参照にしない。独立して確定したReference原文Inventoryに結合する。対象Inventoryの正式境界はX02。

Glue原文に含まれる非承認情報をそのままEvidenceとして保存することはできない。独立Readerが原文を資格管理下で検証し、非機密の証明に結合する契約が必要。Digestを新たなLakeObjectV2 Fieldとして無断追加しない。

**上限：** 1 Document最大4,000,000 bytes、v2追加入力を含む全体最大64,000,000 bytes、Evidence Ref 1〜128件＋Approval Ref 1件、各Ref 1〜128印字可能文字、Sample 1〜256件、Hit Inventory各1〜256件。P6 `_bundle_limit`は深度12・Container最大256。共通の64 MiB上限が別途存在してもElasticの64,000,000 bytes制限を緩和しない。Asset専用深度64、250,000 nodes等はM02 C.5候補であり、共通Parserの制限変更を意味しない。

### 10.6 E113 v1／v2 Compatibility Matrix

| 入力 | 結果 |
|---|---|
| 旧E113 v1、OFFLINE、同一Generation、既存全条件成立 | TransportのREADY_OFFLINEのみ |
| historical v1要求＋両追加引数省略＋厳密なv1 Mapping／Subject | 旧比較専用。変更後構成の証明には不使用 |
| v2固定Purpose＋v2 Mapping／Subject＋両追加引数＋全9 Lane | v2専用比較。E113 v1の再Binding必須 |
| 片方のみ省略、片方または両方None | 拒否 |
| v2 Mappingで両引数省略、v1に追加引数、旧Detectionのみ | 拒否 |
| Version混在、未知Kind、欠落・余剰・未使用Document | 拒否 |
| v2失敗後のv1再試行 | 禁止 |

追加Keyword-only引数候補は`evidence_manifests=_MISSING, evidence_documents=_MISSING`。省略と明示nullの区別を維持する。

Historical要求を外部Callerの自己申告だけで選択させない。v2 Hostからv1成功を返さない。v2 SubjectとMapping Kindの両方を要求し、Detection原文の最終識別方式はX02が確定するまでBLOCKED。

### 10.7 Population and Correlation Contract

1. 取得前にAccount、Region、対象Source、Event ID集合、期間、Snapshot／Cutoff、Generation、対象Prefix、遅延到着と無効化条件を独立承認する。
2. CloudTrail LookupEventsはEventId、全Page、MaxResults 50、90日制約。`LookupEvents.EventId = CloudTrail.eventID = Lake.metadata.uid = Indexed.event.id`。sharedEventID代替禁止。
3. Glueの実Catalog、Database、`cloud_trail_mgmt_2_0`、Version、Location、Partition、Schemaを確認。Table VersionとS3 Object Versionを混同しない。Partitionの継続Tokenを全消化し、更新差分を検知する。Glue取得だけでS3全体のAtomic Snapshotとは認定しない。
4. ListObjectsV2全Prefix／全Page、HeadObjectのExpectedBucketOwner・IfMatch、GetObjectの実Version／ETag、Length、LastModified、暗号化、KMS Key ARN、Bucket Key Mode、HTTP 200、EOF、SHA-256を照合する。不変Version失敗をCurrent取得に切り替えない。不存在と文字列`"null"`を区別し、Mutableは明示承認時のみ。
5. Objectは1〜67,108,864 bytes。全Objectを無Hit含めて走査し、取得後の再列挙とIdentityを照合。不一致時は全破棄。前後一致だけでは遅延到着不存在を証明しない。
6. F3結果は`v=2,object_sha256,parquet_schema_sha256,group_rows,matches`。Readerの検証済み一時対応`object_record_id→Decoder Result→group_rows`を使用。Object Digest単独で別Objectを同一視しない。
7. 件数・座標を以下で照合する。

```text
1 <= row_group_count <= 256
1 <= row_count <= 1,000,000
len(group_rows) == row_group_count
各group_rows[g]は厳密な非負整数
sum(group_rows) == row_count
0 <= row_group_index < row_group_count
0 <= row_index < group_rows[row_group_index]
```

GroupごとにOffsetを0へ戻し、実際の`batch.num_rows`で非一致行も含めて進める。空Groupに有効座標なし。Group合計とObject合計の両方を照合する。

8. 物理座標は`(bucket_arn,object_key,immutable_version_or_approved_acquisition,row_group_index,row_index)`。同じObjectの異なるRowは許容。同一物理座標、同一Eventの複数Row、同一`(cluster_uuid,backing_index_uuid,document_id)`、CloudTrail／LakeRecord／IndexedRecordの再利用は禁止。
9. Hit対象Recordは全て参照済み。無Hit Objectは独立Coverage Inventoryで走査完了を証明し、Hit Inventoryの未使用Record禁止と分離する。
10. Indexed検索は正確な3 Stream、`term event.id`、size=2、track_total_hits=true、timeout=15s、partial=false、欠落Index不可。total.relation=eq、value=1、実Hit 1件、Shard Failure・Timeoutなし。実Backing UUIDとNamespaceを検証する。
11. 3 Stream外の誤Routing不存在、全件性、Scalar性、遅延境界は別途独立証明する。15分Lookbackや最大256件のSampleを母集団に置換しない。
12. 3 Class、使用Recipient Branch、Cross-account、他Account、他Region、非Management、Pipeline Error、Operation欠落、Root ConsoleLogin、Nonrootの証明を維持。Negativeを肯定Joinに押し込まず、独立Coverageで除外根拠を照合する。観測不能なNegativeを合成LIVEにしない。

### 10.8 Decoder Qualification Register

| 項目 | 判定・条件 |
|---|---|
| 純粋Schema | C.3 Record型、F3 Group、上限、一意性、失敗条件は局所確定 |
| Interface | F3、4-byte unsigned big-endian長、入力2 Frame、出力1 Frame、両EOF・正常終了 |
| 入力 | `v=2,event_ids`の厳密JSON、1〜256件、昇順非重複、65,536 bytes以下＋実Object bytes |
| 出力 | 1〜4,000,000 bytes、深度8以下。matchesはLakeRecordV2からrecord_id／object_record_id／source_record_sha256を除いた16 Field。Workerによる3 Field発行禁止 |
| Implementation | 既存の適格なWorker・供給経路未成立。未導入を成功扱いしない |
| Approved Artifact | PyArrow 26.0.1は候補。承認済みDependencyではない |
| Metadata | `pyarrow-26.0.1-cp312-cp312-manylinux_2_28_x86_64.whl`、公開長55,043,763 bytes、公開SHA-256 `c718bf97a92a6dea97fd1062c3b9f9e2e83cb9cc926e752289fa4ffff41738f9`。実測なし |
| Provenance | PyPI対象行Without provenance。Build来歴・配布者真正性は未成立 |
| Signature | 第2回確認のGitHub Wheel／asc／sha512 Asset ID 704940409／704940421／704940419。署名・鍵・失効の検証なし |
| SBOM | Wheel固有の完全なSBOM、NOTICE、Native依存、Advisory／KEV処置未確認 |
| ABI | CPython 3.12、Linux x86-64、glibc 2.28以上は候補Metadata。実Host ABI未確認 |
| Isolation | 既存固定Supervisor、cgroup v2、独立非特権Identity、Immutable Root、Network／Credential／永続書込不可、専用Pipe、FD制限。実効性未確認 |
| Resource Limits | 1 GiB、Swap 0、Tasks 16、60秒、全子Process終了・Reap、空cgroup確認。候補であり互換性未確認 |
| Decoder API | F4のBufferReader／ParquetFile、checksum有効、Arrow拡張無効、暗号化Parquet・外部Chunk拒否、Group別1024件上限、単一Thread、full validation。実行なし |
| Independent Witness | Qualified Single Decoderを既存承認範囲でTCBとする方式と、敵対的Decoderにも独立な証明を区別。後者は同一Object・座標・Projection・完全一致集合を検証する既存認証済み別Evidenceが必要 |
| Runtime Qualification | NOT_QUALIFIED。署名掲載、同一Binary再実行、自己申告、件数一致だけでは不可 |

F3が選択Projectionしか返さない以上、Readerが出力のみから元Row全体のDigestを生成する契約は成立しない。X03で独立Producerの元Row証明が必要であり、Workerへの無断Field追加では解消できない。

## 11. Producer / Consumer / Caller Mapping

| Path／Function | Producer→Consumer／Caller | 変更境界 |
|---|---|---|
| Fleet main.tf L1–68→P1 | `local.namespace`・Integration／Policy→既存単数Output＋有限Map | 入口1件維持 |
| P5 L714–788→P2 | `module.elastic_security_lake_fleet[each.key]`→`module.elastic` | 同一candidate、旧単数＋新Map、非選択時null |
| P2→P3 | `security_external_stream(s)`、`security_rules`→Lifecycle／Role／`this[each.key]` | 7／3-2-2／1＋6同時 |
| P3→P4→P5 L846–856 | `this`→既存Output＋`security_streams,security_rule_indices,security_rule_candidates_v2`→`external_services_candidate.elastic` | 旧出力の意味不変 |
| ECK `resolve_elastic` L49–86 | 選択→`security_data_stream` | 既存event入口。7 Input化禁止 |
| P6 `_security_edge`→`_lake_comparison`→`_elastic_input` | E113 Envelope／Profile／Snapshot／Readback→Transport | OFFLINE v1維持 |
| P6 `bind_handoff_bundle`→`_bind_bundle`→`bind_root` | 同一Observation→Bundle／E113／reserved_refs | 共通Signature不変 |
| P7 `TrustedHandoffHost.compare_elastic_detection`候補→P6 `bind_elastic_detection` | Host Session／認証Reader→8項目Observation→Binder | Read-only専用。既存には当該Entryなし |
| P6 `_elastic_mapping,_elastic_rules` | historical v1専用Caller | v2の肯定証明に使用禁止 |
| P6 `_elastic_sample_join` | 現行未接続→v2型・取得・Coverage検査後の同一Inventory | Group別検証、全段一意性、原文Scalar性を追加要求 |
| P6 `_anchored,_storage_refs,_sec_shape,_bundle_limit` | 既存共通Helper→v2専用比較 | 上限・共通権限・例外境界を変更しない |

`security_rule_candidates_v2`の局所契約は、Key=既存3 Rule、値=`terraform_resource_id:r.id, rule_id:r.rule_id, space_id:r.space_id, enabled:r.enabled, query_sha256:sha256(r.query), index:r.index, revision:r.revision`。既存`security_rule_ids`と旧`security_rule_candidates.rule_id=r.id`は互換維持。

Terraform IDは実SpaceとKibana Object UUIDのComposite ID、`rule_id`は別のAPI識別子。Name、Package Version、Asset IDで代替しない。既存IDの一律設定変更、Space変更、Rule再作成は禁止。

**Host比較順序：** 非Busy・Private Directory・既存Trust確認→Scope／Phase／Placeholder検査→Host自身のGit Identity固定→認証済みReader取得→同一Bundle再Binding→E113 READY_OFFLINE・非活性・Selection／Profile／Generation確認→9 Lane・原文・Subject・Approval／Evidence・Expiry／失効確認→Asset・Mapping・Coverage・Join・Rule照合→終端でGit／Authority／Generation／期限再確認→必ずSession終了。

成功可能な結果は`SECURITY_BOUND_OFFLINE, activation_permitted=false`のみ。既存blockersを保持。部分成功、Cleanup失敗、暗黙再取得、v1再試行は禁止。

`retrieved_at <= context.now <= reader_observation.now <= host_now`、取得後30分以内、`observed_at <= host_now < expires_at`。ApprovalとEvidenceの最短期限を適用。長期Baselineの過去の観測時刻と現在の資格有効性を区別する。

Readでは`_claim_approved_operation,_consume_plan,consume_authorization,_dependent_prepare`を使用せず、Mutation Approvalを消費しない。実変更時の既存1〜900秒の単回Approval、Journal、Lock、Marker、fsync契約は今回変更しない。

## 12. Shared Source and Ownership

- P1–P6：U10のProducer／Consumer／Comparator一体変更境界。
- P7：M02 §0.1、C.6、F5の既存Protected Host接続境界。U10の6 Pathに混同して追加しない。
- P6：CI-INT、main／EXCLUSIVE。P7：GUARD-01、main／EXCLUSIVE_MAIN_ONLY。既存Ownershipを維持する。
- P1–P5：第2回の明示Writer一致未確認を維持。権限がないことも、任意Writerが許されることも推定しない。
- `AGENTS.md`、Ownership Catalog、`run.py`、`preflight.py`、ECK Template、既存共通Authority、他Vendor処理は変更対象外。
- 新規Worker File、別Binder、別Journal、別Reader Authority、汎用Launcherを追加しない。

## 13. Dependency and Conflict Register

| Conflict ID | Related Task／Source | Shared Interface・競合 | Required Main Astra Decision |
|---|---|---|---|
| R3-04-C01 | R3-01／P2・P3・P5 | 共通Module環境対応と第2回DEV条件 | DEV限定をRoot／実装Scopeに限定し、共通Moduleの環境能力を維持 |
| R3-04-C02 | R3-06／P6 | 他ACGとのBundle、reserved_refs、共通Digest競合 | 共通Signature・上限・予約意味を不変とする単一変更台帳 |
| R3-04-C03 | R3-06／P7 | Vendor Mutation SessionとElastic非消費Read | Claim不可の専用比較と既存共通保護を分離 |
| R3-04-C04 | R3-06／P5 | 他Vendor Root変更とElastic局所変更 | 同一箇所の整合、既存M2a維持、ACG-13保留範囲を明示 |
| R3-04-C05 | R3-01／R3-06、X05 | 一般APIの管理権限記載とVersion別monitor経路 | 実Buildの既存認可Reader証明を要求。無断権限追加なし |
| R3-04-C06 | R3-06、X03／F3 | Projection限定と原Row Digest必須 | 元Rowの正式Preimage・独立供給を要求。Projection代替禁止 |

他依存は既存RC06-D01〜D05を維持する。RC01のReader資格、RC02の供給来歴、RC03のS3／KMS実効条件、RC05のN13経路、共通Profile／Bundleは必要Inputであり、他担当の成立結果を推定しない。

## 14. Classification Ledger

既存のRC06独立25明細を維持する。新規Source候補なし。集約表示は7分類行、展開後25件。ACG-13の6件は同じS01–06であり二重計上しない。

| 主要分類 | 明細ID | 件数 |
|---|---|---:|
| ALREADY_SATISFIED | RC06-A01 | 1 |
| SOURCE_READY | RC06-S01, RC06-S02, RC06-S03, RC06-S04, RC06-S05, RC06-S06 | 6 |
| OWNER_DECISION_REQUIRED | 該当なし | 0 |
| EXTERNAL_CONTRACT_REQUIRED | RC06-X01, RC06-X02, RC06-X03, RC06-X04, RC06-X05, RC06-X06 | 6 |
| ENVIRONMENT_CHECK_REQUIRED | C01, C02, C03, C04, C05, C06 | 6 |
| RUNTIME_EVIDENCE_REQUIRED | RC06-R01, RC06-R02, RC06-R03, RC06-R04, RC06-R05 | 5 |
| UNVERIFIED | RC06-U01 | 1 |
| 合計 | | **25** |

既存項目との対応：

| 第1回 | 第2回／第3回 | Delta | SOURCE_READY属性・限定範囲 |
|---|---|---|---|
| SA06-B01 | RC06-S01 | REFINED | PRODUCER_CONTRACT、CONSUMER_CONTRACT。環境共通有限Map |
| SA06-B02 | RC06-S02 | CONFIRMED | CONDITIONAL_SOURCE_SCOPE。Role 7対象、Rule 3／2／2 |
| SA06-B03 | RC06-S03 | REFINED | CONDITIONAL_SOURCE_SCOPE。ILM 1＋6、権限条件の限定訂正 |
| SA06-B04 | RC06-S04 | REFINED | LOCAL_LOGIC。Canonical KQL、未定義Field拒否 |
| SA06-B05 | RC06-S05 | CONFIRMED | PRODUCER_CONTRACT、CONSUMER_CONTRACT。ID分離 |
| SA06-B06 | RC06-S06 | REFINED | REJECTION_ONLY、LOCAL_LOGIC、NON_ACTIVATED_BINDINGの局所範囲。完全な肯定接続を除外 |

RC06-A01=CONFIRMED。X01–04、X06=REFINED、X05=CORRECTED。C01–06、R01–05=DEFERRED。U01=UNVERIFIED維持、差分REFINED。

ACG-13全体の`ATOMIC_GROUP_READY`は0件。局所SOURCE_READYを統合実装可能件数に変換しない。

## 15. Implementation-ready Scope

| 候補 | U10を維持した局所確定範囲 | 一体保留理由 |
|---|---|---|
| S01 | 1 Input、7 Map、旧単数互換、環境別Namespace | 新Inventoryと正の比較X02 |
| S02 | 権限2種、7完全名、Rule別Index、false維持 | Analyst例外は比較・所有整合との同時成立が条件 |
| S03 | 既存1＋追加6、同一ILM、許容差分 | 実Template Inventory・独立権限X02／05 |
| S04 | 3 Queryの完全生成規則、UTF-8、Recipient拒否 | 正式Mapping／Population X03／04 |
| S05 | Terraform／Kibana／Rule／Spaceの分離、v2 Output | Asset Identityと実Build別Readback X02 |
| S06 | `_MISSING`、厳密型、Digest、座標、参照、拒否、非消費境界 | 全Wire Schema、認証済みReader、Coverage、Decoder X01–06 |

上記は設計確定範囲である。既存の未接続Helperだけを変更して成功とする方式、先行Role変更、恒久的にBLOCKEDを返す空実装はU10の完成条件を満たさない。

## 16. Deferred / External / Environment / Runtime Scope

### External Contract Residuals

| ID | 必要提供者 | 成立条件・Source依存 |
|---|---|---|
| RC06-X01 | 既存Security／Host Owner、独立Approval Authority | 実Provider認証、Reader／Issuer／Verifier／Approver分離、期限、失効、Generation、Rollback防止、参照Receipt、終了保証。P6／P7肯定接続 |
| RC06-X02 | Elastic／ECK Owner、独立Reference Operator／Evaluator | 実Stack Build、Installer、全Asset、正式Kind・Nested・asset_id・型タグ、Detection原文v2識別、Baseline原文Inventory、Template／Rule省略条件。P1–P6 |
| RC06-X03 | AWS Data Owner、独立Reader、Decoder Owner | Glue原文とVersion、Physical Schema、unmapped実表現、元CloudTrail／Row／Indexed Preimage、非機密の独立結合。P6／F3 |
| RC06-X04 | AWS／Elastic Data Owner、独立Coverage Reviewer | Snapshot、全Source・Page・Object・Group、無Hit、Negative、遅延到着、完全Scalar証明、Object別group_rows対応。P6 |
| RC06-X05 | Elastic Security Administrator、既存独立Inventory発行者 | 実Build別Template GET認可、完全なTemplate／Component／Shadowing Inventory、取得世代、所有者。既存monitor経路利用可否を正式証明。P3／P6 |
| RC06-X06 | 既存Worker Host Owner、Supply Chain Verifier | 実Artifact、信頼鍵、署名、Provenance、SBOM、ABI、既存固定Supervisor、隔離と終了の独立証明。P6／P7 |

### Installed Asset確認条件

C.4のtenant、package、agent_policy、integration_policy、pipeline、index_template、component_template、stream_lifecycle、detection_ruleを実取得主体ごとに照合する。

Packageは公式ArchiveとInstalled Assetのtype/id・Verificationを区別し、AgentはCompiled Policyと適用Revision、Integration Policyは全`policy_ids`、Input、Stream、Queue、Role、Parser、Flagsを確認する。旧`agent_policy_id`単数Stateだけでは全関連付けを証明できない。

固定Packageの入口22＋Routed Default 6の28 Pipelineは参考生成候補であって実Inventory件数の確定値ではない。全Custom参照、Pipeline順序、Reroute後到達性、循環、未解決参照を比較する。Template Priority 200等も実Version別Baselineを必要とする。Templateの設定意図と全Backingの実効ILM／Retention／Errorは別証明。

既存のFleet EPM、Package Policy、Agent Policy、Pipeline、Data Stream、Mapping、Field Caps、Detection Rule、ILM Explain、Template GETを取得元候補とする。今回の実API呼出しはなし。Template管理権限・SimulationをReaderへ追加せず、Writer自己確認で代用しない。

### Environment／Runtime

- C01：指定実装環境のCheckout及び許可境界。
- C02：対象Path、実効Writer、Protected Purpose。
- C03：認証Reader、非消費Session、失効確認、Cleanup。
- C04：Worker Host、ABI、FD、cgroup、隔離、終了。
- C05：実Artifact、署名、Native依存、SBOM、License、Advisory。
- C06：Stack Version、正式Schema、Population、Independent Authority。
- RC06-R01：実Package、Installed Asset、Compiled／Applied Policy。
- RC06-R02：元Recipient、Scalar、Management、Class、Mapping、Negative。
- RC06-R03：実7 Stream、Backing、ILM、Role、Rule設定とID。
- RC06-R04：Snapshot、全Object・Group・Record・Indexed相関。
- RC06-R05：実主体、資格、失効、期限、Generation、Session終了。
- RC06-U01：対象Wheelの完全なSBOM及び実Artifactに対応する資格資料。第2回統合監査U05に対応。

## 17. Owner Decisions Required

現時点の新規必須Owner Decision：0件。

OD-R09、既存Analyst例外、Qualified Single Decoder方針は再審議不要。以下は将来の条件付き判断候補であり、今回承認済みとは扱わない。

- 既存Reader、既存Worker Host、既存Writerでは契約を満たせず、新Authorityや追加Pathが必要と正式に確認された場合。
- 正式Producer契約がC.3のField集合、既存上限、Approval境界への変更を要求する場合。
- 敵対的Decoderにも独立な意味検証を必須化する場合。
- 承認済みCoverageの観測不能が実証され、Negative要件変更を求める場合。

いずれも未決のまま権限・Evidence基準を緩和しない。

## 18. Acceptance Criteria Evaluation

| 要件 | 評価 |
|---|---|
| 6候補の再評価・既存ID維持 | 充足 |
| Field、型、Multiplicity、Nullability、Equality、拒否条件の具体化 | C.3及び固定Sourceの確定可能範囲で充足 |
| 未確定Kind、Nested Identity、Asset IDの区別 | 充足。正式Wireは未成立 |
| E113互換、Downgrade防止 | 局所契約充足 |
| KQL、Mapping、Namespace、Data View、Escape | 生成規則充足。実Build証明未成立 |
| Template確認権限 | Version別の差異を特定。実資格未成立 |
| Object／Group／Record／Population | 局所比較充足。独立全件証明未成立 |
| Decoder Interface／Qualification／Witness | 境界特定済み。適格性未成立 |
| Exact Path／Function／Caller | 固定Sourceと追加候補を分離して特定 |
| U10 Atomicity | 一体保留継続。分割実装を承認しない |

## 19. Errors, Limitations and Unverified Items

- M10内部の`01_DESIGN/Architecture_01_Production_Target(1).pdf`、`Architecture_02_EKS_Platform_Reference.pdf`、`Architecture_Design_Notes_JA.md`、`Relationship_Matrix_Option_A.csv`、`External_Relationship_Retention.csv`、`ECR_Relationship_Retention.csv`、`Option_A_Functional_Flows.pdf`、`Technology_Selection_Matrix.csv`、`Portfolio_Architecture_Complete_20261212_R5.drawio`の各内部原文を独立取得できなかった。R5別ファイルは抽出可能部分のみ。Elasticの正式Relationship行・図面全体との独立照合は未完了。
- PyPI Integrity APIの対象Wheel個別URLは取得不可。HTTP 404や全配布経路でのProvenance不存在とは断定していない。PyPI Filesの表示は独立確認済み。
- 実Stack、Reader、Approval、Installed Asset、Glue／Parquet、Indexed原文、Population、実Artifact、Qualificationは取得・検証していない。
- C.3の未列挙Field、Receipt、Kind、Digest Preimageを製品仕様または確定済み承認契約として補完していない。
- Source変更、Test、Terraform操作、CI、認証試験、Dependency導入、Decoder起動、AWS／Elastic実環境操作は実施していない。

## 20. Final Research Status

**RESEARCH_COMPLETED**

- 担当Source候補：6件
- 局所Source契約：6件
- 新規Source候補：0件
- ACG-13統合実装可能：0件
- U10に基づく一体保留：6件
- 外部契約：6件
- 環境確認：6件
- Runtime Evidence：5件
- 未確認：1件
- 新規必須Owner Decision：0件

RC06-S01〜S06の局所仕様を保持し、Template確認権限のVersion別経路、共通Moduleの環境対応、未定義Fieldの拒否、原文Digest境界、PyPI Provenanceの差分を具体化した。

ACG-13の完全な非活性Source契約は、X01〜X06の正式な接続・Schema・供給条件が未成立のため一体保留を継続する。SOURCE_IMPLEMENTED、SOURCE_COMPLETE、RUNTIME_VERIFIED、PRODUCTION_QUALIFIEDのいずれも今回の調査完了から導出しない。

# Research Round 3 — R3-05 / SA05

## 1. Execution Status

- 担当調査：`RESEARCH_COMPLETED`
- 直接実装・Git格納の総合判定：**`PILOT_REQUIRED`**
- 標準ChatGPT GitHub App単独：`UNSUPPORTED_WITH_AVAILABLE_ROUTE`
- Dots内部サブエージェントによる通常Git Push：未実証
- Implementation Authority／Governance Authority：ともに`CLOSED`
- Source：`SOURCE_INCOMPLETE`
- Runtime：`RUNTIME_NOT_VERIFIED`

標準GitHub Appの参照能力、別途提供されるファイル操作・GitHub API関連機能、通常Gitクライアントによる格納能力は別物である。後二者の存在または機能説明だけでは、指定Branchへの通常Commit／Push成立を証明できない。

本調査ではSource変更、ファイル作成・編集、Git操作、認証試験、権限試験、コマンド実行、Pilot、実効モデル確認を行っていない。

## 2. Assigned Scope

R3-05の対象は、確定済み実装指示書に従い、Codex、ChatGPT Work、通常ChatGPT会話を経由せず、Dots内部サブエージェントが直接Source変更からGit格納までを担当できる条件の確定である。

22 Capability、3実装方式、APIと通常Pushの相違、既存Governanceとの整合、最小操作確認、独立Pilot案を調査した。

Source候補31件の実装充足評価、共有ファイルの最終分割、技術設計、実装担当決定は対象外。R3-05は他担当の起動・調査の前提条件ではない。

## 3. Reference Documents and Source Access

| ID | 資料 | 取得・利用状況 |
|---|---|---|
| D01 | MASTER INSTRUCTION — DOTS v1.2 | §§0–8、13、15–19を原文取得 |
| D02 | AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf | 原文取得。特にpp.2–3、7–9、11を独立確認 |
| D03 | Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md | §0、Part I §§1・8、Appendix G、保持されたPart II §§3・8を原文確認 |
| D04 | dots調査結果(1).md | Round 1 C01、既存Writer境界を再利用 |
| D05 | dots調査結果Part2.md | Round 2 C01・C02、Tree、Binder／Handoff、CR16を再利用 |
| D06 | 固定Commit、AGENTS.md、Ownership Catalog、既知の有効Workflow 7件 | 固定SHA指定で独立確認 |
| D07 | OpenAI公式Help、Release Notes、公式System Card | 新規取得 |
| D08 | GitHub公式REST、GraphQL、Git操作・保護・Actions資料 | 新規取得 |
| D09 | 現在提供されている公開可能な機能説明 | 静的参照のみ。実効許可・実行結果ではない |

D03の指定Content SHA-256は`857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581`。指示書記載値であり、今回は再計算していない。

R5管理ZIP、図面、9種類の設計資料はWorkspace・Git転送仕様の直接根拠ではないため独自のArchitecture再調査を行っていない。Batch 11B-3実行報告全文、Round 1・2統合監査全文、OD-R01〜09原文すべての独立再取得も行っていない。D01の承認済み状態とD04・D05の関連記録を利用し、それ以外の承認内容は推定しない。これらに依存する個別技術判断、追加Writer権限は確定していない。

## 4. Fixed Commit Verification

- Repository：`takayuki-ishida-engineer/aws-terraform-portfolio`
- 指定Branch：`claude/preimpl-option-c-20261211`
- [固定Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)：`53b654884e472e1f8029566f771d23cb9a6ff5fb`
- Commitメッセージ：`Implement Batch 11B-3 remaining source contracts`
- 取得したCommit差分：15ファイル
- [固定Source](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- Tree SHA：`ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`（D05 L3035再利用。今回のCommit取得結果からの独立再取得ではない）
- Recursive Tree：2,138 entries、1,674 Blob、truncated=false（D05 L3782、4532再利用）

| Repository Path | 独立取得したGit Blob SHA |
|---|---|
| `AGENTS.md` | `f5fda22fc8c78bddb453b86b1359dde360608e56` |
| `infra/catalog/ownership.json` | `6699e321f6fa61de519726fad7dc782f547cbba2` |

両BlobはD03 §1の記録と一致した。固定Commitの取得は、そのCommitが現在も指定Branchの先端であること、実Checkoutが存在すること、Push権限があることを証明しない。Branch HEAD、実効権限、ローカル状態は照会していない。

## 5. Reused Previous Evidence

| 既存ID | 再利用事項 | R3-05での扱い |
|---|---|---|
| C01 | 実Checkout、Branch、HEAD、Parent、Tree、Origin、清浄性、Workflow、Open PR | 実装開始時の新鮮な確認が必要。固定Source参照だけでは代替不能 |
| C02 | Exact Path、Blob、Mode、Owner、FU、Writer、Protected Purpose | 既存68ファイルの権限を新Batchへ移さない |
| C03 | Reader、Launcher、Broker等の実効接続境界 | Git認証・実装主体の成立とは別契約。既存権限を流用しない |
| CR16 | Binder／Handoffの共有競合 | 同一ファイルの分散編集を認めない |
| I08 | Producer／Consumer、共有差分、最終整合 | 最終格納単位を決める入力。SA06の結論を先取りしない |
| O-02、O-13、O-21 | Protected Source、Writer・Ownership変更 | D02の個別Decision要件を維持 |

D03の旧開始Commit `3851c3f6b6ff63f216780f6247ea702ced2748ae`、旧Tree、旧実装命令、使用済みの正常Push承認を新Batchへ転用しない。

## 6. Newly Investigated Delta

1. OpenAI公式資料は、標準GitHub AppについてRepository参照専用と明記している。
2. dot専用Cloud Computer、許可された接続コンピュータ、個別のクラウド実行環境は区別される。dot専用Computerの存在と、内部サブエージェントに永続・共有されたGit Checkoutの存在は同義ではない。
3. 現在の機能説明には、ファイル作成・編集、GitHubのBlob／Tree／Commit／Ref操作に対応する機能がある。ただし、実効許可も通常Git Push経路も証明されていない。
4. GitHubには単一Commitへ複数ファイルを含める公式APIが存在する。一方、D03はAPI Commitへの代替を明示禁止している。
5. D02はChatGPTを第一担当として実装役割も許容しているが、Dots内部Astraを既存Codex Taskの権限保持者とみなす規定は確認できない。
6. したがって、技術的な実行可能性、正式な実装主体の指定、Repositoryの実効保護、個別Writer権限を別々に成立させる必要がある。

## 7. Evidence Register

以下のF系列はすべて固定Commit `53b654884e472e1f8029566f771d23cb9a6ff5fb`。O系列は2026-12-16調査時の公開版、G系列RESTは公式掲載例のAPI version `2026-03-10`を含む参照資料。実際の接続機能が使用するAPI Versionは未確認。

| Evidence ID・Source Type | 参照位置・Field | 証明できる事項／証明できない事項 | 関連 |
|---|---|---|---|
| P01・OWNER_POLICY | D02 v19.1 pp.2–3、§03 | Phase 02と検証工程分離、Git識別情報・結果確認の区別。個別実行権限は証明しない | C01 |
| P02・OWNER_POLICY | D02 pp.7–9、§06、06A、L364–370、388–406、466–479 | ChatGPT第一担当、Owner責任、独立性、個別Decision、通常Pushの境界。Dotsへの自動権限移転なし | C01/C02、O-02/13/21 |
| P03・APPROVED_SPEC | D03 v1.0 L7–40、193–204、805–807、958–966、1132–1140 | 既存Checkout前提、API代替禁止、一時Identity、単一通常Commit／Push、即終了。新Batch権限ではない | C01/C02、I08 |
| F01・FIXED_SOURCE | [AGENTS.md L20–47](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md#L20-L47)、L594–665 | 現行Owner指定Policy優先、個別権限、拒否時停止、既存検証・PR規則。現在の実効許可なし | C01/C02 |
| F02・FIXED_SOURCE | [ownership.json L9–35](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L9-L35)、L4422–4431 | `writer_authority`、`writer_catalog`、CI-INT、GUARD-01は設計・排他境界。指定Branchへの権限ではない | C02、CR16 |
| F03・FIXED_SOURCE | [有効Workflowディレクトリ](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb/.github/workflows)、詳細は§8.4 | 既知7件のSource Trigger。将来のOpen PR・実効設定は証明しない | C01 |
| R01・PREVIOUS_REPORT | D04 L570、1469、D05 L896、3035、3068、4323、5133–5134 | 既存Checkout確認、共有Writer競合、Tree。最新の実行環境ではない | C01/C02、CR16 |
| O01・OPENAI_OFFICIAL | [Connecting GitHub to ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt)「Can I push code, updates, or PRs…?」 | 標準AppはRead-only。別経路一般の不可能性までは証明しない | 001、015–016 |
| O02・OPENAI_OFFICIAL | [Getting started with your dot](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot)「Can my dot use my own computer?」「Can my dot use Codex cloud environments?」 | dot専用Cloud Computer、任意のローカル接続、別Task経路の存在。共有Git Checkout保証なし | 004–012 |
| O03・OPENAI_OFFICIAL | [Managing dots in ChatGPT workspaces](https://help.openai.com/en/articles/20001554-managing-dots-in-chatgpt-workspaces)「Local computer access」「Cloud computer settings」 | コンピュータ、コマンド、ネットワークに設定依存性がある。対象個人環境の設定値は証明しない | 004–012 |
| O04・OFFICIAL_RELEASE | [ChatGPT release notes](https://help.openai.com/en/articles/6825453-chatgpt-release-notes)「Meet your dot」、2026-12-02掲載項目、[Expanding Dots to ChatGPT Plus](https://deploymentsafety.openai.com/expanding-dots-to-chatgpt-plus/introduction) Introduction | dotのComputer・委譲機能。内部担当ごとのGit書込保証なし | 007–009、024 |
| G01・GITHUB_REST | [Contents](https://docs.github.com/en/rest/repos/contents#create-or-update-file-contents) `path/sha/branch/author/committer` | ファイル単位更新と競合条件。複数Pathの単一Commit保証なし | 014–017 |
| G02・GITHUB_REST | [Blobs](https://docs.github.com/en/rest/git/blobs)、[Trees](https://docs.github.com/en/rest/git/trees)、[Commits](https://docs.github.com/en/rest/git/commits)、[Refs](https://docs.github.com/en/rest/git/refs#update-a-reference) | `base_tree`、`tree[]`、`parents`、`author`、`committer`、`sha`、`force`。Gitオブジェクト格納とRef移動は別操作。通常Pushではない | 003、010、013–019 |
| G03・GITHUB_GRAPHQL | [Commits](https://docs.github.com/en/graphql/reference/commits) `createCommitOnBranch`、`CreateCommitOnBranchInput` | `fileChanges`、`expectedHeadOid`、認証主体によるCommit。任意Author／Committer指定不可 | 013–017 |
| G04・GITHUB_OFFICIAL | [Pushing commits](https://docs.github.com/en/get-started/using-git/pushing-commits-to-a-remote-repository)、[Authentication](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github) | 通常Push、Branch指定、非Fast-forward拒否、Git認証の別途必要性。現環境の実効認証なし | 011–018 |
| G05・GITHUB_OFFICIAL | [Protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)、[Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) | 更新制限、署名・PR・保護要件。対象Repositoryの実効設定は未取得 | 020、022 |
| G06・GITHUB_OFFICIAL | [Events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) `push/pull_request/pull_request_target/synchronize` | PR更新時の間接起動可能性。実際のOpen PR有無は未確認 | 021 |
| G07・GITHUB_OFFICIAL | [Configuring Git to handle line endings](https://docs.github.com/en/get-started/git-basics/configuring-git-to-handle-line-endings) Global／Per-repository settings | 改行変換の可能性。実際のByte保持は未実証 | 010 |
| A01・PROVIDED_CAPABILITY | 現在提供されているファイル操作・Repository参照・GitHub API関連機能の公開可能な範囲 | 機能の説明上の存在。実効許可、認証、成功、永続性を証明しない。非公開内部情報・個別識別子は記載しない | 001–022 |

SA05の判断は既存ACGすべての格納工程に共通する。X01〜X10の個別外部製品契約は変更しない。

## 8. Technical Findings

### 8.1 Capability Evidence Matrix

ID欄の001〜024はすべて`R3-05-`を接頭辞とするローカル調査明細。既存Source候補のIDではない。

分類は対象機能についての主要判定を1つ付与した。`DOCUMENTED_SUPPORTED`は記載した範囲のみ。`AVAILABLE_BUT_UNVERIFIED`は機能説明が存在するが実装経路として未試験。いずれも今回の実行許可を意味しない。

| ID | Capability | 主要判定 | Evidence・成立範囲／不足 |
|---|---|---|---|
| 001 | Read-only Repository access | DOCUMENTED_SUPPORTED | O01、F01–03。許可されたRepositoryを参照可能 |
| 002 | Fixed Commit access | DOCUMENTED_SUPPORTED | F01–03、G02。指定SHAに固定した本文取得済み |
| 003 | Tree and Blob access | DOCUMENTED_SUPPORTED | G02、D05、F01–03。Treeは既存証拠、Blobは独立確認。現環境からの全Tree再取得とは区別 |
| 004 | Workspace file creation | AVAILABLE_BUT_UNVERIFIED | O02–03、A01。ファイル操作機能あり。対象Workspaceの実効書込み未確認 |
| 005 | Existing file editing | AVAILABLE_BUT_UNVERIFIED | 同上。既存ファイルの権限・保全未実証 |
| 006 | Multi-file editing | AVAILABLE_BUT_UNVERIFIED | A01。複数ファイル操作と全変更の不可分性は別 |
| 007 | Persistent workspace | UNKNOWN | O02–04。Computerの存在は再接続・別起動後の同一Checkout保持保証ではない |
| 008 | Shared workspace | REQUIRES_CONTROLLED_PILOT | O02–04。複数内部担当が同じ作業領域を参照できるか未実証 |
| 009 | Cross-subagent artifact visibility | REQUIRES_CONTROLLED_PILOT | 同じくPath、内容、世代、受渡しの一致を要する |
| 010 | Exact file content preservation | REQUIRES_CONTROLLED_PILOT | G07、G02。UTF-8、BOM、改行、末尾改行、Mode、無関係Byteの保持 |
| 011 | Git repository checkout | NOT_EXPOSED | 対象Repositoryの準備済み適合Checkoutは提示されていない。一般的なファイル操作は代替にならない |
| 012 | Git authentication | UNKNOWN | G04。App参照権限とGit transport認証は別。実効主体・権限未確認 |
| 013 | Git author／committer specification | REQUIRES_CONTROLLED_PILOT | P03、G02–03。前回の一時Identity方式を同一経路で再現できるか未実証 |
| 014 | Atomic multi-file commit | AVAILABLE_BUT_UNVERIFIED | G02–03、A01。GitHubに複数Pathを1 Commitにする機能あり。許可された通常Git経路の成功未実証 |
| 015 | Branch-specific write | REQUIRES_OWNER_APPROVAL | P02–03、G01–05。Branch指定機能と対象Branchの実効許可を区別 |
| 016 | Normal push | REQUIRES_CONTROLLED_PILOT | O01、G04、P03。標準Appでは不可。Computer上の通常Gitは別途実証対象 |
| 017 | Expected base commit protection | AVAILABLE_BUT_UNVERIFIED | G02–04、A01。期待SHAを扱うAPI機能あり。通常Pushでの厳密な旧SHA一致保証は別 |
| 018 | Remote update result | REQUIRES_CONTROLLED_PILOT | G04、P03。正常・拒否・不明を実際のPush応答から区別する必要 |
| 019 | Commit SHA reporting | AVAILABLE_BUT_UNVERIFIED | G01–03、A01。SHA返却機能あり。通常Gitで作成した新Commitの報告は未実証 |
| 020 | Branch Protection compatibility | UNKNOWN | G05。実効Ruleset、更新主体、署名条件、保護を未確認 |
| 021 | Workflow Trigger visibility | DOCUMENTED_SUPPORTED | F03、G06。固定Source上の既知Triggerを確認。将来の全実効Triggerとは別 |
| 022 | Simultaneous write conflict prevention | NOT_EXPOSED | 共通Workspace・Index・Branchの排他を自動保証する専用機能は確認できない |

22件の機能分類内訳：

- DOCUMENTED_SUPPORTED：4件（001、002、003、021）
- DOCUMENTED_UNSUPPORTED：0件
- AVAILABLE_BUT_UNVERIFIED：6件（004、005、006、014、017、019）
- NOT_EXPOSED：2件（011、022）
- REQUIRES_OWNER_APPROVAL：1件（015）
- REQUIRES_CONTROLLED_PILOT：6件（008、009、010、013、016、018）
- UNKNOWN：3件（007、012、020）

標準Appに限定したWrite／Commit／Pushは`DOCUMENTED_UNSUPPORTED`である。016は標準App以外のComputer経路も含む直接実装全体を評価しているため、Pilot分類とした。

### 8.2 Read／Write Boundary・Workspace Sharing Assessment

| 経路 | 確認できた範囲 | 本件で未成立の条件 |
|---|---|---|
| 標準ChatGPT GitHub App | 許可Repositoryの検索・参照 | Source編集、Commit、Push、PR書込み |
| dot専用Cloud Computer | 公式に存在。ファイル・コード作業の一般能力 | 内部担当への同一Checkout提供、永続性、Git実効認証、ネットワーク、通常Push |
| Ownerの接続Computer | 明示的に接続を許可した場合のファイル作業 | 内部担当だけで処理できる経路か、別Taskを伴わないか、対象Checkout・実効許可 |
| Codex Cloud／ChatGPT Work | 別の正式な実行形態が存在 | D01により本件では利用不可 |
| ファイル受渡し・保存領域 | 成果物の受渡しという機能とGit Working Treeは別 | `.git`、Index、Mode、原子性、同時編集排他の保証なし |
| GitHub API関連操作 | Blob、Tree、Commit、Ref操作の機能説明 | 標準Appと同一の許可経路とは確認できず、通常Git Push要件にも不一致 |

同じ固定Commitを複数担当が読めることは、変更中のファイルを共有できる証拠ではない。同じComputerを利用できても、同じWorkspace、同じCheckout、同じIndex、同一時点の内容、排他制御まで保証されたことにはならない。

### 8.3 Git Delivery Feasibility Matrix

| 格納方式 | 複数Pathの単一Commit | Base制御 | Identity | 通常Push要件 |
|---|---|---|---|---|
| 標準GitHub App | 不可 | 参照のみ | 対象外 | 不成立 |
| Contents API | 原則1 PathごとのCommit。複数回更新は途中状態を公開し得る | 更新対象のBlob SHA。Branch先端固定とは別 | API仕様に指定Fieldあり。個別連携の対応は未確認 | 不成立 |
| Git Database REST | 複数Blobを含むTreeから1 Commitを作成可能。Ref更新は別操作 | 親CommitとBase Tree、RefのFast-forward制約。公式RESTの更新Fieldだけで厳密な旧SHA一致とは断定不可 | 公式APIにAuthor／Committer Fieldあり。提供機能側の任意指定は未確認 | 不成立 |
| GraphQL `createCommitOnBranch` | 複数のFile Changesを1 Commitに集約可能 | `expectedHeadOid` | 認証主体。任意Author／Committer指定不可 | 不成立 |
| 適合Checkout上の通常Git | 選択した複数Pathを単一Commitにまとめる設計が可能 | 固定開始点、直前のRemote一致、非Fast-forward拒否、排他が必要 | 一時的な承認済みIdentityを要する | 唯一の既存契約適合候補。未実証 |

**Atomic Commit、Ref更新、通常Pushは異なる。** RESTではオブジェクト生成が成功してもRef更新で拒否され得る。複数ファイルが1 Commitに入ることと、そのCommitが指定Branchへ正常格納されたことも別である。

通常の非Force Pushは一般に非Fast-forwardを拒否する。しかし、そのことだけで「承認時の固定SHAが、更新直前にも必ず現行先端である」という厳密な期待値条件すべては保証されない。Branch削除・巻戻し・第三者更新等を防ぐ運用上の排他と実効保護が必要。厳密な条件を証明できない場合、Force系の操作やAPIによる代替は行わず停止する。

### 8.4 Workflow Trigger visibility

D03の既知7ファイルについて、固定SourceのTriggerとBlob一致を独立確認した。以下のSHAは一意参照用の先頭12桁。

| `.github/workflows/`配下 | Blob短縮値 | 固定Source参照位置・Trigger |
|---|---|---|
| `aws-emulator-contracts.yml` | `3581fa19f29f` | L2–6、PR→main／integration/**、push→main |
| `aws-emulator-rehearsal.yml` | `c9f800326a0c` | L10–23、mainの対象Path変更、manual |
| `aws-emulator-verification.yml` | `dc2c95a5405e` | L2–8、manual |
| `integration-full-ci.yml` | `0ad43e569a42` | L3–5、PR→指定integration Branch |
| `integration-premerge.yml` | `3fbdcb00c785` | L2–5、PR target→integration/**、synchronizeを含む |
| `pr-safety-ci.yml` | `71677711b8a3` | L12–14、PR→main／integration/** |
| `terraform-offline-ci.yml` | `a004af98fa07` | L16–19、workflow_call／manual |

固定7件には指定先行Branchへの直接Pushを対象とする明示的push Triggerは見当たらない。ただし、指定BranchをHEADとする既存PRがあれば、Pushが`synchronize`を発生させる可能性がある。PRの対象Branch側の定義や実効設定も関係する。

したがって「CIが起動しない」とは未確定。実装時に全適用Workflow、既存Open PR、関連設定、外部自動化の影響が判別できなければ停止する。

### 8.5 Method A／B／C Comparison

| 評価軸 | A：複数担当・排他File Set・単一格納 | B：独立Branch・承認済み統合 | C：単一担当・順次変更・単一格納 |
|---|---|---|---|
| Workspace依存 | 共有Checkoutまたは厳密な受渡しが必要 | 各担当の隔離Checkoutと統合領域が必要 | 1つの適合Checkout |
| 認証依存 | 格納担当のみGit権限に限定可能 | 各Branchへの書込み・統合権限が必要 | 1主体に限定可能 |
| File競合 | 同一Pathの重複禁止。共通Index競合に注意 | 統合時に競合が判明し得る | 同時編集なし |
| Binder／Handoff | 専任1 Writerへ集約 | Branchごとの別編集で競合しやすい | 同一担当が順次統合。ただし所有権は別途必要 |
| Artifact受渡し | Base、Path、Blob、Mode、世代照合が必要 | Branch／Commit／Tree単位 | 同一Checkout内で完結 |
| Base Commit整合 | 全担当同一Base。途中更新禁止 | Branchごとの派生親と統合Baseが必要 | 単一Baseを維持しやすい |
| Partial Commit防止 | 全担当完了後に単一格納担当が集約 | 中間Commit・中間Branchが存在 | 全許可差分を1 Commit化しやすい |
| Push失敗 | 集約済みLocal Commitの状態を維持し停止 | 一部Branchのみ格納済みになり得る | Local CommitとRemote結果を分離して停止 |
| Branch Protection | 指定Branchに対する1主体の適合 | 各Branchと統合先の保護全件に依存 | 指定Branchに対する1主体の適合 |
| Workflow Trigger | 最終Pushと既存PRに注意 | Branch作成・複数Push・統合で増加 | Push回数を最小化可能 |
| Governance | 排他Manifest・引渡し・統合責任を追加 | 現行の別Branch禁止・統合禁止に抵触 | 既存単一格納契約に最も近い |
| Owner承認負担 | 中～高 | 高 | 相対的に低い |
| 実装時間 | 独立差分に並列効果。統合待ちあり | 並列可能だが統合と承認コスト大 | 順次処理。受渡し待ちなし |
| 失敗時復旧 | 共有作業差分の帰属確認が必要 | 複数Branchの残存状態を再調停 | 同一Workspaceを保全できれば比較的単純 |
| Phase 02整合 | 追加の排他・受渡し契約とPilot後に条件付き | 現行条件では不成立 | 既存規則を維持する場合の第一候補 |

**方式別判定：**

- Method A：`PILOT_REQUIRED`。共有・受渡し・排他の追加証拠が必要。
- Method B：`UNSUPPORTED_WITH_AVAILABLE_ROUTE`。現行の単一指定Branch、別Branch禁止、Merge禁止を維持したままでは成立しない。
- Method C：`PILOT_REQUIRED`。実装主体、適合Checkout、通常Pushが成立すれば、最も少ない追加契約で実施可能な候補。

実測所要時間や並列化の短縮率は取得していない。方式の正式決定は行わない。

## 9. Architecture and Policy Consistency

### 9.1 Governance Delta

D02 §06では、ChatGPTは調査・設計・実装・検証・CI・レビュー・文書を許可範囲内で担当する第一担当。Codex／ClaudeはChatGPTで実行不能な作業、独立性、重大な不確実性への対応で委譲される主体である。

D02 §06AにはBatch 05E以降の各Codex Taskについて、承認済みExact Files、固定開始点、指定先行Branch、通常Commit／Push、成功直後終了の制限がある。これはCodex Taskの制限であり、Dots内部Astraへ承認済み権限を移転する条項ではない。

F01にはv18.0時点の役割・終了条件や旧手順が残る。一方L30–47はOwnerが現行指定するPolicyの優先、実質的変更時の整合、矛盾時の停止を要求する。D03 Part II §3ではPhase 02限定で検証義務の延期が明記されたが、旧Batchの例外を自動延長できない。

**判断：**

- Dots内部AstraをChatGPT第一担当の実装経路としてOwnerが明示的に認定し、既存の通常Git、単一Branch、既存Writer、Guard、非検証、即終了等をすべて維持する場合、D02本文から恒久的MASTER POLICY改訂が必須とは断定できない。Batch限定Decisionで対応できる可能性がある。
- ただし、その認定、既存Codex Task条件の準用、AGENTSとのPhase 02限定の差分、責任分担、適用期限の明示は必要。現時点で承認済みとは扱えない。
- API Commitへの置換、複数Branch作成・統合、恒久的な担当変更、Writer権限の変更、保護・検証・承認条件の変更を伴う場合、単なる担当名の変更ではない。上位PolicyとRepository統制に対する正式な変更判断が必要。既存禁止事項をBatch文言だけで迂回しない。
- 実装者による自己点検はIndependent Reviewではない。別内部サブエージェントという名称だけでも独立性は成立しない。実装・格納に関与しない主体、その証跡への独立アクセス、利益相反・自己承認の排除を後続の承認済みレビュー工程で確保する。

### 9.2 Architecture整合

実装経路変更によってSTG／PROD基準、DEV縮小、26-root、6 KMS Domain、M2a、Q3、Kustomize=false、既存State Address・Resource Identity、Activation Guard、承認消費境界を変更しない。

Cloud Computerの利用を、AWS／EKS／SaaS操作、依存関係導入、CI実行、Runtime Authority取得の許可と解釈しない。

## 10. Exact Source Contract

Portfolioへの新規Function、Field、Schema、ソース変更契約は**Not Applicable**。本担当は格納主体と経路を評価するためである。

将来の実装指示書に必要な格納契約は以下。

1. **固定入力**：Decision ID、対象Repository、完全なBranch名、固定Commit／Tree／Parent、仕様Version、SHA-256、Exact Path・Base Blob・Mode・変更目的、既存Writer、ACGと一体変更条件。
2. **開始条件**：実効権限、既存の適合Checkout、清浄性、Origin一致、現行Remote Ref一致、保護・Guard・Workflow・PR条件成立。権限を得るための変更は禁止。
3. **編集境界**：承認済みPathのみ。既存Guard、Writer、Mode、無関係Byteを保全。共有Pathごとに1編集責任者。未確定技術事項を実装者が独自決定しない。
4. **一体変更**：同一ACGの必須Producer／Consumer／Caller／比較条件が不足した場合、その不可分単位を格納対象から除外し、不足を報告。独立して成立する別単位のみ、次回の明示された継続規則に従う。
5. **格納**：許可された実変更だけをPath単位で選択し、承認済み一時Identity、単一通常Commit、単一指定Branchへの通常Push。変更ゼロならCommit／Pushなし。
6. **結果**：Commit SHA、親、変更Path、Identity、既知のPush応答、残存差分・未解決事項を区別。正常Push後は即終了。失敗・不明時は追加Mutation、再送、別経路修復禁止。
7. **終了**：限定権限の終了、PR・Merge・CI・追加Readback・次Batch着手なし。後続の独立確認は別Decision。

前回の68 Path上限、個別承認、Commitメッセージ、Identityを次Batchの確定入力としては扱わない。

## 11. Producer / Consumer / Caller Mapping

| Producer | Consumer／Caller | Interface・成立条件 |
|---|---|---|
| Owner | Main Astra | 方針、実装主体、許可／禁止、期限、終了条件 |
| Main Astra | 実装担当 | 版固定の詳細仕様、Exact Manifest、ACG、既存Writer、未解決時の規則 |
| SA06の独立調査結果 | Main Astra | I08、共有Path、Atomic Change、既存実装重複、Protected Scope |
| 実装担当 | 単一格納担当 | Base Commit／Blob／Mode、正確な変更内容、担当帰属、未完了単位。Cでは同一主体 |
| 単一格納担当 | Git Remote | 適合Checkout、単一Commit、承認済み通常Push、指定Branch |
| Git Remote | 格納担当・Owner | 実際の結果と既知のCommit ID。応答不明を成功としない |
| 格納済み固定Source・後続CI Evidence | 独立Reviewer | 実装担当と分離した後続Gate。今回未実施 |

実装担当をGit格納責任者に指定しても、Terraform、KMS、Binder、Handoff、Runtimeの既存Writer権限が付与されるわけではない。

## 12. Shared Source and Ownership

| 対象 | 固定証拠 | 制約 |
|---|---|---|
| `scripts/ci/draft_interface_binding.py` | D05 L2944、4140、Blob `48786dbf77ed726cef88a743c07655ed88720d88`、F02 L26–35 | CI-INT境界。複数ACGが関係しても単一編集責任者 |
| `scripts/local-workflow/handoff.py` | D05 L2951、Blob `37a959abf2c87f428c6984d93c39a9c4bb6a0d3a`、F02 L4422–4431 | GUARD-01、EXCLUSIVE_MAIN_ONLY。計画承認と先行Branchの実効書込許可を区別 |
| `AGENTS.md` | F01 | 権限獲得のため変更禁止 |
| `infra/catalog/ownership.json` | F02 | Catalog自体は実行権限を付与しない |
| `.github/workflows/` | F02、F03 | 既存有効Workflow変更、Trigger追加禁止 |
| Git Index／Branch Ref | P03、G04 | 同時Stage・Commit・Push不可。担当別File Setが排他的でもIndex競合は残る |

F02の`branch: main`、`CANDIDATE`、`R3_OWNER_APPROVED_FOR_PLAN`は、そのまま先行実装Branchに対する書込み承認を意味しない。実装主体の名称変更でこの不整合を解消しない。

## 13. Dependency and Conflict Register

| Conflict ID | Related Task／Source | Shared Interface | 衝突・依存 | Required Main Astra Decision |
|---|---|---|---|---|
| R3-05-CF01 | R3-06、F01、P02–03 | 実装主体とPhase 02 | Codex向け既存命令とDotsへの担当変更 | 適用主体・限定例外・非検証境界をOwner Decisionへ |
| R3-05-CF02 | R3-06、F02 | Binder／Handoff | 候補Catalog、main限定規則と指定先行Branchの差 | 実効Writer・Exact Purpose成立まで対象単位を保留 |
| R3-05-CF03 | R3-01〜04、06 | 共通Module／Binder／Handoff | 技術担当ごとの変更が同一Pathへ集中 | SA06のConflict Matrixに基づき単一編集責任者と整合順序を確定 |
| R3-05-CF04 | R3-06、P03、G01–03 | Git格納経路 | APIで単一Commit可能でも通常Push契約に不一致 | API代替を不採用。変更するなら上位契約の正式判断 |
| R3-05-CF05 | R3-06、F03、G06 | Push／Workflow | 直接push対象外でも既存PR経由のCI起動余地 | 実装開始時および格納前の非起動条件を確定 |
| R3-05-CF06 | R3-06、G04–05 | Baseと同時更新 | Fast-forward制約だけでは厳密な期待SHA排他を保証しない | 変更期間中の排他、Remote一致条件、不明時停止 |
| R3-05-CF07 | 全実装候補、P02 | Independent Review | 実装者の自己確認と独立受入の混同 | 後続の非実装Reviewerと証跡境界を正式指定 |

他担当が具体的にどのPathを採用し、どのACGを同時実装可能と判定するかは未確定。上記は必要な入力と衝突条件であり、他担当の結論ではない。

## 14. Classification Ledger

§8.1の22件に、独立Acceptanceを持つGovernance・外部契約2件を追加する。

- `R3-05-023`：Dots内部Astraを正式実装主体とする限定Decision。
- `R3-05-024`：標準App以外の許可された通常Git経路についての正式な機能・利用条件。

以下の各IDは主要分類を1つだけ持つ。集約表示7行、展開後24件。`R3-05-`は表中で省略。

| 主要分類 | ID | 件数 |
|---|---|---:|
| ALREADY_SATISFIED | 001、002、003、021 | 4 |
| SOURCE_READY | 該当なし | 0 |
| OWNER_DECISION_REQUIRED | 015、022、023 | 3 |
| EXTERNAL_CONTRACT_REQUIRED | 024 | 1 |
| ENVIRONMENT_CHECK_REQUIRED | 004、005、006、011、012、017、020 | 7 |
| RUNTIME_EVIDENCE_REQUIRED | 008、009、010、013、014、016、018、019 | 8 |
| UNVERIFIED | 007 | 1 |
| 合計 | 001～024 | 24 |

ここでの`RUNTIME_EVIDENCE_REQUIRED`は格納経路の独立Pilot実証を指す。PortfolioのAWS・EKS・SaaS Runtime検証ではない。Aを採用しない場合、008・009の実証はCの成立条件から除外可能。

**既存項目との対応・Delta**

| 既存項目 | ローカルID | Delta | 件数 |
|---|---|---|---:|
| 固定Source、C01の既取得部分 | 001、002、003 | CONFIRMED | 3 |
| C01のCheckout・保護・Trigger、C02のWriter・排他 | 011、015、017、020、021、022 | REFINED | 6 |
| 新たなWorkspace・Git経路・主体評価 | 004、005、006、007、008、009、010、012、013、014、016、018、019、023、024 | NEW | 15 |
| 計 | 001～024 |  | 24 |

新規Source変更候補：0件。既存38候補・13 ACG、暫定採用31候補・11 ACG、保留7候補・2 ACGを変更しない。上記24件をSource候補へ加算しない。

## 15. Implementation-ready Scope

**現時点で実装・格納可能と確定した範囲：なし。**

以下は将来の明示承認後に実装担当へ限定して許可する最低限の操作確認案である。今回は未実施。

| 時点 | 操作確認 | 停止条件 |
|---|---|---|
| 編集前 | Repository、指定Branch、Originの取得・格納先、HEAD／Parent／Tree、Remote Ref、Tracked／Index／Untrackedの状態 | 不一致、汚染、不明、適合Checkoutなし |
| 編集前 | 実効Write Permission、Actor、Guard、Ruleset、Protected Path、Writer、FU、対象目的 | 権限不足、未承認、対象不明。試験書込みで確認しない |
| 編集前 | Exact Path、Base Blob、Mode、Symlink、既知生成物、既存Workflow、Open PR | 不一致、非検証Phaseで自動検証が起動し得る |
| 編集後 | 許可した変更範囲の静的目視、不可分単位の充足、無関係Pathなし | 変更漏れ、仕様不足、余計な差分 |
| Commit前 | 実変更Pathと選択済みPathの一致、Identity、Base、保護、Remote、排他 | 不明な変更、先端変動、権限失効 |
| Commit後・Push前 | 新Commit SHA、親、対象Path、Author／Committer、直前のRemote・Trigger条件 | 承認対象外のCommit、Base差異、CI誘発 |
| Push時 | 正常／拒否／通信結果不明の応答区分 | 成功後即終了。失敗・不明は追加操作せず報告 |

技術検証に該当するTest、Lint、Build、Formatting、検証用スクリプト、`git diff --check`、Terraform Init／Validate／Plan、Schema取得CLI、Runtime操作、CI、実装担当による新規技術調査は含めない。

形成済みCommitの識別・変更範囲確認と、Sourceの技術的成功を証明する検証を区別する。

## 16. Deferred / External / Environment / Runtime Scope

### 16.1 Blocking Conditions

- 正式な直接Git経路と利用条件を確定できない。
- OwnerがDots内部Astraを実装担当として承認していない。
- 適合する既存Checkout、対象Branch、実効Git認証が確認できない。
- Branch Protection、Workflow非起動、Guard、単一Writerを証明できない。
- 承認済みIdentity、複数ファイルの単一Commit、通常Push、結果報告を同一経路で実証できない。
- Aの場合は、共有Workspace、成果物の可視性、世代一致、排他の証明が追加で必要。
- 技術契約不足、保護拒否、既存承認の期限切れを迂回する必要がある。

個別Pathの権限不足は、そのPathと不可分な変更単位を止める。Repository全体の前提不成立、実際のCommit／Push Guard拒否、結果不明は全体停止条件とする。

### 16.2 Proposed Controlled Pilot

**提案のみ。実行・作成・認証・準備は一切行っていない。**

通常Gitを使う実行経路が公式に利用可能で、Ownerが別途Pilotを明示承認した場合に限る。公式に認められない経路を試験によって正当化しない。

| 項目 | 最小Pilot契約案 |
|---|---|
| 対象 | Portfolioと無関係なOwner管理の隔離Disposable Repository 1個。Fork・本体への接続なし |
| 実行方式 | 最初はMethod C。Dots内部担当1体だけ。別Task・Codex・Workへの委譲なし |
| 環境 | 専用の準備済み既存Checkout。Workflow、Open PR、外部Webhook、Deployment、Secrets、実システム連携なし |
| 権限 | Disposable Repositoryの必要最小限のContents書込み。管理権限、保護回避、Workflow変更、他Repositoryへの書込みなし |
| 指定Branch | Ownerが事前準備した非mainの専用Branch 1本。例`pilot/r3-05`。本調査では未作成 |
| Base | Ownerが事前に確定するCommit／Tree／Parentと対象Blob・Mode。架空SHAを使用しない |
| Dummy Files | 既存の非機密UTF-8テキスト2ファイル以上。例`sample-a.txt`、`sample-b.txt`。改行・末尾改行・日本語を含む正確な期待内容を事前指定 |
| 変更 | 既存2ファイルの指定文字列だけを変更。無関係な内容・Modeを保全 |
| 格納 | 承認済み一時Author／Committer。2ファイル以上を1つの通常Commitにまとめ、指定Branchへ非Forceの通常Pushを1回 |
| Commit確認 | Push前に新Commit ID、親、変更Path、対象Blob・Mode、Identityを確認。技術検証は行わない |
| 結果 | Pushの実応答を報告し即終了。別途許可された非実装ReaderがRemote Ref、Commit ID、親、Tree、変更ファイルの一致を独立確認 |
| 不許可 | Portfolioへのアクセス・変更、別Branch、PR、Merge、Force、API Commit代替、権限拡大、認証情報出力、CI、Test、Lint、Build、依存導入、実AWS等 |
| 失敗 | 変更を保全して停止。再送、修復、Reset、別経路への変更なし。曖昧な結果は独立照合まで不明 |
| 終了 | 1回のPush結果確定または停止条件成立で権限終了。権限撤回・廃棄はOwner管理の別操作。成功をPortfolio書込許可に転用しない |

**Method Aが必要な場合のみ追加する共有確認案：**

- 同じ隔離環境で、明示承認した複数担当に互いに異なるDummy Fileのみを割り当てる。
- 単一格納担当のみがIndex、Commit、Pushを扱う。
- 担当間で同一Base、変更内容、世代、未変更領域の一致を確認する。
- 共有ファイルへの同時書込み試験、競合を故意に発生させる試験は行わない。
- 受渡し不一致、不可視、他担当の差分消失、Index干渉の兆候があれば停止。
- Aの可否はCの成功だけでは確定しない。Cを選択するなら追加共有Pilotは不要。

**Pilot Acceptance：** 指定経路以外を使用せず、指定2ファイル以上だけが1 Commitに含まれ、承認済みBaseが親で、Identity・内容・Modeが一致し、指定Branchだけへ通常Pushされ、独立したRemote結果確認が一致すること。自動検証や権限逸脱がないこと。1項目でも不明なら合格としない。

## 17. Owner Decisions Required

| ID | 承認対象 |
|---|---|
| R3-05-OD01 | Dots内部AstraをD02 §06のChatGPT第一担当の実装経路として認めるか。対象Batch、期限、Actorの範囲 |
| R3-05-OD02 | Method CまたはAの選択、単一格納担当、共有Pathの編集責任者、独立Reviewerの分離 |
| R3-05-OD03 | 非Portfolioの隔離Pilotの実施可否、専用Repository・Branch・Base・Dummy Files・Identity・操作数・停止条件・費用0 |
| R3-05-OD04 | Pilotでのみ必要な認証・最小権限、独立Readback、追加共有確認の要否、終了後の権限撤回・廃棄責任 |
| R3-05-OD05 | 将来のPortfolio対象Exact Manifest、固定Base・Tree・Parent、変更目的、Writer、Protected Scope、対象ACG、一体変更条件 |
| R3-05-OD06 | Phase 02限定の検証延期、既存Codex Task条件の準用、AGENTSとの実質的差分、Guard・Workflow・非起動条件 |
| R3-05-OD07 | 一時Identity、単一通常Commit／Push、排他、失敗時保全、成功直後終了、後続独立確認の責任境界 |
| R3-05-OD08 | 既存枠外の方式が必要になった場合の上位Policy改訂要否。API代替・複数Branch・恒久的Writer変更を暗黙承認しない |

これらは承認候補であり、Ownerの既存Decision IDを変更するものではない。Pilot承認、Source実装承認、Git格納承認、Independent Review、Merge承認は別々の成立条件である。

## 18. Acceptance Criteria Evaluation

| Acceptance | 結果 |
|---|---|
| 22 Capabilityの独立分類 | 充足。§8.1 |
| 標準AppのRead-onlyと別経路の区別 | 充足。§8.2 |
| Workspace、永続性、共有、成果物可視性の区別 | 充足。未確認事項を明示 |
| 通常GitとContents／REST／GraphQLの比較 | 充足。§8.3 |
| A／B／Cの15評価軸 | 充足。§8.5 |
| MASTER POLICY、AGENTS、Writer、独立レビューの差分 | 充足。§9、12 |
| 最小操作確認と技術検証の区別 | 充足。§15 |
| 独立Pilot、停止条件、Owner承認対象 | 充足。提案のみ |
| Dots内部Astraの通常Push実効成功 | 未実証。今回の禁止範囲 |
| Portfolioの実装権限・格納権限 | 未付与。判定対象外 |

## 19. Errors, Limitations and Unverified Items

- 固定Commitの参照、対象Governance資料、既知Workflowの読取りに重大な取得障害は認められなかった。
- Tree SHAは既存報告から再利用した。新たな全Tree取得、実Checkoutの照合ではない。
- OpenAI公開資料から、特定のDots内部サブエージェントが永続的なGit Checkoutを直接利用し、指定Identityで通常Pushできるとの保証は確認できなかった。
- GitHub公式API機能の存在とDot側の実効利用許可、個別Repositoryの保護・書込み認可を混同していない。
- 実効Git認証、書込み権限、Branch先端、Open PR、Ruleset、Remote応答、ファイル共有・永続性・Byte保全は今回の禁止範囲のため実動作確認していない。
- 個別環境に必要な成立条件が見つからない場合は、Pilotを実施する前に当該経路を不成立として停止する。別製品への代替実行は行わない。
- 今回の調査結果は、Source完成、技術検証成功、Runtime実証、Production適格性を示さない。

## 20. Final Research Status

**`RESEARCH_COMPLETED` / `PILOT_REQUIRED`**

標準ChatGPT GitHub App単独では直接実装・通常Git格納は成立しない。別途確認されたファイル操作・GitHub API関連機能も、既存の通常Push契約を満たす証明ではない。

Codexを使用しない直接実装には、正式に許可されたComputer上の既存適合Checkout、Git認証、対象Branchの実効権限、単一格納責任、固定Base保護、既存Writer・Guard、非起動条件、通常Commit／Pushの独立実証が必要である。

Method Cが既存契約との差分を最小化できる候補。Method Aは追加の共有・排他実証が必要。Method Bは現行契約と不整合。

実装主体および方式の正式決定、Pilot、Source変更、Git格納、権限付与は行っていない。