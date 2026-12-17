**AWS PORTFOLIO / MASTER POLICY v19.1**\
2026-12-13 | GOVERNANCE

**01 / PURPOSE & AUTHORITY**

## 現行開発方針・完成定義

**AWS TERRAFORM & KUBERNETES PORTFOLIO**

## MASTER POLICY v19.1

2026-12-13｜全設計のSource完成と公開を目的とする現行Governance。Ownerの開発方針変更指示を反映し、過去の工程・評価・実装報告は管理対象から分離する。

> ### 絶対規則：検証フェーズ以外では検証・テストを一切実行しない。
>
> 調査・実装・整合・文書整備はSourceと公式仕様の読解、設計判断、許可された編集に限定する。実行検証は明示された検証フェーズでのみ行う。

### 完成条件

- 現行R5 Draw.io第1ページ、Technology Selection全22項目と全選択肢、Relationshipおよび技術設計契約をSourceとして充足する。選択肢は設定に従って実効的に分岐し、必要な外部サービス側の構成も含む。
- 完成Source、最終統合形、環境別構成、CI、独立レビュー、Owner承認、Main Merge、Documentationと構成図の一致を成立させる。
- Ownerが最終成果をLinkedInに公開した時点をPortfolio Completionとする。Source完成・Offline検証・実環境実証・Production Qualificationを混同しない。

### 管理原則

GitHubは実装Source・変更履歴・CI・Evidenceの唯一の正本。設計は現行統合管理ZIPと最新Owner承認済みDraw.io、進行と権限は本書を正とする。実装不足・未検証・外部入力・Activation待ちを区別し、PASSを捏造しない。

**適用：** Owner指示に基づく方針改訂。個別Writer権限、保護変更、Activation、実環境操作、最終Mergeの承認を一括付与するものではない。

> ### AWS First, Multi-Cloud Ready（Owner承認済み）
>
> 今回の完成対象はAWSに限定する。外部サービス、Kubernetes、Application、CI/CD等の共通機能は、Cloud固有のInfrastructure・Identity・Integrationから分離し、将来のAzure/GCPで再利用可能なSource構造とする。追加のCloud実装・実行検証は今回のScope外。詳細は04A・04B・06Aを正とする。

**02 / ROADMAP**

## 完成までの工程とGate

工程を順守する。前工程の成果とOwnerの必要な判断を確定してから進む。実装不足が後続工程で発見された場合は該当工程へ戻り、修正後に必要な検証を再開する。

| **工程** | **目的・終了条件** |
|---|---|
| **01 全体Source調査** | main全体・先行Branch全体・全追加/修正/削除/移動・最終統合想定を調査。Claudeによる追加調査を含む。Read-only、テストなし。 |
| **02 実装完成** | 外部サービスIaCを優先し、全体調査で確定した不足を解消。Source・設定・依存・Test Sourceを整備するが実行しない。 |
| **03 全実装充足確認** | R5・全22選択・全Relationshipとの静的照合。未解決事項を分類し、OwnerがSource充足を承認。実行検証なし。 |
| **04 技術検証** | Owner承認後、必要最小限のOffline検証を許可範囲内で実施。真のSource不具合は実装工程へ戻す。 |
| **05 全体統合整合・CI最適化** | 完成SourceにCI・Catalog・契約・Workflowを合わせる。正式承認を要する変更を確定。検証コマンド実行なし。 |
| **06 Local Full CI** | 完成した統合対象に対して正式Local Full CI。初回成功を目標。必要な再検証は許可する。 |
| **07 PR / GitHub CI** | 必要なPRを作成し、各固定HEADで必須CIを実行。実効Ruleset・保護・費用条件を守る。 |
| **08 独立レビュー・Main Merge** | 最終設計との一致、Evidence、変更範囲、安全境界を確認。Owner承認後に保護されたMergeとReadback。 |
| **09 DEV / STG / PROD** | 共通実装を参照し環境固有差分のみ完成。別PR、必要な検証・CIは専用検証工程に分離。 |
| **10 最終Documentation / 図** | Sourceのコメントと文書・構成図を整合。変更に伴う必須CIは明示的な検証工程に分離。 |
| **11 LinkedIn / Completion** | Ownerが成果と限界を確認し公開。実環境で未実証のものを運用済み・本番適格と表現しない。 |

**現在の開始点：** 全体Source調査。外部サービスIaCの完成を優先するが、部分修正だけで完了判定しない。

> **Phase 02 / 03 補足：** 共通機能とAWS固有接続の分離、Owner承認済みの設計契約（04A・04B・06A）を実装・静的充足確認に適用。Azure/GCP実装は工程に追加しない。検証・CIの工程とGateは変更しない。

**03 / PHASE CONTROL**

## 検証実行の絶対規則

> ### 実行検証は許可された検証フェーズのみ
>
> 検証フェーズ外では「軽量」「念のため」「既存の必須Check」「自動実行」を理由に例外を作らない。

| **区分** | **許可 / 禁止** |
|---|---|
| **調査・設計・充足確認** | Source/差分/Tree/既存ログの読取、公式Documentation・既存Schema・公開仕様の参照、静的な人間/AIによる照合は許可。新規のテスト、検証スクリプト、実行結果の生成は禁止。 |
| **実装・CI整合・文書** | 許可されたファイル編集、Test Source作成、契約・期待値・Workflow候補の作成は許可。テストや検証としての実行は一切禁止。 |
| **禁止コマンドの例** | terraform fmt（check含む）/ init / validate / test / plan、provider schema取得のためのCLI実行、pytest、unit/integration test、lint、Checkov、Trivy、Helm template、Kustomize build、git diff --check、Local CI、GitHub CI dispatch。 |
| **検証フェーズ** | Ownerの工程移行判断、固定Scope・HEAD・Tree・許可コマンド・終了条件の下で必要なOffline検証・CIのみ実行。実環境操作は禁止のまま。 |
| **自動Trigger** | 非検証フェーズでは、実行検証を誘発するPush・PR作成・Workflow dispatch等も行わない。WorkflowのTriggerをSourceから事前に読解し、不明なら停止。 |
| **証跡・Readback** | 既存証跡の閲覧、Gitの識別情報・変更範囲・書込結果のReadbackは実行テストとは区別する。新たな検証結果の生成を兼ねてはならない。 |

### フェーズ移行・失敗時

実行検証の開始には明示的なフェーズ移行が必要。検証でSource不具合が判明した場合、CI弱体化で通さず、実装フェーズへ戻して修正する。検証フェーズへ戻った後に影響範囲を再検証する。

Repositoryの既存指示に非検証フェーズでの必須テストが記載されている場合、本書の方針との矛盾を記録し、正式な契約変更まで該当操作を保留する。Guardを別経路で迂回しない。

**適用範囲：** PortfolioのSource・構成・CIに対する実行検証。本管理PDF等の成果物の体裁確認やファイル保存確認はRepositoryの技術検証には該当しない。

**04 / SOURCE & CONFIGURATION**

## 全体調査・実装・設定の完成条件

### 全体Source調査

main、先行実装Branch、追加・変更・削除・移動全件、変更なしの関連Source、Protected Patch、Workflow候補を対象とする。固定Base/HEAD/Treeを記録し、最終Main統合想定の依存・競合・欠落を調査する。対象一覧と未調査範囲を明示する。

成果：Architecture Coverage、Technology Selection、Root/Module/Resource/Provider、設定、依存・接続、State/Writer、Security、CI保証、環境共通化、保護変更の各Register。FindingはSource path・根拠・影響・修正案・優先度・分類を含め、実装計画に統合する。

### 選択式構成と外部サービス

- ORは1選択のみ、ANDは必須を全て、OPTIONALは有効/無効、CONTEXTは適用条件に応じる。tf内のcount/for_each等による実効分岐、Root間の型付き受渡し、非選択経路の排除、Provider初期化・認証を確認する。
- 選択に対応するAWS、Kubernetes、Agent、IAM、Secret参照、Network、Vendor API/設定、監視・通知・CI/CDまで一貫させる。公式Documentationと採用VersionのSchemaを根拠とし、不要な機能拡張はしない。
- 意図的なM2a null、Closed Draft、Activation Gateは保持する。Gateの背後に実装欠落がある場合は別途解消し、Gate解除や実環境接続を完成のために行わない。

### ダミー値・設定値

| **値の性質** | **規則** |
|---|---|
| **環境実値** | Account ID、Domain、IP、ARN、Tenant ID、Endpoint等の実値は入れない。非秘密のDummyまたは明示的nullを使い、DUMMY / EXTERNAL INPUTと置換場所をコメントで示す。例：000000000000、example.invalid、文書用IP。 |
| **設計値・固定値** | CIDR設計、Retention、Timeout、容量、Version、Checksum/Digest等は根拠ある値。公式配布物のHashを捏造しない。未確定値は理由を明示する。 |
| **Secret・Safety Gate** | 秘密値はGit/State/Plan/CI/Log/Evidenceへ渡さない。Terraformはメタデータ・参照のみ。実値は非追跡のlocal.auto.tfvars等の正式経路、Secretは別経路。Dummyによる実環境構築はFail Closed。 |

判定分類：SOURCE_COMPLETE / IMPLEMENTATION_GAP / DESIGN_GAP / CONNECTION_GAP / CONFIGURATION_GAP / INTEGRATION_CONFLICT / SECURITY_GAP / EXTERNAL_INPUT_REQUIRED / OWNER_APPROVAL_REQUIRED / ACTIVATION_BLOCKED / NOT_VERIFIED。

> **追加の設計契約：** 04A・04Bに従い、Cloud非依存の機能・型付き契約とAWS固有の接続を分離する。06AのSecret・Egress条件は独立した必須境界とする。

**04A / CROSS-CLOUD DESIGN**

## AWS First, Multi-Cloud Ready

2026-12-13 Owner承認済み | O-16改訂・O-25

### O-16 / External Services Root & Cross-Cloud Module Reusability

Cloud・Environment単位の単一External Services Rootを基本とし、今回は既存AWS Rootを維持する。Vendor共通設定/API処理とCloud固有Integration（AWS IAM/STS、CloudWatch、S3/Firehose等）を責務・Provider依存で分離する。将来のAzure/GCP側は各Cloud固有AdapterとRootを追加する方式とし、今回は実装・検証しない。

共通ModuleはCloud固有Resourceへの直接依存を避け、型付きInput/Outputから必要な情報を受け取る。Provider/Backend設定はRootで管理。Vendor Providerのみを必要とする共通ModuleにAWS Providerを不要に要求しない。Cloud固有Metrics、CloudTrail等のDetection Query、Identity、Storage、データ配送は共通処理から分離する。

既存のModule/Resource Address、State/Writer、Source Path、Catalog、CI保証を保全し、必要最小限のRefactoringに限定する。全Moduleのディレクトリ移動、Repository分割、Azure/GCP用の先行Stubは必須としない。既にCloud非依存のSourceを再構築しない。単一RootがProvider認証等の制約で成立しない場合は根拠を提示してOwnerに再判断を求める。

### O-25 / Technology Selection・Interface

既存technology_selection ModuleをEnum・Default・依存規則の単一正本とし、Selection Rootが環境の選択値を確定する。全22項目・全選択肢を維持し、ORは機能単位の排他、ANDは必須共存、OPTIONAL/CONTEXTは明示条件。Vendor全体を一律排他としない。Cloud固有Capabilityは共通契約から区別する。

既存Interface Catalog/Handoffを拡張し、各Terraform Root・Kubernetes Renderer・Vendor設定へ型付き契約を伝播する。選択の独立複製や別Handoff機構を作らない。Scope（Cloud・Project・Environment・対象Account/Region等）、Version、Hash、Producer、State世代・鮮度、Readiness、Writerを確認し、不一致・欠落・古い値はActivation時にFail Closed。M2aは独立したGateとして維持する。

HashiCorp VaultのInterfaceはhashicorp-vault-ref、既存vault-refはAWS Backup用として区別する。具体的なSchema・Protected Source・Writer所有JSON変更はO-02等の個別Decisionに従う。

> **完成境界：** AWSのR5/全22選択/全RelationshipのSource充足を維持。共通機能の再利用性は依存構造と契約の静的充足として確認し、Azure/GCPの動作保証・実環境実証は主張しない。

**04B / VENDOR INTEGRATION**

## 外部サービスの承認済み設計契約

2026-12-13 Owner承認済み | O-07・O-08・O-18・O-24・NEW-01

### O-07 / Elastic：ECK Self-managed

既存ECKによるElasticsearch/Kibanaを採用し、同一環境内のCluster共有を基本にLog Analytics（Data Stream・ILM）、AI Search（Vector Mapping・Embedding次元）、SIEM（Security Data Stream・ECS・Detection）のデータと権限を分離する。DEV/STG/PROD間で共有しない。Elastic Cloudの追加はScope外。必要なIsolationが成立しない場合はCluster分離を再判断する。

### O-08 / SIEM：Security Lake主経路・補完配送

AWS Security DataはSecurity Lakeを主経路とし、CloudWatch Logs由来の必要なデータをFirehose/Collector等で補完する。VendorごとのS3/SQS/HTTPS/Lake Formation等の公式対応、OCSF/ParquetとVendor形式の変換・Parser・CIM/ECS/CSE Mappingを確定する。非対応の場合は必要なAdapterを設計し、同一Eventの無条件な二重配送は禁止。既存CloudTrail Pollingとの重複も制御する。

### O-18 / Vendor Principal・IAM

Site/Tenant固有のPrincipal・Account・External IDは明示入力またはVendor生成値とし、捏造・無条件Defaultを禁止する。公式固定値は対象Scopeへの適合性を確認する。IAM Actionは公式仕様と対象サービスに限定し、包括的ReadOnlyAccessで代替しない。SolarWindsは公式IAM Policy、Principal、External ID、AWS Config依存を確定して既存Role Moduleを再利用する。

### O-24 / New Relic：Metric Streams主体＋必要なPolling

CloudWatch Metric Streamsを主方式、未対応サービスのみAPI Pollingとし、Namespace/Integration単位で重複を防止する。FirehoseはSecrets Manager参照による実行時認証、暗号化S3失敗Backup、分離した最小権限Roleを用いる。公式Version・Format・Endpoint・Secret契約、既存PULLからの移行とResource Replacementを確定し、未承認の実行はしない。

### NEW-01 / Sumo Logic：Secret非保存

Polling SourceのProvider-computed SNS通知URLの認証能力を確認し、Secret非保存を維持する。非保存の公式手段がない場合、Source ProvisioningをTerraform外の宣言的・冪等なAPI処理に分離し、安全な認証・所有権・Handoffを実装する。sensitiveのみでの対応、StateへのSecret例外は不可。URLの性質・安全な方式の確定前はActivation禁止。実際の漏洩が確認されたという意味ではない。

> Vendor固有のNative Detection・IAM・API・Transport等の残存Source不足は解消または依存Batchに明示して引き継ぐ。公開仕様の調査不足を恒久的な外部入力に置換しない。

**05 / INTEGRATION & CI**

## 全体統合整合・CI最適化

目的は最終Mainの全体整合と必要十分な品質保証。CIの通過自体を目的にしない。Source完成後は、正しいSourceに合わせてCI・Test契約・Catalog・Impact Map・Expected Counts・Workflow等を調整する。

| **方針** | **実行規範** |
|---|---|
| **保証範囲** | 重複・旧設計固有の固定値・過剰なMock組合せ・無関係なRegression等は統合・縮小候補。削減前後の保証範囲、代替Test、失敗モード、影響を明示しOwnerが正式承認する。 |
| **維持する境界** | Security、Secret、IAM、State/Writer、依存、選択分岐、供給網、Negative/Regression、保護・Licenseを弱めてPASSを得ない。固定Test数自体は目的としない。 |
| **Source固定** | CI整合は原則CI側変更のみ。実際のSource不具合は実装工程へ戻す。期待値を改変して誤った実装を合格させない。 |
| **PRサイズ** | 単一統合PRを優先検討するが、現行300ファイル上限は正式変更まで有効。調査で分割コスト、依存、CI能力、レビュー可能性を比較し、必要なら上限変更をOwner別Decisionで承認する。未承認なら最小Waveに分割。 |
| **Wave・実行回数** | 各Waveは最新main基準、依存成立、対象範囲固定、必要CI、独立レビュー、Owner承認、Mergeを経る。Local Full CI / GitHub CIは初回成功を目標。失敗時の修正・必要再検証は許可。 |
| **GitHub CI・保護** | 無料Runner、最小権限、固定SHA、許可Trigger、Required Check、Conversation Resolution、Linear History、実効Rulesetを維持。High-risk/全体統合はFULL。重複起動なし。Timeout原則60分、既存承認済み例外のみ維持。 |

### Main Merge直前の独立レビュー

主目的はR5・正式設計と最終Sourceの一致、統合後の構成・依存・意図しない変更の確認。固定Base/HEAD/Tree、CI Run/Attempt、必須Check、未実行/失敗/取消、Security境界、Owner承認の最小受入監査も維持する。新規の包括調査やテストをここで繰り返さない。

実装者の自己レビューを独立レビューと呼ばない。必要に応じ別環境またはCodex/Claudeへ依頼する。新たな不具合発見時は前工程へ戻す。MergeはOwnerの明示承認後、通常Squash MergeとReadback。

**06 / GOVERNANCE & SAFETY**

## 権限・安全契約・停止条件

| **主体** | **責務** |
|---|---|
| **Owner** | Scope、完成、Risk、費用、実行権限、保護変更、最終Merge・公開を決定する。 |
| **ChatGPT** | 第一担当。調査・設計・実装・検証・CI・レビュー・文書を許可範囲内で担当。 |
| **Codex / Claude** | ChatGPTで実行不能な作業または独立性・重大な不確実性のために必要な作業を委譲。今回のClaude包括調査はRead-only。重複実装を避ける。 |

**Decision：** ID、Authority、固定Base/HEAD/Tree、Task、Exact Files、Version、Writer、許可/禁止、根拠、終了条件、有効期限・依存・結果を記録。個別承認なしの書込み、保護変更、Activationは禁止。Writer変更・Guard経路変更も正式化する。

### 絶対安全境界

- 追加費用0。実AWS/EKS/SaaS Tenant操作、実Credentials/SSO/STS、認証付き実AWS API、実Plan/Apply/Destroy/Import/State操作、実Deploy、実Secret/Private Key、Registry Push、OIDC AssumeRoleは禁止。実環境へのFallbackなし。
- main直Commit、Force Push/Merge/Delete、自動Merge、保護Bypass、無断Ruleset変更、main/evidence相互PR/Mergeは禁止。Guard拒否は停止し、別Toolで回避しない。
- Runtime承認はTTL 1–900秒、単回消費、副作用直前の権限確認、Timeout後の再承認、曖昧結果のReconcile。実行検証禁止フェーズでRuntime操作を行わない。

### 維持する設計・Security契約

Provider/BackendはRoot、ChildはSecure Default・Validation・Typed Output。1 State/Resource/Managed Attribute 1 Writer。State/Address/movedを保全し無断Import/Deletionなし。Account/Region Guard、最小IAM、MFA、管理とWorkloadの分離、KMS/PKI/Secret、Private API/Node、対称経路、Firewall、Istio STRICT mTLS/AuthZ、RBAC/IRSA、NetworkPolicy、Admission、Digest pin、Backup/RestoreとRotationの単一Writer、冪等性・Retry/Timeout・復旧境界を維持。

公式配布・Version/Hash/Lock・License/NOTICE・Advisory/KEVを根拠とする。Production採用はRelease Age 14日条件を維持。実使用上のCritical/HighまたはKEVはBLOCKING。未信頼Binary実行、架空Evidence・例外、無断HOLD解除禁止。既存Emulatorの隔離14条件およびFake-only安全規範は変更しない。

**停止：** Scope、所有権、保護、Privacy、Security、実効入力、権限が不明・不成立なら該当作業を停止し、Owner判断を得る。

> **承認境界：** 04A・04B・06Aの設計方針を承認済みとする。O-02その他のProtected Source、Writer変更、Runtime、Activationの個別権限は付与しない。Cloud間のState・Provider・Identity・Security境界を分離する。

**06A / SECURITY BOUNDARIES**

## 承認済みSecurity設計・権限境界

2026-12-13 Owner承認済み | O-22・O-23

### O-22 / Kubernetes Secret供給：限定CSI同期

Secrets Store CSI VolumeによるFile mountを原則とし、Kubernetes Secretを要求するVendorに限りCSI同期を許容する。対応するWorkloadは直接File mountを優先し、External Secrets Operatorの追加は今回採用しない。これは既存のKubernetes Secret非作成方針への限定例外であり、Git/State/Plan/CI/Log/EvidenceへのSecret保存禁止は一切変更しない。

Vendor・Namespace・Service Account・Secret ARN単位で最小権限を設定する。EKSのSecret暗号化・RBAC・NetworkPolicyを前提に、必要なSecretProviderClass、同期を維持するPodのLifecycle、Rotation・再読み込み・Pod更新、停止時のSecret削除を設計する。Vault選択時も同等のSecurity契約を維持する。同期の有効化・実Secretの登録・実環境接続は別承認まで禁止。

### O-23 / SaaS Egress：FirewallとFQDN制御

外部SaaSへのVPC内Workload通信は、選択したVendorに対応するNetwork Firewall・公式の承認済みFQDN Allowlistを必須とする。未選択のSaaS向け経路は追加しない。Firewall無効、FQDN未確定、到達経路不成立時はActivation拒否。Firewall障害時に無制御NAT経路へのFallbackを行わない。DEVでもSecurity境界を緩和しない。

Firehose等のAWS Managed ServiceからVendorへの通信はWorkloadのVPC Egressと異なる制御境界として扱い、同一Firewall経路を通ると仮定しない。認証・TLS・Endpoint・IAM・失敗時Backup等の契約を個別に確定する。追加費用0と実環境操作禁止を維持する。

### 承認の範囲と後続作業

承認済みの設計判断はO-07、O-08、O-16（改訂）、O-18、O-24、NEW-01、O-22、O-25、O-23の9項目。O-02は具体的なProtected Source変更、O-13/O-21等はWriter・Ownership変更の個別Decisionが必要。他の監査判断事項は本改訂だけで承認済みにしない。

Batch 05E以降の詳細設計とSource実装に本契約を適用する。各Codex Taskは許可されたExact Files・固定開始点・指定先行実装Branchへの通常Commit/Pushに限定し、Push成功をもって即終了する既存条件を維持する。検証、テスト、CI、PR、Merge、実環境操作を付加しない。非検証フェーズでCIを誘発する操作は禁止のまま。

> **承認済み設計 ≠ 実装済み ≠ Activation許可 ≠ 検証済み。** 本改訂は上位方針を更新するもので、Repositoryの変更権限・実行権限を包括付与するものではない。

**07 / ENVIRONMENT & ARCHITECTURE**

## 環境共通化・構成図の編集規則

### DEV / STG / PROD

基盤Main Merge後、別PRで環境固有構成を完成。Module、Kubernetes Base、Application、CI/CD、Security契約は全環境共通とし、Root/Overlayから参照する。前環境の実装コピーによる重複を避ける。CIDR/Subnet/AZ、Account、Domain、Capacity、Replica、Retention、KMS、Backend等、設計上差分が必要な項目のみ変更する。環境別State・Account境界を維持し、実値は置かない。

### 構成図の正本と必須参照

統合管理ZIP内の **Architecture_Design_Notes_JA.md**、Relationship Matrix、External Relationship Retention、ECR Relationship Retention、Architecture参考PDFを必ず参照。最新Owner承認済みのR5 Draw.io第1ページを編集原本とし、後続のOwner手動修正版があれば優先する。

- AWS全体とKubernetes詳細を単一統合図に維持。AZ1のみ詳細描画し、AZ2は同等のAZ-local構成を示す英語コメントのみ。共通Control Plane・Cluster-scoped Resourceを複製しない。既存第2・第3ページは保持。
- 既存Resourceの配置・サイズ・余白・グループ・AWS/Kubernetes/外部製品の公式アイコンを保持。AWS Global / Region / VPC / AZ / Subnet、Kubernetes Namespace / Scopeの正確な配置区分を維持。
- Resource単位の接続元・接続先・方向・線種・色を保持。ネットワーク/API実線、データ配送は緑または既存凡例、設定/関連/reconcile灰色破線、条件付き赤破線。長距離の関連は識別可能な参照ラベルとRegisterを使用。架空の共通通信バス・誤った直列hopは禁止。
- 新規Resourceは既存描画規則に従い、適切な公式アイコン・配置・接続先を選択。現行Draw.ioの必要箇所を直接編集し、全面再生成しない。大幅な配置変更は理由を示してOwner判断を得る。
- 確認用成果物はネイティブDraw.io等から直接生成したベクターPDFを原則とし、拡大時に文字・線が劣化しないことを条件とする。編集可能なDraw.io原本を保持。PNGや簡易再生成図を完成版としない。

### 最終Documentation

README、Architecture、Module/Root、Deployment、Technology Selection、CI、AGENTS.md等を現行Sourceに合わせる。SourceコメントはDummy・設定根拠・責務・依存・Security・変更時の影響を明示し、人間とAI双方が保守可能にする。外部サービスIaCを優先し、図の最終更新は完成工程で実施。Ownerの並行編集は許容する。

> **Cloud間の再利用：** 共通BaseとCloud固有Root/Overlayを分離し、環境間・Cloud間でStateと認証を共有しない。現行R5のAWS図をAzure/GCP図へ変更しない。

**08 / RECORDS & ACCEPTANCE**

## 正本管理・完成判定

### 正本の責務

| **正本** | **保持する情報** |
|---|---|
| **MASTER POLICY（本書）** | 現行目的、工程、権限、禁止事項、完成条件、設計/安全の上位契約。過去の進行方法・旧評価・旧Backlog・Commit/CI結果等を転記しない。 |
| **統合管理ZIP** | 現行設計資料、Draw.io、Matrix、参考PDF、技術設計付録とManifestを保管。技術付録の設計データは保持し、旧工程・旧承認を実行権限として扱わない。 |
| **GitHub Repository** | 実装Source、履歴、差分、CI、Review、Decision、Evidenceの正本。Readme/AGENTS/Guard等の実効契約を適用し、変更は正式承認経由。 |
| **Lock原本** | 未追跡Terraform Lock Fileは正式採否判断まで原状維持。正式採用は公式Artifact・Hash・保護変更を経る。 |

参照先：[github.com/takayuki-ishida-engineer/aws-terraform-portfolio](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio)。設計の起点は現行統合管理ZIPと最新Draw.io。最新の実装状況はGitから取得し、管理PDFに重複保管しない。

### 保管・公開・変更管理

統合管理ZIPの次回更新では、旧方針PDF、旧実装報告、旧作業指示、Git Bundle、重複情報を整理し、現行設計と技術付録を保全する。Manifest・参照先を更新する。必要な非公開原本の参照先・Digest・Size・保持主体・可用性は記録し、公開しない。

Evidence branchはpublic orphan、既存成果物不変、新Path/Index追記のみ、通常Fast-forward。公開はOwner別承認、noreply・Privacy・License/NOTICE・Manifest・SHA-256・Remote Readback・main不変の条件を維持。

### Portfolio Completion受入条件

- 設計・全選択肢・外部連携・全体統合・環境差分・設定・文書・構成図がSource上で充足し、承認済みの検証とCIが完了する。
- 独立レビュー、必要な修正・再検証、Ownerの正式Merge承認、Main統合の完了。残存する外部入力・Activation待ち・実環境未検証は明示し、実装不足と区別する。
- Ownerが公開内容を確認しLinkedInへPostした時点で完成。実AWS/EKS/SaaSの運用、性能、費用、復旧、Production Qualificationは実測されていない限り主張しない。

**方針変更：** Scope・安全・役割・費用・完成条件・工程の実質変更時のみ本書を改訂。Git上の件数・HEAD・結果更新だけを理由にPDFを改訂しない。

> **追加受入条件：** 04A・04B・06AのSource実装充足、共通機能のCloud固有依存分離、明示的な未確定値とActivation Gateを確認する。Azure/GCPの動作実証は要求せず、互換性を検証済みと主張しない。

SOURCE COMPLETION / PHASE-GATED VERIFICATION
