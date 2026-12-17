# Research Round 3 — R3-02 / SA02

## 1. Execution Status

- Original artifact: RECOVERY_FAILED. This is the owner-authorized R3-02 rerun, not a recovered copy of the original report.
- Execution: RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES（読み取り専用・SA02の担当範囲のみ）。
- Source: SOURCE_INCOMPLETE（Phase 02）。Runtime: RUNTIME_NOT_VERIFIED。実効Route、Stateおよび双方向通信は未観測。
- Implementation Authority: CLOSED。Governance Authority: CLOSED。Activation: NOT_PERMITTED。
- Repository、Source、Terraform State、設定、権限、Gitおよび実環境は変更していない。テスト、CI/CD、Terraform実行、認証・権限・モデル・使用量の検証なし。依頼された報告ファイルのみ作成対象。

## 2. Assigned Scope

R3-02：Multi-AZ Network、NAT、Network Firewall、Route Ownership。OD-N01／OD-N02、OD-R03、CR06／CR07／CR16、ACG-12、RC05-A01–A03／N01–N06、X36-A／B／C、E004／E005／E008／E118／E140、RC05-R00–R23。影響を受けるCallerは参照のみ。他の担当領域、全Batch、I08統合評価、新規設計承認および実装は対象外。

## 3. Reference Documents and Source Access

| 資料 | 取得状態・使用箇所 | 影響／限界 |
|---|---|---|
| 第3回調査指示書、MASTER INSTRUCTION — DOTS v1.2 | 再添付原本1,677行を取得。§3–8、§10、§15–18 | STG／PROD設計基準、階層、禁止事項、報告要件。今回のOwner指示により担当2体とMD出力のみ変更 |
| MASTER POLICY v19.1 | PDF原本 O-23・O-02・O-13／O-21（抽出行443–469付近） | 設計承認は具体的な変更・実行許可ではない |
| R5 Draw.io正本とR5管理ZIP | 原Draw.io 第1ページ冒頭／AZ2注記。管理ZIPの§7 A02–A06を参照 | 目標設計であり実CIDR、AZ ID、リソース数・Runtimeを確定しない |
| Batch 11B-3 FINAL v1.0 | 承認ファイルのU03／U04および関連契約を取得 | E118／E140を分離。本調査では前回仕様のファイルSHA-256を再計算していない |
| 第2回成果物 §RC05 | Part2.mdの該当節、固定Source／Provider Register、Lane表、各Blockerを取得し再利用 | 23 Laneの製品・Runtime調査を繰り返さない。Round 1の旧IDはRC05の紐付けを使用 |
| 第2回統合監査、OD-R01–09、既存統治 | 指示書のOwner承認・固定基準、RC05記録から当該範囲を適用 | 統合監査正本や過去の全Caller報告を読み直したとは扱わない。既存承認の再議不要 |
| 実State・実配備・Tenant・Readback・正式Permit | 未取得。実State取得、実環境操作等は今回禁止 | Routeの存在／所有、無停止、実効権限、実行認定は不可 |

## 4. Fixed Commit Verification

- Repository: `takayuki-ishida-engineer/aws-terraform-portfolio`。Branch名は `claude/preimpl-option-c-20261211` を記録するだけとし、HEADを参照基準に使っていない。
- [指定Commit](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb) `53b654884e472e1f8029566f771d23cb9a6ff5fb` をGitHubのCommit取得で照合。各Source取得は同じ不変Commitを指定し、主要Blobを§7に記録した。Round 2のTree参照は再利用扱い。Commit・Blob・文書SHA-256を混同しない。
- Network Root Terraform `~> 1.17.0`、Provider `~> 6.72.0`。Network Protection Root Terraform `= 1.17.0`、Provider `= 6.72.0`。両RootのLockは `hashicorp/aws 6.72.0`（共通Blob `8ec623b3780c4dda5764511fa1d06aea96eba3c2`）。実環境CLI・Provider起動なし。[E02、E07]

## 5. Reused Previous Evidence

| 既存項目 | 再利用した結論 | 今回の扱い |
|---|---|---|
| Round 1 SA03-D01／X36／N01–N23 | O-23の独立Topology、選択別送信契約、両方向実観測、Managed境界 | Lane一覧はRC05から引継ぎ、配置とRoute Tableの差分のみ |
| RC05-A01–A03 | 共有Table方向、保護候補AZの直接NAT除外、既存比較分離 | CONFIRMED。R5資料と固定Sourceを照合 |
| RC05-N01–N02／ACG-12 | 局所拒否強化／Domain入力契約の整合 | N01/N02のみSOURCE_READY。実装許可なし |
| RC05-N03／N06 | 公開Route管理者移管、DEV単一NATと共通設計 | OD-N01／N02に対応。A1-S/A1-Z/A2-S/A2-Zの同条件比較を追加 |
| RC05-N04／N05、X36-A/B/C、C01/C02/C03/C06、R00–R23 | 独立Inventory、版付きLane、正式Host/Destination、環境・実観測 | 依存解消と実証明はない。既存IDを維持 |

## 6. Newly Investigated Delta

1. **目標の共有Tableは図のアイコン数からの推測ではない。** R5管理ZIP `Architecture_01_Production_Target(1).pdf` のPublic Table注記はPublic1／Public2の関連付けとIGW Defaultを記載している。同時にProtectedの同一AZ経路、短縮したAZ2注記、条件付きNAT Bを明示。共有Tableと同一AZの保護経路は両立するため、AZ別Public Tableは対称性の必須条件ではなく、R5／OD-R03からの追加差分である。[A02、A03、A04、F03]
2. **4案の決定軸を分離。** A1/A2は同一Public Table内での単一管理方式、S/ZはPublic Tableの分割方式。AZ分割してもProviderのInline/Standalone排他、独立Reader、経路対称性、Guard要件は解消しない。[E01、E03、F01–F04]
3. **現行Rootによる未選択と共通Moduleの不足を分離。** DEVのNAT制約は保護可能AZ数を制限する。共通Moduleは複数AZのNAT、Firewall Subnet、Private Tableの型・キーを取れるが、現行Public混在とBinder受入れの不整合は共通側の差分であり、DEVの縮小だけでは解決しない。[E02–E06]
4. **実費の差分は保護AZ追加とTable分割を分ける。** Table分割だけではNAT／Firewallを増やさない。同一Region・同一経路等の公開割引条件はあるが、既存DEVの未選択経路や将来の個別利用量・割引成立を仮定しない。[F07、F08]
5. 新規SOURCE_READY候補0件、新規Owner Decision ID 0件（明示されたOD-N01／N02への推奨のみ）。新しいTopology／Schema案はRC05-N03/N04/N05の差分として記録。

## 7. Evidence Register

Library内Owner資料は公開URLの代わりに同一版の資料名・位置を明記。固定Source URLはすべて指定Commitに固定。一次資料はHashiCorp v6.72.0またはAWS公式公開仕様（実導入版・実Routeではない）。

| ID・取得区分 | Source／Path・参照位置・Version | 証明する事項 | 証明しない事項／関連 |
|---|---|---|---|
| A01・原本 | MASTER INSTRUCTION §4/5/6/10/15–18（v1.2）；MASTER POLICY O-23・O-02・O-13／O-21（v19.1、抽出443–469付近） | STG／PRODを基準、DEVの縮小、選択VendorのO-23と単一Writer | 変更権限なし。OD-N01/02、CR16 |
| A02・原本 | 管理ZIP `01_DESIGN/Architecture_01_Production_Target(1).pdf`、p.1 Public Route Table／Protected Egress／AZ B注記、R5 | 共有Public1/2、IGW、保護経路の要件 | 実Assoc・実CIDR・実保護状態ではない。OD-N01/02 |
| A03・原本 | `Portfolio_Architecture_Complete_20261212_R5.drawio` Page 1、L17–20、268–271、331、364、1197（`rev-az2-note`）；ZIP `Architecture_Design_Notes_JA.md` L7,20–26 | 同じEKSと同等AZ-local、NAT B条件、図面は参照CIDR、Route Tableは設定 | 物理個数の断定不可。OD-N02 |
| A04・原本 | ZIP `Relationship_Matrix_Option_A.csv` B101–B106／L102–107；`Architecture_02_EKS_Platform_Reference.pdf` ECR/S3配置；`Option_A_Functional_Flows.pdf` B157／B161／B162 | Unprotected、Protected、AWS Gateway経路、Firewall/DNS責務分離 | 参照関係でありReturn到達や適用証明ではない。CR06 |
| A05・原本 | ZIP `External_Relationship_Retention.csv` R5、`ECR_Relationship_Retention.csv` ECR-01–04、`Technology_Selection_Matrix.csv` APM／Registry | AWS ECR/S3経路の保持、Vendor選択、DEV NATと将来Gateway Endpoint目標を区別 | 実選択・実経路・全Relationship監査完了ではない。O-23 |
| A06・原本＋再利用 | Batch 11B-3 FINAL v1.0 U03/U04（L95付近～）、関連Scope／E118／E140；Part2.md L3761–4500 RC05 | 旧ID、比較候補、23 Lane区分、同一世代とEdge分離 | 過去のContractを実観測に昇格しない。ACG-12、X36 |
| E01・固定Source | [VPC/main.tf L147–216](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/main.tf#L147-L216) `04b173fe8095b4094266571d45967eaa70de082f` | Table `public[0]`、IGW Inline、Subnet Association、Legacy `moved` | 実管理State未取得。CR07、N03 |
| E02・固定Source | [Network main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/main.tf#L12-L31)、[variables.tf L121–151](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/variables.tf#L121-L151)、[terraform.tfvars L9–39](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/terraform.tfvars#L9-L39)、[versions.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/versions.tf)、[lock](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/.terraform.lock.hcl#L4-L6) | DEV 1 NAT、2 AZのSubnet宣言、検証条件・固定Version | 実値、有効AZ数、準備済STG／PROD Rootを証明しない。N06 |
| E03・固定Source | [VPC inspection.tf L18–175](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/inspection.tf#L18-L175) `a35aee967840bf2aeed47816b1799526a0673c88`；[Root inspection.tf L1–33](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/inspection.tf#L1-L33) | same-AZ条件、全CIDR Return、二段階、Standalone `public_return`、Candidate Output | 実Firewall Attachment/Readiness不可。CR07、N03/N04 |
| E04・固定Source | [routing.tf L1–44](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/routing.tf#L1-L44) `bfa502f54fb1152851823d37bfef3c7213d4408a`、[variables.tf L97–124](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/variables.tf#L97-L124)、[endpoints.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/endpoints.tf#L64-L188) | Zonal NAT、保護要求段階から直NAT除外、AWS Gateway Endpointの別Owner | 運用SG・ACL・VPCE・NAT状態は不明。N06、R00 |
| E05・固定Source | [Root outputs.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network/outputs.tf#L199-L253)、[VPC outputs.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/vpc/outputs.tf)、[compose_network_v1_binding L875–926](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L875-L926)、[verify_network_versions L1543–1606](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/local-workflow/handoff.py#L1543-L1606) | v1／v2の単一 `public_route_table_id`、同一観測Scope・Payload世代の比較 | Z案にそのまま適用できない。N04、CR06/CR16 |
| E06・固定Source | [Binder `_o23_domains／_o23_network／_o23_paths／_o23_input` L2566–2696](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L2566-L2696)、[`_helix_egress` L3703–3733](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/ci/draft_interface_binding.py#L3703-L3733) Blob `48786dbf77ed726cef88a743c07655ed88720d88` | AZ横断Public ID一意性衝突、E118/E140両Caller、旧証拠の限界 | 経路を実観測したものではない。ACG-12、N01/N02/N04/N05 |
| E07・固定Source | [Network Protection main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/main.tf.json)、[network-firewall-rule-group.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf#L120-L190) Blob `8a81feec58f1ab33984d0f6a1a6348076d7d7718`、[Firewall Module](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/modules/network_firewall/main.tf.json)、[versions.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/versions.tf)、[lock](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/services/dev/ca-central-1/network-protection/.terraform.lock.hcl#L4-L6) | M2a閉鎖・PolicyとAttachment分離・Ref長 | Activated Firewall・実Readerなし。N02、X36 |
| E08・固定Source | [dependencies E004/E005](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/dependencies.json#L67-L109)、[E008](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/dependencies.json#L147-L166)、[E118](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/dependencies.json#L2309-L2331)、[E140](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/dependencies.json#L2767-L2790)；[interface contracts 観測](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L6982-L7036)、[E140](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/interfaces/contracts.json#L8181-L8190)、旧Payload L2825–3118／4497–4788 | Independent ReadbackとNamed Projectionの違い、既存Scope・Closed Schema | Full Tableの実経路を表示しない。N04/N05 |
| E09・固定Source | [Ownership CI-INT](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L26-L35)、[PR-S／PR-C Module](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L554-L598)、[PR-C Root](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/infra/catalog/ownership.json#L679-L689)；[Selection caller](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py#L664-L705)、[AGENTS.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/AGENTS.md) | 既存Writer・Scope、Callerと証拠束の境界 | 実効Permitなし。CR16、C02 |
| F01・独立再確認 | HashiCorp [aws_route_table v6.72.0](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route_table.html.markdown) Argument Reference、[公式Go Source](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route_table.go) Route Schema/Update/Delete | 管理方式排他、省略と空配列の差、削除リスク | Plan／Stateなし。N03・CR07 |
| F02・既存検証再利用 | HashiCorp [aws_route](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route.html.markdown)、[vpc_route.go](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route.go#L203-L279)、[Association Update](https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route_table_association.go#L143-L171)、[Terraform attribute-as-blocks](https://developer.hashicorp.com/terraform/language/attr-as-blocks) | Table/Destination別のIdentity、既存Routeの自動取得なし、Association再関連付け | 既存RouteのOrigin、無停止、実際の移行可否なし。N03 |
| F03・独立再確認 | AWS [Asymmetric routing](https://docs.aws.amazon.com/network-firewall/latest/developerguide/asymmetric-routing.html)、[Subnet route tables](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-route-tables.html) Routes/Association、[Route priority](https://docs.aws.amazon.com/vpc/latest/userguide/route-tables-priority.html) | 同一Endpointで往復、共有Table・具体CIDR、最長一致 | 実優先順位や隠れたRoute不明。N04／R00 |
| F04・再利用＋再確認 | AWS [VPC firewall route tables](https://docs.aws.amazon.com/network-firewall/latest/developerguide/vpc-config-route-tables.html)、[Zonal NAT basics](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html) 冒頭、[NAT gateway](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html) | Firewall／NATの配置、Reverse変換、AZ単位障害性 | Regional NAT・新方式を採用しない。N06 |
| F05・再利用 | AWS [DescribeRouteTables](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeRouteTables.html)、[Route](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_Route.html)、[FirewallStatus](https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_FirewallStatus.html)、[Attachment](https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_Attachment.html) | 独立Inventory/状態・Identityの取得形状 | Readerが取得済みではない。X36-A、R00 |
| F06・再利用 | AWS [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)、[Stateful domain lists](https://docs.aws.amazon.com/network-firewall/latest/developerguide/stateful-rule-groups-domain-names.html) | Prefix List関連とTLS SNI制御の境界 | HTTPS SG・DNS aloneは選択Vendorへの到達証明でない。X36-B/C |
| F07・独立再確認 | AWS [VPC Quotas](https://docs.aws.amazon.com/vpc/latest/userguide/amazon-vpc-limits.html) Route Tables、[VPC Pricing](https://aws.amazon.com/vpc/pricing/) NAT | Table当たりRouteと経済性評価軸 | 実Quota・個別レートなし。N03/N06 |
| F08・独立再確認 | AWS [Network Firewall Pricing](https://aws.amazon.com/network-firewall/pricing/) Standard endpoint／NAT same network path、instances/provisioning | 同一Region・一対一での条件付きNAT料金適用 | 割引成立、STG／PROD費用総額なし。N06 |

## 8. Technical Findings

### 8.1 Four-option Decision Matrix

| 比較基準 | A1-S: Standalone／共有 | A1-Z: Standalone／AZ別 | A2-S: Inline／共有 | A2-Z: Inline／AZ別 |
|---|---|---|---|---|
| v6.72.0と管理方式 | PublicにはInlineを宣言しない。IGW/Returnは各 `aws_route` | 各TableでA1-Sと同じ制約 | Public TableがIGW＋全Returnの単一所有者。旧Standalone共存不可 | AZ別でTableごとにInline統一。Standalone共存不可 |
| R5／OD-R03、Multi-AZ | R5共有方向に整合。回路・EvidenceはAZ-local。共有Tableの全CIDR在庫とQuotaが集中 | AZ-localの要件は満たせるがR5共有方向から逸脱。Route総量を分散、Table／Assoc増 | R5共有方向を維持。複数AZ分の各CIDRを同Tableに集約 | AZ-localの要件は満たせるがR5共有方向から逸脱。TableごとにRoute集合が分かれる |
| AZ-local・Return責務 | 同じTable内で各Private CIDR→そのAZのFirewall Endpoint、独立Route | そのAZのNAT Subnet Tableが当該AZのCIDR→Firewall Endpointを所有 | 共有Public Tableが全選択AZのCIDR→対応Endpointを所有 | そのAZのTableが当該AZの全選択CIDR→Firewall Endpointを所有 |
| Resource／State Address | Public Table/Assocを維持。Return従来Key。独立IGW Route Addressを新設 | IGW/ReturnのTable IDが変わる範囲でRoute Identityも変化。Assoc参照先変更、新Table | Public Table/Assoc/IGW Inline維持。旧Returnの独立Addressを廃止するため実State条件あり | Table Key追加または再キー化。Inline RouteはTable Identityと共に管理。旧ReturnとAssocの状態条件あり |
| Lifecycle・Drift | Route単位。未管理Routeは見落としやすい。既存IGWは新規宣言だけでは所有されない | A1-Sに加え複数Table/Assoc切替。新旧RouteやDriftが分散 | Table配下の管理Route集合の差分。Inline未列挙の静的Routeを意図せず削除するリスク | 同じ削除責務に加えAssoc置換・Table切替、AZごとの所有確認が必要 |
| 未管理Route・削除/置換 | 全Inventoryで未知Writer／実Routeを照合。`route=[]` 不可 | 旧Tableの残存管理と新Table完全性を両方検査 | AWS管理Local/Gateway Endpoint、伝播、別Writerの静的Routeを分類。正当な未知Routeが残るなら保留 | A2-Sと同様の分類に加えAssoc切替後のMain Tableへの暗黙割当も検査 |
| 依存関係・Guard | Public IGW→Table→IGW Route/Assoc→NAT、Returnターゲットは独立Endpoint。IGW RouteをNATに依存させない。段階Gate必須 | A1-Sの依存をAZ別に維持しRoute／Assoc切替条件を追加 | Inline ReturnはNATの値やNAT readinessに依存させず既存Endpoint供給のみ。Firewall基盤を同じTable／NAT readinessへ逆依存させない | A2-Sの依存に加えAZキーの安定性、Assoc段階化。Gateは変更しない |
| 運用・増分費用 | sharedのまま比較と運用は中程度。既存IGW引継ぎに追加工数 | Table・Route・Evidence・Associationの運用コスト最大級 | 条件成立時に最小差分。共有Inventoryの完全性に特に依存 | Table複製・関連付け・契約更新の工数増。Table分割だけでNAT/FW料金は変えない |
| 採否 | 条件付き次点。旧Standalone Returnを維持する意義があり、IGW移管・Writer・Guardが承認済みの場合のみ | 現行R5／OD-R03および単一Public Outputに対し採用保留。明示的な再設計承認が必要 | **条件付き第一候補**。既存ReturnのState不存在または正式移管、実Route/Writer完全性、Binderの別版根拠が必須 | 現行R5／OD-R03からの差分が大きい。Z要件・容量上の独立根拠、再設計/移行の承認がない限り不採用 |

同じPublic Tableで現行Inline IGWとStandalone `public_return` を併用するSourceは、`inspection_return` が空の固定DEV入力ではReturn宣言がインスタンス化されないが、Endpoint-boundが非空のとき単一Tableに二つの管理方式を持ち込み技術的に不適合。現行実Stateが空と推定してはならない。A1のIGW管理移管もA2のReturn管理移管も、既存AWS Routeの存在・Owner・Origin、Terraform State、未管理／伝播Routeを別々に判断する。管理方式を変えるために空配列を設定したり、`ignore_changes`でDriftを隠したりしない。[E01/E03、F01/F02]

### 8.2 Per-AZ Route Ownership Matrix

仮のAZ名を `z`、当該AZの保護Private Subnetを `S(z,i)`、完全なCIDRを `C(z,i)`、Private Tableを `T(z)`、Firewall Endpointを `E(z)`、Firewall Tableを `F(z)`、Public NATを `N(z)`、Public Tableを `U`（Z案だけ `U(z)`）、VPCのIGWを `G` とする。これらは論理記号で、実IDではない。

| 所有面 | Route／関連付け | 既存または選択案における責務 | Fail-closed条件 |
|---|---|---|---|
| Protected Private `S(z,i)` / `T(z)` | Subnet Association、IPv4 Default→`E(z)` | Network PR-C/C1。既存 `private_firewall[z]` がStandalone。全要求保護AZに直NATなし | Endpoint未供給/未準備、誤AZ、片方向、未知経路ならBLOCKED、NATへFallbackしない |
| Firewall Subnet / `F(z)` | 専用Subnet Association、IPv4 Default→`N(z)`、保護PrivateへのVPC Local | Network PR-C/C1のSubnet/Table/`firewall_nat[z]`。Firewall実体・Policy・AttachmentはPR-S/S7 | Endpointは別AZと共有しない。Firewall Subnetに一般Workloadを配置しない。Returnを再度Endpointへ向けない |
| Public NAT Subnet | 同一AZのEIP/Zonal `N(z)`、Subnet Association→`U` または `U(z)` | Network PR-C/C1。既存NAT,EIP,Subnet Key維持 | 実AssocとNATのSubnet/AZ ID一致。Main Table暗黙関連を代用しない |
| Public IGW Default | `U(またはU(z)): 0.0.0.0/0 → G` | Tableの既存Network Writer。A1はStandalone手法、A2はTable Inline。VPCのIGWは共通 | Route owner/tableの重複、意図しないIGW、blackholeは拒否 |
| Protected CIDR Return | `U(またはU(z)): C(z,i) → E(z)` | A1ではStandalone、A2ではTable Inline。全対象CIDRに一つずつ | Same-AZ NATから元の各Privateへの全CIDR網羅。想定外のより具体的Route・未承認代替の存在は拒否 |
| Unprotected Subnet | 正式に選択された通常NATまたはInternet Defaultなし | O-23保護経路の代替にならない。既存明示Mappingのみ／上位環境は承認Configuration | 未承認Vendorや保護予定AZにDirect NATを新設しない |
| AWS managed／VPCE | AWS-managed deliveryは別証明。Gateway EndpointはEndpoint側のPrefix List Association、Interface EndpointはPrivate DNS/ENI/SG | 着信／AWS API／S3イメージ層はSaaS Internet egressと同一視しない | IP/Scope/Principal/Endpoint Policyの差を保ち、AWS経路でVendor経路を成立扱いしない |

### 8.3 Forward／Reverse Path Matrix

| 環境・区間 | Forward | Reverse | 判定 |
|---|---|---|---|
| DEVのCommitted A、通常NAT | private1→Private Table A→NAT A（public1）→共有Public Table→IGW | IGW→同じNATの逆変換→Public/Local→private1。これは保護未選択時の設計宣言 | `inspection=null`、Runtime未観測 |
| DEVで将来正式選択された保護A | `S(A,i) → [T(A):default] E(A) → [F(A):default] N(A) → [U:default] G` | `G → N(A)`（既存セッション逆変換）`→ [U:C(A,i)] E(A) → [F(A):local] S(A,i)` | 条件案、Endpoint／戻りRoute／双方のEvidenceなし。未成立 |
| DEVのCommitted B | private2にNAT Mappingなし | NAT Bも保護Returnも宣言なし | BをA経由で保護成立とは扱わない。現在のDEV Root制約ではA/B保護は不可 |
| STG／PROD目標 A、B、追加の任意選択AZ `z` | 各AZで `S(z,i) → E(z) → N(z) → G`。F/Uは経路判断であり通信hopではない | `G → N(z) → E(z) → S(z,i)`。S案は各CIDRの最長一致、Z案はAssocと各CIDRの両方 | AZ2はEquivalent AZ-local。NAT B等は保護が必要なAZで必須。配置・Route・Reader未観測 |
| Managed／Internal／VPCE | §9.2の契約でVPC区間のみ上記判定 | Managed・内部区間は異なる証拠のまま | 外部区間がないLaneにPublic Returnを加えない |

共有Tableでの追加成立条件：VPCとIGWはScope単位で一意、NAT/Firewall Endpoint/Firewall Table/Private Tableは保護AZごとに対応、同用途の例外（Public Table共有）以外のTable衝突を拒否、各明示Subnet Associationを確認、全CIDR canonical・重複なし、全Returnの対象は同AZ Endpoint。VPC Localより具体的な全Subnet CIDR Returnを使用し、対象に優先する競合、Loop、Blackhole、迂回、未承認IPv6/NAT64、未知のPropagationやSG/ACL不整合を独立在庫・区間観測で拒否する。検査予定だがEndpoint未供給のAZはインターネットDefaultを与えない。Endpointの実Healthは構文や`vpce-…` IDから推定しない。共有Tableでは非伝播Routeの公開既定上限500（IPv4/IPv6別）に対し全管理・未管理Routeを数える。Binderの現行64 Subnet上限をもって実効Quotaの余裕とはしない。[E03/E04/E06、F03–F07]

## 9. Architecture and Policy Consistency

### 9.1 DEV／STG／PROD Variable Contract

| Input／選択 | DEV Root | STG／PRODの目標契約（未実装・未承認実値） |
|---|---|---|
| `active_workload_az`、AZ Name/ID | 単一。Committed例A。A/B Subnet存在とA/B保護を混同しない | 各環境の配置から保護対象集合を導出。正式AZ ID/Name対応と実在性を独立検証。図の値をコピーしない |
| `private_subnets`、`public_subnets` | 同じ共通Module。宣言上A/BのPrivate/Public Subnet | Root/Variable/Overlayから安定Key、canonical非重複CIDR、AZ対応、Subnet用途。専用DB/Firewall層を区別 |
| `private_routing.mode`、`nat.public_subnet_key_by_nat_az`、`nat.nat_az_by_private_az` | per_az、NAT Key集合={active_workload_az}、そのAZは自身にMapping。非保護の他AZの挙動は固定入力どおり。保護用途のCross-AZは不可 | per_az、少なくとも全保護AZでAZ自身→NAT→同AZ Public Subnet。既存Rootの非DEV分岐は2件以上・全Private AZに対応するNAT Keyと、宣言されたMappingが同AZであることを検査するが、これだけで全Mapping／実配置／到達は証明しない |
| `inspection.firewall_subnets`/`protected_private_azs`/`firewall_endpoint_ids_by_az` | 現行 null。将来保護を正式選択した場合も1保護AZ/1 NAT、専用Subnet、独立取得のEndpoint、既存Gate | 保護対象集合非空なら各AZにPrivate/Firewall専用Subnet・NAT・承認済みEndpoint。同一AZの複数Private Subnetを全て網羅。Pendingは保護未成立 |
| Public Table方式 | 承認されればA2-Sを共通の狭い候補。DEV専用Route Writerを追加しない | A2-Sの同一契約を利用する設計候補。分割が真に必要ならSource/Caller/Stateの別承認 |
| O-23、M2a、依存関係 | 選択された承認FQDN、Guard、Independent Readerが必須。M2aでFirewall/SaaS供給は閉じる | DEVと同じSecurity、IAM、KMS、Approval、Writer、独立観測。上位環境の正式設定／Enableを今回承認しない |

Root と共通Moduleから静的に得られる制約：`P` を保護AZ集合、`N` をNAT Key集合、`W` をActive DEV AZとすると、DEVは`N={W}`、保護の同一AZ条件から`P⊆N`。従って`inspection!=null`かつ保護宣言が有効なら`P={W}`。この制約は共通Moduleに`|P|=1`を導入する根拠ではない。Firewall Subnetを用意する段階と選択WorkloadのActivationを分離し、Endpoint付与前の保護要求はDrop/Blocked側を維持。[A01–A04、E02–E04]

### 9.2 23 LaneのArchitecture差分

R00＝全Topologyと両方向の前提。Committed DEVの非選択は過去の固定Source上の事実であり、今後の実行用Selectionではない。V＝VPC発外部経路はAZ-local解析を要求、M＝AWS-managed、I＝内部、E＝外部Runner/第三者、H＝混在（V区間のみ新Topology条件を適用、その他の契約を保持）。以下はRC05-R01〜R23の再分類ではなく差分適用表。実製品・到達性は再調査していない。

| Lane | 機能／区間 | R3差分 |
|---|---|---|
| R01 | Datadog Agent／V | Agent実配置の各保護AZの独立経路証拠。Relayとの証拠共有なし |
| R02 | Datadog OTLP Relay／V | RelayのScope/AZ、採用SiteをR01と別証拠にする |
| R03 | Datadog SIEM／M | Managed Subscriber→通知の区間はPublic Table変更対象外 |
| R04 | Dynatrace／V | 実Operator/送信配置のAZを対象に比較 |
| R05 | New Relic Kubernetes／V | 実CollectorのAZに対応。R06と独立 |
| R06 | New Relic Metric Stream／M | Firehose等のManaged区間はPublic Tableと結びつけない |
| R07 | Splunk Observability／V | 実承認Realmと送信元AZごとに同一AZ経路を要求 |
| R08 | Splunk HEC／M | Managed Deliveryの固有証拠を維持 |
| R09 | Splunk Native ES／H | S3 Ingestion／LAKEFORMATION Searchは別。任意VPC CollectorのみV判定 |
| R10 | AppDynamics OTIS／V | DEV限定・期限等の承認を変えず、他環境への昇格やFallbackなし |
| R11 | AppDynamics OTIG／H | Gatewayの実配置を確定後、内部・外部/V区間を分離 |
| R12 | Elastic Logs／I | Private ECK区間にPublic Returnを追加しない |
| R13 | Elastic Security／H | Private ECK／AWS Endpoint／必要な外部区間のみ別判定。E113を一般通信の証明にしない |
| R14 | Elastic AI／I | 内部クエリは別。Public Route変更の根拠なし |
| R15 | Sumo Native／H | Hosted/Managed区間の既存供給とOwnerを維持 |
| R16 | Sumo Complementary／H | VPC Collectorを実選択した区間だけV。Nativeと別 |
| R17 | SolarWinds Hybrid／H | VPC側はAZ別、外部部分は既存独立証拠 |
| R18 | PagerDuty Adapter／V | E117/E118既存比較の実Function・同一世代。R19代用不可 |
| R19 | PagerDuty Alertmanager／V | 実Receiver/WorkloadのAZをR18と別に結合 |
| R20 | BMC Helix／V | E138–140、`_helix_egress`、実Function/SG、選択同一Origin。E118転用不可 |
| R21 | JFrog Publisher／E・H | 外部Runner独自Egress。VPC Runnerを選択した場合のみV |
| R22 | JFrog Pull／H | Node／Runtimeの実PullとCredential更新を分離。V区間にのみV証拠 |
| R23 | JFrog CodeBuild／V | 実Build VPC・Subnet・SG、`allow_internet_https=false`維持。不明ならBLOCKED |

## 10. Exact Source Contract

### 10.1 Old／New Terraform Address Matrix

以下の新形は**設計候補**。Address例は現行 `module.network` を前提。上位Rootの実Addressとして扱わない。

| 対象 | 固定Source旧Address | A1-S／A2-S | AZ別A1-Z／A2-Z | State・承認区分 |
|---|---|---|---|---|
| Internet Gateway | `module.network.aws_internet_gateway.this[0]` | 保持／保持 | 保持（VPC共有） | Source保持可。実IDは観測が必要 |
| Public Route Table | `module.network.aws_route_table.public[0]` | 保持／保持 | 既存primary Table維持＋`public_by_az[z]`追加を先に評価。全面再キー化は別承認 | 追加だけで既存Aliasを解消しない。既存Address消滅はState migration依存、今回は変更禁止 |
| IGW IPv4 Default | `public[0].route`内（独立Terraform Addressなし） | A1-S: 独立 `aws_route.public_igw[0]`候補／A2-S: Inline継続 | A1-Z: `public_igw_by_az[z]`候補／A2-Z: Table各Inline | 既存RouteがAWSにある時は自動取得不可。承認されたImport/Adoption/所有移管の検討が必要。Inlineを独立Addressの`moved`元にしない |
| Protected Return | `module.network.aws_route.public_return[private_key]` | A1-S: Keyと管理方式を保持／A2-S: `public[0].route`のCIDR別要素 | A1-Z: 既存Keyを維持してもTable/Destinationで独立Route Identityが変化／A2-Z: 対応TableのInline | A2は旧Standaloneを削除するだけで済まない。旧Addressの実State不存在、実RouteとWriterの確認、存在時は承認移管 |
| Public Associations | `module.network.aws_route_table_association.public[public_key]` | 保持／保持 | キー維持が優先。参照Table変更でAWS Association IDの変更があり得る | State Address維持≠無停止。Table移管と暗黙Mainへの落下リスクは独立 |
| Private/Firewall Tables | `private_by_az[z]`、`firewall_by_az[z]`、`aws_route_table_association.private[private_key]`、`.firewall[key]` | 保持／保持 | 保持／保持 | 移管不要が設計目標。実配置は未確認 |
| Private/Firewall Default | `aws_route.private_nat[z]`、`aws_route.private_firewall[z]`、`aws_route.firewall_nat[z]` | 所有を維持。保護選択とPendingで直NAT排他 | 同じ。Public移管とは別 | 同一Table/Default DestinationのOwner交代を一回の適用で安全と見なさない |
| Zonal NAT/EIP、Legacy | `aws_nat_gateway.this[z]`、`aws_eip.nat[z]`、`aws_route_table.private[0]` と既存`moved` | 保持／保持 | 保持／保持 | NAT増は上位環境設定。Legacyの`route = []`をPublicへ転用しない |

### 10.2 ACG-12 Delta

| ID | 主分類／実装属性 | 変更契約（設計、未実装） | 成立しない条件 |
|---|---|---|---|
| RC05-N01 | SOURCE_READY／REJECTION_ONLY | `_o23_network` と `_o23_paths`に対する既存形状の拒否強化。Private/Path非空、同一AZのPrivate Table一致、全PathのIGW一致、異なる用途のTable衝突と異AZ Private Table再使用を拒否。既存同AZ NAT/Subnet/FW/Public一致とAZ横断の従来判定、全対比較を保持。既存Scope/CIDR/Domain/Endpoint条件、Canonical Digestの入力・既存戻り値とCallerは保持 | Public共有が正しいと認めるために旧v1比較の一意性を削除することは承認されない。不完全Pathは既存BLOCKED、未知・矛盾・余分・異型は拒否 |
| RC05-N02 | SOURCE_READY／PRODUCER_CONTRACT | PR-Sの `saas_egress_contract` とCI-INT `_o23_domains` の原子的な狭い整合。`review.evidence_ref`は既存Catalogの1～128文字、Domain本体1–253文字、先頭ドットSuffixと厳密なreview承認、末尾.やWildcard禁止。Helixは選択時、Callerの`expected`と独立に単一Literal Host／一Route。PagerDuty既存単一Host、正規Scope/Digest/期限/重複拒否、M2a null維持 | 旧Schema緩和、成功Path追加、Default推測、既存Domain承認の経路/Reader/資格情報への転用は禁止 |
| RC05-N04/X36-A | EXTERNAL_CONTRACT_REQUIRED | 新版Network Observationを別契約とし、旧 v1/v2 projections と独立Route在庫の比較を分離。Public共有では全Public Subnet→単一Tableへの関連を特別に許容し、他用途のTableとAZごとのPlacementは排他。固定旧Schemaを註釈だけで拡張しない | 実Inventory、Reader、approved Schemaが欠ける場合Multi-AZ Positive Proof不可 |
| RC05-N05/X36-B | EXTERNAL_CONTRACT_REQUIRED | 区間別版付きLane ObservationsをTopology Evidenceと同一Scope/世代に結合。`route_readbacks`は有限の候補Map（確定Fieldではない） | 旧版Downgrade、追加Field無検証、Evidence余剰、E118/E140相互流用を拒否 |

旧`route_paths_by_private_subnet`の閉じた値はPrivate Subnet IDをKeyとし、各Pathに `private_route_table_id`、`firewall_route_table_id`、`nat_route_table_id`、`nat_subnet_id`、`nat_gateway_id`、`nat_ipv4_default_target`、`availability_zone`、`private_ipv4_default_target`、`firewall_ipv4_default_target`、`nat_return_cidr`、`nat_return_target`、`ipv6_default_route`（厳密null）、`alternate_egress_targets`（厳密空配列）を含む。RTB/Subnet/NAT/IGW IDは既存の対応Prefixと8/17桁小文字16進形。Scope/AZ/CIDR/Topologyの一致、全Expected setとDigest比較を保持。現行`_o23_paths`はPlacement TupleにPublic IDも含めてAZ横断で「全要素が異なる」とするため、R5共有Public Tableで複数AZを比較すると失敗する。**これはBinderの受入れ上の矛盾であり、AWSがこのTopologyを拒否する証拠ではない。** [E05/E06]

### 10.3 Network Evidence v1の限界と追加契約の輪郭

- Native EvidenceのSource候補とIndependent Readbackを混同しない。E004（Firewall Identity）、E005（Firewall readiness）、E008（Route readiness）は活用するが、全Tableの全Association、AZ-local NAT、全CIDR Return、Lambda/Pod実配置、実効経路をそれだけでは証明しない。E006／E007の`network_v2`もNamed Projectionであり実観測を代用しない。[E08]
- **Inventory候補（X36-A）**：version付きScope (project/environment/partition/account/region/VPC)、Commitと対象構成世代、観測時刻・期限・独立Reader Subjectおよび承認付きDigest、AZ Name⇔AZ ID、完全なSubnet→Table Association、各TableのRoute Destination/Target/Origin/State/Propagation、VPC/IGW、NAT→Public Subnet、Firewall ARN→AZ/Attachment/Endpoint、NACL/SG/VPCEと受入れに必要な完全性。実Stateを得たとは扱わない。別承認された将来の管理在庫との突合境界を用意。
- **Lane Evidence候補（X36-B）**：有限集合 `route_readbacks` の各行には既存Route/Selection ID、送信元Scope・Subnet/AZ/Principal、送信先の認証済みIdentity、実効Next-HopとForward/Reverseの証拠Ref、観測／失効時刻、Reader Subjectが必要。例示Fieldは確定Schemaではない。非選択LaneはEvidenceを捏造せず、選択済みで欠落・曖昧・世代不一致・対象外はBLOCKED。Domain同一性と実到達を別々に比較する。
- **互換性**：既存Named Projections、旧 `network_v1_binding_schema`、`public_route_table_id`、Caller Signature、E118/E140、`purpose_ids`/`reserved_refs`、OFFLINE／LIVE区分、Scope・Nonce／Ref・Digest・寿命・既存上限を変えない。Z案で単一IDをAZの片方に丸めることを禁止。新版供給・Reader・Transportと比較器の版一致を承認し、旧Callerの正常動作／新旧混用拒否は別フェーズに限る。既存125件超でのページング留意や個別Document/Eventの上限を無視しない。

## 11. Producer / Consumer / Caller Mapping

| Producer（既存Owner境界） | Interface／段階 | Consumer／Caller | 採用条件・証拠の独立性 |
|---|---|---|---|
| Network base PR-C/C1 | `network`/`network_v2`、`network_inspection` | Firewall Rootおよび既存Network/Platform Caller。`compose_network_v1_binding`、`verify_network_versions` | VPC/Firewall Subnet出力→既存Firewall準備→独立Endpoint供給。NAT/Returnの準備をFirewallの前提に循環流用しない |
| Firewall Root PR-S/S7と別枠の独立Reader | E004 `firewall-ref` → E005 `firewall-readiness` | `network-protection:ready`、`network:protected-routes` | 同一Scope/Gating。Resource宣言とAttachmentの認証観測を別にし、`vpce`文字列を証拠にしない |
| Network protected routes PR-C/C1と別枠の独立Reader | E008 `route-readiness`、E006／E007の`network-v2` | Network readiness、各下流Root | 独立の実Route、Assoc、全CIDR、同一世代。Named Projectionだけでは受入不可 |
| Firewall allowlist producer PR-S/S7、独立O-23審査人 | E118 `egress-allowlist-ref`、E140 `helix-egress-allowlist-ref` | CI-INTの`_o23_input`／`_helix_egress`、Observability／Promotion | 書き手の宣言ではなく証跡を比較し、別Edge、異なるFunction／SG／同一世代Scopeを維持 |
| 将来の既存承認済みNetwork／Workload／Vendor Reader | X36-A／X36-B／X36-C（版付き候補） | CI-INT `_o23_paths`周辺の限定比較、既存Section/Caller統合境界 | Reader契約未取得。追加Authorityを今回導入しない。既存認証・用途・件数上限を超えない |

## 12. Shared Source and Ownership

- PR-C/C1（EXCLUSIVE候補）：`infra/modules/vpc`、`infra/services/dev/ca-central-1/network`。VPC Route Table／Subnet／NAT／IGWのWriter。FirewallのPolicyや独立証明を作らない。[E09]
- PR-S/S7（EXCLUSIVE候補）：`network-protection`。Firewall／Rule Group／Allowlistの既存所有。Runtime Route Table、独立Inventory、独立審査を兼務しない。[E07/E09]
- CI-INT：`scripts/ci/draft_interface_binding.py` の比較を保持。E118/E140両経路、Promotionの`_proof`／`_current_phases`、Phase／Scope／Digest、既存Local handoffの関係を破壊しない。比較の変更とOwnership Catalog変更は別。実変更時のPermitは閉じている。[E05/E06/E09]
- 共通Source候補の対象はACG-12の既存2件のみ。R3-01のArchitecture環境差分、R3-03/04の共有Binder、R3-06のI08最終判断は各担当またはMain Astraの責務。Scope、Writer、既存Non-activation/Guard、26 Roots・6 KMS Domain、M2a/Q3、Kustomize=false、既存Approval境界を広げない。

## 13. Dependency and Conflict Register

### State Impact and Migration Dependency Register

| 依存 | 事前に必要な正式情報 | 判定／所有・承認 |
|---|---|---|
| A2-Sの旧Return Address | 対象すべての`public_return[private_key]`の管理State存在/不存在、実RouteのOrigin／所有、対象Stack/Scope・世代 | 不存在かつOwner・管理集合に衝突なしなら最小差分候補。既存管理があればState migration／承認済み移管検討。コード上 `inspection=null` は代用不可 |
| A1-SのIGW | 既存Inlineの物理Route、別State／Writerの有無、単一所有へ移す契約、独立Route単位Identity | 既存Routeがある場合は自動取得を前提にしない。別承認のImport/Adoptionなどの扱い、承認済みSteady Stateが必要 |
| A1-Z／A2-Zの再キー化 | 既存StateのTable/Assoc/Route Address、AWS実ID、正当なShared契約、版付きNetwork Output | 極力既存キー維持。変更を要するならState migration／Import／所有の追加承認。未管理の扱い・無停止は未確定 |
| 未管理／伝播／AWS管理Route | 完全なRoute/AssociationのAuthoritative Inventory。Local、Gateway Endpoint、伝播、手動静的Routeの区別 | 正規AWS管理Routeを通常の管理Routeとして勝手に引き取らない。未知の静的Routeがある場合はA2の集合管理を保留 |
| Protected defaultのOwner移行 | 既存`private_nat[z]`／`private_firewall[z]`と有効Route、Endpoint準備の独立証拠 | 同Destination・別Address。安全な同一Plan切替も無停止も推定しない。既存段階Gateを維持。現時点では変更禁止 |
| 差分の実行許可 | 固定Checkout・Actual Blob、許可Path、Writer、目的、承認範囲、Audit、撤退時の非迂回条件 | 実装・State・Cloud操作はすべて別フェーズ。既存Owner未変更。C01/C02/C06 |

### Conflict Register

| Conflict ID | Related Task／Source／Shared Interface | Conflicting Requirement | Required Main Astra Decision |
|---|---|---|---|
| CR06／RC05-N04 | R3-01/R3-06、Network outputs、`compose_network_v1_binding`、`_o23_paths`、E118/E140 | R5で単一Public Tableは有効だが、旧Multi-AZ比較はAZごとに異なるPublic IDを要求 | 新版比較の支給とReaderを正式化。旧判定の単独緩和なし |
| CR07／RC05-N03 | R3-06、VPC `main.tf`／`inspection.tf`、Networkの既存Writer／State | Inline IGWとStandalone Returnの混在不可、既存Address・保護経路は維持 | A2-Sを条件付き推奨し、実Stateが不明な間は全管理移管をHOLD |
| CR16 | R3-03／R3-04／R3-06、CI-INT Binder、Security Runtime/Promotion/Local handoff | 局所比較の改善と既存Scope、閉じたSchema、Approval、既存Writerの両立 | Main Astraが共有Patch命令・受入れ境界を一元管理。別担当結果の補完はしていない |
| OD-N02／RC05-N06 | R3-01、DEV network variable／共通VPC | 現行DEVの1 NATと、上位環境の同一AZ Multi-AZ要件 | DEVは縮小で維持し、共通能力は残す。正式なDEV選択や上位環境設定を自動許可しない |

## 14. Classification Ledger

| Existing Item→R3-02扱い | 主分類 | 差分 | 根拠・残余 |
|---|---|---|---|
| RC05-A01 | ALREADY_SATISFIED | CONFIRMED | 共有方向がOwner/R5と整合。New Binder proof別。A01–A04、E01/E06 |
| RC05-A02 | ALREADY_SATISFIED | CONFIRMED | 保護要求AZのDirect NAT除外、Pending保持。E03/E04 |
| RC05-A03 | ALREADY_SATISFIED | CONFIRMED | 既存Scope/比較/Readback境界の分離。Full R00なし。E05/E06/E08 |
| RC05-N01 | SOURCE_READY | REFINED | 既存Reject-only、共通受付拡大なし。E06/E09 |
| RC05-N02 | SOURCE_READY | CONFIRMED | 既存入力長とHost契約の狭い原子的整合。E06–E08 |
| RC05-N03／OD-N01 | OWNER_DECISION_REQUIRED | DEFERRED | A2-S条件付き推奨、State/Writerがなければ全案HOLD。E01/E03、F01/F02 |
| RC05-N04／X36-A | EXTERNAL_CONTRACT_REQUIRED | REFINED | shared-aware、独立Inventory、版付きNetwork Observationが必要。E05/E06/E08、F03/F05 |
| RC05-N05／X36-B | EXTERNAL_CONTRACT_REQUIRED | REFINED | 23 Laneに区間適用、版付き選択/観測契約。E06/E08、A06 |
| RC05-N06／OD-N02 | OWNER_DECISION_REQUIRED | REFINED | 1 AZ/1 NATの維持を推奨。Ownerの方向は承認済み、今回は実配置の決定や追加NAT承認なし。A01–A04、E02/E04 |
| RC05-X36-C | EXTERNAL_CONTRACT_REQUIRED | CONFIRMED | Placement、承認済Destination、正式Tenant/Readerの入力残り。A06 |
| RC05-C01 | ENVIRONMENT_CHECK_REQUIRED | BLOCKED | 固定Checkoutと実装開始時の鮮度/入力。E09 |
| RC05-C02 | ENVIRONMENT_CHECK_REQUIRED | BLOCKED | 実際の許可PathとWriter。E09 |
| RC05-C03 | ENVIRONMENT_CHECK_REQUIRED | BLOCKED | 実Host/独立Reader接続とScope。E05/E08 |
| RC05-C06 | ENVIRONMENT_CHECK_REQUIRED | BLOCKED | 正式AZ ID/Name、CIDR、選択、環境設定版。A02/E02 |
| RC05-R00 | RUNTIME_EVIDENCE_REQUIRED | BLOCKED | Topology、State所有、Association、対称経路。F03/F05、E03–E08 |
| RC05-R01–R23（§9.2に全展開） | RUNTIME_EVIDENCE_REQUIRED | REFINED | 選択時に個別証跡。非選択なら独立に対象外を確認。A06、E06/E08 |

| 主要分類 | 明細数 |
|---|---:|
| ALREADY_SATISFIED | 3 |
| SOURCE_READY | 2 |
| OWNER_DECISION_REQUIRED | 2 |
| EXTERNAL_CONTRACT_REQUIRED | 3 |
| ENVIRONMENT_CHECK_REQUIRED | 4 |
| RUNTIME_EVIDENCE_REQUIRED | 24 |
| UNVERIFIED | 0 |
| 合計 | 38 |

台帳は16行（末尾23 Laneを1表示に集約）→ 38明細（15＋23）。R00は別枠、R01～R23の全ID・区間は§9.2。RC05の旧IDからの対応は表の全行、X36-A/BはN04/N05へ対応し重複計上しない。UNVERIFIED=0は独立の主分類明細数であって、実State等が確認済みの意味ではない（未取得事項は他の分類と`19に明記）。この38は本担当の分類明細数であり全Batch候補38件とは別の母集団。新規R3-02-NNN候補なし。

## 15. Implementation-ready Scope

- ACG-12の既存RC05-N01（REJECTION_ONLY）、RC05-N02（PRODUCER_CONTRACT／該当箇所を原子的に整合）の局所2件のみ。正式実行許可と実装計画は別。
- A2-Sの論理設計を優先候補にできるが、Route移管や共有Multi-AZの正の受入れをSOURCE_READY扱いにしない。Terraformの設計スケッチ（実行可能コードではない）：

~~~text
for each selected protected AZ z:
  protected_private_table[z].default := observed_firewall_endpoint[z]
  firewall_subnet_table[z].default  := same_az_nat[z]
  for each protected private CIDR c in AZ z:
    public_table_owner.return[c]    := observed_firewall_endpoint[z]

A2-S: one table owns authorized IPv4 default to IGW and all authorized returns.
No return, direct NAT fallback, or activation if required evidence is missing.
~~~

共通ModuleのRoot入力／OutputやCallerを拡張するときは既存Named Projection、Evidence Digest、保護経路、Provider管理方式の衝突を設計で解消してから個別承認とする。Source候補≠SOURCE_IMPLEMENTED。

## 16. Deferred / External / Environment / Runtime Scope

| 必要事項 | 正式供給元／必要条件 | 未成立時 |
|---|---|---|
| X36-A Network Inventory | 既存の承認済み独立Network Reader。VPC/IGW、AZ ID、Subnet/Assoc、Table/Routeの全件、Firewall Policy/Rule Group/Attachment、NAT/EIP/ENI、ACL/SG/VPCE、完全性・Scope・世代。同じ実体をCloud/管理State側で別々に照合する条件 | A2-S/A1-SのRoute移管と共有Multi-AZのPositive Proofを停止 |
| X36-B Lane Observation | 正式SelectionのSourceと独立のLane Reader。Lane/区間・Host/TLS/送信元/AZ・Identity・同一世代。各Edge独立Reference。欠落や不明をFalseに変換しない | 当該選択LaneはBLOCKED。Schema・Evidenceの版を勝手に変更しない |
| X36-C Placement／承認Host | Workload/Registry/Vendorの既存Ownerと独立Reader。承認済み正規FQDN/用途/選択、配置、Secretの内容ではないRef、Valid scope | DNS解決やSource例から到達・Tenantを推定しない |
| C01/C02/C03/C06 | 正式Checkout/Permit、既存Writer、承認済み実Host/Reader接続、非機密環境Inventory | 実装・検証を開始しない |
| R00 | 独立の実State所有・実Route/Association全件・IPv4 forward/reverseの同Endpoint・誤経路なし・Fail-closed・AWS管理経路と非保護境界の分離。ここでは実観測を取得しない | RUNTIME_NOT_VERIFIED |
| R01–R23 | R00に加え正式選択した各区間の独立実観測、非選択は正式Selectionで境界確認。未選択Vendorを開かない | Laneの有効化禁止。Managed通信を利用してVPC経路を成功扱いしない |

費用：`ΔNAT時間・処理量−承認済の該当割引＋ΔFirewall Endpoint時間・処理量＋EIP／データ転送／必要VPCE／Log等＋運用工数`。TableのS/Z選択は同じ物理NAT/FW数と経路なら構成・運用差が主。保護AZを増やすことはFW/NAT/Endpointの容量・時間費用に影響。AWS Public Pricingのsame-region/same-network-path・一対一割引条件、対象外処理量・オプションを分離し、実費・Free Tier・補償額は推定しない。AZ越えを費用目的で保護経路に導入しない。[F07/F08]

## 17. Owner Decisions Required

| Decision | 推奨 | 採用不可条件／追加承認 |
|---|---|---|
| OD-N01 | **A2-Sを条件付き第一候補**。R5共有Tableと現行Public Table/Assoc/IGW責務を維持し、正式に所有を確認した全Returnだけを同じ単一管理に揃える | 実Standalone State存在／不明、説明できない未管理Route、別Writer、所有移管未承認、Readback/Binder版未成立では変更保留。A1-Sは独立IGWへの正式引継ぎが成立する場合に限り次点。Z案は別のR5/Output/Caller/State判断が必要 |
| OD-N02 | **DEVは1保護AZ／1 NATを維持し、STG／PRODの同一AZ Firewall＋NATと対称経路は共通Moduleで能力維持**。実際に保護対象となる各上位AZに固有NATが必要 | DEV複数保護AZ、Cross-AZ fallback、未選択Vendor、SG拡張、Firewall無効化、Provider Upgrade前提は採らない。承認済み方向を再審議せず、正式選択・値・実装権限は別 |

新しいOwner Decision IDは申請しない。OD-R01–09の既存承認と付随条件は変更しない。

## 18. Acceptance Criteria Evaluation

- **達成（調査の範囲）**：4案同一比較、R5共有TableとAZ-localを区別、DEV／STG／PROD条件、両方向RouteのOwner、既存と候補Address、State依存、ACG-12差分、23 Laneの差分、外部Evidence、Owner推奨を記述した。
- **達成（境界）**：Inline/Standalone混在を許容せず、保護経路Cross-AZ・直NAT fallback、`route=[]`の安易な採用、SG拡張、無断のState Address変更、Provider Upgrade前提、O-23解除を排除した。
- **未達成（別フェーズ）**：実State不存在、実AWS Route 所有、実効双方向経路、Multi-AZ比較の新版受入れ、統合実装、Runtime、Activationは認定しない。Route管理の移行が完了したとは言わない。

## 19. Errors, Limitations and Unverified Items

- 旧添付は当初参照不可だったため代替内容で調査せず、Owner再添付の同じ指示書を読み取って今回の再調査を開始した。
- 固定Sourceの実ファイルは`network-protection/main.tf.json`と`network-firewall-rule-group.tf`であり、初期参照の`main.tf`および`interfaces/contracts.json`は該当せず、正式`infra/catalog/interfaces/contracts.json`を使用した。
- 実State・実AWS/Vendor/Runtimeは調査対象外で未取得。AZ、CIDR、Quota、価格、実効SG/ACL、Endpoint、IAM、資格情報、SaaS条件、整合済みInventory、Readerの実接続は確認していない。固定Source・図・公式ドキュメント・過去報告からこれらを補わない。
- Provider公式記述と固定Sourceの静的照合であり、移管時の無停止、実Route作成順序、関連付けに関する運用保証はない。テストコード／CIは実行していない。

## 20. Final Research Status

**RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES**（R3-02の読み取り専用再調査のみ）。A2-Sは条件付き、DEV 1保護AZ／1 NAT維持を推奨。ACG-12は局所候補2件のみ。Route移管、共有Multi-AZのPositive Proof、実装認定は保留。Batch 11B SOURCE_INCOMPLETE、RUNTIME_NOT_VERIFIED、Implementation Authority CLOSED、Governance Authority CLOSED、Activation NOT_PERMITTED。
