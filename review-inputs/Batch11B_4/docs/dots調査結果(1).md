T06｜SA06｜X08・I07-A・I07-F19・Elastic Decoder 調査報告

1. Execution Information
- Order ID：B11B-POST3-RESEARCH-01
- Task ID：T06
- Subagent ID：SA06
- Assigned Scope：Elastic Security Lake、7 Data Streams、Native Detection、Terraform、KQL、Evidence v2、Independent Reader、Decoder Qualification
- Execution Status：READ_ONLY_RESEARCH_COMPLETED_WITH_LOCAL_BLOCKERS
- 調査日：2026-12-16 UTC
- Repository：takayuki-ishida-engineer/aws-terraform-portfolio
- Branch指定：claude/preimpl-option-c-20261211
- 固定Commit：53b654884e472e1f8029566f771d23cb9a6ff5fb
- 固定ソース：GitHub固定Commit (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- 固定Tree取得：成功、recursive listingのtruncated=false
- 主要調査対象ファイル：取得成功
- 参照資料：
  - AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf
  - Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md
  - 統合指示文v1.2
  - Elastic Integration、Terraform Provider、Kibana Fleet、OCSF、AWS、Apache Arrow、PyPI、CISA、systemd、Linux、Pythonの公式資料および公式Source
- 未取得：実Tenant、実AWS、実Worker Host、実Wheel、独立承認済みBaseline、実行時Credential、実環境Evidence。いずれも今回の取得禁止対象。
- 前回確定仕様書は指定Library IDの本文を取得した。指定SHA-256とのバイト単位の再照合は実施していない。
2. Executive Summary

I07-A/B11B-V02は引き続きPARTIAL_COHERENT。X08全体をSOURCE_READYまたはSOURCE_COMPLETEとは判定できない。

一方、次の論点は公開情報と固定Sourceから具体化できた。
1. Elastic Integration 2.10.1では、入口の`event`と6個のRouting先を区別する必要がある。7ストリームを7個のFleet Inputとして作成する設計ではない。
2. AWS公式資料でCloudTrail Management Eventsの製品名、Vendor、Feature、対象3クラス、OCSF 1.1.0を確認した。
3. 既存Terraformの単一ストリーム依存を解消するProducer、Consumer、Analyst Role、ILM、Rule別Indexの変更契約を具体化した。
4. Provider v0.17.0の実Sourceから、Terraform Resource IDとKibana Object ID、rule_idの違いを確認した。現在の`security_rule_candidates.rule_id = r.id`は識別子の意味が不正確である。
5. KQLの3クラスとDatasetの組合せ、Recipientの競合排除条件を具体化した。ただしKQLだけでは配列、欠損、意味の誤対応を排除できない。
6. 既存の`_elastic_sample_join`は実装されているが、bind_elastic_detectionから呼び出されていない。さらにRow Group内位置の上限判定が不十分である。
7. 既存Trusted Context Schemaは既に`LIVE`を許容している。I07-F19向けに共通SchemaのEvidence Classを拡張する必要はない。
8. PyArrow 26.0.1の対象Wheelについて、公開Registryから正確なファイル名、SHA-256、55,043,763 bytes、ABI、Architecture、公開日時を確認した。
9. PyArrow 26.0.1ではCISA KEV掲載のBrotli CVE-2026-111497に対する依存更新が公式ReleaseおよびSourceで確認できた。ただし実Wheelの適格性は未成立。
重要な残存Blockerは以下である。
- Elasticsearch/Kibana/Fleetの実VersionとInstalled Assetの独立Baseline。
- RecipientおよびCloudTrail eventIDのSource固有Mappingの証明。
- 3段階の全件列挙とSnapshot Boundary。
- 元Record DigestおよびPhysical Schema Fingerprintの正式なPreimage。
- 認証済みReader、Approval Authority、既存Isolated Hostとの実接続。
- Worker Hostおよび実Artifact Qualification。
- Template Read APIに必要な管理権限とIndependent Read-only Readerの整合性。
前回報告の「比較Helperはあるが実取得経路が不足」という評価は妥当である。ただし、固定Source上の新Helperの局所的な不足、共通Schemaの既存LIVE対応、Providerの識別子処理、Wheelの正確な長さは今回追加で確認できた。

3. Investigation Coverage
ID	調査項目	調査結果	判定	Evidence ID
A01	Package・Source Version	2.10.1、2.0、OCSF 1.1.0の指定整合	ALREADY_SATISFIED	S01,S08,E01,A01
A02	既存SQS Input	単一入口、Role、Namespace、Parser、Parquet設定あり	ALREADY_SATISFIED	S01,E03
A03	E113	v1 Transport、外部証跡要求、非活性	ALREADY_SATISFIED	S06,S08
A04	既存Rule非活性	外部選択時false、既存Metadataあり	ALREADY_SATISFIED	S03,S05,P02
A05	I07-F19共通列挙	4 Class定義済み	ALREADY_SATISFIED	S09
B01	7ストリームProducer/Consumer	有限Mapと旧Output維持	SOURCE_READY	E01,E02,S01–S05
B02	Rule別Index・Analyst	3/2/2と7の分離	SOURCE_READY	E02,P02,S03–S05
B03	ILM宣言	既存1＋追加6、同一Policy	SOURCE_READY	P01,S03
B04	KQL文字列	Class/Dataset、Recipient条件の固定案	SOURCE_READY	E02,E04,A01,S05–S06
B05	Rule Identity	Terraform ID、Kibana ID、rule_id分離	SOURCE_READY	P02,P03,S04
B06	v2 Dispatch・比較拒否条件	既存v1を変更せず独立判定	SOURCE_READY	S06,S09
D01	隔離実BaselineのClass	実観測と独立評価成果物の分類境界	OWNER_DECISION_REQUIRED	M01,F01
X01	Reader/Authority	認証済み供給経路不足	EXTERNAL_CONTRACT_REQUIRED	S07,F01
X02	Installed Asset Baseline	正式Stack別生成・所有権契約不足	EXTERNAL_CONTRACT_REQUIRED	E05,E06,F01
X03	Physical Schema・Digest	元RowのPreimageとEncoding不足	EXTERNAL_CONTRACT_REQUIRED	A01,D02,F01
X04	Population	確定境界、遅延到着、Coverage Authority不足	EXTERNAL_CONTRACT_REQUIRED	A02,A03,F01
X05	Template Reader	読取専用権限と管理APIの分離不足	EXTERNAL_CONTRACT_REQUIRED	E07
X06	Worker供給・Provenance	承認済みLauncher、Worker配置、真正性契約不足	EXTERNAL_CONTRACT_REQUIRED	D01–D05,F01
C01	Checkout/統制	次回実行時の実Checkout	ENVIRONMENT_CHECK_REQUIRED	M01,F01
C02	Blob/Owner/Writer	有効な変更許可を別途照合	ENVIRONMENT_CHECK_REQUIRED	S09
C03	実Reader接続	Host側の真正なProvider接続	ENVIRONMENT_CHECK_REQUIRED	S07
C04	実Worker	Identity、ABI、Isolation、Limits	ENVIRONMENT_CHECK_REQUIRED	D04,D05
C05	実Wheel	実測、Provenance、SBOM、Advisory	ENVIRONMENT_CHECK_REQUIRED	D01–D03
C06	承認済みBaseline	非機密Schema、Lock、Manifest	ENVIRONMENT_CHECK_REQUIRED	M01,F01
R01	実Stack/Fleet	導入Version、適用Revision、Asset実在性	RUNTIME_EVIDENCE_REQUIRED	E05,E06
R02	Recipient・Actor・Management	実Source固有の意味とスカラー性	RUNTIME_EVIDENCE_REQUIRED	A01,E03,E04
R03	ILM・Rule・Role実効性	Backing Index、実効設定、実効権限	RUNTIME_EVIDENCE_REQUIRED	E07,P02
R04	3段階全件相関	実Record、全件性、一意性	RUNTIME_EVIDENCE_REQUIRED	A02,A03,E08
R05	Authority有効性	有効期限、失効、Generation、独立性	RUNTIME_EVIDENCE_REQUIRED	S07,F01
U01	Wheel個別署名・SBOM公開状況	対象Wheel固有の完全な真正性資料は未確認	UNVERIFIED	D01,D03
4. Detailed Findings

T06-F01｜X08｜I07-A｜B11B-V02：Version Contract

固定Sourceでは以下を確認した。
- elasticstack_fleet_integration.security_lake.version = "2.10.1"
- AWS Native Source、Subscriberとも`source_version = "2.0"`
- Root Provider制約は`~> 0.17.0`
- Child Provider制約は`>= 0.17.0, < 0.18.0`
- ECK Elasticsearch、Kibana、Fleet Server、Security Lake AgentのTemplateは`${elastic_stack_version}`を参照する。
- ECK OperatorのPinとElastic Stack本体のVersionは別物である。
Elastic公式Integrationの固定Commitは`b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018`。

ManifestはKibana ^8.16.5 || ^9.0.0、Integration Subscription basic。Elastic公式Integration DocumentationもOCSF 1.1.0対応を記載する。

AWSのSecurity Lake Source Version 2はCloudTrail Managementを以下として定義する。
Field	Value
metadata.product.name	CloudTrail
metadata.product.vendor_name	AWS
metadata.product.feature.name	Management
metadata.version	1.1.0
Class	API Activity、Authentication、Account Change
OCSF v1.1.0のCategory/Class定義との組合せは、それぞれ6003、3002、3001。

重要： IntegrationがBasic対象であることは、対象Tenantの全Detection機能、Reader権限、機能設定を保証しない。ProviderのVersion制約も実際に選択されたBinaryの証明ではない。固定Treeのexternal-services Rootには追跡された`.terraform.lock.hcl`を確認できなかった。

実Stackは原則同一VersionでBaseline化する。Fleetの互換性条件はElasticsearchがFleet Server以上、Fleet ServerがAgent以上、KibanaはElasticsearchと同一Minorを満たすこと。既存Templateの同一Version参照は維持する。

判定：宣言済みVersionはALREADY_SATISFIED。実導入VersionはC06/R01。

T06-F02｜7 Data Streams

N = replace("${project}-dev", "-", "_")とする。固定Sourceから実Project値を捏造しない。
Dataset	正確なData Stream	Routing条件	Detection
event	logs-amazon_security_lake.event-N	入口・未Reroute	全3ルール
application_activity	logs-amazon_security_lake.application_activity-N	category_uid=6	全3ルール
iam	logs-amazon_security_lake.iam-N	category_uid=3	root_usage
system_activity	logs-amazon_security_lake.system_activity-N	category_uid=1	なし
findings	logs-amazon_security_lake.findings-N	category_uid=2	なし
network_activity	logs-amazon_security_lake.network_activity-N	category_uid=4	なし
discovery	logs-amazon_security_lake.discovery-N	category_uid=5	なし
表の末尾`N`は実際のNamespaceへの置換記号であり、文字列`N`を使用しない。

Index Templateは上記から`-N`を除いた名前。Custom Componentは各Template名の末尾に`@custom`を付ける。

公式Routingは入力Namespaceを優先し、取得できない場合に`default`を使う。ただし本案件は既存Namespace以外を受け入れない。defaultへのRoutingは成功扱いにしない。

既存Fleetは`amazon_security_lake.event`だけをInputとして持つ。公式Packageでも残る6 DatasetはRouting先であり、各Directoryはfieldsとmanifestを持つ。入口を7重化する理由はない。

現状の`data_stream_name`、index_template_name、security_data_stream_name、ECK Resolverの`security_data_stream`はいずれも入口の意味を保持する。

判定：B01/B02/B03。

T06-F03｜KQL・Recipient

公式Pipelineの固定Sourceで確認した変換：
- ocsf.cloud.account.uid → cloud.account.id
- ocsf.cloud.region → cloud.region
- ocsf.metadata.uid → event.id
- ocsf.class_uid、ocsf.category_uid → string
- ocsf.unmappedがStringの場合はJSON解析。非Mapまたは解析失敗時は`.value`へ格納される経路がある。
- ocsf.unmappedは対象3 Datasetとも`flattened`。
- ocsf.api.operation、ocsf.api.service.name、ocsf.actor.user.typeは対象PackageのKeyword定義を確認。
- ocsf.metadata.product.feature.*はDynamic Mappingを利用しており、個別の`feature.name`が実Indexで期待どおり生成された事実は別途必要。
- Pipelineは状況により重複したOCSF Fieldを除去する。既存`preserve_duplicate_custom_fields=true`を維持する。
AWSが保証するのはCloudTrailの`recipientAccountId`がイベント受領Accountであり、userIdentity.accountIdと異なる場合があること。OCSFのCloud Account自体は任意のCloud Account情報であり、常にCloudTrail Recipientを意味するという普遍的な仕様は確認できなかった。

ocsf.unmapped.recipientAccountIdについても、Fieldを保持し得ることと、全対象イベントで値が存在することは別である。

従って：
- Primaryのみ：Recipientと等しいことを独立証明する。
- Fallbackのみ：元のRecipientが保持され、検索可能であることを独立証明する。
- 両方存在：両方とも同一のRecipientに一致する。
- 両方不在、競合、不正形式、明示nullによる代替、配列、同じ値の重複配列：拒否。
- ActorをRecipientの代替にしない。
KQLは複数値を個別に評価するため、正しい値と別の値が同居した配列を完全には排除できない。Synthetic _sourceは条件によって配列の順序変更、重複除去、null消失を起こす。Indexed Recordの見かけだけで元のスカラー性を証明してはならない。

明示的なMapping、Field Caps、実際の検索可能性、原記録側の型、変換経路、対象母集団の完全性を組み合わせる。

判定：KQL文字列B04、意味の証明R02。

T06-F04｜Provider・Rule Identity・ILM

Provider v0.17.0の実Sourceで確認した。
- indexはList of String。
- enabledは省略時true。既存外部選択時false指定の維持が必須。
- Query Rule生成時に`rule_id`を省略すると自動生成。
- rule_idはOptional＋Computedで明示変更にReplacement条件がある。
- space_idもReplacement対象。
- Terraform IDはSpaceとKibana Object IDから構成するComposite ID。
- ReadはKibana Object UUIDを使用。
- Query Updateでは既知の`rule_id`があれば`id`を送らず`rule_id`を使用する。
- actions、exceptions_list等は空Listが必ず空Listとして送信されるわけではない。
このため、既存`security_rule_candidates.rule_id = r.id`はTerraform IDをRule IDと呼んでいる。既存Outputの意味を突然変更せず、後述のv2 Outputで正確に分離する。

ILM Attachmentは既存Componentを読み、Nested Settingsへ`index.lifecycle.name`をMergeして書き戻す。Versionは更新しない。既存ILMがあっても、Create時は警告のうえ上書きし得る。Provider自身は第三者Writerとの排他性を保証しない。

@custom変更はNamespaceを含まないTemplateに作用するため、同一Cluster内の他Namespaceにも影響し得る。環境専用Clusterと対象Templateの排他的所有を確認できない場合、実適用を拒否する。

判定：B03/B05、実効性R03。

T06-F05｜Fleet生成Asset・Independent Reader

Kibana v8.19.0公式Sourceを参照すると、以下の生成規則が確認できる。これは対象Tenantが8.19.0であることを意味しない。
- IntegrationのEvent Pipeline Directoryには22ファイル。
- 6 Routing先には既存Pipeline Fileがなく、FleetはDefault Pipelineを生成する経路を持つ。
- この条件では22＋6＝28個のPackage関連Pipelineが候補となる。
- Pipeline IDは基本`logs-amazon_security_lake.<dataset>-2.10.1`。子Pipelineには元のPipeline名が付く。
- Custom Pipeline呼出順は`global@custom`、logs@custom、logs-amazon_security_lake.integration@custom、logs-amazon_security_lake.<dataset>@custom。
- その後にRouting Ruleを追加する。
- Rerouteが成立した場合は元Pipelineの後続処理がスキップされる。最終処理が必ず行われるという証明にはならない。
- 通常のDataset TemplateはPriority 200、Patternは`logs-amazon_security_lake.<dataset>-*`。
- 基本Componentsはlogs mappings/settings、Package、logs custom、Dataset custom、ECS mappings、Fleet globals、設定依存のAgent ID verification。
Package 2.10.1のAgent Templateでは`decoding_process_parallel=false`の場合、Handlebars条件によって設定行が省略され得る。Filebeat公式の既定値はfalse。宣言値、Compiled Policy、適用したAgent Versionの既定値を区別し、falseの意味を保ったことを確認する。

ProviderのIntegration Policyでは`.id`と`.policy_id`はAPIのPackage Policy IDから設定される。一方、単数`agent_policy_id`を構成した場合、State更新では単数Fieldを優先する経路がある。実際の複数Policy関連付けの不存在はStateだけでは証明できない。独立Readbackで`policy_ids`全件を確認する。

重要な権限上の問題：

Elasticsearch公式APIではIndex TemplateおよびComponent Template取得にも`manage_index_templates`が記載されている。Read-only Readerにこの権限を安易に追加することはできない。Simulationだけを避けても解消しない。

既に認可された独立したInventory発行者から、完全なTemplate/Component原文、取得主体、Generation、時刻、Scope、署名・承認の検証結果を受ける経路が必要。単なるTerraform Writerの自己申告やHashだけでは不足する。

判定：X02/X05/R01。
T06-F06｜Evidence v2・I07-F19

固定Sourceの`infra/catalog/interfaces/contracts.json`では既にEvidence Classとして次を許容する。
- SOURCE
- OFFLINE
- EMULATOR
- LIVE
一方、現在の`bind_elastic_detection`は`OFFLINE`だけを受け入れ、異なるEvidence Referenceが同じDigestを持つ場合も拒否する。

現行の`_elastic_sample_join`は以下を照合する。
- 4 InventoryとSample IDのCanonical Digest。
- 共有Lake Object以外のRecord再利用禁止。
- ObjectのSource名、Version、容量。
- Event ID、Document Identity、Physical Positionの重複。
- Recipient、Actor、Region、Operation、Service、Feature。
- 3 Class、許可Dataset、Namespace。
- 未使用Record禁止。
ただし、このHelperは定義のみで、現行Binderは引き続き`_elastic_mapping`と`_elastic_rules`を呼び出している。

さらに次の不足がある。
1. row_index < obj["row_count"]はObject全体の件数と比較している。Group内位置の妥当性は証明できない。
2. Category UIDはLakeとIndexedの一致を確認するが、3001/3002→3、6003→6の強制がない。
3. Metadataの完全な型・真正性、Object Version、ETag、Actual KMS Key、Physical Schemaは独立検証されない。
4. ActorやOperation等の一致だけでは、それらの元データの意味を保証しない。
5. 最大256件のInventoryと未使用Record拒否は、HitがないObjectまで含む母集団Inventoryの代替にはならない。
6. _anchoredのSelf DigestおよびCanonical Hashは真正なAuthorityの証明ではない。
7. _JournalHost._check()はClaim済みの場合にApprovalを再確認する。ClaimしないRead-only比較経路では、これだけに失効確認を依存できない。
判定：B06、X01/X03/X04、R04/R05。

T06-F07｜Three-stage Correlation

正式な取得設計は以下。今回は実行していない。

Stage 1：CloudTrail
- 承認済みAccount/Region/期間/IDを先に固定する。
- LookupEventsを`EventId`で実施する設計。Managementは`EventCategory=insight`を指定しない。
- MaxResults 50、同じ検索条件でNextTokenを最後まで処理。
- 90日以内、Account/Regionごと2 requests/secの制約を考慮。
- 応答`EventId`と原イベント`eventID`を照合。
- sharedEventIDは同一操作の別Accountイベントを識別できないため代替禁止。
- イベント時刻、Account、Region、Recipient、Actor、Category、Operation、Serviceを別Fieldとして保持する。
- 90日を超える対象はLookupEventsで取得できたことにしない。
Stage 2：Security Lake
- Glue GetTableによる実際の`cloud_trail_mgmt_2_0`テーブル、Catalog ID、Database、Location、Schema確認。
- 承認されたPrefixのみListObjectsV2で全件列挙。継続Token再利用、欠落、重複Key、Scope逸脱、途中打切りを拒否。
- ListObjectsV2はVersion IDを返さない。HeadObjectでExpectedBucketOwner、IfMatch、ETag、Length、LastModifiedを照合。
- GetObjectはExpectedBucketOwner、IfMatch、実際のVersion IDがある場合のみVersionIdを指定。
- Version指定失敗からCurrentへのFallbackは禁止。
- Versionなしまたは`null`の場合は、Mutable Inputを明示承認された場合のみ条件付取得。
- HTTP 200、完全なEOF、正のLength、最大67,108,864 bytes、Actual KMS ARN、Bucket Key Mode、SHA-256を確認。
- ETagをDigestとしない。
- Bucket Key有効時はBucket ARN、無効時はObject ARNのS3 Encryption Contextを確認する。
- GetObject API ReferenceはSSE-KMSについて`kms:GenerateDataKey`と`kms:Decrypt`を記載する一方、S3 User GuideおよびRequired Permissionsではダウンロードについて`kms:Decrypt`を記載する。HeadObjectのChecksum Modeには別途両権限の記載がある。独断でReaderにGenerateDataKeyを追加せず、SA03の実効権限契約で対象操作を限定する。
- 全Object、全Row Group、全Recordを走査。対象IDに一致しないObjectも完了証明に含める。
- 前後の列挙とObject Identityを再照合し、変化があれば全取得結果を破棄する。
- 同一列挙結果が2回得られてもAtomic Snapshotや遅延到着の不存在は証明できない。
Stage 3：Elastic Indexed Record
- 対象は`event`、iam、application_activityの正確な3 Stream。
- allow_partial_search_results=false、allow_no_indices=false、ignore_unavailable=false。
- event.idの完全一致、size=2、track_total_hits=true、timeout=15s。
- hits.total.relation=eqかつ値1、実Hit数1、timeoutなし、Shard Failureなしを必須とする。
- 0件は未観測、複数は曖昧、部分結果は拒否。
- Cluster UUID、Backing Index名/UUID、Document ID、Data Stream、Dataset、Namespace、実Mapping、正規化結果を照合。
- 全件走査が必要な場合、正式に許可されたPITと`search_after`による同一Snapshot取得を候補とする。PITを使用する場合は開始時に正確な対象Indexを指定し、その後の検索ではPITを指定する。最新PIT ID、同一Query、完全なSort値、最後のPageまでの完了が必要。PIT自体の導入権限は別途必要。
- 3 Stream外への誤Routing不存在を、3 Stream検索の結果だけから推測しない。
全件一意性の成立条件

対象Populationと確定したCutoffを独立Authorityが先に承認し、その範囲内で各Event IDに対してCloudTrail、Lake Record、Elastic Indexed Recordがそれぞれ厳密に1件。Object内位置は`(bucket, key, version/immutable observation, group, row-within-group)`で識別する。

途中取得不能、重複、Late Arrival、対象外データ混入、未承認Snapshot、同一イベントの複数経路投入、Source固有のMapping不明をすべて拒否する。

判定：X03/X04/R04。

T06-F08｜Decoder Qualification
項目	確認結果
Candidate	PyArrow 26.0.1
Official Distribution	PyPI、Apache Arrow
Wheel	pyarrow-26.0.1-cp312-cp312-manylinux_2_28_x86_64.whl
SHA-256	c718bf97a92a6dea97fd1062c3b9f9e2e83cb9cc926e752289fa4ffff41738f9
Artifact Length	55,043,763 bytes
Upload UTC	2026-11-03T10:49:45.732331Z
ABI	cp312-cp312
Architecture	x86-64
Platform	Linux、glibc 2.28以上
Requires Python	>=3.11。選定対象は3.12
PyPI License Expression	Apache-2.0
PyPI requires_dist	null。Native Dependencyなしという意味ではない
PyPI has_sig	false
PyPI Provenance	対象Wheelについて公開Attestationを確認できず
Yanked	false
PyPI vulnerabilities	取得したVersion JSONでは空配列。安全性の証明ではない
実Wheel SHA/Length	未実測
SBOM、NOTICE、Native Dependency	未確認
実Host適合性	未確認
採用可否	NOT_QUALIFIED
前回Appendix F6のSHA-256は今回取得した公式JSONと一致した。Appendix C.6の過去の撤回情報をそのまま再利用したのではなく、Registryを独立参照した結果である。

Apache Arrow 26.0.1の公式ReleaseではBrotliのセキュリティ修正を記載。固定Tagの`cpp/thirdparty/versions.txt`ではBrotli v1.2.1を指定する。

CISA公式KEV Catalogの確認時点のVersionは2026.12.11、1,826件。CVE-2026-111497は2026-10-27に登録されている。

この結果は上流で修正対応された事実を示す。対象Wheel内部に実際にどのLibraryが含まれるか、Native Libraryの他のVulnerability、Host Libraryとの動的Link、実使用条件は未証明。実Artifactの独立SBOMとAdvisory/KEV判定が必要である。

MASTER POLICY v19.1の実使用上のCritical/HighまたはKEVをBLOCKINGとする条件を維持する。
5. Confirmed Source Implementation Contracts

以下は技術契約の確定範囲であり、書込許可、導入許可、実適用許可ではない。ファイル名、Resource名は既存のものを維持する。

B01｜7ストリームProducer/Consumer

対象：
1. infra/modules/elastic_security_lake_fleet/outputs.tf
2. infra/modules/elastic_stack_config/variables.tf
3. infra/modules/elastic_stack_config/main.tf
4. infra/modules/elastic_stack_config/outputs.tf
5. infra/services/dev/ca-central-1/external-services/main.tf
6. scripts/ci/draft_interface_binding.py
Fleet Outputに追加する契約案：
- security_streams：map(object({data_stream_name=string,index_template_name=string}))
- Keyは`event,application_activity,iam,system_activity,findings,network_activity,discovery`の完全一致。
- 値は`logs-amazon_security_lake.<key>-<N>`と`logs-amazon_security_lake.<key>`を既存`local.namespace`から生成する。
- 既存IntegrationとIntegration Policyへの依存を維持する。
- data_stream_name、index_template_name、security_lake_ingestion_candidateは変更しない。
Rootは選択された`module.elastic_security_lake_fleet[each.key]`から既存`security_external_stream`と追加`security_external_streams`を同時に渡す。

Stack変数は追加MapのDefaultをnullとし、内部Managed Modeは従来どおり両方null。外部選択時は両方必須。片側のみ、空Map、余分なKey、欠落Key、nullメンバー、異なるNamespace、重複名、Wildcard、default、既存Logs/AIとの衝突を拒否。

既存Eventフィールドと追加Mapの`event`値を完全一致させる。

Rootの`external_services_candidate.elastic`に、従来の単数Outputを保持したまま`security_streams`、security_rule_indices、security_rule_candidates_v2を追加する。

未選択時に新規Stream、Role、Rule、Attachmentを作らない。旧ECK Resolverの単一入口契約、M2a null Guardを変更しない。

B02｜Analyst Role・Rule別Index

elasticstack_elasticsearch_security_role.security_analyst[0]を維持する。
- 外部選択時：上記7個の正確なStream名のみ。順序は完全名の昇順。
- 内部選択時：既存Managed Stream 1件。
- Privilegesは`read`、view_index_metadataのみ。
- Logs Analyst、AI Reader/Writer、Cluster権限、AWS IAMの変更は禁止。
- 既存`elasticstack_kibana_security_detection_rule.this`の`for_each`キーを変更しない。
Rule Indexは次の順序でListを生成し、TerraformとBinderで一致させる。
Rule	Index順序	Severity	Risk
root_usage	event, iam, application_activity	high	73
trail_tamper	event, application_activity	critical	99
kms_deletion	event, application_activity	high	73
Kibanaに送る値は略号ではなくNamespace付き完全名。外部選択時にRule Key集合がこの3件と異なる場合は拒否する。内部Managed Modeの一般Rule定義には新しい3件制約を適用しない。

既存`enabled = var.security_external_stream == null`を維持し、外部選択時の実値がfalseであることをv2でも比較する。

B03｜ILM

既存Address：

elasticstack_elasticsearch_index_template_ilm_attachment.security_external[0]

追加Address：

elasticstack_elasticsearch_index_template_ilm_attachment.security_external_routed["<key>"]

追加KeyはEvent以外の6件。for_eachのKey集合は固定し、生成後にしか判明しないIDをKeyに使わない。
- index_template：各有限MapのTemplate名。
- lifecycle_name：既存`elasticstack_elasticsearch_index_lifecycle.security[0].name`。
- Eventの既存Attachmentを新Mapへ移動させない。
- index.lifecycle.name以外の設定、Mappings、Aliases、Metadata、Versionを変更対象に含めない。
- 既存logs AttachmentとのTemplate重複を拒否する。
- 既存Componentの他Writer、既存ILM競合、対象Templateが対応する`@custom`をComposeしない場合は適用不可。
- security_retention_daysはRootの既存指定を維持する。Default 365を無条件な観測値として扱わない。
受入条件は宣言7件、Event Address不変、他6件が一意、既存Security ILMのみ、Logging/AIへの影響なし。実際のBacking Indexへの反映はR03。

B04｜KQL固定案

次の定義は4個の文字列部品から構成する。各部品を1行とし、結合区切りはASCIIの` and 、先頭末尾空白・改行なし。N`、A、Rはそれぞれ既存Namespace、12桁Account、ca-central-1の置換記号。下記は展開前の正確な文字列契約案である。

共通部品 C：
data_stream.namespace:"N" and ocsf.metadata.product.name:"CloudTrail" and ocsf.metadata.product.vendor_name:"AWS" and ocsf.metadata.product.feature.name:"Management" and not event.kind:"pipeline_error" and cloud.region:"R" and (cloud.account.id:"A" or ocsf.unmapped.recipientAccountId:"A") and (not cloud.account.id:* or cloud.account.id:"A") and (not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:"A")
IAM部品 I：
(ocsf.class_uid:("3001" or "3002") and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.iam"))
API部品 P：
(ocsf.class_uid:"6003" and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.application_activity"))
Rule別最終結合：
root_usage = C + " and (" + I + " or " + P + ") and " + 'ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"'
trail_tamper = C + " and " + P + " and " + 'ocsf.api.service.name:"cloudtrail.amazonaws.com" and ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")'
kms_deletion = C + " and " + P + " and " + 'ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"'
上記の`+`は生成規則であり、Terraform HCLの文字列加算演算子ではない。HCLでは`join`またはInterpolationで同じ文字列を生成する。
- HCLの引用文字列内ではKQLの`"を"、必要なリテラルBackslashを\`とする。
- 既存のScope Validationに合格したProject由来Namespace、Account、Regionのみ展開する。任意のQuery Fragment入力を追加しない。
- sha256(r.query)とBinderの`hashlib.sha256(query.encode("utf-8")).hexdigest()`の入力を同一にする。
- BinderはTerraform出力のQuery Hashだけを信頼せず、独立して上式を再生成する。
- query、kuery、now-15m、now、5m、max_signals=100、既存Name、Description、Author、Tags、Severity、Riskを維持する。
- 間違ったClass/Dataset積、ActorによるAccount代替、ConsoleLogin、Pipeline Error、Management以外を拒否する。
これはSourceの文字列契約であり、実Mappingの成立証明ではない。Owner承認済みC.1との整合を保ち、最終文字列の採用はメインAstraの確定対象とする。

B05｜Provider Identity

既存`security_rule_ids`と`security_rule_candidates`は互換用に残し、旧`rule_id`値をKibana Rule IDの証拠として使用しない。

新規`security_rule_candidates_v2`は3キーのMapで、各値に以下を保持する。
- terraform_resource_id = r.id
- rule_id = r.rule_id
- space_id：既存Default Space
- enabled = r.enabled
- query_sha256 = sha256(r.query)
- index = r.index
- revision = r.revision
実Kibana Object IDは独立APIの`id`で確認し、ProviderのComposite IDとの対応を比較する。Terraform KeyをRule IDに代入しない。

既存Rule Resourceに新たな`rule_id`、space_idを強制設定しない。再作成、Import、State変更なし。

GET /api/detection_engine/rules?id=<object_uuid>で取得した`id`、rule_id、Space、Revision、Ownershipを照合し、必要に応じ同一Ruleを`rule_id`で照会した結果との一致を要求する設計とする。

B06｜Evidence v2の独立Dispatchと拒否契約

bind_elastic_detectionにKeyword-onlyの`evidence_manifests=None`、evidence_documents=Noneを追加する設計。
- 旧v1は両引数なしの歴史的比較に限定。
- v2では両方必須。
- v2目的の要求をv1に降格しない。
- 文書のVersion混在、片側不足、Unknown Kind、未知Field、Duplicate Key、型不正を拒否。
- bind_handoff_bundleによる同一Bundle再Bindingと`E113=READY_OFFLINE`を先に要求。
- bundle_sha256、consumer_commit/tree、scope、selection_payload_sha256、profile_binding_sha256、lake_binding_sha256を厳密に照合。
- lake_binding_sha256は再Bindingされた同一`bundle["edges"]["E113"]`のCanonical Digest。
- ApprovalとEvidence Referenceは既存BundleのReserved Referencesと非重複。
- 設計上の成功時も`SECURITY_BOUND_OFFLINE`、activation_permitted=falseのみ。
_elastic_sample_joinはv2の前段で全Recordの型、Digest、Population、Authorityを検証した後にのみ使用する。

追加必須条件：
- Group別`group_rows`の配列長と`row_group_count`一致。
- 総和と`row_count`一致。
- 0 <= row_group_index < len(group_rows)。
- 0 <= row_index < group_rows[row_group_index]。
- Integer判定ではBooleanを認めない。
- 3001/3002はCategory 3、6003はCategory 6。
- 物理Object Identity、Group/Row、Indexed Document Identity、Original Event IDを独立に一意化。
- 同一Objectの異なる行は許可。共有Object以外のRecord再利用は禁止。
- 一致したサンプルのInventoryと全走査ObjectのInventoryを区別する。
- 全件相関が未証明ならPositive Resultを返さない。
既存C.3の`LakeObjectV2`に`group_rows`は存在しない。既存Recordの意味を黙って変更せず、Coverage Review側のObjectごとの独立した走査証跡にGroup件数を束縛する。実際の供給元はX03/X04。
6. Existing Implementation Already Satisfied

変更不要または保持すべき部分：
- Fleet Integration 2.10.1の既存宣言。
- 単一`aws-s3`入口、collect_s3_logs=false。
- SQS、Subscriber Role、External ID、Region、Parserの既存結合。
- visibility_timeout=300s、api_timeout=120s、Workers=2、Batch Size=1、Parallel=false。
- preserve_original_event=false、preserve_duplicate_custom_fields=true。
- 既存Security Policy、Event Attachment、Terraform Rule Key。
- 既存3ルールのSeverity、Risk、Metadata、外部非活性状態。
- ECK Resolverの単一Ingestion Stream。
- E113のTransport限定v1、独立Readback、非活性。
- 共通Trusted ContextのLIVE列挙。
- _elastic_sample_joinの既存一意性・一致判定のうち上記不足に抵触しない部分。
これらは設計全体の合格を意味しない。

7. Owner Decisions Required

D01｜隔離した実Reference環境のBaseline Evidence Class

§0.1でI07-F19の4分類および単一Qualified Decoderの方向は承認済み。再承認対象ではない。

未確定なのは、実際の隔離Reference環境で生成した期待Baseline原文のClassである。
- 案A：実Reference環境の観測原文はLIVE、独立Comparatorの承認済み期待BaselineはOFFLINE。上流Package原文はSOURCE。
- 案B：期待BaselineをすべてOFFLINEとし、その原文取得事実を独立したLIVE参照で追跡する。
案Aは取得対象の違いと評価責任を分離しやすい。一方、LIVEがTarget Deploymentのみを意味する統制であれば採用できない。案Bは比較成果物としての分類が明確だが、原文と評価結果の対応を別途厳密に保持する必要がある。

推奨：案A。ただしReference Environment ID、Target Environment ID、Reader Principal、Acquisition ID、承認者を分離し、Targetの実観測を期待Baseline生成に流用しない。

判断後も実際のBaseline作成、Artifact Qualification、実Tenant Evidenceは残る。

8. External Contracts Required

X01｜Independent Reader・Authority

既存`TrustedHandoffHost`の`_reader`は注入されたCallableである。_beginはHostとMethodの結合を検査するが、Readerの発行元、認証主体、遠隔失効、取得経路までは証明しない。

必要提供元：Security/Host Owner。

必要情報：
- 認可済みProviderのIdentityと既存Launcher。
- AWS ReaderとElastic Readerの独立したPrincipal、Scope、Origin/TLS、Session Generation。
- Approval Authority、Verifier、Writerとの分離。
- 取得前後の失効検査、Expiry、Session終了保証。
- Host自体のIdentityと禁止された入力経路の遮断。
X02｜Elastic Installed Asset Baseline

必要提供元：Elastic/ECK Owner。
- 実Elasticsearch、Kibana、Fleet Server、AgentのBuild/Version。
- Kibana Space、FleetのGlobal/Space設定、Deployment ID、Cluster UUID。
- Package ArchiveのDigest、署名検証結果、Verification Key、Installation Source。
- 公式Installerの同一Version・同一設定で独立生成した期待Baseline。
- Pipeline、Template、Component、Shared Assetの完全な原文Inventory。
- 実Tenant側の独立観測と全参照先の照合。
- 省略、null、空配列、Defaultを含む対象API固有のSchema。
未知のCustom Pipeline、Dynamic Reference、循環参照、未確認のShadowing Templateを合格扱いにしない。

X03｜Physical Schema・Digest

必要提供元：AWS Data Owner、独立Decoder/Reader Owner。
- Glue Catalog/Table/Version、Location、対象Partition。
- 実ParquetのPhysical Path、Logical Type、Nullability、Nested Encoding、Field順序、Schema FingerprintのCanonical Encoding。
- unmappedの実表現および`recipientAccountId`の取り出し方。
- source_record_sha256の正確なPreimage。
- CloudTrail原文、Parquet Object、元Row、選択Projection、Indexed RecordのDigestを区別する正式契約。
選択した列だけから完全な元RowのDigestを算出したと主張しない。ParquetのColumnar Encodingにおいて「元Rowのバイト列」を無条件に定義できるとも仮定しない。

X04｜Population Authority

必要提供元：AWS/Elastic Data Owner、Independent Coverage Reviewer。
- 有効Account、Region、Source、期間、確定Cutoff、Generation。
- 対象Prefixと全Objectの確定Inventory。
- 無Hit Objectを含む走査完了記録、Group件数、対象Event集合。
- Late Arrivalの処理、再取得条件、取得結果の無効化条件。
- 3 Class、Primary/Fallback、Cross-account、Negative Coverageの独立した成立根拠。
既存隔離により他Account等のNegativeが存在しない場合、それを人工的に生成してLIVEとしない。元のCoverage要件を変更する場合のみ別途Owner判断が必要。

X05｜Template Read Authority

必要提供元：Elastic Security Administrator、承認済み独立Inventory発行者。

Index/Component Template取得について、管理権限の追加なしで、真正な全件原文Inventoryを供給できる既存経路が必要。

manage_index_templatesの無断付与、Writerの自己確認、管理権限を用いたSimulation、未確認の内部API利用は拒否。

X06｜Decoder Identity・Launcher

必要提供元：Worker Host Owner、Supply Chain Verifier。
- 既存の固定Launcher、実Worker Path、Immutable Root Image。
- Wheel単位の真正性、実測Digest、Length、SBOM、License/NOTICE。
- Native Library全件と対象Host依存のInventory。
- Supervisorによる実効制御、終了、Cleanup、実行記録。
- WorkerとReaderを分離した権限体系。
新規サービス、Worker File、Dependency導入は今回の範囲外。

Evidence v2 Schema接続仕様

前回Appendix C.3の以下を維持する。
Schema	役割
CloudTrailRecordV2	原イベントとRecipient/Actor
LakeObjectV2	S3、Version、KMS、SHA、Schema、件数
LakeRecordV2	物理位置、OCSF、原Record Identity
IndexedRecordV2	Cluster、Backing Index、Document、正規化
MappingSampleV2	上記4 Recordの参照
ExpectedAssetBaselineV2	独立Reference環境のBaseline
ElasticEvidenceBatchManifestV2	Lane単位の取得者、Scope、Acquisition、Record一覧
ElasticEvidenceRecordV2	Record ID、Kind、Asset ID、Raw/Canonical Digest、Byte Length
ElasticDetectionSubjectV2	Bundle、E113、全Manifest、Mapping、DetectionのIdentity
ElasticObservationRequestV2	Host自身が生成した比較要求
ElasticHostObservationV2	実取得結果、Manifest、Documents、承認参照
9 Laneを分離する。

expected_asset, observed_asset, cloudtrail, lake_object, lake_record, indexed_record, reader_authority, coverage_review, detection_rule
- Kind：elastic-cloudtrail-mapping-observation-v2
- Subject/Purpose：elastic-security-detection-offline-v2
- Schema Version：整数2
- Record ID：自身のIDを除いたCanonical ContentによるSHA-256。
- UTC：既存Binderに合わせた秒精度の`YYYY-MM-DDTHH:MM:SSZ`。
- Account ID：12桁String。
- Digest：小文字64桁Hex、Placeholder拒否。
- 最大4,000,000 bytes/Document、64,000,000 bytes/Bundle、128 Evidence References、256 Samples。
- Manifestと原Documentを分離。Hashだけの提出は禁止。
- Expected/Observedが同じ内容でも、独立した取得主体、取得Generation、参照を持つ場合のみ同じDigestを認める。
- 同一Acquisitionの使い回し、未使用Document、欠落、未知Kind、余分なReferenceを拒否。
- Asset比較は専用の厳格なJSON解析。Duplicate Key、非有限数、不正UTF-8を拒否し、整数・小数表記、Boolean、null、欠落、配列順序を区別する。共通`_strict`や`_sec_limits`を緩和しない。
- 既存`_bundle_limit`はContainerやDepthに独自制限があるため、Raw Assetを既存構造に無制限に展開しない。
- SubjectにApproval自身を含む自己参照Digestを作らない。
Actual Stack別のRaw Asset Schema、Physical Digest契約、Population全件Inventoryの承認済みEncodingが未確定のため、このSchema全体を最終実装可能とする判定は保留する。
9. Codex Environment Checks Required
ID	確認環境・対象	合格条件	不合格時
C01	次回の実Checkout	承認済みBranch、HEAD、Tree、Parent、Remote、Clean Worktree、統制、CI Trigger条件一致	書込停止
C02	実Checkoutの7経路	指定Blob、100644、既存Owner、単一Writer、CI-INT/GUARD-01と提出された個別許可一致	該当Unit保留
C03	既存Host/Runner	真正なReader、独立Approval、Credential発行者、Generation/失効/終了の実接続	Positive比較禁止
C04	指定Worker Hostのみ	下記IsolationとABIを独立Inventoryで実証	Decoder使用禁止
C05	承認済みArtifact Review環境のみ	正確なWheel実測、真正性、SBOM、License、Native Library、Advisory/KEV合格	Dependency導入禁止
C06	承認済み非機密資料	実Version、Baseline、Manifest、Physical Schema、Coverage、Authority契約が対象Scopeと整合	不足部分保留
C04｜Worker Profile

前回F2の候補を維持する。
- Linux、cgroup v2、固定Supervisor。
- 短命WorkerをObjectごとに分離。
- 専用非特権Identity、Immutable Minimal Root、固定Executable。
- ProtectSystem=strict、ProtectHome=yes、PrivateDevices=yes、PrivateNetwork=yes。
- NoNewPrivileges=yes、Capability/Ambient Capabilityなし、NamespaceとControl Groupの保護。
- Core Dump禁止、Host Mount、Credential、永続書込領域、Socket、外部IPCの継承禁止。
- PrivateNetworkだけではLoopbackが残る。Socket作成および不要な非同期I/O等を含む実効制限が必要。
- CPython 3.12の隔離実行、-I -B、Shellなし、固定引数、Clean Environment。
- stdin/stdoutの匿名Pipeのみ。stderrは`/dev/null`。close_fds=Trueと最終FD Inventoryの独立確認。
- Type=exec、MemoryMax=1073741824、MemorySwapMax=0、TasksMax=16、RuntimeMaxSec=60s。
- KillMode=control-group、SendSIGKILL=yes。
- 起動要求からEOF、正常終了までを独立Monotonic Deadline 60秒で制限。
- 異常時は全Group停止、Reap、空Group確認、部分結果破棄。Cleanup成功でTimeoutを成功に変えない。
これらはProject候補であり、実Hostで成立することを確認していない。

C05｜Decoder APIおよびIPC

Apache Arrow 26.0.1公式Sourceで`ParquetFile`の以下の引数を確認した。

memory_map=False, pre_buffer=False, decryption_properties=None, page_checksum_verification=True, arrow_extensions_enabled=False, thrift_string_size_limit=4000000, thrift_container_size_limit=1000000, schema_depth_limit=32

BufferReaderに検証済みObject bytesを渡す。Physical Schema未承認、外部Column Chunk、暗号化Parquet、未知拡張、重複Field、意図しないPrefix展開を拒否する。S3 SSE-KMSとParquet暗号化は別問題。

iter_batches(batch_size=1024,row_groups=[g],columns=approved_paths,use_threads=False,use_pandas_metadata=False)でGroup昇順に走査し、各Batchの`validate(full=True)`を値参照前に要求する。全Batchの実件数でOffsetを進め、Group/全体件数を照合する。Page Checksumは存在するPageでのみ検査できる。

IPCは前回F3どおり4-byte unsigned big-endian Length Prefix。入力は厳格JSONとObject bytesの2 Frame。Event IDは1–256件、Header最大65,536 bytes。出力は最大4,000,000 bytesの単一JSON Frame、EOF、正常終了必須。

出力Key：

v, object_sha256, parquet_schema_sha256, group_rows, matches

Group数1–256、総Row数1–1,000,000。座標順、ID重複禁止。WorkerからRecord ID、Object Record ID、元Row Digestを自己申告させない。Readerが独立に取得・結合する。

selectors.DefaultSelectorによる上限制御された双方向I/O。途中EOF、余分なFrame、超過Length、Invalid UTF-8、深度超過、型不正、件数不一致を全拒否。

Independent Witness：

§0.1で承認された、適格性を確認した単一Decoderを意味解釈上のTrusted Computing Baseに含める案では、別Decoderを必須としない。ただし資格審査と隔離を省略できない。

悪意あるDecoderに対する意味の独立検証まで主張する場合は、同一Object、位置、Projection、完全な一致集合を独立に証明する既存の認証済みWitnessが必要。同一Binaryの再実行、Checksum、自己署名、Row Countだけでは成立しない。

10. Runtime Evidence Required

対象環境はDEV、ca-central-1、承認済みAccount、環境専用ECK Cluster。
ID	発行元・取得主体	必須Evidence	拒否条件
R01	ECK/Fleet独立Reader	実Build、Package 2.10.1、Verification、Agent/Package Policy、policy_ids、Compiled Policy、Agent policy_revision	未適用、版違い、欠落、不明な追加Policy
R02	CloudTrail/AWS/Elastic独立Reader	原Recipient、Actor、Management、Class、Region、Operation、Scalar性、両Mappingの一致	Actor代用、配列、競合、欠損、Synthetic Sourceの損失未確認
R03	権限分離済みElastic Inventory	7 Stream、全Backing Index UUID、ILM Explain、Retention、Template、Role、3 Ruleの完全な実効設定	未確認Template、他Writer、実効権限過大、不正Index、Enabled
R04	独立Population Reviewer	Snapshot、全Page、全Object、全Group、Hit/無Hit、イベント一意性、Late Arrival処理	途中省略、変化、複数件、0件、欠落
R05	Security Authority/Verifier	Session ID、Origin、Principal、Generation、取得時刻、Expiry、Revocation、独立承認	期限切れ、失効、自己承認、Generation不一致
Evidenceは同一比較Sessionの開始時・取得時・比較後に真正性を確認する。retrieved_at <= context.now <= now、Contextの取得から最大30分、各Evidence/Approvalの`expires_at > now`を要求する。

長期保持する期待Baselineは最新の有効性・独立承認が必要。Runtime操作用の最大900秒・単回消費Approvalと比較Evidenceの有効期間を混同しない。

TrustedHandoffHost接続

既存`TrustedHandoffHost`にRead-only専用の`compare_elastic_detection(*,root_phases,expected_scope)`を置く方向を維持する。
1. Busy状態、Private Directory、既存Environment、Scope、Git Identityを確認。
2. Host自身が`purpose,scope,root_phases,consumer_commit,consumer_tree`を生成。
3. 認証済みReaderがC.3の8項目を返す。
4. bundle_observationをBinderの`observation`に対応付け、now,detection_bytes,mapping_bytes,evidence_manifests,evidence_documents,approval_ref,evidence_refsを名前付きで渡す。
5. Binder成功後も独立Authority、失効、Generation、Git Identityを再確認。
6. 成否を問わずSession終了。
7. Journal Claim、Approval消費、_dependent_prepare、Terraform Input生成、Receipt自己発行を行わない。
現在の`_begin`は`consume_authorization`とのMethod結合を要求するため、既存Materialization経路をそのままRead-only取得経路として転用しない。既存安全条件を維持する独立したRead-only Session境界が必要。

_check()だけではClaimなしのAuthority再検査を保証しないため、認証済みReader/Authorityの実供給契約成立まで接続完了とはしない。

11. Cross-Task Dependencies
依存先	必要入力	想定出力	不一致時
T01 / SA01	Host Identity、独立Reader、Approval、Credential、失効・Rollback保護	Read-only Sessionの真正性、取得前後のAuthority検査	X01/R05保留
T02 / SA02	Artifact Origin、Digest、Provenance、SBOM、Independent Verifier、Runner	Wheel/Worker/Reference Baselineの独立Qualification	C05/X06保留
T03 / SA03	Security Lake実効Policy、S3 Object/Version権限、KMS ARN、Context、Bucket Key、Route	最小権限の読取範囲と実効性	X03/R04保留
メインAstraによるI08照合対象は、同一Scope、Generation、Source Commit/Tree、ReaderとWriter分離、Approval Referenceの非再利用、実際のPolicy、Qualification、非活性維持。SA06は他担当の結論を確定していない。
12. Official Reference Register

参照日は全件2026-12-16 UTC。Elastic APIの現行v9資料は公開契約の参考であり、実Tenantに無条件適用しない。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
E01	Elastic	Amazon Security Lake	2.10.1	Integration (https://www.elastic.co/docs/reference/integrations/amazon_security_lake)・Manifest (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/manifest.yml)	Compatibility/conditions	OCSF、Kibana、Basic
E02	Elastic	Integration Routing	2.10.1	routing_rules.yml (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/routing_rules.yml)	L1–32	6 Routing先
E03	Elastic	Ingest Pipeline / Agent Template	2.10.1	Pipeline (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/elasticsearch/ingest_pipeline/default.yml)・Agent (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/agent/stream/aws-s3.yml.hbs)・Filebeat (https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-aws-s3)	Mapping/Parquet	Account、ID変換、既定値
E04	Elastic	KQL / Field Types	現行	KQL (https://www.elastic.co/docs/reference/query-languages/kql)・Flattened (https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)・Synthetic Source (https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)	Matching/Arrays	スカラー性を保証しない
E05	Elastic	Fleet EPM Generator	8.19.0参考	Pipeline Helpers (https://github.com/elastic/kibana/blob/v8.19.0/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/ingest_pipeline/helpers.ts)・Install (https://github.com/elastic/kibana/blob/v8.19.0/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/ingest_pipeline/install.ts)・Template (https://github.com/elastic/kibana/blob/v8.19.0/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/template/template.ts)	Generation	Custom順序、Routing、Priority
E06	Elastic	Fleet API	v9参考	Package (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-epm-packages-pkgname-pkgversion)・Policy (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-package-policies-packagepolicyid)・Full Policy (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-agent-policies-agentpolicyid-full)・Agent (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-agents-agentid)	Read	Installed Asset、Revision、Policy IDs
E07	Elastic	Template/ILM/Privileges	v8/v9参考	Index Template (https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template)・Component (https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template)・ILM Explain (https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)・Privileges (https://www.elastic.co/docs/reference/elasticsearch/security-privileges)	Required privileges	Template管理権限との競合
E08	Elastic	Search/PIT	v9参考	Search (https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)・PIT (https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time)	Partial/Snapshot	完全性条件
E09	Elastic	Detection Rule / Common settings	v9参考	Read Rule (https://www.elastic.co/docs/api/kibana/operation/operation-readrule)・Limits (https://www.elastic.co/docs/solutions/security/detect-and-alert/common-rule-settings)	ID/Max alerts	ID区別、System上限
E10	Elastic	Fleet/ECK	現行	Compatibility (https://www.elastic.co/docs/reference/fleet/add-fleet-server-kubernetes)・Reroute (https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)	Version/Processing	互換性と後続処理制限
P01	Elastic	ILM Attachment	v0.17.0	Schema (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/docs/resources/elasticsearch_index_template_ilm_attachment.md)・Write (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/elasticsearch/index/templateilmattachment/write.go)	L37–98	Merge、既存ILM上書き可能性
P02	Elastic	Detection Rule	v0.17.0	Schema (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/schema.go)・Models (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/models.go)	ID/Index/Enabled	Computed、Default、空配列
P03	Elastic	Rule Read/Update / Fleet Model	v0.17.0	Common Fields (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/models_common_rule_fields.go)・Query (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/models_query.go)・Fleet (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/fleet/integration_policy/models.go)	Identity	Composite ID、rule_id、policy_ids
A01	AWS/OCSF	Security Lake OCSF	2.0/1.1.0	AWS Source表 (https://docs.aws.amazon.com/security-lake/latest/userguide/open-cybersecurity-schema-framework.html)・Table (https://docs.aws.amazon.com/security-lake/latest/userguide/subscriber-query-examples2.html)・OCSF (https://github.com/ocsf/ocsf-schema/tree/v1.1.0)	Version 2	CloudTrail管理3クラス
A02	AWS	CloudTrail	現行	LookupEvents (https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_LookupEvents.html)・Record Contents (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html)	Event ID/Recipient	90日、Pagination、Actor区別
A03	AWS	Glue/S3 Read	現行	GetTable (https://docs.aws.amazon.com/glue/latest/webapi/API_GetTable.html)・ListObjectsV2 (https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectsV2.html)・HeadObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html)・GetObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html)	Identity/Version	取得設計
A04	AWS	S3 SSE-KMS	現行	KMS (https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)・Permissions (https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html)	Encryption/Permissions	操作別権限と資料差異
D01	PyPI	pyarrow	26.0.1	Registry JSON (https://pypi.org/pypi/pyarrow/26.0.1/json)・Files (https://pypi.org/project/pyarrow/26.0.1/#files)	Wheel metadata	Digest、Length、ABI
D02	Apache	Arrow/Parquet	26.0.1	Source (https://github.com/apache/arrow/blob/apache-arrow-26.0.1/python/pyarrow/parquet/core.py)・Security (https://arrow.apache.org/docs/cpp/security.html)・RecordBatch (https://arrow.apache.org/docs/python/generated/pyarrow.RecordBatch.html)	ParquetFile/ValidateFull	API、入力検証
D03	Apache/CISA	Security Release/KEV	26.0.1/2026.12.11	Release (https://arrow.apache.org/blog/2026/11/03/26.0.1-release/)・Dependency (https://github.com/apache/arrow/blob/apache-arrow-26.0.1/cpp/thirdparty/versions.txt)・KEV (https://github.com/cisagov/kev-data/blob/1f882a9b12d36d6d3d0d29e6b0a02ddba7b501cb/known_exploited_vulnerabilities.json)	Brotli	KEV該当依存の上流修正
D04	systemd/Linux	Execution/Resource	公式現行	Execution (https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)・Resources (https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)・Kill (https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html)・Service (https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)・cgroup (https://docs.kernel.org/admin-guide/cgroup-v2.html)	Isolation	実効制御と終了条件
D05	Python	subprocess/selectors	3.12	subprocess (https://docs.python.org/3.12/library/subprocess.html)・selectors (https://docs.python.org/3.12/library/selectors.html)	FD/Pipe	継承制御と上限付きI/O
13. Source Evidence Register

全Sourceは固定Commit 53b654884e472e1f8029566f771d23cb9a6ff5fb。Blob欄は識別用先頭12桁。主要対象のFile Modeは100644。
Evidence ID	File Path	Symbol	Line Range	Commit／Blob	確認結果
M01	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	O-07/O-08、Governance	pp.3,6,8,11	v19.1	ECK、分離、Writer、実行禁止
F01	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0.1、U10、C、F、G、H7	11–19,125–128,311–687,701–775,799–826,902–910	FINAL v1.0	承認範囲、Schema、保持条件
S01	infra/modules/elastic_security_lake_fleet/main.tf	security_lake	1–68	8ef80cb18051	単一入口とVersion
S01a	infra/modules/elastic_security_lake_fleet/variables.tf	scope/configuration	1–73	fc3e405bc224	Namespace・Scope元入力
S02	infra/modules/elastic_security_lake_fleet/outputs.tf	data_stream_name等	1–43	9978494925c9	既存単数Producer
S03	infra/modules/elastic_stack_config/main.tf	security_external/security_analyst/this	6–18,105–183	0823a75211aa	単一Index依存
S03a	infra/modules/elastic_stack_config/variables.tf	security_rules/security_external_stream	105–126,144–161	e17ab3c6309d	単一Stream型
S04	infra/modules/elastic_stack_config/outputs.tf	security_rule_candidates	20–35,57–64	5e9bb6582f1a	r.idとrule_idの混同
S05	infra/services/dev/ca-central-1/external-services/main.tf	var.elastic、security_lake_kql、module.elastic	300–351,714–788,830–862	d2898b2d6238	M2a、3 Rule、Root Output
S05a	infra/services/dev/ca-central-1/external-services/versions.tf	elasticstack	36–39	df55de8d13fe	Version制約
S06	scripts/ci/draft_interface_binding.py	digest、_strict、_anchored、_storage_refs	37–43,316–331,345–378,1799–1823	48786dbf77ed	Context、Hash、Reference制約
S06a	同上	_elastic_input、_lake_comparison	2082–2140,2158–2196	48786dbf77ed	E113 Transport
S06b	同上	_bundle_limit、bind_handoff_bundle	4407–4421,4480–4495,4579–4638	48786dbf77ed	Generation、Bundle
S06c	同上	_elastic_sample_join	5154–5214	48786dbf77ed	部分比較、Group内上限不足
S06d	同上	_elastic_mapping、_elastic_rules	5217–5323	48786dbf77ed	v1、単一Stream
S06e	同上	bind_elastic_detection	5326–5390	48786dbf77ed	新Helper未接続、OFFLINE限定
S07	scripts/local-workflow/handoff.py	_binder、_JournalHost、TrustedHandoffHost	446–476,642–780	37a959abf2c8	Provider注入、Read-only専用入口なし
S07a	同上	_dependent_request、_dependent_prepare	1186–1200,1379–1504	37a959abf2c8	Materializationと分離必要
S08	infra/modules/security_lake/main.tf.json	native、subscriber	54–99	24cdfa520215	Source 2.0
S08a	infra/modules/security_lake_subscriber/main.tf	this、notification	1–47	368216db890a	S3/SQS
S08b	infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf	security_lake_reference_candidate	297–302,325–370	bf19830f64f3	BLOCKED、v1 Producer
S09	infra/catalog/interfaces/contracts.json	interface_trusted_context_schema	4794–4957	5f3876099895	LIVE定義済み
S09a	infra/catalog/ownership.json	CI-INT/GUARD-01	26–35,4402–4431	6699e321f6fa	排他的Writer制約
S10	kubernetes/gitops/alternatives/eck/resolve_elastic.py	resolve_elastic	49–86	f6554dc78cb0	単一入口の意味
S10a	kubernetes/gitops/alternatives/eck/elastic.template.yaml	Elasticsearch/Kibana	9,90	4e2029e6cdb8	Stack Version参照
S10b	kubernetes/gitops/alternatives/eck/security-lake-agent.template.yaml	Agent	15–19	cc849154ccef	VersionとPolicy ID
S10c	kubernetes/gitops/alternatives/eck/fleet-server.template.yaml	Fleet Server	15–19	6d4c685a801d	Version参照
補足：infra/stacks/security/main.tf.jsonのComposition、security-baseline/main.tf.jsonのCaller、scripts/local-workflow/run.py、preflight.py、関連CI/Integration Sourceも参照した。確認したCaller範囲に、独立したElastic v2取得経路はなかった。

前回F5の旧Binder/Host Blobではなく、今回の固定CommitのBlobを現行基準として用いた。

14. Unresolved Issues and Blockers
Blocker	未解決理由	最小解消条件	Owner	独立して進められる作業
T06-BL01	Reader/Approvalの真正性が未接続	既存Provider、Principal、失効、Generation契約	Security/Host	B06
T06-BL02	実Stackと独立Baseline不明	Version固定、公式Installer由来の期待Asset原文	Elastic Owner	B01–B05
T06-BL03	Recipientと元Event IDの普遍的Mappingが未証明	Source固有Mapping、実相関、Scalar完全性	AWS/Elastic Owner	KQL固定
T06-BL04	母集団・Late Arrival・Digest定義不明	確定Cutoff、全件証跡、Physical Schema、Preimage	Data Owner	局所Join補強
T06-BL05	Template取得に管理権限要求	独立した認可済みInventory供給経路	Elastic Security	ILM宣言
T06-BL06	WorkerとWheel未適格	C04/C05、Launcher、SBOM、Advisory、承認	Supply Chain/Host	API/IPC契約
T06-BL07	Reference Baseline分類境界	D01の明示分類	Owner	共通4 Class維持
T06-BL08	限定変更権限は終了済み	次回のExact Files、Writer、保護対象の正式許可	Owner/Governance	調査結果の利用のみ
15. Self-Review and Verification Results
- T06-01～T06-06：全項目を調査対象とした。
- 前回承認済みの7ストリーム、Analyst Role例外、F19の4分類、単一Qualified Decoder方向を保持。
- Fixed Commitと公式Integration、Provider実Source、Kibana参考Versionを区別。
- 実装済みHelperと実際の呼出元を区別。
- Source ReadyとRuntime Evidenceを分離。
- 3 Class、7 Stream、3 Rule、2/3 Index、7 Role対象、1＋6 ILMの整合を再照合。
- I07-F04～F22は§4～§10の対応論点で照合。元資料に明示されないF01～F03を新たに旧Findingとして創作していない。
- B11B-V02は未解決。ほか14 Historical Findingの合否は担当外のため変更しない。
- I08への入力は、上記のVersion、Scope、Identity、Writer、Evidence、Authority、Decoderの未充足事項。
- 実Tenant、AWS、EKS、Worker、Wheelの未確認事項を明示。
- 公開情報のみで確定できる技術契約と、実際の提供元を必要とする契約を切り分けた。
- Repository変更、テスト、Import、Terraform、CI、導入、実Credential取得、実環境API、Activationは未実施。
16. Errors and Deviations
- 一部の公式Source取得時にTransport Closedまたは候補Pathの404が発生した。取得可能な正しい公式PathとTagに基づき該当Sourceを確認した。
- PyPIのVersion別公式JSONから対象WheelのMetadataを取得した。追加のWheel付随Metadataへの直接アクセスは安全審査で拒否されたため実施していない。代替実行で回避していない。
- CISA公式Webページが取得不能だったため、CISA公式`cisagov/kev-data`が公開するCatalogを確認した。
- 対象Wheel個別の完全な署名・SBOM・実測Dependency情報は未確認。Registry MetadataだけでQualificationを認定していない。
- 対象Elastic Stackの導入Versionは未確定。Kibana v8.19.0の生成規則および現行v9 APIを実Tenantの確定仕様とは扱っていない。
- 指定仕様書の本文取得と固定SourceのBlob確認は実施したが、仕様書ファイル自体のSHA-256再計算、実Checkout、実Tenant確認は実施していない。
- 実装、実行検証、ファイル作成、外部Vendor連絡は行っていない。
17. Final Research Status

集計対象は§3の独立判定29件。
Classification	Count
ALREADY_SATISFIED	5
SOURCE_READY	6
OWNER_DECISION_REQUIRED	1
EXTERNAL_CONTRACT_REQUIRED	6
ENVIRONMENT_CHECK_REQUIRED	6
RUNTIME_EVIDENCE_REQUIRED	5
UNVERIFIED	1
Total	30
訂正：上記集計対象は30件である。内訳の合計30件を正とする。
- T06 Research：COMPLETED_WITH_LOCAL_BLOCKERS
- X08：PARTIALLY_RESOLVED
- I07-A：PARTIAL_COHERENT
- I07-F19：CLASS_ENUM_ALREADY_SUPPORTED / AUTHENTICATED_V2_CONNECTION_INCOMPLETE
- B11B-V02：PARTIAL_COHERENT
- Decoder：NOT_QUALIFIED
- Runtime：RUNTIME_NOT_VERIFIED
- Activation：NOT_PERMITTED
今回の許可範囲で取得可能な公式一次資料および固定Sourceから、Version、Routing、Provider、KQL、局所比較、取得API、Decoder APIおよびRegistry Metadataについて独立して解消可能な論点を処理した。

残存事項は、実導入Version、独立したAuthority、承認済み物理Schema、母集団境界、元RecordのDigest契約、実Artifact、実Host、実Runtime Evidence、Reference Baseline分類および変更権限である。これらを公開仕様だけで成立済みとは認定しない。
SA04｜T04｜X02 — BMC Helix Runtime Authority and Reconciliation

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-01
Task ID	T04
Subagent ID	SA04
Assigned Scope	X02：BMC Helix Runtime Authority、Tenant Version、Independent Reader、Baseline、State Transition、Reconciliation
Execution Status	READ_ONLY_RESEARCH_COMPLETED_WITH_BLOCKERS
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Branch	claude/preimpl-option-c-20261211
Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
主対象Work Unit	I04-B
関連Work Unit	I03-C、I03-D、I04-A、I08
関連Historical Finding	B11B-V05
調査日	2026-12-15 Toronto／2026-12-16 UTC
固定ソース取得状況	指定Commitの主対象3ファイルおよび関連Terraform、IAM、Binder、Caller、Ownershipを取得・静的確認
実環境操作	未実施
Source変更	未実施
参照資料：
- 今回の調査指示書 v1.2 全2,605行。
- Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md 全2,553行。取得本文の末尾改行を含むUTF-8表現は451,085 bytes、SHA-256 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。指定値と一致。
- AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf の関連統制・承認条件。
- 前回確定仕様書Part I §0、§4～6、Appendix B/C/D/F/G/H、Part IIのR6、Delta 03、Delta 05。
- BMC Helix Operations Management 26.2、25.4、BMC Helix Portal 26.4、26.2、AWSおよびPython公式資料。
取得できなかった資料：
- 実Tenantの製品Release／Build、実際のAPIレスポンス契約、実効権限、Visibility、Retention、Event Policy。
- 実際のRuntime Authority発行者・供給機構・失効確認機構。
- 独立取得済みBaseline、Exclusive Writer、Quiescence、実デプロイArtifactの証明。
- 指定Codex環境のCheckout、Mode、実行時接続状況。
いずれも公開資料や固定Sourceから実在を認定できない。実環境からの取得は今回の禁止事項である。

2. Executive Summary

X02の主要Blockerは、Helix APIの基本的な呼出方法ではなく、認証済みRuntime Authorityの供給、実Tenant契約、独立した可視性・所有権・初期状態の証明である。

確認結果：
1. BMC Helix Operations Management 26.2候補では、イベント作成、単一イベント更新、raw document検索の公式APIが存在する。前回修正済みの単一PATCH成功判定は維持する。
2. context.helix_route_authority はAWS Lambdaの標準Context属性ではない。指定CommitのHandler、Terraform、Lambda module、Offline Binderから本番供給元までの接続は成立していない。
3. 既存の3状態、Generation、Claim、ACCEPTED、Strong Read、CAS、非TTL Watermarkは主要アルゴリズムが実装済み。ただしRuntime Authority、Claim不明時の独立調停、外部競合排除を証明しない。
4. 追加の外部契約なしで確定できる防御的Source変更を6件特定した。
5. AWS公式Composite Alarmイベント例と既存時刻Normalizerの間に、+0000形式および秒精度のEnvelope時刻に関する具体的不整合を確認した。変更には既存の厳格な時刻契約に対する明示的な判断が必要。
6. BMCのrestricted user向けmsearchには、グループ名の昇順で先頭50グループという制約がある。検索結果の一意性だけではTenant Visibilityを証明できない。
7. 30秒Lambdaに対しCLOSE経路は最大7回のHelix HTTP呼出を含む。185秒Queue設定は正しいが、個別処理の完了時間や実効的なタイムアウト管理を保証しない。
前回Codex報告との差異：
- SOURCE_INCOMPLETE および RUNTIME_NOT_VERIFIED を覆す根拠はない。
- 前回の PUSHED_PARTIAL_SOURCE_EXHAUSTED は当時の実装結果として維持する。一方、今回の追加調査では、外部契約から独立した比較処理の具体的な改善余地を確認した。
- I04-AのPATCHスペル、185秒、DEV削除保護を未実装へ戻さない。
- I04-BおよびB11B-V05は、End-to-End成立を認定できない。
3. Investigation Coverage

以下の分類は各小項目単位であり、Work Unit全体の完了判定ではない。
ID	調査項目	調査結果	判定	Evidence ID
A01	26.2候補のAPI構成	POST v2、PATCH v1、msearch v1の経路は整合	ALREADY_SATISFIED	B01,F1,F3
A02	Mutation API KeyとJWT分離	CREATE/CLOSEとLOGIN/SEARCHを分離	ALREADY_SATISFIED	B01,B03,F3
A03	Single Event PATCH応答	successfullEventIds完全一致、失敗Field拒否	ALREADY_SATISFIED	B01,B02,F5
A04	POST成功応答の型・矛盾	数値200、boolean position等の受理余地を排除可能	SOURCE_READY	B01,F1,P01
A05	msearch応答の構造	上位status、型、error、skippedを追加比較可能	SOURCE_READY	B01,F3
A06	Credential Metadata	VersionStagesの型、Mutation KeyのTenant一致を追加可能	SOURCE_READY	B03,B08,W07,F3
A07	実Tenant Release・API Schema	公開版と実Tenantの対応未確定	EXTERNAL_CONTRACT_REQUIRED	B01–B04,B09
A08	実際のCredential権限	Writer／Reader分離と実効権限未証明	RUNTIME_EVIDENCE_REQUIRED	B04–B08,F3,L2
A09	Tenant Visibility	検索制限、Retention、Policy適用範囲の契約不足	EXTERNAL_CONTRACT_REQUIRED	B01,B05–B07
B01	AWS標準Contextとの境界	非標準属性欠落時に拒否するGuard成立	ALREADY_SATISFIED	W01,F6
B02	Authority発行・取得	本番発行者、認証済み取得、失効契約なし	EXTERNAL_CONTRACT_REQUIRED	F6,M1,D3
B03	ApprovalとRuntime認可	Offline比較とActivationを分離	ALREADY_SATISFIED	D3,Q1
B04	Runtime供給経路	実際のArtifact／Launcher／Authority接続確認が必要	ENVIRONMENT_CHECK_REQUIRED	F6,M1,L1
B05	Runtime認可実効性	Route・実行主体・Generation・期限・失効の実証なし	RUNTIME_EVIDENCE_REQUIRED	D3,F3,F6
B06	Independent Reader契約	credential分離だけでは独立性未成立	EXTERNAL_CONTRACT_REQUIRED	B03–B08,D3,L2
B07	Exclusive Writer／Quiescence	Vendor側競合排除と不明Claim調停契約不足	EXTERNAL_CONTRACT_REQUIRED	B01,F5
B08	Authorityと承認の有効性	実際の継続認可・操作前確認Evidenceなし	RUNTIME_EVIDENCE_REQUIRED	F3,F5,D3
C01	3状態Transport	両Ruleに3状態、Disabled、変換なし	ALREADY_SATISFIED	O1,D2
C02	Queue／Table	Helix 185秒、DEV保護、既存PK/SK、非TTL行	ALREADY_SATISFIED	M1,F4,W02
C03	Incident／Generation	scoped hash、ALARM起点、ID分離	ALREADY_SATISFIED	F4,F5
C04	Strong Read／CAS	条件付きPut、再読、非Lease Claim	ALREADY_SATISFIED	W04–W06,F4
C05	Revision容量・Proof整合性	状態遷移分の残容量と既存Digest再比較を追加可能	SOURCE_READY	F4,F5
C06	同一世代の重複・再送防止	CLAIMED再送拒否、ACCEPTED読取専用調停	ALREADY_SATISFIED	F5
C07	Baseline静的比較	時刻・主体ID・Stage型の比較を追加可能	SOURCE_READY	D2,D3,F2
C08	初期Baseline取得契約	完全な旧・現行InventoryとReview契約不足	EXTERNAL_CONTRACT_REQUIRED	D3,W09–W12
C09	Baseline実証	Actual predecessor、競合なし、Coverage未証明	RUNTIME_EVIDENCE_REQUIRED	D3,F5
C10	AWS Native Timestamp互換性	公式例と既存厳格契約が衝突	OWNER_DECISION_REQUIRED	W08,F2
C11	RFC3339入力の局所検証	ASCIIおよび時差範囲を厳密化可能	SOURCE_READY	P02,F2
C12	実際のイベント形式・連続性	実経路の時刻・順序・再作成履歴が未証明	RUNTIME_EVIDENCE_REQUIRED	W08–W13,F2
D01	不明結果の自動再送防止	Claim保持、Partial Failure、DLQを使用	ALREADY_SATISFIED	F5,F6,W03
D02	Accepted ID基準のReadback	一意のGeneration・ID・Tenant・状態を比較	ALREADY_SATISFIED	B01,F3,F5
D03	実際のMutation後調停	独立した現物Evidence未取得	RUNTIME_EVIDENCE_REQUIRED	B01,D3,F5
D04	30秒処理予算	実サービス遅延・SDK再試行・余裕時間契約不足	EXTERNAL_CONTRACT_REQUIRED	W14,P03,M1,F3
D05	実時間予算・失敗経路	実際の所要時間・停止・再配信観測なし	RUNTIME_EVIDENCE_REQUIRED	W02,W03,F6
E01	C01 Checkout統制	実装開始時の一致確認が必要	ENVIRONMENT_CHECK_REQUIRED	G1
E02	C02 Path／Mode／Writer	固定Blob確認済み、実作業環境の権限照合が必要	ENVIRONMENT_CHECK_REQUIRED	G1,G2
E03	C06 承認済み非機密資料	実際に提供されたSchema等の確認が必要	ENVIRONMENT_CHECK_REQUIRED	D3
4. Detailed Findings

F04-01｜Helix API、Event ID、認証の境界

関連：X02、U03/U04、I04-A/B、B11B-V05。対象：A01～A09。
操作	公式候補・既存Sourceの契約	成功判定
CREATE	POST /events-service/api/v2.0/events、Authorization: apiKey、単一要素配列	HTTP 200、単一SUCCESS、position 1、有効なaccepted ID。最終OPENではない
CLOSE	"PATCH /events-service/api/v1.0/events/{event_id}、Authorization: apiKey、{""status"":""CLOSED""}"	HTTP 200、既存の厳格な4 Field成功応答。最終CLOSEDではない
LOGIN	POST /ims/api/v1/access_keys/login、access_key、access_secret_key	HTTP 200、tenant_id、user_id、principal_id一致、json_web_token取得
SEARCH	POST /events-service/api/v1.0/events/msearch、Authorization: Bearer	完全な検索結果かつ対象Generation・Tenant・Event ID・Class・状態が一意に一致
根拠：B01～B04、F1～F5。

CREATEは class="EVENT"、severity="MAJOR"、status="OPEN"、Alarm ARNを`object`、Alarm名を`msg`、Generation digestを`source_identifier`とする。Vendor IDを自作・強制しない。

BMC 26.2はAPI処理後にEvent Policyが作用し得る。取り込み応答の成功と、対象イベントが期待状態で存在することは別の事実である。返却されたIDから別IDへの暗黙の置換、_idの代用、表示名や類似メッセージによる同定は禁止する。

_event_idの [A-Za-z0-9_.:@-]{1,256}、.／`..`拒否、単一Path SegmentのURL Encodeは保守的なローカル契約として維持する。

PATCH成功条件は既存のまま：
- JSON objectのField集合が responseTimeStamp、statusCode、statusMsg、successfullEventIds のみ。
- responseTimeStamp はbooleanでない正整数。
- statusCode は文字列 "200"。
- statusMsg は "OK"。
- successfullEventIds は当該accepted IDだけからなる配列。
- failedEventIDs、failedEventIds その他の追加Field、異なる綴り、不一致、矛盾を拒否。
25.4でも失敗Fieldの綴りを確認したが、25.4・26.2間や将来版の全面互換性は認定しない。Bulk UpdateのSchemaを単一PATCHに流用しない。

BMC PortalのAPI Key一般説明とBHOMの個別API・権限表は適用範囲が異なる。BHOM権限表の`core.events.ingest`にはAPIでの作成・更新が含まれる。一方、core.events.viewと`core.events.operations`は別権限である。実導入版のKey種別・対象API・Role設定が一致することを確認しなければならない。

F04-02｜Runtime Authority供給経路

関連：X02、I04-B、I03-C/D、B11B-V05。対象：B01～B08。

固定Source上の経路：
observability root
  → event_integration_adapter
  → lambda_workload
  → S3上の指定VersionのZIP
  → forwarder.handler(event, context)
  → _helix_route(config)
  → _normalize_helix_record(record, route)
  → getattr(context, "helix_route_authority", None)
  → authority.require_current(route, "INGRESS")
  → _helix_transition(...)
  → authority.require_current(route, "TRANSITION")
  → authority.require_incident_free(...)〔初回・再OPEN〕
  → _helix_request(...)
  → authority.require_current(route, action)
  → reader_version／writer_version
AWS Python Lambda Contextが提供する標準属性に helix_route_authority は含まれない。AWSがこの属性を自動生成するとの根拠はない。

Terraformは`handler="forwarder.handler"、python3.13`、arm64、S3 Artifact Version、環境変数を設定する。HELIX_ROUTE_JSONは非機密設定でありAuthorityではない。指定経路から認証済みのProvider、Wrapper、独立したInjectionを確認できない。

_helix_route_bindingは入力文書のOffline比較を行い、成功側でも`activation_permitted=False`を返す。これは実行主体へRuntime権限を付与する経路ではない。selection_contract.pyのSecurity比較、handoff.pyの既存操作一覧も当該LambdaへのRuntime Authority供給を証明しない。

現状のGuardは適切に閉じている。しかし非標準属性への依存を残しただけで本番供給が完成したとは認定できない。
Runtime Authority供給契約
前回確定済みD2の5つの論理的役割を維持する。
役割	必要な責務
Independent Reader	現在のRoute、Deployment、IAM/KMS、Tenant、Reader権限、所有権、Baselineを独立取得
Verifier	発行主体、真正性、Scope、世代、鮮度、失効、競合、Receipt間の整合性を検証
Approval Authority	設定変更承認とQ3のRoute実行認可を分離して管理
Exclusive Writer	対象Generationへの単独Mutation権限と排他を保証
Existing Execution Client	既存Lambda／固定HTTPS Clientで条件成立時だけ実行
必要な認可対象：
- Issuer ID、Verifier ID、Writer principal、Reader principal、対象Lambda ARN／Role ARN／Artifact Version。
- Project、DEV、AWS partition、Account、ca-central-1。
- route_id=helix、Queue ARN、Dispatch Rule ARN、Composite Alarm ARN、Tenant ID、固定Origin。
- Source／Consumer Commit・Tree、選択Profile、Bundle、H各Edge、実設定Digest。
- Mutation／ReadbackそれぞれのARN、VersionId、Key、Purpose、権限Receipt。
- Authority generation、発行・有効開始・失効時刻、失効確認、対象Action。
- Incident、Generation、Transition、Claim、既知のaccepted IDに対する操作範囲。
- Ownership、Visibility、Baseline、排他証明との結合。
上記は必要な意味契約であり、新しい署名方式・サービス・Issuer・Schema Versionを承認済みとするものではない。

現在の require_current(route, action) 呼出だけでは、Claim・Generation・消費対象をどのように外部Authorityへ結合するか未確定である。引数追加だけでは解決しない。

要求する検証時点：
1. INGRESS時。
2. 強整合読取後のTRANSITION判断時。
3. 初回／再OPENのBaseline利用時。
4. Credential取得前と各HTTPS送信直前。
5. Claim、ACCEPTED、最終調停、Watermarkの各肯定的な状態更新直前。
6. 失効・競合・不明結果からの再調停時。
現行コードでは、HTTP後の各CAS直前の認可再確認、外部排他、失効の即時反映が実証されていない。送信後にAuthorityが失効した場合、結果を消去せず、現在の永続状態を保ったまま独立した再認可・調停へ移す。
設定変更承認と継続的認可
- D5のOperator設定変更は一回限りの承認。対象、期限、消費、変更結果、再承認を管理する。
- Q3の自動処理は別途レビュー済みのRoute実行認可が必要。One-shotの設定変更承認を繰り返し使用しない。
- 既存方針の1～900秒・単回使用の対象となる操作承認については、適用対象と消費点を既存Authority側で確定する。無期限Grantへの読み替えは禁止。
- 新たなイベント単位の人間承認システムは導入しない。
- Workstation Journal移植、Fixture、Lambda自己発行、自己承認、任意環境変数による権限付与は禁止。
実際の供給方式はEXTERNAL_CONTRACT_REQUIRED。Q3認可が未成立ならActivationは拒否する。
F04-03｜Independent ReaderとTenant Version

関連：X02、I04-B、I03-C/D、B11B-V05。対象：A07～A09、B06、C08～C09。

現在のSourceは、Mutation SecretとReadback Secret ARNを分離し、後者に別のLOGINを使用する。JWTの永続保存、Refresh Token利用、CREATE用API KeyによるSEARCHへの切替は行わない。

一方、同じLambda実行Roleが両Secretにアクセスできる設計である。これはCredentialの論理分離であって、取得主体・証明・実効権限の独立性を単独で証明しない。

必要なReader契約：
- Writerとは異なるTenant内Principal／User／Credential。
- 実際の`core.events.view`と対象全体への読取権限。
- core.events.ingest、Close、Assign、変更操作等の不必要なMutation権限なし。
- Group、Authorization Profile、対象Device、分類、未所属イベントを含む完全な可視範囲。
- 隠れた代理権限、Composite Role、別Group経由、全権限Role継承を含む独立確認。
- ReaderのCredential Metadata、現在Version、Owner、失効、Key custodyを独立確認。
- 実際のQuery対象に適用されるPolicy、Retention、Suppression、Deduplication、Correlation、Merge、Blackoutの評価。
- 取得結果をWriter自身が作成したReceiptや自己申告で置き換えない。
BMC 26.2のrestricted user向けmsearchは、グループ名の昇順で先頭50グループに関連するイベントのみを取得する制約がある。グループ数50以下でも、対象イベントの割当・未所属・Authorization Profileによっては完全なVisibilityにならない。

Portal APIからApplication情報、Role Permission、Group Mappingを確認できるが、これらだけでBuild、完全なVisibility、実際のIAMとの結合は確定しない。監査権限をHandlerへ追加する根拠にもならない。
Helix Tenant Version確定条件
以下を同じTenant・Origin・観測時点に結合する。
1. Operations Management実製品名、Release、Patch／Build、SaaSまたは導入Edition。
2. Portal実Release／BuildおよびAccess Key種別。
3. Tenant ID、承認済みOrigin、組織・Region・実際のAPI entitlement。
4. CREATE v2、Single PATCH v1、LOGIN v1、msearch v1のサポート対応。
5. 実際のSuccess／Failure／Partial／Authentication ErrorのSchemaとField型。
6. _source._identifier、_tenant_id、class、source_identifier、statusの実表現。
7. 実適用Event Policy、Retention、検索制限、索引反映時間、Role／Group制限。
8. 認証された管理情報または承認済みRelease Manifestと独立Review。
api_version="v2.0/v1.0"はEndpoint組合せであり、製品Release 26.2を証明しない。Portal 26.4資料との併用は候補契約であって実Tenantの互換性証明ではない。

F04-04｜Baseline契約

関連：X02、I04-B、B11B-V05。対象：C07～C09、C12。

既存Offline BinderのBaseline Field集合：
scope
route_id
tenant_identity_sha256
alarm_arn
baseline_state
baseline_transition_utc
legacy_inventory_document
owned_incident_inventory_document
observed_at
valid_until
owner_review_ref
Ownership Field集合：
tenant_id
route_id
writer_principal_id
reader_principal_id
reader_user_id
writer_permission_document
reader_permission_document
visibility_document
exclusive_writer_document
observed_at
valid_until
現状は`baseline_state`、Scope、Tenant digest、Reader／Writerの不一致、両Inventoryの空配列などを比較する。ただし、以下が不足している。
- baseline_transition_utcの形式・時間整合性。
- visibility_receiptのtruthy判定を超える、独立発行元・対象・完全性の証明。
- owner_review_refが単なる参照集合への所属ではなく、対象Baselineへの真正なReviewであること。
- Permission／Visibility／Exclusive Writer文書の実効権限・取り消し・完全性。
- 実際のCloudWatch predecessorとBaselineの照合。
- 初回／再OPENごとの現在性および未解決旧Incidentとの競合確認。
used == set(evidence_refs)があるため、既存`owner_review_ref`とは別の独立Review文書を追加する場合、文書取得・消費ルールを含む正式なSchema契約が必要。独自Field追加は行わない。
正式なBaseline成立条件
- 指定Scope、Alarm ARN、Tenant、Route、実Alarm世代が一致。
- 初期状態は`OK`または`INSUFFICIENT_DATA`。初回ALARM受理時に実際のprevious stateとTransition timestampが一致。
- 再OPENでは既存CLOSED Watermarkとの完全な連続性と、未解決の旧Incidentが存在しないことを独立確認。
- CloudWatchの`StateTransitionedTimestamp`と設定更新時刻を混同しない。
- DescribeAlarmsのComposite Alarm指定、必要に応じた`DescribeAlarmHistory`の全ページ、履歴の有効範囲と欠損を独立確認。
- AWS公式の履歴保持期間を超えた欠落を現在状態から推測しない。
- Alarm再作成、設定世代変更、同一ARN再利用を検出した場合は以前のBaselineを流用しない。
- 旧形式、現行形式、未所有、未解決、Policyにより置換・統合されたIncidentを含む完全性が証明されたInventoryを要求。
- 空配列または0 hits単独は不在の証拠にならない。
- 取得主体・Review主体・Writerを区別し、有効期限と失効を検証。
DescribeAlarmsでComposite Alarmを取得する際のAWS権限要件は、既存Handlerへ広いCloudWatch権限を追加する理由にならない。既存の許可されたIndependent Readerで取得できない場合は保留する。

F04-05｜State Transition Matrix

関連：X02、I04-A/B、B11B-V05。対象：C01～C06、D01～D03。

固定Sourceの識別子：
incident_sha256 =
SHA256(canonical UTF-8 JSON [
  "helix-incident-v1", project, environment, partition,
  account_id, region, alarm_arn, tenant_id
])

generation_sha256 =
SHA256(canonical UTF-8 JSON [
  "helix-generation-v1", incident_sha256, open_transition_utc
])

PK dedupe_key = "helix-lifecycle-v1:" + incident_sha256
SK status = "lifecycle-v1"
Incident、Generation、EventBridge UUID、SQS MessageId、Vendor Event IDを混同しない。

既存14 Field：
dedupe_key, status, revision, generation, generation_sha256,
last_event_id, last_transition_state, last_transition_utc,
open_transition_utc, disposition, claim_id,
accepted_event_id, reconciled_event_id, reconciliation_sha256
revisionと`generation`は正整数、上限`2^63-1`。Nullable FieldはDynamoDB NULLを明示する。expires_atはCLOSEDを含むLifecycle行に存在してはならない。Table自体のTTL設定とは区別する。
State Transition Matrix
全行でScope、Authorization、行の完全性、時間、Generationを検証する。既知の同一Transition重複を除き、直前状態・直前時刻がWatermarkと完全一致することが前提。
現在のDisposition	入力	処理	成功後の状態
行なし	ALARM＋独立したincident-free baseline	Generation 1、Claim、CREATE 1回、ACCEPTED、独立照合	OPEN_RECONCILED
行なし	OK	Partial Failure、Baseline調停	行なし
行なし	INSUFFICIENT_DATA	Partial Failure、Baseline調停	行なし
OPEN_RECONCILED	INSUFFICIENT_DATA	WatermarkのみCAS	OPEN_RECONCILED
OPEN_RECONCILED、前状態INSUFFICIENT_DATA	ALARM	同一Generation、WatermarkのみCAS	OPEN_RECONCILED
OPEN_RECONCILED	OK	OPEN再読、CLOSE Claim、再読・Claim照合、PATCH 1回、ACCEPTED、CLOSED照合	CLOSED
CLOSED	INSUFFICIENT_DATA	ID／Generation保持、WatermarkのみCAS	CLOSED
CLOSED、前状態INSUFFICIENT_DATA	OK	WatermarkのみCAS、PATCHなし	CLOSED
CLOSED	ALARM	再Baseline確認、Generation＋1、新規Claim、CREATE 1回	OPEN_RECONCILED
OPEN_CLAIMED／CLOSE_CLAIMED	同一または後続イベント	自動送信・Claim奪取・Watermark前進禁止	既存Claim保持
OPEN_ACCEPTED／CLOSE_ACCEPTED	同一Transition	同一accepted IDの限定Readback、成功時のみCAS	OPEN_RECONCILED／CLOSED
OPEN_ACCEPTED／CLOSE_ACCEPTED	異なるTransition	調停完了まで前進禁止	ACCEPTED保持
OPEN_RECONCILED／CLOSED	最新の状態・時刻と同一	Mutationなしで重複処理	不変
任意	同時刻異状態、古いイベント、欠損、連続性不成立	Partial Failure、独立調停	不変
任意	同一状態の新規Transition	Mutation拒否	不変
任意	不明なSchema、Domain、Generation	Fail-closed	不変
固定SourceではClaim書込み時点で`last_transition_*`が対象Transitionへ進む。この段階の値を「Vendor側まで検証済みのWatermark」と解釈してはならない。未解決Dispositionが後続Mutationを遮断する。

CASは次の境界を維持する。
- _get_lifecycleは ConsistentRead=True。
- 新規作成はPK／SK双方の不存在条件。
- 更新はrevision、generation、generation digest、disposition、claim、旧state、旧timestampを比較するFull PutItem。
- 更新後にStrong Readして完全な行一致を確認。
- 曖昧なCAS結果、条件失敗、再読不一致は送信権限にならない。
- 新規Table、UpdateItem、DeleteItem、TTL Lease、Claim Takeoverを追加しない。
AWS Standard SQSは重複・順序逆転があり得る。上記は安全側の連続性判定であって、イベント欠損からの自動復元やExactly-onceの保証ではない。
F04-06｜Reconciliation Matrix

関連：X02、I04-B、B11B-V05。対象：D01～D05。
ケース	判定・永続状態	許可される処理	禁止処理
POST完全成功	OPEN_CLAIMED→OPEN_ACCEPTED	accepted ID永続化後、同一GenerationのOPEN確認	応答だけでOPEN確定
PATCH完全成功	CLOSE_CLAIMED→CLOSE_ACCEPTED	同一IDのCLOSED確認	応答だけでCLOSED確定
Response Timeout	結果不明、Claim保持	独立した停止確認・調停	自動再送
Connection切断・応答不明	同上	送信者・操作・対象を独立確認	未送信と推定
HTTP 207・部分成功	完全成功ではない	Claim保持、調停	成功要素のみ採用して再送
Malformed／過大／重複Key	結果不明	安全な診断分類のみ	緩いParser、ログへの本文出力
Accepted ID不一致	所有権不成立	隔離・Owner確認	類似ID採用、別IDへのPATCH
0 hits	未確認	保留、独立調停	未送信認定、再POST
2件以上	一意性不成立	保留、競合調査	先頭／最新の1件を採用
Incomplete Visibility	照合不能	Coverage再証明	0件・1件を完全と認定
Generation不一致	古い／別のIncident	保留	現在のIncidentへ転用
Tenant／Class／状態不一致	所有対象不一致	保留	Class変換、状態推測
Authority失効	次の操作を拒否	未解決状態保持、再認可	期限切れGrant利用
Concurrent Mutation	排他不成立	停止、現在状態の独立再取得	Last-write-wins、推測上書き
Readback Failure	ACCEPTED保持	同一対象の限定Readbackのみ	CREATE／CLOSE再送
Claim CAS失敗・曖昧	送信権限なし	強整合再読、独立調停	読み直しただけで送信
Mutation後のACCEPTED CAS失敗	送信済みの可能性あり	現在行と独立Dispatch証明の照合	送信のやり直し
最終CAS失敗	未確定	同じGeneration／IDのみ再調停	別世代の完了認定
既知IDで一意なOPEN	OPEN_ACCEPTED	Proof比較後にCAS	未確認状態の先行処理
既知IDで一意なCLOSED	CLOSE_ACCEPTED	Proof比較後にCAS	他GenerationのCLOSED流用
重要点：
- POST後にaccepted IDが永続化されず、独立した真正な操作記録からも復元できない場合、検索で見つけたイベントを自動採用しない。
- CLOSE_CLAIMEDには既知のOPEN IDが存在するが、元の実行主体がまだ送信可能な状態では調停を進めない。
- CLAIMEDからの例外調停には、元実行主体の停止・送信不能、対象Claim、Generation、認証済みのDispatch結果、現在のOwnershipを要求する。
- Vendorでの条件付き更新、Idempotency Key、If-Matchによる競合排除を今回確認した資料から保証できない。「資料から確認できない」と「公式に非対応」は区別する。
- 外部Writer、手動操作、Event Policyによる変更が排除できない場合は自動Mutationを許可しない。
- Readback結果が0件でも、Vendor Index反映遅延、権限制約、Retention、Suppression、Mergeが存在し得る。再送の根拠にしない。
F04-07｜AWS時刻互換性

関連：X02、I04-A/B、B11B-V05。対象：C10～C12。

AWS公式のComposite Alarmイベント例には以下の組合せがある。
time = 2022-07-22T15:57:45Z
detail.state.timestamp = 2022-07-22T15:57:45.394+0000
現行 _utc は`Z`または`±HH:MM`のみを許可するため、+0000を拒否する。また、仮に`+00:00`へ変換しても、Envelope時刻が整数秒、State時刻が小数秒のため、stamp <= envelope_timeに失敗する。

これは一般的な時刻解釈上の可能性ではなく、AWS公式例と固定Sourceの具体的な不整合である。

ただし前回仕様R6はOffset-aware RFC3339、Envelope時刻がState時刻より前ではないこと、丸め禁止を明示する。したがって勝手な受入拡大は行わない。§7の判断対象とする。

AWSのComposite Alarmは作成直後を除いて`INSUFFICIENT_DATA`にならない旨の公式説明がある。既存3状態の防御的処理は維持する。初期作成や再作成のGenerationを既存履歴と混同しない。

F04-08｜処理時間・Timeout・再試行

関連：X02、I03-C/D、I04-B、B11B-V05。対象：D04、D05。

現在：
- Lambda Timeout：30秒。
- SQS Visibility：185秒。
- Batch Size：10。
- Maximum Batching Window：5秒。
- Maximum Concurrency：2。
- _budget：残時間から4秒を引き、1秒以上を要求。
- HTTP Timeout：設定値と残時間予算の小さい方。
Helix HTTP呼出数：
経路	呼出数
新規OPEN	CREATE＋LOGIN＋SEARCH＝3
CLOSE	事前LOGIN／SEARCH、Claim後LOGIN／SEARCH、PATCH、事後LOGIN／SEARCH＝7
ACCEPTED再照合	LOGIN＋SEARCH＝2
例えば5秒の各HTTP Timeoutを単純加算するとCLOSEは35秒相当であり、SDK、Secret取得、DynamoDB操作、Cold Start、残りのRecord処理も存在する。

urllibのTimeoutはすべての処理を包含する絶対Deadlineの保証ではない。さらに既存のDynamoDB／Secrets Manager取得には明示的な最大全処理予算・SDK試行回数の契約が不足している。

Queueの185秒はAWS推奨の`6 × 30 + 5`に一致するが、単一Invocationが安全に完了する証明ではない。

推奨：
- 実サービスの遅延上限、SDK接続・読取Timeout、総試行回数、残時間、結果CAS余裕を一体で決定する。
- botocore.config.Configの`total_max_attempts=1`は自動試行を抑える候補。適用対象、SDK Version、時間配分、エラー時の永続状態を確定してから採用する。
- 予算不足ならClaim／送信を開始しない。
- 送信後のTimeoutは曖昧結果として扱う。
- Lambda Timeout、Batch、Queue Visibility、Concurrencyの無断変更は禁止。
5. Confirmed Source Implementation Contracts

以下6項目は、実Tenantの認定・Runtime Authority供給とは独立して技術内容を確定できる。SOURCE_READYは変更権限、実行許可、実環境合格を意味しない。

共通変更統制
項目	契約
Forwarder対象	ops/lambdas/event_forwarder/forwarder.py
Forwarder Owner	PR-O／O4、EXCLUSIVE、既存Owner規則との再照合必須
Binder対象	scripts/ci/draft_interface_binding.py
Binder Owner	CI-INT、EXCLUSIVE、既存保護規則との再照合必須
Writer Rule	前回限定権限はCLOSED。次回の明示的・対象別変更権限が必要
Error Handling	既存`_need`、Permanent、RetryLater、requireの拒否経路を使用。HTTP送信後はClaim保持、Partial Failure。拒否のために既存Guardを弱めない
互換性	非Helix、PagerDuty、一般配信、既存PK/SK、既存Terraform Interface、既存14 Fieldを維持
禁止	新規Store、Service、Credential、IAM拡大、実行許可、Fallback、Secret／Token／本文ログ、未知結果の再送
S04-01｜CREATE成功応答を厳密化

対応：A04。根拠：B01、F1、P01。
- 対象：forwarder.py::_check_bmc_response。
- Producer：Helix CREATE応答。
- Caller：_helix_request(...,"CREATE",...)。
- Consumer：_helix_transitionのOPEN_ACCEPTED作成処理。
- Input：HTTP Response、本文上限65,536 bytes、既存Strict JSON。
- Output：検証済みEvent IDの`str`のみ。
現在は`str(doc.get("statusCode")) == "200"、position == 1`で数値型やboolean／Decimalが意図せず成立し得る。

変更内容：
1. 成功時のrootはdict、Field集合を`responseTimeStamp,statusCode,statusMsg,results`に限定する。
2. responseTimeStampは`type(x) is int`かつ正。
3. statusCodeは`str`の`"200"、statusMsg`は`str`の`"OK"`。
4. resultsはlist、長さ1。
5. 成功要素はdict、Field集合は`position,id,status`。
6. positionは`type(x) is int`かつ1。
7. statusは`"SUCCESS"、id`は既存`_event_id`を通す。
8. 明示的なFAILURE拒否、HTTP 207拒否、過大・重複Key拒否を維持する。
これは公式26.2成功例に基づくプロジェクト側の狭い許容契約で、すべてのTenantがこの形を返すとの保証ではない。実際の別表現は拒否して版別確認へ戻す。

同時変更：他ファイル不要。PATCH Parserを変更しない。

Acceptance：正しい1件のみIDを返し、数値200、boolean position、浮動小数position、異なるID型、追加のFailure情報、矛盾するstatus、複数件、不完全な値はACCEPTEDへ進まない。

S04-02｜msearch応答の厳密な上位・下位比較

対応：A05。根拠：B01、F3、P01。
- 対象：forwarder.py::_helix_readback。
- Producer：LOGIN／msearch応答。
- Caller：_helix_transition、_reconcile。
- Consumer：事前CLOSE判定、最終CAS。
- Input：既存Query、既存Reader、Generation、accepted ID、期待状態、SEARCH本文上限262,144 bytes。
- Output：既存`_hash([generation,ident,tenant_id,status])`形式を維持。
追加検証：
- root、response row、_shards、hits、hits.total、hit、_sourceはdict。
- rootの`status`は必須の厳密な整数200。
- responsesはlist、長さ1。nested statusも厳密な整数200。
- root／rowに`error`が存在する場合は拒否。errorsがある場合はbooleanのfalseだけを許可。
- nested timed_out is Falseを維持。
- _shards.total/successful/failedは厳密な整数、total==successful>0、failed==0。
- _shards.skippedはOptional。存在時は厳密な整数で`0 <= skipped <= successful`。
- hits.total.relation=="eq"、valueは厳密な整数1。
- hits.hitsはlist、長さ1。
- _sourceの5比較を維持。source_identifier、_tenant_id、_identifier、class、statusの代替Fieldを認めない。
- Queryのsize 2、内部生成の64桁小文字hex、status／期間Filterなしを変更しない。
同時変更：他ファイル不要。Vendor応答全体の未知の記述的Fieldまで無条件に閉じる別Schemaは追加しない。

Acceptance：型不一致、上位失敗、部分結果、0件、複数、Shard矛盾、Generation／ID／Tenant／Class／状態不一致で肯定的なProofを返さない。完全な結果でもVisibility自体の証明には使用しない。

S04-03｜Secret MetadataとMutation Tenantの比較

対応：A06。根拠：B03、B08、W07、F2、F3。
- 対象：forwarder.py::_get_vendor_secret、_helix_request。
- Producer：既存Secrets Manager ClientとRuntime Authority。
- Caller：LOGIN、CREATE、CLOSE。
- Consumer：固定OriginへのRequest生成。
- Input：Purpose、ARN、Authorityが指定するVersionId、既存`readback.tenant_id`。
- Output：既存のread用2 Field dict、mutate用メモリ内文字列。レスポンスやログへ出力しない。
変更内容：
1. VersionStagesは非空list、全要素が非空str、重複なし、文字列`AWSCURRENT`を正確に1件含むこと。
2. 期待Versionと返却`VersionId`は非空strで完全一致。
3. ARN完全一致、SecretBinary拒否、SecretStringをstrとして検証する。
4. Mutation Keyを既存の3要素形式で検証後、先頭要素と独立設定の`route["readback"]["tenant_id"]`を完全一致比較する。
5. 不一致の場合、Authorization Header作成前に拒否する。
6. AWSCURRENT指定、Readerの2 Key制限、用途別分離、秘密値非永続を維持する。
同時変更：_helix_requestのMutation分岐内で検証済み文字列を一時変数に受け、Tenant比較後にHeaderを作成する。既存Caller以外の新規Interface不要。

Acceptance：Stageを文字列で偽装した値、別Tenant、異なるVersion、空値、誤った型からHTTP Mutationが作成されない。Key先頭要素一致だけで実効所有権を認定しない。

S04-04｜Lifecycle容量とProofの内部整合性

対応：C05。根拠：F4、F5、W04～W06。
- 対象：forwarder.py::_helix_transition、_reconcile。
- Producer：Strong Readした既存Lifecycle行。
- Consumer：Claim、ACCEPTED、Terminal CAS。
- Input：検証済み旧行、Route、Generation、実行Action。
- Output：既存14 Fieldの行または拒否。
MAX = 2**63 - 1とする。
1. 新規Mutationを開始する前に、旧revision（行なしは0）について`old_revision <= MAX - 3`を要求。Claim、ACCEPTED、Terminalの3更新分を確保する。
2. 新規Generationを開始する前に旧generationが`MAX`未満であること。
3. Watermarkのみ、既存ACCEPTEDからの最終CASには`revision <= MAX - 1`を要求する。
4. 新たな外部副作用を生じないTerminal重複ACKは容量上限だけでは拒否しない。
5. 既存Generation hash検証後、OPEN_RECONCILED、CLOSE_CLAIMED、CLOSE_ACCEPTEDではOPEN、CLOSEDではCLOSEDを期待値として、既存`reconciliation_sha256`を次の順序で再計算して比較する。
_hash([generation_sha256, accepted_event_id, tenant_id, expected_status])
6. OPEN_CLAIMED／`OPEN_ACCEPTED`の未調停Proofは既存どおりNULL。
7. Proof不一致時は外部Mutationおよび肯定的な状態更新を拒否。無断修復しない。
既存`_put_lifecycle`の上限検査、CAS、全項目再読を維持する。既存のDigestは内部整合性検査であり、独立した署名・真正性の証明ではない。

同時変更：同一ファイルのみ。Table Schema、IAM、既存Digest形式を変更しない。

Acceptance：残りrevisionが2以下の新規Mutationは送信前に停止し、3以上なら他条件成立時のみ既存経路を継続する。CLOSE進行中のOPEN ProofをCLOSEDと誤比較しない。
S04-05｜Offline Baselineの局所比較

対応：C07。根拠：D2、D3、F2、W07。
- 対象：draft_interface_binding.py::_helix_route_binding、E139のSecret Metadata比較を行う`_notification_source_input`。
- Producer：既存のRoute Document、Baseline、Ownership、E139 Metadata。
- Caller：既存Offline Binder経路。実際の最終呼出配線は別途C03。
- Consumer：Offline Security／Route比較。
- Output：既存のOffline結果のみ。activation_permitted=Falseを維持。
変更内容：
1. baseline_transition_utcは必須str。ASCII数字の`YYYY-MM-DDTHH:MM:SS.ffffffZ`を厳密に検査する。
2. 既存の`datetime`と`timezone.utc`で実在日時を検証し、同じ6桁UTC形式への再表現と一致させる。
3. baseline_transition_utc <= observed_at <= now < valid_untilを要求する。observed_atの既存秒精度を保ち、将来値を切り捨てて合格させない。
4. tenant_id、reader_user_id、reader_principal_idはForwarderの`[A-Za-z0-9_.:@-]{1,128}`と一致させる。
5. writer_principal_idは非空str、Readerと異なること。正式契約なしに新規のVendor固有ID文法を導入しない。
6. Mutation／Readbackの`version_stages`はS04-03と同一のlist・要素・重複・`AWSCURRENT`条件で検証。current_version_idは非空str。
7. 既存のAlarm singleton、Scope、Tenant digest、Receipt参照、Route digest、H Closureを維持する。
同時変更：同一Binder内の2比較箇所のみ。instant()は他の契約にも使用されるため、その共通秒精度Parser自体を変更しない。

Acceptance：不正日付、精度不足・超過、未来時刻、Runtimeで拒否されるReader ID、Stage型不一致をOffline側でも拒否する。真正なOwner ReviewやVisibilityを新たに証明できるとは扱わない。

S04-06｜既存RFC3339許容集合内の厳格化

対応：C11。根拠：F2、P02、前回R6。
- 対象：forwarder.py::_utc。
- Producer：Native Event時刻、Lifecycle時刻。
- Caller：_normalize_helix_record、_get_lifecycle。
- Consumer：Watermark比較、Generation決定。
- Input：既存のOffset-aware str。
- Output：UTCの6桁小数秒＋`Z`。
変更内容：
1. Unicode数字を含む`\d`に依存せず、年月日時分秒・小数秒・OffsetにASCII [0-9]を使用する。
2. 時刻は00～23時、00～59分、00～59秒。Offsetの時間00～23、分00～59。
3. Zまたは`±HH:MM`、小数秒なしまたは1～6桁を維持。
4. 実在日付を`datetime`で検証し、UTCへ正規化する。
5. 丸め、7桁以上の許容、Timezoneなし、異常Offsetの正規化受入を禁止。
6. 既存の前後関係・60秒の上限は変更しない。
同時変更：なし。+0000への受入拡大はS04-06に含めない。

Acceptance：現行の正当な厳格入力の意味は同一。不正Offset、非ASCII数字、超過精度を拒否する。AWS公式例との互換性はOD04-01で別途解決する。

6. Existing Implementation Already Satisfied

変更不要または維持対象：
1. Helix専用QueueのVisibility 185秒。非Helixは180秒のまま。
2. Helix専用TableのDEV削除保護。非DEV・他のDEV経路の既存条件を維持。
3. 既存TableのPK／SK、PITR、Lifecycle行の非TTL化。
4. 2つのEventBridge Ruleに`ALARM`、OK、INSUFFICIENT_DATAを含める設計。
5. Disabled Rule、Disabled Mapping、既存のTransport／Processing DLQ分離。
6. MutationとReadbackの異なるSecret ARN、用途別認証、固定Origin、TLS、Proxy／Redirect禁止。
7. 既存のSingle Event PATCH成功応答の厳格判定。
8. Generationを基準とする単一msearch、size=2、Status Filterなし。
9. OPEN_CLAIMED等の6 Disposition、Strong Read、Conditional Put、Claim後の照合。
10. CLAIMEDの自動再送・自動引継ぎ禁止、ACCEPTEDの同一対象再照合。
11. 不明結果のPartial FailureとDLQ経路。
12. deliver()等の旧Helix直接配信経路によるLifecycle迂回の拒否。
13. HELIX_ROUTE_JSONをRuntime権限と見なさないGuard、Offline結果のActivation禁止。
以上は各Source制御の成立を示す。実際のTenant、Runtime Authority、IAM、Deployment、Visibilityの成立を意味しない。

7. Owner Decisions Required

OD04-01｜AWS Native時刻表現と既存R6厳格契約の衝突

判断理由：AWS公式Composite Alarm例を現行の時刻型・順序条件では受理できない。W08、F2、前回仕様R6が根拠。
案	内容	メリット	デメリット・リスク
A	現行のRFC3339・厳密なEnvelope比較を維持	既存契約を一切変更しない	公式例と同じ実イベントが拒否され、経路が機能しない可能性
B	AWS Native専用の限定的な表現・精度契約を承認	実Transition時刻を失わず公式例に対応可能	Envelope精度の例外を明文化する必要。実経路の独立証明が必要
推奨：Bを明示的に承認した場合のみ、次の限定契約を採用する。
- 対象は認証済みの既存AWS CloudWatch Native Eventのみ。
- detail.state.timestampおよび`detail.previousState.timestamp`の末尾`+0000`をUTC表現としてのみ`+00:00`へ変換する。
- その他の未承認形式を広く受け入れない。
- UTCでの実Transition timestampの精度・Generation identityを変更しない。
- Envelopeが小数秒を含まない場合のみ、Stateと同一UTC秒内の差を許容する。秒が異なる逆転は拒否。
- Envelopeに小数秒がある場合は従来の完全な時刻比較。
- previous < current、実Stateと信頼時計の60秒上限、Scope、Replay、Generationの条件を維持。
- 任意の許容秒幅、丸めたTransition identity、外部Normalize Service、Input Transformerを導入しない。
セキュリティ影響：比較対象を誤るとReplay／非連続遷移の受入につながる。例外は表現とEnvelope精度に限定する。

アーキテクチャ影響：既存Normalizerの調整のみ。新規Resource不要。

判断後に解消可能：公式例に対するSource時刻整合性。

残存：実際のイベント表現、Alarm再作成履歴、真正性、Runtime Authority、実Tenant契約。

既承認のD1-03、D2-03、OD-01、3状態設計、API Key／JWT分離は再承認事項へ戻さない。
8. External Contracts Required

EC04-01｜BMC実Tenant API／Release契約

対象：A07、I04-B。

確認済み：B01～B04、B09。26.2候補のPOST、Single PATCH、msearch、Portal LOGINの公開仕様。

不足：
- 実Operations Management／Portal Release、Build、Edition、API entitlement。
- 同一Originで使用する4 Endpointの実際の対応。
- Success、Failure、Partial、認証失効時のSchema。
- _identifier、class、Tenant ID、Generation、statusの実表現。
- 実際のMutation API KeyでのCREATEとSingle PATCH許可。
- Vendor側の排他・条件付き更新・Idempotencyの正式な適用条件。
提供元：BMC製品提供元の版別契約、承認済みTenant管理者・API Owner。

解消条件：同一Tenantに結合した版別資料、独立取得した非機密Schema、適用範囲、Owner Reviewが揃うこと。

影響：F1、F3、F5、D3。独立先行：S04-01～03。

EC04-02｜Visibility、Reader権限、Event Policy契約

対象：A09、B06。

確認済み：B01、B04～B08。core.events.view、core.events.ingest、Group制限、Access Key権限継承、Event Policyの存在。

不足：
- 対象User、Principal、Role、Composite Role、Group Mapping、Authorization Profile。
- 対象Eventの所属・未所属を含む全件可視性。
- 先頭50グループ制約の実際の適用有無。
- Tenant・Subscription別Retention、索引反映上限、Policyによる変更・抑止・統合条件。
- Read-only Principalの実効権限とWriterから独立した検証責任。
- Visibility Receiptの正式Schema、Issuer、Version、期限、失効、Coverage。
提供元：Tenant Security Owner、BMC管理者、Independent Reader／Verifier Owner。

解消条件：同一Scope・版・Principalに対する完全な権限・可視性・Policy証明契約が存在し、一部検索を全件証明に使用しないこと。

影響：F3、F5、D3。独立先行：S04-02、03、05。

EC04-03｜Runtime Authority発行・供給契約

対象：B02。

確認済み：W01、F6、M1、L1、D3。標準Context、設定、非標準属性Guard、Offline比較は確認済み。

不足：
- 実際のIssuer、Trust Anchor、Verifier、独立した取得経路、認証済みInjection／Acquisition。
- Q3 Route実行権限のVersioned Schema、Scope、Generation、許可Action、期限・失効判定。
- Lambda／Role／Artifact／Route／Credential Version／Claimとの結合。
- 認可の再確認・消費・失効後の安全な結果調停。
- 既存Roleの範囲での実現性および供給経路の真正性。
提供元：SA01接続対象の既存Authority Owner、Q3 Owner、Security／Runtime Owner。

解消条件：既存の承認済み機構による認証済み取得から実Caller、操作直前確認、拒否・Cleanupまで追跡できること。

影響：F3、F5、F6、M1、D3。独立先行：S04-01～06。

EC04-04｜Baseline・Ownership・Review Schema契約

対象：C08。

確認済み：前回仕様Delta 03／05、D3の外側Field集合、W09～W12のCloudWatch取得候補。

不足：
- 旧・現行Incident Inventoryの検索対象・全ページ性・欠損判定。
- visibility_receipt、owner_review_ref、Permission、Exclusive Writerの正式な内部Schema。
- Alarmの同一世代判定、実際のTransition証明、保持期限超過の扱い。
- Issuer・Owner・Verifierの独立性、失効・更新・再評価条件。
- 初回／再OPEN時の`require_incident_free`の実際の取得方法。
提供元：Observability Owner、CloudWatch Independent Reader、Tenant Inventory Owner、Review Authority。

解消条件：Baseline・両Inventory・Review・実predecessorが同一対象へ認証済みで結合されること。

影響：D3、F5。独立先行：S04-05、06。

EC04-05｜Exclusive Writerと不明ClaimのQuiescence契約

対象：B07。

確認済み：F4、F5、B01、W04、W05。DynamoDB上のClaimはローカル競合を抑止するが、BMC側操作の排他を証明しない。

不足：
- Vendor側で利用可能な条件付き操作または承認済み既存専用Writerの排他管理。
- 同じIncidentを変更できる他のAPI Key、人、Automation、Policyの除外条件。
- 元Lambda実行主体が送信不能になったことの独立証明。
- Claimと実Dispatch／accepted IDを結合する真正な非機密記録。
- 既存の承認済み調停主体、期限、再認可、復旧条件。
提供元：SA01接続対象、Tenant Owner、Deployment／Execution Owner、Independent Auditor。

解消条件：他者および停止未確認の元実行主体が同一ClaimへMutationできず、不明状態の処理が再送に依存しないこと。

影響：F5、F6。独立先行：S04-04。

EC04-06｜時間予算と失敗処理契約

対象：D04。

確認済み：30秒Lambda、185秒Visibility、HTTP経路数、残時間4秒Reserve、SDK設定の現状。

不足：
- 実際のSDK Version・Timeout・総試行回数。
- Authority検証、LOGIN、SEARCH、CREATE、PATCH、Secret取得、Strong Read、CASの遅延上限。
- Mutation開始に必要な最小残時間、応答取得・ACCEPTED永続化余裕。
- Batch途中で時間不足になった場合の未着手Recordの扱い。
- 期限切れ・失効時の安全な調停境界。
提供元：Runtime Owner、既存AWS Client Owner、BMCサービス契約Owner。

解消条件：既存30秒制約内で安全な開始拒否条件と曖昧結果処理を数値で確定し、Runtime Evidenceと比較可能であること。

影響：F3、F5、F6、M1。独立先行：S04-01～06。

9. Codex Environment Checks Required

前回Appendix G3の分類を使用する。今回の静的確認済み事項の単純な再調査は要求しない。
ID	確認対象・環境	方法・期待値・合格条件	不合格条件・影響
C01	次回実装用Checkout、HEAD、Worktree、Remote、統制	対象Repository、指定SHA、対象Branch、予定した差分、適用される現行統制を実装開始時に照合。変更権限は新規に明示された範囲のみ	HEAD／Remote不一致、未承認差分、前回権限の流用。全S04変更を保留
C02	実装対象Path、Blob、Mode、Owner、Writer、Caller	§13の固定Blobと次回Checkoutの対応、実Mode、保護規則、PR-O／CI-INTのExclusive Writer、最新の対象別許可を照合	別Blob、Mode不一致、無権限、未承認Caller変更。該当Sourceだけ保留
C03	実際のAuthority、Reader、Credential、Runner接続	承認済みの既存Launcher／Artifact Manifest／非機密構成から発行者→Verifier→実Handler→操作直前確認→Cleanupを追跡。実際の供給主体・File／Symbol・識別値が必要	標準Contextの想定、Fixture、設定Digestだけ、自己発行、接続先不明。I04-BのRuntime部分を保留
C04	実Worker Host、Isolation、ABI	T04では対象外。U10の別担当範囲	今回実施禁止
C05	実Artifact、SBOM、Security Qualification	T04ではU10の実Wheel評価等は対象外。Helixでは承認済みDeployment識別情報との結合をC03／Runtime Evidenceとして扱う	今回実施禁止
C06	提供済み非機密Schema、Manifest、Baseline	EC04-01～06に対応する承認済み資料のVersion、Producer、Consumer、Owner、Scope、期限、独立性を照合	未提供、実Tenant不一致、期限切れ、自己署名だけ、例示データ。該当契約の肯定的受入を拒否
既に確定したもの：固定Commitの主対象Blob、現行Handler、非標準Context依存、既存Terraform設定、現行Baselineの検証不足、KMS比較の明示的なBlock、既存PATCH・Queue・Table条件。

未確定なのは次回実行環境の事実と、今回提供されていない承認済み外部契約・接続である。
10. Runtime Evidence Required

実際のEvidenceは取得していない。以下は取得・比較設計である。

共通条件：
- 対象：承認対象のDEV、ca-central-1、実Account、選択された単一のHelix Scope。
- 識別：Issuer、独立取得主体、Subject、Resource ID、Route／Deployment generation、観測時刻、期限、失効状態、認証された参照。
- 真正性：既存の承認済み取得経路とTrust Anchorにより検証。Hash一致だけでは不足。
- 独立性：Writerによる自己作成・自己承認・自己申告を拒否。
- 鮮度：有効期限は正式契約で定義し、操作前の現行性と失効を確認する。JWT有効期間はRoute認可期間ではない。
- 秘密値、JWT、Authorization Header、SecretString、Vendor本文をEvidenceへ保存しない。
ID	必要なEvidence・発行元	取得主体・時点	比較対象・期待条件	欠落／不一致
RE04-01	Tenant管理情報、Operations Management／Portal実Release・Edition・Build	Independent Tenant Reader、導入時・版変更時	EC04-01、対象Origin、4 APIの版別契約	対象外版として拒否
RE04-02	BMC Role／Group／Profile／Key権限・Visibility・Policy	独立Security Reader、事前・権限変更時・期限前	ReaderとWriterが異なり、対象全範囲の可視性、不要なMutationなし	検索結果を証明に使わない
RE04-03	AWS Lambda、Mapping、Rule、Queue、Table、Role、Key、Secret Metadata、Network観測	承認済みAWS Reader、Deployment世代変更時・利用前	E033～036、E065～067、E138～140、選択Logs、実Versionと現行設定一致	Route拒否
RE04-04	Runtime Authority、認可消費、失効・Credential Version	実IssuerとVerifier、INGRESS・各操作直前	対象Action、Principal、Claim、Generation、期限、失効なし	次の操作を拒否
RE04-05	CloudWatch Alarm世代、実Transition、履歴、旧・現行Incident Inventory、Owner Review	AWS／Tenantの独立Reader、初回・再OPEN直前	predecessor、未解決Incidentなし、在庫完全性	Baseline不成立
RE04-06	Mutation受理結果と別Readerによる実効イベント観測	既存ClientとIndependent Reader、送信後および限定調停時	同一accepted ID、Generation、Tenant、EVENT、OPEN／CLOSED、完全な一意結果	Claim／ACCEPTED保持
RE04-07	元実行主体停止、送信不能、外部競合排除、実Dispatchの真正な記録	Independent Execution Auditor、曖昧Claim発生後	該当Claim・Generation・操作・既知IDに結合、競合なし	自動復旧・再送禁止
RE04-08	実イベント形状、発行順序、保持期間、実処理時間、失敗・再配信状況	独立Observability Reader、別途許可された検証時	承認済み時刻契約、30秒予算、185秒Visibility、残時間、Partial Failure	Runtime成立を認定しない
各Evidenceは再利用可能なものと単回操作に固有なものを分離する。Grant変更、Credential Rotation、Release変更、Policy変更、Alarm再作成、Role／Artifact変更、Scope変更時は影響するEvidenceを失効・再取得対象とする。

11. Cross-Task Dependencies

T01／SA01

必要な入力：
- 既存の独立Authority／Reader／Verifier／Approval／Exclusive Writer／Execution Client契約。
- 認証済み取得、署名・真正性の検証、期限・失効、操作対象への結合、競合・Quiescenceの証明方式。
- 設定変更承認とRuntime Route認可の分離。
期待する出力：
- EC04-03、EC04-05の供給元・呼出経路・認可主体・失敗処理を確定できる既存契約。
- Q3実行認可における一回限りの設定変更承認の非再利用と、操作直前の権限検証条件。
不一致時：I04-BのRuntime部分を拒否。Workstation JournalをLambdaへ転用しない。既存Handoffの13 Vendor ActionにHelixを無断で14番目として追加しない。

メインAstra照合事項：共通Authorityの役割とLambda Runtime境界、設定変更と継続実行、既存機構から独立性を供給できるか。

T03／SA03

必要な入力：
- E033／E034／E035／E036のIAM・KMS実効権限、正確なDomain、Purpose、Consumer。
- E065／E066／E067のTransport・Composite Alarm情報。
- E138／E139／E140のRule、Queue、Mapping、Table、Secret、Network、FQDN、Tenant。
- 選択されたE136／E137のLog関連Evidence。
- O-23のHelix VPC双方向経路、直接迂回なし、実際のKey Grantと条件。
期待する出力：
- Mutation／Readback Secretの用途、実Version、CMK、ViaService、Encryption Context、実行Role、受入可能なPolicy／Grant。
- 既存Lifecycle Table、Queue、DLQ、Log、Bus、Forwarderの実効権限とTopology。
- _notification_keysが現在`unavailable`としている対象の正式な解消条件。
固定Sourceでは`obs.helix.lifecycle`等について`unavailable.add(purpose)`が残り、notification-effective-key-authority-requiredで肯定的な比較を遮断する。Helix独自の例外でこのBlockを解除してはならない。

E118はPagerDuty。HelixのE138～E140へ代用しない。Event Integration AdapterとAlertmanager、VPC経路とManaged Service経路を混同しない。

メインAstra照合事項：H Closureの各Leaf、Tenant・Credential・実Role・Key・Networkの同一世代、Authorityの対象範囲、選択条件、I03-C/Dの未解決事項がI04-Bへ伝播すること。
12. Official Reference Register

Access Date：全資料2026-12-15 Toronto／2026-12-16 UTC。BMCは各記載版の公開製品資料、AWSは各サービスの現行公開資料、Pythonは3.13。実導入版・実Tenantの証拠ではない。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
B01	BMC	Event management endpoints in the REST API	BHOM 26.2	公式API (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/)	Event ingestion v2、Single Event Update、msearch	成功・部分・失敗例、認証、検索、restricted user先頭50グループ。実Tenantの全Field保証ではない
B02	BMC	Event management endpoints in the REST API	BHOM 25.4	旧版公式API (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom254/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/)	Single Event Update	失敗Field綴りの版間照合
B03	BMC	Access and authentication for the REST API	Portal 26.4／26.2	26.4 (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/Access-and-authentication-for-the-REST-API/)、26.2 (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal262/Role-based-access-control-management-with-the-REST-API/Access-and-authentication-for-the-REST-API/)	Access Key Login	User-level Key、Tenant／User／Principal、JWTとRefresh Tokenの区別
B04	BMC	Roles and permissions	BHOM 26.2	権限表 (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Setting-up-and-going-live/Roles-and-permissions/)	Event permissions	view、operations、ingestの役割。実権限は別証明
B05	BMC	Configuring authorization profiles	BHOM 26.2	Authorization Profiles (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Setting-up-and-going-live/Setting-up-access-control/Configuring-authorization-profiles/)	Restricted visibility	Profileによる可視範囲の制約
B06	BMC	EVENT base event class	BHOM 26.2	EVENT Class (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Monitoring-events-and-reducing-event-noise/Event-classification-and-formatting/Event-base-event-class/)	Slots、status	_identifier、_tenant_id、source_identifier、状態の区別
B07	BMC	Event deduplication and suppression for filtering unwanted events	BHOM 26.2	Event Policy (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Monitoring-events-and-reducing-event-noise/Defining-event-policies-for-enrichment-correlation-notification-and-suppression/Event-deduplication-and-suppression-for-filtering-unwanted-events/)	Deduplication／Suppression	Policyによる処理後状態の差。Tenant設定は未確認
B08	BMC	Setting up user-level access keys／Using API keys for external integrations	Portal 26.4	User-level Key (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Setting-up-role-based-access-control/Setting-up-user-level-access-keys/)、API Key (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Administering/Using-API-keys-for-external-integrations/)	Credential、Rotation	Key種別・権限・更新の境界
B09	BMC	Application／Role／User group endpoints in the REST API	Portal 26.4	Application (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/Application-endpoints-in-the-REST-API/)、Role (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/Role-endpoints-in-the-REST-API/)、Group (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/User-group-endpoints-in-the-REST-API/)	Application metadata、Permissions、Mappings	独立監査の取得候補。製品Build・実効性は別途確認
B10	BMC	BMC Helix Operations Management service	Subscriber Information	Service (https://docs.helixops.ai/bin/Helix-Common-Services/Other/BMC-Helix-Subscriber-Information/helixsubscriber/BMC-Helix-services/BMC-Helix-Operations-Management-service/)	Data retention	契約・サービス別条件。実Tenantの保持期間を推定しない
W01	AWS	Using the Lambda context object	Python Lambda	Context (https://docs.aws.amazon.com/lambda/latest/dg/python-context.html)	Properties／Methods	標準ContextにHelix Authorityなし
W02	AWS	Configuring an Amazon SQS queue to trigger Lambda functions	Lambda／SQS	SQS configuration (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)	Visibility timeout	6倍＋Batch Window推奨
W03	AWS	Handling errors for an SQS event source	Lambda／SQS	Partial failure (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)	ReportBatchItemFailures	Partial Failureと再配信
W04	AWS	GetItem	DynamoDB	GetItem (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_GetItem.html)	ConsistentRead	強整合読取
W05	AWS	PutItem	DynamoDB	PutItem (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PutItem.html)	ConditionExpression	条件付き全Item置換
W06	AWS	DynamoDB TTL／Error handling	DynamoDB	TTL (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)、Errors (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Programming.Errors.html)	Expiration、Ambiguous write	非TTL Itemと書込み結果不明の区別
W07	AWS	GetSecretValue	Secrets Manager	GetSecretValue (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)	VersionStage、VersionId、Response	AWSCURRENT、ARN、VersionStagesの比較
W08	AWS	Amazon CloudWatch alarm events and EventBridge	CloudWatch	イベント例 (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html)	Composite Alarm State Change	+0000、EnvelopeとStateの精度差
W09	AWS	PutCompositeAlarm	CloudWatch	PutCompositeAlarm (https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_PutCompositeAlarm.html)	Initial state	作成時INSUFFICIENT_DATA
W10	AWS	CompositeAlarm	CloudWatch	CompositeAlarm (https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_CompositeAlarm.html)	StateTransitionedTimestamp	Transitionと更新時刻の区別
W11	AWS	DescribeAlarms／DescribeAlarmHistory	CloudWatch	Alarms (https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DescribeAlarms.html)、History (https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DescribeAlarmHistory.html)	Composite selection、Pagination	独立した属性・履歴取得候補
W12	AWS	Using Amazon CloudWatch alarms	CloudWatch	Alarm history (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html)	Alarm history	履歴保持期間の制約
W13	AWS	Amazon SQS standard queues	SQS	Standard queues (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html)	Delivery、Ordering	重複・順序逆転を考慮
W14	AWS	Botocore Config reference	Botocore	Config (https://docs.aws.amazon.com/botocore/latest/reference/config.html)	Timeout、Retries	個別Timeout、総試行回数を設定可能。実導入版は未証明
P01	Python	Built-in Types／JSON	3.13	Types (https://docs.python.org/3.13/library/stdtypes.html)、JSON (https://docs.python.org/3.13/library/json.html)	Boolean、Numeric、Decoding	booleanとintの関係、型厳密比較の必要性
P02	Python	datetime／re	3.13	datetime (https://docs.python.org/3.13/library/datetime.html)、re (https://docs.python.org/3.13/library/re.html)	ISO parsing、Digit matching	許容文法と実日時の二段階確認
P03	Python	urllib.request	3.13	urllib (https://docs.python.org/3.13/library/urllib.request.html)	Timeout、Proxy、Redirect	個々のブロッキング処理と全体Deadlineの区別
13. Source Evidence Register

Repository：takayuki-ishida-engineer/aws-terraform-portfolio。

以下の`C`は全行共通の固定Commit 53b654884e472e1f8029566f771d23cb9a6ff5fb を表す。Blobは各Fileの取得値。
Evidence ID	File Path	Symbol	Line Range	Commit／Blob	確認結果
F1	ops/lambdas/event_forwarder/forwarder.py	load_config, _check_bmc_response, deliver, _strict_json	56–91,193–201,237–262,287–315,333–363	C／`74e3a6cd2c6553764a482395d69ca99fb379dfcd`	POST応答の型比較不足、旧経路拒否、Strict JSON
F2	同上	_utc, _helix_route, _normalize_helix_record	366–422	C／同Blob	Scope、Route、時刻、3状態、Queue・Alarm照合
F3	同上	_budget, _event_id, _get_vendor_secret, _helix_request, _helix_readback	425–494	C／同Blob	4 API、認証、Secret、Generation検索、応答比較
F4	同上	_get_lifecycle, _put_lifecycle	497–541	C／同Blob	14 Field、Strong Read、CAS、上限、非TTL
F5	同上	_helix_transition, _reconcile	544–606	C／同Blob	Generation、Claim、ACCEPTED、PATCH、最終調停
F6	同上	handler	642–698	C／同Blob	Context依存、Authority Guard、Partial Failure
M1	infra/modules/event_integration_adapter/main.tf	aws_sqs_queue.events, DynamoDB、module.forwarder、IAM、Mapping	30–91,119–150,174–221,226–300	C／`4704e7cec8c9a1617d44fe8fba67f743207c2510`	185秒、Table、Lambda環境、Secret IAM、Disabled Mapping
M2	infra/modules/event_integration_adapter/variables.tf	destination, helix_route等	35–94,157–165,190–223	C／`8b510ba669f45f7f576eabf70622d8789b4aac03`	入力Metadata、制約、Null Guard
O1	infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf	Helix forward／dispatch rules	348–406	C／`77bf68ef084fea52bc4e811545128af2f8110164`	両Ruleの3状態、Disabled、Transport
O2	infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf	Adapter typed inputs／module	8–66,79–87	C／`4a9241e6d8e2c590a5acc846951e0eea8f6d46aa`	Adapterへの供給、M2a非活性境界
O3	infra/services/dev/ca-central-1/observability/technology-selection-input.tf	Selection fields	56–78,153–161	C／`d57f1ca27f9a14773b4cca05eb15e0aa9265d50a`	選択情報とOwnershipの境界
L1	infra/modules/lambda_workload/main.tf	Lambda resource	1–51	C／`fd2b891335dba3cf43935046056c4efc6c5da9c6`	Handler・ZIP・環境変数、Authority供給未確認
L2	infra/modules/lambda_workload/policies.tf	Secret read／Decrypt	28–58	C／`8ab1df5ee0858f49fcf34a83cad4df8c7d8b91e7`	Mutation Secret側の既存Role Policy
D1	scripts/ci/draft_interface_binding.py	_notification_keys, _helix_egress	1550–1560,2995–3009,3462–3513,3605–3615,3663,3700–3733,3983–3984	C／`48786dbf77ed726cef88a743c07655ed88720d88`	H関連、KMS明示Block、O-23
D2	同上	_notification_source_input、Pattern比較	3818–3865,4070–4099	C／同Blob	E139、185秒、権限・Secret・Mapping、3状態比較
D3	同上	instant, bind_handoff_bundle, bind_security_runtime, _helix_route_binding	42–43,4477–4638,5102–5151,5393–5514	C／同Blob	Offline比較、Baseline、Ownership、Activation禁止、取得不足
Q1	cicd/promotion/selection_contract.py	Security comparison caller	693付近	C／`1a1a8a9204a18bfd679e033daf893b87057776cb`	Security比較のCaller。Helix Runtime供給ではない
Q2	scripts/local-workflow/handoff.py	_VENDOR_ACTIONS関連	846–859,904–914	C／`37a959abf2c87f428c6984d93c39a9c4bb6a0d3a`	既存Operation一覧とHelix Runtimeの境界
G1	AGENTS.md	Repository rules	1–55,121–135	C／`f5fda22fc8c78bddb453b86b1359dde360608e56`	既存統制。最新の指定方針・今回のRead-only命令を優先
G2	infra/catalog/ownership.json	CI-INT、PR-O／O4	14–35,3909–3921	C／`6699e321f6fa61de519726fad7dc782f547cbba2`	Candidate Exclusive Writer。変更権限そのものではない
前回確定仕様書の主要参照位置：9–19、46–60、95–101、140–167、303–307、787–791、805–810、819、896–900、1327–1343、2146–2189、2297–2321行。

14. Unresolved Issues and Blockers
Blocker ID	対象・未解決理由	実施済み調査・Evidence	解消に必要な最小条件／Owner	影響範囲・独立先行
BL04-01	実Tenant Version・API契約	B01～B04、B09、F1～F5	同一Tenantの版別API／Schema／Key適用証明。BMC Tenant Owner	I04-B。S04-01～03先行可能
BL04-02	Runtime Authority供給元なし	W01、F6、M1、L1、D3	認証済みIssuer→Verifier→実Callerの供給・失効契約。Q3／Authority Owner	Runtime全体。6件の局所比較は独立
BL04-03	Reader独立性・Visibility未証明	B01、B04～B10、F3、L2	完全なCoverageと読取専用権限の独立証明。Tenant Security Owner	OPEN／CLOSE／Baseline。S04-02、03、05先行
BL04-04	Baseline・旧Incidentの完全性不足	W09～W12、D3、F5	実predecessor、Alarm世代、完全なInventoryと独立Review。Observability／Tenant Owner	初回・再OPEN。S04-05、06先行
BL04-05	外部競合・曖昧Claimの調停不能	F4、F5、B01、W04～W06	Exclusive Writer、元実行主体の送信不能、実Dispatchとの結合。Execution／Tenant Owner	CLAIMED調停。S04-04先行
BL04-06	AWS時刻契約不整合	W08、F2、前回R6	OD04-01と実イベント形状Evidence。メインAstra／Owner	I04-A/BのIngress。S04-06は独立
BL04-07	IAM/KMS／O-23未成立	D1～D3、M1、L2	SA03経由の全対象実効権限・Grant・Network証明。Security Owner	I03-C/D→I04-B。局所比較を妨げない
BL04-08	全体時間予算未確定	W02、W14、P03、F3、M1	数値化したDeadline契約と実遅延・失敗観測。Runtime Owner	Runtime liveness。Queue 185秒は再実装不要
BL04-09	実作業環境・変更権限未確認	G1、G2、固定各Blob	C01／02／03／06の対象別合格、次回の正式変更許可。該当Writer Owner	実装・実接続。今回のRead-only判断には影響なし
15. Self-Review and Verification Results
確認事項	結果
T04-01 API全項目	POST、PATCH、ID、Mutation API Key、LOGIN、msearch、Visibility、Schemaを確認
T04-02 Authority全項目	標準Context、Handler、Terraform、Offline Binder、Supply・Identity・Generation・失効・Approvalを区別
T04-03 State Transition	3状態、6 Disposition、PK/SK、CAS、Watermark、Baseline、Claimを確認
T04-04 Reconciliation	指定された全異常ケースとCAS失敗・停止確認をMatrix化
公式資料との整合性	版別資料、AWS公式例、権限表、Authentication、Event Policyを相互照合
固定Sourceとの整合性	主対象3ファイルと関連Producer／Consumer／Callerを固定Commitで照合
Versionの整合性	26.2／Portal 26.4を候補として扱い、実Tenantへの適用は未認定
方針との整合性	最新指定方針、前回仕様の優先関係、閉じた変更権限を維持
Security制約	自己発行、Guard緩和、権限拡大、再送、Secret露出、新規Authorityを提案契約に含めていない
既実装項目	PATCH、185秒、DEV保護、3状態・既存CAS等の不要な再実装を除外
Historical Finding	B11B-V05に直接影響。関連I03-C/DはSA03依存。その他のHistorical Findingを再判定していない
未確認事項	外部契約、Owner判断、実環境、Runtime Evidenceを明示
追加公開・固定Source調査	それだけで解消できる担当範囲内の残課題は特定していない
禁止事項	Source実行、変更、テスト、実環境API、Credential取得、実Handoff、承認消費、Guard変更等を実施していない
16. Errors and Deviations

Errors
- 一部の推定Repository Pathは取得時に404となった。実際の既存Pathを確認して関連Sourceを取得した。存在を確認できなかったPathを根拠には使用していない。
- BMC公開資料の旧リンク・異なるURL構成の一部は直接取得できず、取得可能な公式製品資料の現行URLで照合した。
- 公式イベントAPI本文内で`core.events.ingest`の文字列を確認できなかったため、別の公式Roles and permissions資料で権限定義を確認した。
Unavailable Sources／Unverified Information

実TenantのRelease、Build、Schema、Credential、Policy、Visibility、外部排他、Runtime Authority、実Artifact、Deployment、実際の処理時間、実環境のMode・Checkoutは未取得。

実Tenant依存のものは、未確認という理由だけで一括UNVERIFIEDとせず、必要な証明主体と取得条件に応じてEXTERNAL_CONTRACT_REQUIRED、ENVIRONMENT_CHECK_REQUIRED、RUNTIME_EVIDENCE_REQUIREDへ分類した。

Deviations from Instructions

該当なし。

Limitations

静的なSource・仕様・公式文書の比較である。実際のArtifact内で標準Handler以外の機構が存在しないことを、実Artifact検査によって証明したものではない。公式資料で条件付きMutation等を確認できなかったことは、製品の非対応を断定するものではない。

17. Final Research Status

§3の独立した35調査項目のみを集計する。
Classification	Count
ALREADY_SATISFIED	12
SOURCE_READY	6
OWNER_DECISION_REQUIRED	1
EXTERNAL_CONTRACT_REQUIRED	6
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	0
Total	35
追加の公開情報および指定固定Sourceの調査だけで解消できる担当範囲の課題は、今回の確認範囲では残っていない。

Source側の独立した6件は次回の正式な変更権限の下で実装候補にできる。Runtime Authorityの実供給、実Tenantの適合性、独立したBaseline・Reader・排他・調停、実際の時間予算は未成立である。

X02について、Runtime有効化、I04-BのEnd-to-End完了、B11B-V05の最終解消、Batch 11B全体の完了を認定する根拠はない。
SA05 — T05｜X05・X06・X07 Native Integration 調査報告

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-01
Task ID	T05
Subagent ID	SA05
Assigned Scope	X05 Splunk、X06 Sumo Logic、X07 Datadog Native Integration／R01・R02・R03
Execution Status	READ_ONLY_RESEARCH_COMPLETED_WITH_EXTERNAL_DEPENDENCIES
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Branch	claude/preimpl-option-c-20261211
固定Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
固定ソース取得状況	指定CommitのTreeおよび関連Blob取得済み。可変HEADによる代替なし
調査日	2026-12-15 Toronto／2026-12-16 UTC
適用方針	MASTER POLICY v19.1、Phase 02、DEV、ca-central-1、26 roots、6 KMS Domain、M2a、Q3、Kustomize=false
参照資料	統合指示文v1.2全文、前回確定仕様書 Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md、MASTER POLICY v19.1、固定ソース、各社公式製品資料・API Reference・Provider Source
取得できなかった資料	実TenantのEdition・契約・Version、非公開のNative Connector API契約、実環境の独立認証済みEvidence、承認済みNative Mapping Baseline、実際のCodex Checkout
実施していない作業	ソース変更、ファイル作成、実行、テスト、Terraform操作、実AWS／SaaS接続、Credential取得、Activation、Commit、Push
前回確定仕様書は参照資料として取得した。指定されたSHA-256について、原本バイト列からの独立再計算は実施していない。前回の変更権限は適用していない。

2. Executive Summary

総括

3社とも、Native Security Lake連携全体を完成済みとは判定できない。 一方で、前回の未確定事項のうち、AWS APIの証明可能範囲、Vendor側の製品構成、Providerの処理、既存ソースの未接続箇所、外部契約に依存しない局所的変更は分離できた。
Work Unit	調査後の状態	主な残課題
R01／X05	BLOCKED_EXTERNAL_CONTRACT	Splunk FAの完全な自動化契約、ES Native Detection契約、LAKEFORMATION側Producer、独立Readback
R02／X06	BLOCKED_EXTERNAL_CONTRACT	Dedicated Sourceの正式JSON、Endpointの秘密管理、CloudTrail Management用CSE Mapping、Native Writer
R03／X07	PARTIAL_COHERENT	Native Dataset・Field Mapping、Rule Producer、SubscriberとManaged Ruleの関連付け、実際のCredential使用証明
前回Codex報告からの主な差異
1. Splunk：10.7のFederated Analyticsは、Scheduled Detection用のローカルIngestionと、リモート検索用Federated Searchを分ける。既存Subscriber実装は前者のAWS側の一部にしか対応していない。既存の汎用Security Indexの保持期間もData Lake Indexの保持契約と異なる。
2. Sumo Logic：専用Sourceの作成順序だけでなく、公式Providerの汎用C2C実装が設定JSONをログ出力する箇所と、Read処理の限界を確認した。Native Sourceの秘密Endpointをこの経路に流すことは認められない。
3. Datadog Notification：Cloud Control GetResourceでもHTTPS設定を完全に再取得できない根拠を確認した。公式CloudFormation Resource SchemaのHTTPS設定5項目はwrite-onlyである。_compare_notification_routeは固定ソース上で定義されているが、実際のNotification作成経路には接続されていない。
4. Datadog SIEM：Batch 11B-3で enabled = optional(bool,true) と enabled = each.value.enabled は実装済み。旧仕様書の「常時true」は現Commitには当てはまらない。ただし上流のRule再構築は enabled を投影せず、Native Rule Producerもないため、全経路でのdisabled保証は成立しない。
5. 独立変更：Datadog用のManagement Source必須化、Subscriber RoleとInvocation Roleの同一ARN拒否、既存Route Comparatorの型・ページ・Secret Stage検証強化は外部Vendor契約と分離可能。
3. Investigation Coverage

以下のIDを本報告のFinding IDおよび集計単位とする。
ID	調査項目	調査結果	判定	Evidence ID
F01	共通Selection・M2a	Scope、選択、未認証時の閉鎖を確認	ALREADY_SATISFIED	S01–03
F02	共通AWS Subscriber	Splunk向けS3・SQSの既存候補あり	ALREADY_SATISFIED	S04–06
F03	Splunk HEC・Legacy分離	Logs専用、既存Detection無効	ALREADY_SATISFIED	S02,S07
F04	Splunk Version・Edition・Licenseの選定	10.7＋ES 8.5を候補化。実採用契約未決定	OWNER_DECISION_REQUIRED	P01–05
F05	Splunk FA Ingestion契約	WizardとAWS入力は確定。完全な自動化契約不足	EXTERNAL_CONTRACT_REQUIRED	P01–03,P06
F06	Splunk Federated Search契約	別LAKEFORMATION SubscriberとRAM／Glueが必要	EXTERNAL_CONTRACT_REQUIRED	S04–06,P02
F07	Splunk ES Mapping・Detection	ESイベントベース検出とFindingの正式設定契約不足	EXTERNAL_CONTRACT_REQUIRED	P04–06,S07
F08	Splunk Writer・Ownership	Ingestion／Query／ESの既存管理主体・競合処理が未割当	OWNER_DECISION_REQUIRED	S03–07
F09	Splunk実効連携	具体的Provider・Indexes・Subscriber・ES状態の実測必要	RUNTIME_EVIDENCE_REQUIRED	P01–05
F10	Sumo Hosted Collector・Partition	既存Producerあり	ALREADY_SATISFIED	S08
F11	Sumo CSE Rule Leaf・Output	DisabledのNative ResourceとID出力あり	ALREADY_SATISFIED	S02,S08
F12	Sumo Native／Polling分離	Caller分離・Polling禁止・E112閉鎖確認	ALREADY_SATISFIED	S01,S02,S09,S10
F13	Sumo Dedicated Source JSON	UI要件確定、正式Create／Read JSON不足	EXTERNAL_CONTRACT_REQUIRED	U01–03
F14	Sumo Endpoint管理	Secret Endpoint取得・非永続化・再照合契約不足	EXTERNAL_CONTRACT_REQUIRED	U01–03,A01
F15	Sumo Parser・CSE Mapping	OCSF候補あり、CloudTrail Managementの正規化契約不足	EXTERNAL_CONTRACT_REQUIRED	U04–06
F16	Sumo Native Writer	Source／Subscriber／Notificationの単一管理主体割当が必要	OWNER_DECISION_REQUIRED	S03,S08–10
F17	Sumo実効Source・CSE	Source、Parser、Mapping、Rule状態の実測必要	RUNTIME_EVIDENCE_REQUIRED	U01,U04–07
F18	DD S3アクセス構成	Integration Role、限定Prefix・KMS構成候補あり	ALREADY_SATISFIED	S11,S12
F19	DD Stage分離・Guard	Subscriber／Notification分離、通常入口閉鎖	ALREADY_SATISFIED	S14,S15
F20	DD Management Source	Python側だけManagement必須条件が不足	SOURCE_READY	S11,S14,S15,A01,A07
F21	DD Role明示分離	Subscriber Role＝Invocation Roleの直接拒否が不足	SOURCE_READY	S14,A01,A02,D01
F22	DD Route Comparator	型、ページ、Secret Stage比較の局所強化可能	SOURCE_READY	S14,A02–05
F23	DD Subscriber→Managed Rule	標準GetSubscriberだけでは直接関連を証明不能	EXTERNAL_CONTRACT_REQUIRED	A01–06,S14
F24	DD Credential Version→実使用	Metadataだけでは実使用を証明不能	EXTERNAL_CONTRACT_REQUIRED	A03–06,S14
F25	DD Notification Reader接続	ComparatorのCaller・独立取得主体・完了通知契約不足	EXTERNAL_CONTRACT_REQUIRED	S10,S14,S15
F26	DD Legacy Rule除外	Lake選択時のRaw Rule除外済み	ALREADY_SATISFIED	S11
F27	DD Rule Leaf Enabled	optional(bool,true)＋each.value.enabled実装済み	ALREADY_SATISFIED	S13,D02–04
F28	DD Native Mapping・Grouping	実Inbound Dataset、正規化、Grouping不明	EXTERNAL_CONTRACT_REQUIRED	D01,D05–07,A07
F29	DD Native Producer・型変換	Native契約不足、現Projectionはenabledを保持しない	EXTERNAL_CONTRACT_REQUIRED	S11,S13,D02–04
F30	DD Writer割当	Subscriber＋NotificationのO-13／O-21管理主体未確定	OWNER_DECISION_REQUIRED	S15
F31	DD Role・Object・Notification実効性	実際のRole、Object、Connection、送達証明が必要	RUNTIME_EVIDENCE_REQUIRED	A01–07,D01
F32	DD Native Rule実効性	実データ、Index、Rule、明示falseの独立GET必要	RUNTIME_EVIDENCE_REQUIRED	D02,D05–07
F33	C01	実装時Checkout・統制の確認	ENVIRONMENT_CHECK_REQUIRED	S01–15
F34	C02	実装時Path・Blob・Ownerの照合	ENVIRONMENT_CHECK_REQUIRED	S01–15
F35	C03	独立Reader・Authority・Runnerの実配線	ENVIRONMENT_CHECK_REQUIRED	S10,S14,S15
F36	C06	承認済みSchema、Baseline、実Provider Lock確認	ENVIRONMENT_CHECK_REQUIRED	S03,S11–15
F37	共通AWS Management正規化	AWS公式例だけでは受信者・全管理イベントの一意な表現を確定不能	EXTERNAL_CONTRACT_REQUIRED	A07,U04,D05
F38	共通実データMapping照合	正例・近接負例・欠損・複数値の観測必要	RUNTIME_EVIDENCE_REQUIRED	A07,P04,U04,D05
F39	3社Version／契約の実配備	採用版・権利・機能の実際の組合せ確認	RUNTIME_EVIDENCE_REQUIRED	P01–06,U01–07,D01–07
4. Detailed Findings

4.1 F01–F03：共通Selectionと既存Subscriber

関連：X05–X07、R01–R03、I08、B11B-V01／V03／V04。

technology_selection → technology_selection_binding → external-services/technology-selection-input.tf → 各Vendor Moduleの経路を確認した。
- 選択はVendor全体ではなく、Logs／APM／SIEM等の機能単位。
- effective_selection_candidate.status は BLOCKED、activation_permitted=false。
- DatadogはSIEM選択と security_lake != null の一致、APMと一般Logsの独立性を要求する。
- SumoはNative選択時にCloudTrail Polling設定やPolling Principalを認めない。
- SplunkはLogsとSecurity Indexの選択を別に保持する。
これらは選択・閉鎖条件として成立しているが、Native連携成功を証明しない。

AWS側では security-baseline → stacks/security → security_lake → security_lake_subscriber を追跡した。

既存Subscriber Moduleは、Splunk Enterprise SecurityとElastic Securityに対するS3アクセス、AWS Source Version 2.0、SQS Notification、prevent_destroy を持つ。Subscriber Candidate OutputにはSubscriber、Role、Bucket、SQSの識別情報がある。

ただし以下は未実装。
- Splunk FA用の別LAKEFORMATION Subscriber。
- Sumo Dedicated Source用Subscriber／HTTPS Notification。
- Datadog Native通知のTerraform側実装。既存外部Writerと重複させてはならない。
- 実在するSubscriberとVendor Providerの独立した相互照合。
- Native SIEMごとのManagement Eventの必須性。共通Subscriber変数は空ではない許可Source集合を要求するが、任意の集合にManagementを必須化していない。
draft_interface_binding.py のE113はElastic用であり、Splunk・Sumo・Datadogの成功Evidenceに転用できない。既存のSQS・同一Account依存の比較をクロスアカウントのVendor固有経路にそのまま使うこともできない。

判定：F01–03は限定的にALREADY_SATISFIED。Native連携本体は後述。

4.2 F04–F09：X05 Splunk Native Integration

関連：R01、U11、B11B-V01。
A. 製品・Edition・License
確認した正式資料はSplunk Cloud Platform 10.7 Federated AnalyticsとSplunk Enterprise Security 8.5。

Federated AnalyticsはAWS商用環境の対象となるSplunk Cloud構成、利用可能な機能・ライセンス、展開形態、対象Regionを確認する必要がある。これらを単なるHEC接続権限と同一視しない。
- IngestionはローカルのData Lake Indexを利用する。
- Remote Searchはリモートデータ検索用の利用条件・容量契約を別に持つ。
- ESのDetection authoring、Finding処理等はEditionごとに確認する。
- ES 8.5のEdition比較は候補の適合性確認に使用できるが、実Tenantの権利を証明しない。
- 既存Provider制約 ~> 1.6.4 は実配備版の証明ではない。
Splunk Federated Analytics 10.7 (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/about-federated-analytics)／ES 8.5 Edition Matrix (https://help.splunk.com/en/splunk-enterprise-security-8/release-notes-and-resources/8.5/splunk-enterprise-security-release-notes/splunk-enterprise-security-editions-cloud-capability-matrix)
B. Ingestion
正式な構成順序は次のとおり。
1. Splunk FA Provider定義を開始。
2. Ingestion用Splunk AWS Accountと専用External IDを取得。
3. 同一RegionのSecurity Lakeに専用S3 Subscriberを構成。
4. Splunk指定のSQS Notificationを構成。
5. Subscriber Role ARN、Subscription Endpoint、Source集合を照合。
6. 同じFA ProviderにLocal Data Lake Indexと対象カテゴリ・クラスを関連付ける。
7. Ingestion済みのローカルデータをScheduled Detection対象にする。
10.7のWizardではSubscriberのSource数上限は10。対象DEVは ca-central-1。Splunk側展開Regionと対象Lakeまたは適用可能なRollup Regionの整合が必要であり、本件で別Regionを代用しない。

Data Lake Indexにはカテゴリ・クラス選択と保持条件がある。標準的な保持設定は30日、上限31日の対象契約を確認した。既存 splunk_platform_config の汎用Security Index既定365日は同じものではない。既存Indexの保持期間を31日に書き換えることも解決策ではない。

対象検出には少なくともApplication ActivityおよびIdentity & Access Managementに対応するクラスが必要。未分類データを収容するIndexだけを根拠に6003／3001／3002が全て取得されるとは判断できない。

Ingestion Subscriber (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-data-ingestion)／Data Lake Index (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/set-up-data-ingest-and-retention-rules-for-data-lake-indexes)
C. Federated Search
別のQuery用Subscriberを構成する。
- accessTypes=["LAKEFORMATION"]。
- Search専用External ID。Ingestion用と異なる値。
- SubscriberのResource Share ARNとResource Share Name。名称末尾のExternal IDを含めて比較。
- 同一RegionのGlue Databaseと対象Glue Tables。
- Federated Providerと各Tableに対応するFederated Index。
- AWS AccountペアごとのQuery Subscriber制約。同じQuery Subscriberを別のProviderへ転用しない。
Splunk側がRAM共有受諾とクロスアカウントTable共有を処理する案内であり、新たなRAM受諾Writerを追加しない。共有受諾の時間制約も独立に管理する。

sdselect 等のRemote Search成功はIngestionまたはScheduled ES Detection成功の証明ではない。

Search Subscriber (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-federated-search-access)
D. Automation API・Ownership
10.7の設定手順にはToken認証、admin_all_objects、ProviderとIndexesの同一Session内設定、Indexer Restartを伴う制約がある。Provider名は許可文字と大文字小文字を無視した一意性が必要。

10.7 REST Referenceの data/federated/provider 等にはAWS S3やFederated Index関連の記述がある。しかし、Security Lakeの二つのSubscriber、External ID発行、RAM／Glue、Local Index、FA Providerの一連の作成・取得・再照合・競合処理について、選定予定のEditionで完全な無人API契約を確認できなかった。

公式Splunk Terraform Provider v1.6.4の splunk_federated_providers はSplunk-to-Splunk向けであり、本件のAWS Security Lake FA Providerの代替ではない。

Splunk REST 10.7 (https://help.splunk.com/en/splunk-cloud-platform/leverage-rest-apis/rest-api-reference/10.7/federated-search-endpoints/federated-search-endpoint-descriptions)／Provider v1.6.4 (https://github.com/splunk/terraform-provider-splunk/blob/v1.6.4/docs/resources/federated_providers.md)
E. ES Detection
既存 splunk_saved_searches.detection はRaw CloudTrailに対する検索・通知候補。Root側でも security_detections=false。これをNative ES Detectionと認定しない。

ES 8.5のEvent-based Detectionは、スケジュールされた検索、FindingまたはIntermediate Finding、対応するアクション、エンティティ・メタデータ・有効状態を含む。採用版で以下を確定する必要がある。
- 原データとES正規化後のフィールド対応。
- Recipient、Actor、Operation、Service、Region、Management Eventの確認。
- Detection ID、Owner、App／Namespace、Schedule、検索対象Index。
- Finding生成に必要な正式Actionと設定。
- Disabled状態の正式表現と取得方法。
- 旧版Detectionが別途有効になっていないこと。
新しい版をDisabledで作成しても既存版の有効状態が自動的に解消されるとは推定しない。

ES Event-based Detections 8.5 (https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.5/detections/create-event-based-detections-in-splunk-enterprise-security)

結論：F04・08はOwner判断、F05–07は外部契約、F09は実効証明。R01をSource Completeへ変更する根拠はない。
4.3 F10–F17：X06 Sumo Logic Native Integration

関連：R02、I05-B、U11、B11B-V03。
A. 正式製品と作成順序
正式名称は Amazon Security Lake Source。Hosted Collector上の専用Hosted Sourceである。Cloud SIEMを使用する契約・権利が必要。Credits契約のEnterprise Security／Enterprise Suiteは候補となるが、実TenantのAccount Type・Provisioningは未確認。

公式手順とAWS APIの境界を合わせると、以下の順序になる。
1. 承認済みSumo AWS Principal、External ID、Source集合でS3 Subscriberを作成。
2. GetSubscriber でSubscriber Identity、Source、Bucket、roleArn を独立比較。
3. 承認済みHosted CollectorのID・Tenant・Ownershipを確定。
4. 専用Amazon Security Lake SourceへSubscriber Role ARNを提供。
5. 実際に発行されたEndpointを承認済み秘密管理経路で取得。
6. 同一Subscriberに CreateSubscriberNotification を実行。
7. Source Detail、AWS側Notification、Vendor側連携を別CredentialのReaderで照合。
External IDは小文字のSumo Deploymentと対象組織のSumo Account IDを : で連結する。空白を加えない。AWSのSubscriber Role ARNとIAM Roleの内部Role IDは別物。

説明用の仮Endpointは使用しない。AWS APIではSubscriberとNotificationが別操作なので、先にSubscriberを作り、実Endpoint取得後にNotificationを作成できる。

Amazon Security Lake Source (https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/)／AWS Subscriber作成 (https://docs.aws.amazon.com/security-lake/latest/userguide/create-subscriber-data-access.html)
B. Source JSONとProvider
公式UIで確認できる設定：
項目	確定範囲
Name	Sourceの識別名
Description	任意
Source Category	検索用メタデータ。本件では既存Security Lake Categoryと一致必須
Fields	追加メタデータ。定義済み・有効なFieldだけが保持対象
Role ARN	AWS側Subscriber用Role ARN
Endpoint	Source作成後に発行される秘密情報として扱う
Collector Managementの一般API：
- POST /api/v1/collectors/{collectorId}/sources
- GET /api/v1/collectors/{collectorId}/sources/{sourceId}
一般APIに source Envelopeがあることは確認できる。しかし専用Sourceの正確な sourceType、対応Version、Create時の必須・任意JSON、Read時の応答・秘匿項目、Endpoint再取得、停止状態の保証までは確定しない。

Sumo Logic Terraform Provider v3.5.1の汎用 cloud_to_cloud_source は、Universal と設定JSONを扱う。実装には設定内容をログ出力する箇所があり、Schema VersionやRead処理にも制約がある。これを専用Sourceの正式契約とみなしてはならない。

特に sensitive=true のみではState非永続化やProviderログ非出力を保証できない。秘密EndpointをTerraform経路に渡す設計は採用不可。

Source API (https://www.sumologic.com/help/docs/api/collector-management/source-api/)／Provider v3.5.1 C2C実装 (https://github.com/SumoLogic/terraform-provider-sumologic/blob/v3.5.1/sumologic/resource_sumologic_cloud_to_cloud_source.go)
C. Parser・Mapping・OCSF
公式Amazon Security Lake AppはOCSFデータを取り扱うが、Appの検索・Dashboard契約とCloud SIEM Recordの正規化契約は別。

Cloud SIEM Content Catalogの /Parsers/System/OCSF/OCSF は候補。ただし以下を確認できなければ採用しない。
- 対象Dedicated SourceからCloud SIEMへのForwarding。
- Parser ID・Version・適用優先順位。
- Mapping HintのFormat／Vendor／Product／Event ID。
- 一つのイベントに適用される実際のMapper。
- Recipient Account、Actor、Operation、Service、Region、Class UIDの正規化後のField型と多重度。
- 正常イベントと除外イベントの一致条件。
既存Raw CloudTrail Mapperの accountId ← userIdentity.accountId はActor Accountであり、Recipient Accountではない。Security Hub用OCSF Mapperの cloud.account.uid、activity_name をCloudTrail Managementへ転載することもできない。

公式Content Matrixで対象Parser／Mapper／Rules欄に記載がないことは、正式な非対応宣言とは区別した。

Cloud SIEM Content Catalog (https://github.com/SumoLogic/cloud-siem-content-catalog/tree/a0fe5fe202c60673f26c430f7ec12e63890eb828)／Amazon Security Lake App (https://www.sumologic.com/help/docs/integrations/amazon-aws/amazon-security-lake/)
D. CSE Native Rule
既存 sumologic_config の sumologic_cse_match_rule.this はNative Match Ruleとして適切なLeaf。
- enabled=false
- is_prototype=false
- expression
- name_expression
- description_expression
- summary_expression
- entity_selectors
- severity_mapping.type="constant"
- suppression_window_size
既存変数はSeverity 1–10、正のWindowと上限、Selector等を検証する。

Providerの正式な作成経路は /api/sec/v1/rules/templated、Detailは /api/sec/v1/rules/{id}。Providerの構造には fields 以下の name、nameExpression、descriptionExpression、summaryExpression、enabled、isPrototype、stream、expression、entitySelectors、scoreMapping、tags、suppressionWindowSize が含まれる。

独立Readerは返却された生のDetailで enabled が存在し、JSON booleanのfalseであることを確認する。Goのbool既定値やProvider内部状態だけで確認しない。DisabledとFailedも区別する。

Rootでは module.sumologic_native に cse_match_rules={}、log_monitors={} が渡される。そのため現在は対象RuleのProducerがない。cse_rule_ids はModuleとRootに出力経路があるので再実装不要。

Match Rule (https://www.sumologic.com/help/docs/cse/rules/write-match-rule/)／Rule Status (https://www.sumologic.com/help/docs/cse/rules/rules-status/)／Provider CSE Match Rule (https://github.com/SumoLogic/terraform-provider-sumologic/blob/v3.5.1/sumologic/resource_sumologic_cse_match_rule.go)
E. 補完用Polling Sourceとの分離
cicd/sumologic/configure_source.py は既存のCloudTrail Polling Source用で、Native Amazon Security Lake Sourceとは異なる。

既存統制を維持する。
- paused=true。
- 更新・Unpause禁止。
- 承認済みCollector、現在所有しているSource、または新規返却された単一の新鮮なIDに限定した独立Detail照合。
- E112で重複しないSource／Object／Event範囲を証明。
- Native Source作成成功をPolling有効化の根拠にしない。
結論：F10–12の既存構造は保持。F13–15が未解消のためR02全体のSource実装は確定できない。
4.4 F18–F25・F30–31：X07 Datadog Notification

関連：R03、I05-B、B11B-V04。
A. 三つのRole
Role	実際の機能	比較対象
Datadog Integration Role	Datadogによる対象S3 Object読取・必要なKMS利用	AWS Account、Role ARN、Trust、External ID、Prefix、CMK
Security Lake Subscriber Role	Security LakeのSubscriberに関連するRole	GetSubscriber.roleArn、Subscriber ARN、Owner
EventBridge API Destination Invocation Role	EventBridgeからAPI Destinationを呼び出すRole	targetRoleArn、Target.RoleArn、Trust、Invoke対象
Datadog公式のSecurity Lake導入手順では、S3データアクセスに既存Datadog AWS Integration Roleを使用する。Subscriber Roleを実際の読取主体とみなさない。

既存 datadog_integration/main.tf のPrefixは候補であり、実際のObject位置を証明しない。Source Enumから生成した候補が実在するObject、対象Account、Region、Version、必要なSource全体と一致することを別途証明する。公式例の広いS3許可へ変更しない。

Datadog Amazon Security Lake (https://docs.datadoghq.com/integrations/amazon-security-lake/?lang_pref=en)
B. 公式APIごとの証明可能範囲
API	証明できる内容	単独では証明できない内容
GetSubscriber	Subscriber ID／ARN、Identity、Role、Access Type、Source、Bucket、状態、Endpoint等	Managed Rule ARN、Connection、使用したKey
DescribeRule	Rule ARN、Bus、状態、ManagedBy、EventPattern	対象Subscriberとの法的・実効的な一対一関連
ListTargetsByRule	対象RuleのTarget ID、ARN、Role、入力設定等	呼出成功、Credentialの実使用
ListRuleNamesByTarget	Target ARNに対する逆引き候補	所有者・Subscriberとの関連の確定
DescribeApiDestination	ARN、Endpoint、HTTP Method、State、ConnectionArn	Keyの実値・Version使用
DescribeConnection	Connection ARN、State、AuthorizationType、ApiKeyName、SecretArn等	API Keyの値、Publisher Secretとの等価性
DescribeSecret	ARN、VersionIdsToStages、削除・変更情報等	実際の値、使用されたVersion、値の存在の完全証明
ListSecretVersionIds	値を持つVersion一覧の確認補助	EventBridgeが選択・使用したVersion
Cloud Control GetResource	対象Resource TypeのRead可能なProperties	Write-only HTTPS設定の完全再取得
Security Lake CreateSubscriberNotification	作成操作と応答Endpoint	送達、管理Ruleの完全な関連、実Credential使用
AWS Security Lake API一覧に、すべてのNotification設定を読める独立した GetSubscriberNotification は確認できない。

AWS Security Lake API (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_Operations.html)／EventBridge ListTargetsByRule (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListTargetsByRule.html)／DescribeConnection (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeConnection.html)
C. Cloud Controlの限界
AWS::SecurityLake::SubscriberNotification のCloudFormation Resource Schemaを確認した。
- Primary Identifier：SubscriberArn。
- Read-only：SubscriberEndpoint。
- HTTPS設定のEndpoint、AuthorizationApiKeyName、AuthorizationApiKeyValue、HttpMethod、TargetRoleArnはwrite-only。
- Read Handlerの許可操作はGetSubscriber。
したがってCloud Control GetResource を追加しても、上記のHTTPS構成全体を独立して再取得する設計は成立しない。

AWS Provider v6.72.0のNotification Read実装でもHTTPS側のRefreshはGetSubscriberで取得できるEndpointに依存する。Terraform Stateに残った設定値は独立した実効状態の証明ではない。

CloudFormation Resource Schema (https://github.com/hashicorp/terraform-provider-awscc/blob/4578184e851a5ef543e22a8f62d67b8bcff92000/internal/service/cloudformation/schemas/AWS_SecurityLake_SubscriberNotification.json#L94-L109)／AWS Resource Schema仕様 (https://docs.aws.amazon.com/cloudformation-cli/latest/userguide/resource-type-schema.html)／AWS Provider v6.72.0 (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/securitylake/subscriber_notification.go#L424-L472)
D. _compare_notification_route の実際の接続
固定ソースの処理は以下のとおり。
- ACTIVATION_ALLOWED=False。
- trusted_context と通常CLIからの作成入口は閉鎖。
- create_subscriber は独立StageでSubscriber作成後、GetSubscriber、Tag比較、context.host.after_readback(...) を呼ぶ。
- create_notification は別StageでOwned Subscriber、READY、Endpoint不存在、Fresh Absence、PassRole等を確認。
- read_key は承認されたSource SecretについてAWSCURRENTと承認Versionを比較する構造。
- create_notification は固定Siteに対してPOST、DD-API-KEY、targetRoleArn を設定。
- 応答の subscriberEndpoint 一致後に NOTIFICATION_CREATED_UNVERIFIED を返す。
- Notification経路では、_compare_notification_route もStage 1と同等の after_readback も呼ばれない。
- 異常・曖昧なWrite結果はUNKNOWN_RESULT。自動再送は不可。
_compare_notification_route はRule、Target、API Destination、Connection、Secret Metadataを比較する純粋関数だが、取得主体・Subscriberとの関連・Secret使用証明を持たず、確認対象の固定ソース内でこのHelperへ到達する実運用Callerを確認できなかった。

Helper自身が成功時にも NOTIFICATION_CREATED_UNVERIFIED を返すのは正しい。これをVERIFIEDに変更しない。
E. 必要な完全関連付け
独立Readerが将来取得すべき範囲：
1. 承認済みSubscriber ARN、ID、Generation、Scope、S3 Source、Role、Endpoint。
2. 対応するManaged Rule ARNへの独立した関連証明。名前パターンの類似やEndpoint一致では不可。
3. 正確なBus、Rule ARN、認定されたManagedBy、EventPattern、State。
4. 同じBus／Ruleを使用した全ページの ListTargetsByRule。NextToken連鎖、重複なし、正確なTarget数、ID、ARN、Role。
5. TargetへのInput、InputPath、InputTransformer、HTTP Parameters等の上書き有無。
6. API Destinationの完全ARN、ACTIVE、Site固定Endpoint、POST、Connection ARN。
7. Connectionの完全ARN、既存の認可状態要件、API_KEY、DD-API-KEY、Connection側Invocation HTTP Parameters。
8. Connection-managed SecretとPublisher側Source Secretの異なるARN。
9. Publisher側の承認Version、書込Generation、Connection側Credentialの生成・変更・失効証明。
10. 実際の配信と使用Credentialの対応を示す独立した非機密Evidence。
ConnectionとTargetのHTTP Parametersには実効的な上書き関係がある。指定Endpointが一致してもRequestの認証・Header・入力変換まで同一とは限らない。DLQ、Retry、送達失敗も別に確認する。

DescribeSecret のAWSCURRENT一致だけでは使用Versionを証明できない。Source SecretとEventBridge管理SecretのVersion IDが等しいことを要求する方法も誤り。両者は別のSecretである。

必要なのは、承認済みSource Versionから対象Connection Credentialへ引き渡されたこと、回転・変更が介在していないこと、実際に使用されたCredentialを識別できることの独立した証明である。秘密値取得や単純なHTTP成功で補わない。

上記の直接関連と実使用証明が欠ける間は、既存状態を維持する。

NOTIFICATION_CREATED_UNVERIFIED
4.5 F26–F29・F32：X07 Datadog Native SIEM Rule

関連：R03-F01／F02／F03、B11B-V04。
A. Edition・取得データ
Datadog公式契約はLog ManagementとCloud SIEMの両方を要求する。利用Siteは既存Allowlistと実際の提供可能性を照合する。

source:amazon-security-lake は探索用Filterとして確認できるが、以下を保証しない。
- Management Event全体の識別。
- AWS CloudTrail Data Eventの排除。
- 対象Recipient AccountとActorの区別。
- ocsf.* というField Pathの成立。
- Class UID、Service、Operation、Regionの格納型・多重度。
- Cloud SIEMが実際に分析するIndex／Filter。
- Groupingに必要なFieldの存在。
Datadogの一般的なOCSF Pipeline、別製品のSQL Detection Dataset、AWS CloudTrail IntegrationのField、Outbound PipelineをSecurity Lake Inbound Mappingとして扱わない。

Cloud SIEMのStandalone、Flex等の契約や旧来Security Filterによって分析範囲の確認方法が異なる。一般Logs Indexの存在だけでは不十分。

Datadog Security Lake (https://docs.datadoghq.com/integrations/amazon-security-lake/?lang_pref=en)／Cloud SIEM分析対象 (https://docs.datadoghq.com/security/cloud_siem/guide/customize-which-logs-cloud-siem-analyzes/)
B. ProducerからProviderまで
固定ソースの経路：

external-services/main.tf
→ datadog_integration/main.tf
→ local.siem_rules
→ module.config.security_rules
→ datadog_config/variables.tf
→ datadog_security_monitoring_rule.this
→ Datadog Provider。

現在の状況：
- local.siem_rules は var.cloud_siem && var.security_lake == null の場合だけ生成。
- 既存3 RuleはRaw CloudTrail専用。
- Lake選択時にはこの3 Ruleを生成しない。これは保持すべき正しい除外。
- module.config.security_rules では各Ruleを name、query、message、status、group_by_fields、tags に再構築する。
- この再構築に enabled がない。
- さらにRaw向け @account、userIdentity.arn、source:cloudtrail が付加される。
したがって、単に local.siem_rules にNative Ruleと enabled=false を追加すると、属性が中間で消失し、Native QueryにもLegacy条件が混入する。
C. enabled=false の保証条件
現Leafの enabled = optional(bool,true) はLegacy互換性を保持するための実装。TerraformはNon-null Optional Defaultを持つ属性について、属性省略だけでなく明示的nullにも既定値を適用する。
上流値・経路	結果
enabled=false が属性として保持される	false
属性省略	true
enabled=null	true
属性を持たないobject型へ変換後に再投入	trueになる可能性
for 式の再構築で属性省略	true
文字列・型変換可能な外部値	意図した厳密なboolean入力の証明にならない
Unknown値	実行前の明示false保証にならない
将来のNative経路では次を全て満たす。
1. Native選択・Version・Mappingの承認済み識別子を使用。
2. Native Rule Producerが enabled=false をbooleanリテラルとして生成。
3. すべての中間object型と再構築に enabled を明示的に含める。
4. Legacy ProjectionとNative Projectionを分け、Raw専用Fieldを追加しない。
5. 選択されたNative Ruleの正確なKey集合と最終値falseを、Resource書込前に検証。
6. Rule名や任意のTagをNative判定の唯一の根拠としない。
7. Provider Readの結果だけでなく、独立したGETのJSONに isEnabled が存在しfalseであることを確認。
8. Legacy経路の既定true、既存Resource Address、通知条件、既存選択を維持。
Terraform Optional Object Attributes (https://developer.hashicorp.com/terraform/language/expressions/type-constraints)／Provider v4.33.0実装 (https://github.com/DataDog/terraform-provider-datadog/blob/v4.33.0/datadog/fwprovider/resource_datadog_security_monitoring_rule.go)
D. Provider v4.33.0とNative Rule
既存Leafは以下を保持する。
- type="log_detection"
- Query名 events
- data_source="logs"
- aggregation="count"
- group_by_fields
- condition="events > 0"
- evaluation_window=300
- keep_alive=3600
- max_signal_duration=86400
Provider v4.33.0はenabled既定trueと明示falseの送信に対応する。独立検証はPOST /api/v2/security_monitoring/rules の応答ではなく、GET /api/v2/security_monitoring/rules/{rule_id} を別権限で実施する設計とする。

単純なbool Getterによるfalseは、JSON上の属性の欠落と同一視できる場合があるので生の存在確認を要求する。

Grouping対象Fieldが存在しない場合に検出対象が落ちる可能性がある。has_optional_group_by_fields の挙動、実際のFieldのCardinality、欠損時の扱いを承認済みMappingと比較する必要がある。Actor ARN一つを無条件に全イベントへ適用しない。

Create Detection Rule (https://docs.datadoghq.com/api/latest/security-monitoring/create-a-detection-rule/)／Get Rule Details (https://docs.datadoghq.com/api/latest/security-monitoring/get-a-rules-details/)
E. 保持する検出意図
Rule Key	Severity	必須意味条件
root_usage	high	対象管理イベント、Root Actor、Operation存在、ConsoleLoginを除外。対象Class 6003／3001／3002
trail_tamper	critical	Class 6003、CloudTrail Service、StopLogging／DeleteTrail／UpdateTrail
kms_deletion	high	Class 6003、KMS Service、ScheduleKeyDeletion
これは検出意味の契約であり、Vendor固有Field名や完成済みQueryではない。実際のMappingが確定するまで架空のQueryを生成しない。

4.6 F37–F39：3社共通Native Mapping

Security Lakeの対象Source Version 2.0とOCSF 1.1.0をAWS側の参照基準とする。

AWS／OCSFの資料から候補にできる情報：
- metadata.product.name
- metadata.product.vendor_name
- metadata.product.feature.name
- metadata.uid
- class_uid
- cloud.region
- cloud.account.uid
- actor.user.account.uid
- actor.user.type
- actor.user.uid
- api.operation
- api.service.name
ただし候補の存在と、3社がLocal Index・Record・Logsへ同じField名・型・多重度で変換することは別問題。

AWSのCloudTrail原本の recipientAccountId とActorの userIdentity.accountId は異なり得る。公式Mapping例の unmapped.recipientAccountId やProduct Featureの例示値だけでも、すべてのManagement Eventの正規化を保証できない。

Security Lake CloudTrail (https://docs.aws.amazon.com/security-lake/latest/userguide/cloudtrail-event-logs.html)／CloudTrail Record Contents (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html)／OCSF Mapping Examples (https://github.com/ocsf/examples/tree/ce0589ece917e9b9c018b795c8979ffb42072cad/mappings/markdown/AWS/v1.1.0/CloudTrail)

必要な共通Descriptorは、Vendor、Ingestion Mode、Dataset／Index／Stream、Schema Version、Source Owner、対象Event Family、全Field Mapping、正規化根拠、Rule ID、承認済みQuery／Payload Digest、Disabled Guardを含む。入力から任意の実行可能Queryを組み立てる設計にはしない。
5. Confirmed Source Implementation Contracts

以下の3件のみ、外部Vendor契約と切り離して変更内容を確定できた。実装権限の付与ではない。

SR05-01／F20：Datadog SubscriberのManagement Source必須化
- File：cicd/security-lake/configure_datadog_subscriber.py
- Symbol：validate(cfg)、L83–112。
- 現状：source_names は許可された4種の非空・重複なしListであれば通る。Terraform側は CLOUD_TRAIL_MGMT を必須とする。
- 原因：Python側と datadog_integration/variables.tf:153 の入力制約が一致していない。
- 変更：既存の重複確認直後に require("CLOUD_TRAIL_MGMT" in names) を追加。
- Producer：承認済みDatadog Subscriber設定。
- Consumer／Caller：preview、subscriber_request、compare_subscriber、inspect_subscribers、既存Stage。
- Input：必須 source_names: list[str]。許可値は既存の CLOUD_TRAIL_MGMT、VPC_FLOW、ROUTE53、SH_FINDINGS。
- Output：既存のmissing一覧、Preview、Subscriber Requestを変更しない。
- Validation：List、非空、全要素str、既存Allowlist、重複なし、Managementを含む。
- Reject：Management欠落、未知Source、重複、不正型。
- Error Handling：既存 require → Refused。外部操作前に停止。
- Ownership／Writer：既存Datadog専用Subscriber Writer候補内の入力検証のみ。新規Writer、権限、Activationなし。
- 依存：infra/modules/datadog_integration/variables.tf:138–159、既存Example L11–13。
- 同時変更：なし。既存ExampleはManagementを含む。
- 互換性：既存の有効なManagement含有設定は維持。Managementのない設定だけが新たに拒否される。
- 変更禁止：共通Security Lake Subscriber全体への無条件適用、Source集合の拡張、Region変更、既存Stage統合。
- Acceptance：すべての既存Datadog Request生成経路が同じ条件を通り、Management欠落設定ではRequestを生成できない。成功時もActivation不可。
- 根拠：S11、S14、S15、A01、A07、前回U11／H3。
SR05-02／F21：Subscriber RoleとInvocation Roleの一致拒否
- File：cicd/security-lake/configure_datadog_subscriber.py
- Symbol：compare_subscriber(item, cfg)、L161–170。
- 現状：roleArn は対象Account内のIAM Role ARNか確認するが、notification_role_arn と異なることを直接確認していない。
- 変更：現行の role_in_account 確認直後、require(item["roleArn"] != cfg["notification_role_arn"]) を追加。
- Producer：Security LakeのSubscriber応答と承認済み設定。
- Consumer／Caller：inspect_subscribers、create_subscriber の作成応答比較・再取得比較、Notification前の検査。
- Input：必須 item.roleArn: str、完全設定時の cfg.notification_role_arn: str。既存ARN・Scope検査を維持。
- Output：既存Subscriber UUID。
- Reject：同一ARN、不正ARN、未確定Account、既存比較不一致。
- Error Handling：Write前はRefused。書込後の既存UnknownResult境界を保持し、自動再送しない。
- Ownership／Writer：既存Subscriber Stageの比較のみ。
- 依存：subscriber_request、validate、既存Authorityの所有者照合。
- 同時変更：なし。
- 互換性：異なるRoleを割り当てた既存構成に変更なし。
- 変更禁止：新たなIAM Role作成、Trust変更、権限拡張、Integration RoleをSubscriber Roleとして採用すること。
- Acceptance：同一ARNが既存所有確認・作成応答・再取得のどの経路でも承認されない。
- 限界：三つ目のIntegration Roleとの完全比較には独立AuthorityのRole Inventoryが必要。ARN差異だけで実効分離を認定しない。
- 根拠：S14、A01、A02、D01、H3。
SR05-03／F22：既存Notification Comparatorの構造検証
- File：cicd/security-lake/configure_datadog_subscriber.py
- Symbol：_compare_notification_route、L368–399。
- 現状："AWSCURRENT" in stages は文字列が誤投入された場合にも部分一致し得る。Target Pageや個別Targetの型検証も不十分。
- 修正範囲：既存の非秘密入力の構造比較のみ。外部API取得やCaller追加を含めない。
確定変更：
1. target_pages は既存どおり1–128件のList。各Pageをdict、Targets をList、各Targetをdictとして検査。
2. 非最終PageのNextTokenは空白だけでないstr、重複なし。最終Pageでは未指定またはNone。既存の単一Target要求を保持。
3. secret_metadata はdict、ARN はConnectionのSecretArnに完全一致。既存Source Secretとの不一致要求を維持。
4. VersionIdsToStages は非空dict。各Version IDは空白だけでない32–64文字のstr。各Stage集合はstrのListで、重複を認めない。
5. Stageの完全一致で AWSCURRENT を持つVersionが正確に一つであることを確認する。文字列の部分一致、型不正、複数Current、Currentなしを拒否。
6. 不正な構造を成功扱いせず、既存 Refused 境界に収める。
7. 成功時の返却は従来どおり {"status":"NOTIFICATION_CREATED_UNVERIFIED"}。
Producer：将来の独立Metadata Reader。現在は未接続。

Consumer：既存比較関数。実作成Stageからの呼出経路は未成立。

Required Input：既存の cfg、rule、rule_arn、pattern、target_pages、destination、connection、secret_metadata。秘密値不要。

Ownership／Writer：純粋比較。Writerなし。新規サービスなし。

同時変更：なし。CallerやAuthority接続はF25として分離。

互換性：正式な非秘密応答形状と既存非検証状態を維持する。

変更禁止：Credential取得、Stageの緩和、Header／Site変更、Role条件の緩和、Helper単独による受入れ、Page Tokenを持つだけで実際の取得連鎖まで成立したとみなすこと。

Acceptance：不正型、重複Token、空白Token、文字列Stage、複数Current、対象違いを受理しない。正しい入力でも検証済みへ昇格しない。

根拠：S14、A02–05、Appendix G2。

6. Existing Implementation Already Satisfied
ID	既存充足事項	再実装不要の理由
F01	機能単位Selection、M2aの閉鎖	Rootが既に選択整合とActivation禁止を保持
F02	Splunk S3・SQS候補	Subscriber Moduleに既存Resourceあり
F03	Splunk Logs／Security分離	HECとRaw DetectionをNative成功扱いしていない
F10	Sumo Hosted Collector・Partition	sumologic_config がProducer
F11	Sumo Native Rule Leaf・ID出力	Disabled指定と既存Root出力が存在
F12	Sumo Polling切離し	Nativeの入力契約と既存Polling経路が分離
F18	Datadog Integration Roleの限定候補	S3・KMSの既存Reader構成を再利用可能
F19	Datadog独立Stage	別承認、閉鎖、UnknownResult境界を保持
F26	Datadog Legacy Rule除外	Lake選択時にRaw Ruleを生成しない
F27	Datadog Leaf Enabled対応	旧仕様の固定trueは現Commitで解消済み
いずれも対象となる小項目のみの充足であり、Native Integration全体の受入れではない。
7. Owner Decisions Required

OD05-01／F04：Splunk製品構成
- 判断：Cloud Platform 10.7とES 8.5を基準に、実際に採用するEdition、FA Ingestion／Search権利、容量・保持契約を確定する。
- 案A：候補Versionに適合し必要機能を持つTenant契約を固定。利点は公開資料と直接比較可能。欠点は契約・利用容量・運用制約の確認が必要。
- 案B：既存Tenantの別Versionに合わせる。利点は既存環境を利用できる可能性。欠点はAPI、Edition、権限、Detection設定のVersion別再照合が必要。
- 推奨：Aを基準に、既存Tenantが異なる場合のみB。
- Security：管理者権限を事前付与しない。広いWizard権限を自動化Runnerへ継承しない。
- 判断後に解消：採用製品、参照Version。
- 残る課題：正式Automation契約、独立Readback、実配備Evidence。
OD05-02／F08：Splunk Ownership
- 判断：AWS S3／LAKEFORMATION Subscriber、FA Provider、Data Lake Index、ES Contentそれぞれの管理主体と既存Resource競合時の扱い。
- 案A：既存AWS側所有者とVendor側所有者を分離し、各Objectに単一Writerを割り当てる。権限分離に有利だが引渡し契約が必要。
- 案B：承認済みの既存統合管理主体が両側の限定操作を統括。運用が一元化されるが、権限集中とCredential分離のリスクが高い。
- 推奨：A。既存のRoot構成とO-13／O-21に整合。
- 既存Resource：所有不明なら停止。自動Import、Adopt、上書き、削除、RAM受諾Writer追加は行わない。
- 残る課題：FA／ES正式API、Reader、Role・Region・Licenseの実効証明。
OD05-03／F16：Sumo Native Sourceの管理主体
- 案A：Hosted CollectorとCSE Ruleは既存Terraform管理を維持し、秘密Endpointを含むNative Source／Notificationは承認済みの限定操作主体に分離。利点はState漏えい回避。欠点は二つの管理境界の連携が必要。
- 案B：専用Sourceの正式Providerが非永続化・秘匿・独立Detailを保証できる場合に限り既存管理境界へ統合。利点は一元化。現時点では保証資料が不足。
- 推奨：Aの責任分離。新規Writer作成は別承認まで禁止。
- 解消事項：Source、Endpoint、Notification、CSEの責任所在。
- 残る事項：専用Source JSON、正式なEndpoint取扱契約、CSE Mapping、独立Authority。
OD05-04／F30：Datadog SubscriberとNotificationの単一Writer
- 案A：既存 configure_datadog_subscriber.py の二つのStageを同一管理主体の別承認操作として維持。既存Guardと秘密非永続化要件に整合。
- 案B：別の既存承認済み管理主体に一括移管。新旧管理の移行・排他・競合解消・監査が必要。
- 推奨：A。ただし既存候補を実効Writerとして承認する決定は未了。
- 禁止：Terraformと外部Writerの二重管理、既存Subscriberの自動採用、KeyのState保存。
- 解消事項：Writer責任とStage排他。
- 残る事項：Subscriber→Rule関連、Credential使用証明、独立Readback、Actual Role Policy。
8. External Contracts Required
Contract ID	対象	不足する正式契約・最小入力	必要な提供元／解消条件	影響Source・独立先行
EC05-01	F05 Splunk Ingestion	採用版FAのProvider開始、Account／External ID取得、Subscriber関連付け、Index作成・取得のURI、Method、JSON、権限、Restart、競合・再試行条件	Splunk製品管理者／公式採用版API資料で一連のCreate・Readを確認	S04–07。既存S3／SQS候補保持
EC05-02	F06 Splunk Search	Search専用Identity発行、LAKEFORMATION、Share ARN／Name、Glue Table、Provider／IndexのRead契約	Splunk・AWS所有者。二つのSubscriberと一つのFA Providerを独立照合可能にする	S04–07。SQSを転用しない
EC05-03	F07 Splunk ES	採用ES版のDetection作成・取得、Action、Finding、Disabled、Owner、App、データモデルとField Mapping	Splunk ES管理者のVersion固定契約	S07。Legacy停止維持
EC05-04	F13 Sumo Source	専用Source Type、対応Version、Create／Read JSON、Required／Optional、停止保証、ID・Collector・Role・Categoryの応答	Sumo公式製品契約または承認された非機密Schema	S08–10。Collector・CSE Leaf保持
EC05-05	F14 Sumo Endpoint	Endpoint生成・取得・再照合・失効／変更、非永続化、AWS HTTPS設定、Header・Method・Role要件	Sumo・AWS管理者と承認済みCredential Custodian	S08–10。Polling経路の再利用不可
EC05-06	F15 Sumo CSE	Parser ID・Version、Mapping Hint、Forwarding、Mapper、対象Record Schema、EntityとExpression	Sumo Cloud SIEM管理者、承認済みMapping Baseline	S08。既存falseとID出力保持
EC05-07	F23 DD Notification関連	Subscriber ARNから正確なManaged Rule ARNへ対応する独立Authorityの非機密記録、Generation、Bus、ManagedBy、Pattern	AWS側管理主体。命名やEndpointだけに依存しない対応が必要	S14。SR05-01–03先行可
EC05-08	F24 DD Credential使用	Source Secret VersionからConnection Credentialへの引渡し・回転・実使用を識別する独立非機密証明	Credential Custodian、EventBridge／Datadog管理主体。Version Metadataだけでは不足	S14。秘密取得なし
EC05-09	F25 DD Reader	実際の独立取得者、Role、Operation ID、前後の照合、排他、失敗後Claim保持、Resultの消費先	SA01のAuthority契約とAWS Reader管理者	S10,S14,S15。比較処理の強化だけ先行可
EC05-10	F28 DD Mapping	Inbound Dataset、適用Pipeline、Index、Field Path・型・多重度、Grouping、全管理イベント識別	Datadogの対象Site／契約に対応するSchema・Baseline	S11–13。Legacy除外保持
EC05-11	F29 DD Producer	EC05-10に対応する承認済み3 Query、Rule Descriptor、Native識別子、Resource／Output Ownership	Native Rule所有者、正式なVersion固定Mapping	S11–13。Leafの再変更不要
EC05-12	F37 共通Mapping	Recipient、Actor、Operation、Class、Managementの意味対応と近接負例。Vendorごとの変換仕様	AWS原本管理者・各Vendor正規化管理者	各Native Detection。Raw代替不可
外部仕様の不足と、既に公開されている一般APIの不足は異なる。一般APIの存在は確認済みだが、指定構成を安全に実装するためのVendor固有契約または独立Authorityが不足している。
9. Codex Environment Checks Required

C01／F33
- 対象環境：次回実装を行う実際のCheckout。
- 対象：Branch、HEAD、Tree、Parent、Worktree、Remote、適用される指示、変更統制、Workflow Trigger影響。
- 方法：実装前の許可された非機密Git Identity・Status・統制確認。
- 期待：新たに承認された固定基準と一致。今回は 53b654884e472e1f8029566f771d23cb9a6ff5fb を調査基準とした。
- 不合格：不一致、未許可の変更、保護範囲不明。自動修復・Branch移動禁止。
- 影響：R01–R03、I05-B、I08。
- 今回確定済み：当該Commitの対象ソース内容。未確認は実Checkoutの鮮度と統制。
C02／F34
- 対象：§13の対象Path、Blob、Mode、Writer、Root Caller、Terraform Module、既存Operationの実装時点の一致。
- 方法：承認された実装対象のみに限定して現行Treeと権限を照合。
- 期待：対象Blobと用途が一致し、実変更が明示的許可範囲内。
- 不合格：旧64／68 Path上限を現在の変更権限と解釈、Mode変更、保護対象の無断変更、新規Writer。
- 今回確定済み：固定CommitのCallerと実装欠落。これらの再研究は不要。実行時差分だけ確認する。
C03／F35
- 対象：I05-BとNative連携の実際のApproval Reader、Credential取得主体、Launcher、Runner、独立AWS／Vendor Reader、Claim解放・失効・Cleanup。
- 必要な値：実行主体、対象Scope、Operation、Credential用途、認証済み注入箇所、承認と実行の分離、失効照合。
- 期待：Callerから独立Readerと権限境界に実際に到達する。
- 不合格：Callbackの存在だけ、自己申告READY、Writer Credential再利用、取得元不明。
- 今回確定済み：Notification Comparatorへの接続なし。CLI閉鎖あり。未確認は承認された実Host上のAuthority実装。
C04・C05

本担当のNative Integrationに対して独立のWorker ABI／Artifact Qualification作業を追加しない。前回G3ではU10対象であり、実Host・実Artifact確認は今回実施していない。

C06／F36
- 対象：承認済み非機密Schema、Native Mapping、Manifest、Baseline、Provider Lock。
- 確認候補：Terraform ~>1.17.0、AWS ~>6.72.0、Datadog ~>4.33.0、Splunk ~>1.6.4、Sumo Logic ~>3.5.1。
- Security BaselineのAWS Providerは固定版6.72.0の契約を確認。External Servicesでは同一のLockを証明できない。
- 期待：選択された実Version・Provider Release・Edition・Schemaが相互一致し、独立所有者の承認済み記録がある。
- 不合格：Version Constraint、サンプル、現地ツールVersionだけで採用版を認定すること。
- 今回確定済み：各候補Versionの挙動。残る確認は承認済み実採用版との差分。
10. Runtime Evidence Required

以下は取得設計であり、今回実取得していない。

共通条件
- 環境：DEV、aws、承認済みProject／Account、ca-central-1、対象Tenant／Site。
- 発行元：対象AWSサービス、Vendorの正式なDetail API、承認済みCredential管理主体。
- 取得者：Writerとは独立した認証済みReader。
- 取得時点：Write直前の所有・不存在・権限確認、Write後の対象Generation確認、受入れ直前の鮮度・失効再確認。
- 識別子：Operation ID、対象Resource ARN／Vendor ID、Scope、Generation、Request ID、取得時刻、承認ID。
- 真正性：認証済み取得チャネル、完全な応答、対象と取得主体の紐付け。自己申告やDigest単独は不可。
- 有効期限：承認済みAuthorityで定めるEvidence TTLとCredential・Approvalの最短有効期間まで。具体的秒数は未承認のため創作しない。
- 失効：Credential Rotation、Role Policy変更、Resource再作成、Mapping・Version変更、所有権移転、Approval Revocation、期限超過で再利用不可。
- 欠落・矛盾：該当Laneを閉鎖。曖昧な書込後は再送せずClaimを保持。
Evidence	発行元・対象	必要な確認	不合格条件
RE05-01／F09	Security Lake、Splunk FA／ES	S3とLAKEFORMATIONの別ID、External ID、Role、Endpoint、Share、Glue、Provider、Index、Detection ID、Disabled	一方しかない、Region違い、権利不足、旧版有効
RE05-02／F17	Security Lake、Sumo Hosted Source、CSE	Subscriber Role、Collector／Source ID、Category、Endpointの安全な対応証明、Parser／Mapper、Rule IDとDisabled	Polling代替、秘密漏えい、Forwarding不明、Failed、重複イベント
RE05-03／F31	S3、KMS、IAM、Security Lake、EventBridge、Secrets Manager、Datadog	三Role、実Object、CMK、Subscriber→Rule→Target→Destination→Connection、Credential Generation、送達	Endpoint一致だけ、Role混同、証明欠落、Rotation介在
RE05-04／F32	Datadog Logs・Pipeline・Index・Security Monitoring	実際のInbound Field、分析対象、Grouping、Rule ID、JSON isEnabled=false、既存Rule重複なし	Field欠落・誤型、分析対象外、省略・null・true、Raw Rule混入
RE05-05／F38	AWS原本管理者と各Vendor	正例、別Account Actor、別Recipient、別Region、Data Event、ConsoleLogin、欠損Operation、誤Service、複数値の対応	ActorをRecipientと扱う、管理対象外を含む、必要な正例を落とす
RE05-06／F39	各VendorのTenant管理主体	実Edition・Version・Feature Entitlement・Region・Site・License	公開候補版しかない、対象Tenantと紐付かない
Datadogの観測設計ではLogs検索、Pipeline設定、Index設定、Security Filter設定を別々に確認する。対象APIは以下。
- POST /api/v1/logs-queries/list
- GET /api/v1/logs/config/pipelines
- GET /api/v1/logs/config/indexes
- GET /api/v2/security_monitoring/configuration/security_filters
- GET /api/v2/security_monitoring/rules/{rule_id}
必要なReader権限は対象APIの契約に限定し、実行Writerの資格情報を流用しない。

11. Cross-Task Dependencies
依存先	必要な入力	想定する出力	不一致時の影響
T01／SA01	Vendor Authority、独立Approval、Credential Custody、Operation ID、Freshness、Revocation、Claim	実際に認証されたReader／Writer境界と非機密Readback	3社とも作成・検証不可。Guard維持
T03／SA03	Security Lake Scope、IAM Trust、PassRole、S3 Prefix、KMS、EventBridge Rule／Target／Connection、Managed Service Route	権限・Reader・対象Resourceの独立照合結果	S3データ取得、通知、Object利用の受入れ不可
メインAstra／I08	各担当の独立報告、変更範囲、Owner判断、未解決契約	Nativeと他Work Unitの整合評価	Batch全体の受入れを保留
メインAstraが照合すべき具体項目：
- DatadogのSubscriber Role、Integration Role、Invocation Roleの識別子とSA03のPolicy対象の一致。
- SA01のClaim・Approval・Authority契約とNotification Stageの実際のCallerの一致。
- Sumo補完PollingのFresh ID ReadbackとNative Source管理の明確な分離。
- Splunk用LAKEFORMATIONを既存Elastic E113またはSQS Subscriberに混ぜないこと。
- 既存26 roots、O-13／O-21、M2a、Q3、Kustomize=false、秘密非永続化と今後の変更範囲の整合。
他担当の結論は本報告では推定していない。
12. Official Reference Register

確認日：2026-12-15 Toronto／2026-12-16 UTC。latestのサービス資料は当該取得時点の公開仕様であり、実Tenant配置版の証明ではない。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
P01	Splunk	About Federated Analytics	Cloud 10.7	公式 (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/about-federated-analytics)	Use cases	IngestionとRemote Search
P02	Splunk	Amazon Security Lake Subscriber	Cloud 10.7	Ingestion (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-data-ingestion)・Search (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-federated-search-access)	Subscriber creation	S3／LAKEFORMATION、別External ID
P03	Splunk	Define Provider／Data Lake Index	Cloud 10.7	Provider (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/begin-defining-an-amazon-security-lake-federated-provider)・Index (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/set-up-data-ingest-and-retention-rules-for-data-lake-indexes)	Setup、Retention	Session・権限・保持条件
P04	Splunk	Create Event-based Detections	ES 8.5	公式 (https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.5/detections/create-event-based-detections-in-splunk-enterprise-security)	Detection／Findings	ES固有処理
P05	Splunk	Cloud Capability Matrix	ES 8.5	公式 (https://help.splunk.com/en/splunk-enterprise-security-8/release-notes-and-resources/8.5/splunk-enterprise-security-release-notes/splunk-enterprise-security-editions-cloud-capability-matrix)	Editions	Editionごとの機能差
P06	Splunk	REST／Provider	10.7／1.6.4	REST (https://help.splunk.com/en/splunk-cloud-platform/leverage-rest-apis/rest-api-reference/10.7/federated-search-endpoints/federated-search-endpoint-descriptions)・Provider (https://github.com/splunk/terraform-provider-splunk/blob/v1.6.4/docs/resources/federated_providers.md)	Federated endpoints	完全なLake FA契約を確認できず
U01	Sumo Logic	Amazon Security Lake Source	SaaS	公式 (https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/)	Subscriber／Source	Hosted、External ID、Role、Endpoint
U02	Sumo Logic	Source API	v1	公式 (https://www.sumologic.com/help/docs/api/collector-management/source-api/)	Create／Get	一般API。専用JSONは別
U03	Sumo Logic	Cloud to Cloud Source Provider	v3.5.1	Source (https://github.com/SumoLogic/terraform-provider-sumologic/blob/v3.5.1/sumologic/resource_sumologic_cloud_to_cloud_source.go)	L54–55、123–152	汎用Config・Read・ログ制約
U04	Sumo Logic	SIEM Content Catalog	a0fe5fe…	Parsers (https://github.com/SumoLogic/cloud-siem-content-catalog/blob/a0fe5fe202c60673f26c430f7ec12e63890eb828/parsers/README.md)・Mappings (https://github.com/SumoLogic/cloud-siem-content-catalog/blob/a0fe5fe202c60673f26c430f7ec12e63890eb828/mappings/README.md)	OCSF／CloudTrail／Security Hub	ParserとMapperの区別
U05	Sumo Logic	Amazon Security Lake App／Content Matrix	SaaS／67dcd30…	App (https://www.sumologic.com/help/docs/integrations/amazon-aws/amazon-security-lake/)・Matrix (https://github.com/SumoLogic/sumologic-documentation/blob/67dcd304bc3d56516a68093a8aa7d2cf9e0c4bf8/docs/integrations/vendors-content-matrix/vendors-content-matrix-a-z.md#L75)	Security Lake	AppとCSE契約は別
U06	Sumo Logic	Cloud SIEM Match Rule	SaaS／3.5.1	Rule (https://www.sumologic.com/help/docs/cse/rules/write-match-rule/)・Provider (https://github.com/SumoLogic/terraform-provider-sumologic/blob/v3.5.1/sumologic/resource_sumologic_cse_match_rule.go)	Rule Fields	Native Match Rule・Disabled
U07	Sumo Logic	Account Types／Rule Status	SaaS	Account (https://www.sumologic.com/help/docs/manage/manage-subscription/sumo-logic-credits-accounts/)・Status (https://www.sumologic.com/help/docs/cse/rules/rules-status/)	License／Status	実契約・実状態は別途
A01	AWS	Security Lake Subscriber API	latest	Create (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriber.html)・Get (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_GetSubscriber.html)・Notification (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriberNotification.html)・HTTPS (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_HttpsNotificationConfiguration.html)	Request／Response	SubscriberとNotification分離
A02	AWS	EventBridge Rule／Target	latest	DescribeRule (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeRule.html)・ListTargetsByRule (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListTargetsByRule.html)・逆引き (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListRuleNamesByTarget.html)	ARN／Paging	RuleとTarget比較
A03	AWS	API Destination／Connection	latest	Destination (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeApiDestination.html)・Connection (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeConnection.html)・HTTP Parameters (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ConnectionHttpParameters.html)	Endpoint／Auth	Key名とSecret ARN。Key値なし
A04	AWS	Secrets Manager	latest	DescribeSecret (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_DescribeSecret.html)・ListSecretVersionIds (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_ListSecretVersionIds.html)	Version	Stageと実使用は別
A05	AWS／HashiCorp	Cloud Control／Resource Schema	latest／4578184…	GetResource (https://docs.aws.amazon.com/cloudcontrolapi/latest/APIReference/API_GetResource.html)・Schema (https://github.com/hashicorp/terraform-provider-awscc/blob/4578184e851a5ef543e22a8f62d67b8bcff92000/internal/service/cloudformation/schemas/AWS_SecurityLake_SubscriberNotification.json)	writeOnlyProperties／Read	HTTPSの完全再取得不可
A06	HashiCorp	AWS Provider	v6.72.0	Notification (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/securitylake/subscriber_notification.go#L424-L472)	refreshHTTPS	Endpoint依存
A07	AWS／OCSF	CloudTrail／OCSF	Source 2.0／OCSF 1.1.0	Security Lake (https://docs.aws.amazon.com/security-lake/latest/userguide/cloudtrail-event-logs.html)・原本 (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html)・Mapping (https://github.com/ocsf/examples/tree/ce0589ece917e9b9c018b795c8979ffb42072cad/mappings/markdown/AWS/v1.1.0/CloudTrail)	Recipient／Actor／API	Vendor変換は別契約
D01	Datadog	Amazon Security Lake	SaaS	公式 (https://docs.datadoghq.com/integrations/amazon-security-lake/?lang_pref=en)	Prerequisites／Integration	実Reader・Endpoint・検索
D02	Datadog	Security Monitoring Rule	v2	Create (https://docs.datadoghq.com/api/latest/security-monitoring/create-a-detection-rule/)・Get (https://docs.datadoghq.com/api/latest/security-monitoring/get-a-rules-details/)	Rule／isEnabled	Native DetectionとDetail
D03	Datadog	Terraform Provider	v4.33.0	Source (https://github.com/DataDog/terraform-provider-datadog/blob/v4.33.0/datadog/fwprovider/resource_datadog_security_monitoring_rule.go)	enabled、Create、Read、Update	既定true・明示false送信
D04	HashiCorp	Terraform Language	1.17系候補	Type Constraints (https://developer.hashicorp.com/terraform/language/expressions/type-constraints)・Conditions (https://developer.hashicorp.com/terraform/language/expressions/custom-conditions)	Optional／Conversion	null・省略・属性消失
D05	Datadog	Cloud SIEM OCSF／分析対象	SaaS	OCSF (https://docs.datadoghq.com/security/cloud_siem/ingest_and_enrich/open_cybersecurity_schema_framework/?lang_pref=en)・分析対象 (https://docs.datadoghq.com/security/cloud_siem/guide/customize-which-logs-cloud-siem-analyzes/)	Mapping／Filters	一般OCSFからの推定禁止
D06	Datadog	Logs／Pipelines／Indexes	v1	Search (https://docs.datadoghq.com/api/latest/logs/search-logs/)・Pipelines (https://docs.datadoghq.com/api/latest/logs-pipelines/get-all-pipelines/)・Indexes (https://docs.datadoghq.com/api/latest/logs-indexes/get-all-indexes/)	Read	実Data Pathの確認手段
D07	Datadog	Security Filters	v2	公式 (https://docs.datadoghq.com/api/latest/security-monitoring/get-all-security-filters/)	GET	SIEM対象範囲の確認補助
13. Source Evidence Register

Repository：固定Commit (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)

全行のCommitは 53b654884e472e1f8029566f771d23cb9a6ff5fb。以下ではBlobを先頭12桁で識別する。M/ は infra/modules/、E/ は infra/services/dev/ca-central-1/external-services/、B/ は infra/services/dev/ca-central-1/security-baseline/。
Evidence ID	File Path	Symbol	Line Range	Commit／Blob	確認結果
S01	M/technology_selection/main.tf	SIEM選択	84–111、175–178、214–217	d8e7f3008e91	機能単位選択
S01	M/technology_selection_binding/main.tf	functions	61付近	e4fc8c6200d4	Binding
S01	E/technology-selection-input.tf	selection_binding、vendor_status、effective_selection_candidate	10–19、42–79、85–130	e1ec0b85c735	Scope、M2a、未解決Blocker
S02	E/main.tf	Datadog／Sumo／Splunk Caller・Output	72–139、229–297、536–569、603–621、667–712、830–871、887–904	d2898b2d6238	Root接続、空Rule、Legacy停止
S03	E/versions.tf	required_providers	2–35	df55de8d13fe	Provider制約
S03	B/versions.tf、B/.terraform.lock.hcl	AWS Provider	1–11、1–27	8ea86fcc1d16／8ec623b3780c	6.72.0
S03	scripts/local-workflow/root_catalog.json	external-services	289–298	79fc50f8f329	LOCAL、既存Root
S03	infra/catalog/ownership.json	security_lake等	438–446、543–553	6699e321f6fa	所有・排他候補
S04	B/main.tf.json	configuration	11–20、46–51、113–115	97b725624256	Splunk／Elastic限定
S04	infra/stacks/security/main.tf.json	Security Lake Caller	65–68、88	c76ae4c5d318	Stack接続
S05	M/security_lake/main.tf.json	Subscriber Caller	20–25、55–66、78–98	24cdfa520215	SourceとSubscriber候補
S06	M/security_lake_subscriber/main.tf	aws_securitylake_subscriber、notification	1–47	368216db890a	S3＋SQS、prevent_destroy
S06	M/security_lake_subscriber/variables.tf	Source Validation	23–46	bba5e3f1b769	対象Vendor・Source
S06	M/security_lake_subscriber/outputs.tf	subscriber_candidate	1–47	09368508ee3c	SQS・Role・Bucket識別
S07	M/splunk_platform_config/main.tf	indexes、detections、saved_searches	14–74	ab12a9cacc32	汎用IndexとRaw検索
S07	M/splunk_platform_config/variables.tf、outputs.tf	Retention／Output	21–31、1–9	c312d2b7b77d／ecc227a78e64	90／365日、既存出力
S08	M/sumologic_config/main.tf	Collector、Partition、cse_match_rule	5–22、77–99	077f239341b6	Native Leaf false
S08	M/sumologic_config/variables.tf、outputs.tf	cse_match_rules、cse_rule_ids	72–106、11–14	983d36a93822／c52495cab953	Validation・ID
S09	M/sumologic_integration/main.tf	Legacy CloudTrail	9–56	8c6ee56c18c7	補完専用
S09	cicd/sumologic/configure_source.py	Polling Source	108–126、158–165、220–256	81e372c82575	Nativeではない
S10	scripts/ci/draft_interface_binding.py	Lake Identity、E112／E113	1683–1690、2035–2070、2206–2217	48786dbf77ed	Native Route Pending、Elastic限定
S10	scripts/local-workflow/handoff.py	Vendor Operation	853–878、1052–1105	37a959abf2c8	Handoff・補完Readback境界
S11	M/datadog_integration/main.tf	Object Prefix、AWS Integration、siem_rules、module.config	21–45、55–150	0b544e884d54	Raw除外、enabled未投影
S11	M/datadog_integration/variables.tf	security_lake	138–159	49cb75aa01b3	Management必須
S11	M/datadog_integration/outputs.tf	Rule／Lake outputs	16–41	91ea88d6cdfc	Native Ready未成立
S12	M/saas_integration_role/main.tf	S3・CMK Reader	52–94、123–161	24cad2fad548	限定読取候補
S13	M/datadog_config/main.tf	datadog_security_monitoring_rule.this	12–32、111–140	34df955180e8	enabled投影、log_detection
S13	M/datadog_config/variables.tf、outputs.tf	security_rules、IDs	84–113、16–19	648829a97fa3／70e191cc0cba	optional(bool,true)
S14	cicd/security-lake/configure_datadog_subscriber.py	validate、subscriber_request、compare_subscriber	11–29、83–170	678a0c3c9d84	Management欠落、Role直接比較不足
S14	同上	_Stage、inspect_subscribers、create_subscriber	192–347	678a0c3c9d84	独立Stage、Stage 1 Readback
S14	同上	read_key、_compare_notification_route、create_notification	350–440	678a0c3c9d84	Helper未接続、未検証状態
S14	同上	CLI	448–483	678a0c3c9d84	Activation閉鎖
S15	cicd/security-lake/datadog-subscriber-config.example.json	source_names	11–13	c0a7e7b177f4	Management含有
S15	cicd/security-lake/README.md	Ownership、Stages、Secret、Failure	3–6、25–64	f370b8014c0f	単一Writer未割当、再送禁止
14. Unresolved Issues and Blockers
Blocker ID	対象・未解決理由	実施済み調査・Evidence	最小解消条件・必要なOwner	影響／独立先行
B05-01	Splunk FAの正式Create／Read契約なし	P01–03、P06、S04–07	Splunk管理者が採用版と二系統の完全な自動化仕様を提供	R01。既存S3候補保持
B05-02	ES Native Mapping、Finding、Disabled未確定	P04–06、S07	ES管理者が対象EditionのSchema・Action・Readbackを固定	R01。Raw検索停止維持
B05-03	Sumo専用JSON・Endpoint秘密管理不足	U01–03、S08–10	Sumo管理者とCustodianが専用Source契約と非永続化を保証	R02。既存Collector保持
B05-04	Sumo CloudTrail ManagementのCSE正規化不足	U04–07、A07	有効なParser・Mapper・Record・Rule契約の承認	R02。Leaf false保持
B05-05	DD Subscriber→Ruleの直接証明不足	A01–06、S14	独立Authorityの対象Generation対応記録	R03。SR05-01–03先行可
B05-06	DD実Credential使用不明	A03–06、S14	Source Version→Connection→使用の非機密証明	R03。未検証状態維持
B05-07	DD Native Field・Rule Producer不足	D01–07、S11–13	実Inbound Mappingと3 Ruleの承認済みDescriptor、最終false比較	R03。既存Leaf保持
B05-08	管理主体・認証済みReader未確定	S03、S10、S14–15	O-13／O-21割当、SA01／SA03の接続契約	3社共通。局所変更のみ
B05-09	実Version、Scope、Credential、実データEvidenceなし	§9–10	別途承認された環境での独立確認	実効受入れ。公開調査の反復不要
15. Self-Review and Verification Results
- 担当範囲：T05-01～T05-04、3社、対象Historical Findingを確認。
- 公式情報：製品手順、API、Provider Documentation、Provider Source、公式Catalogを区別した。
- 固定ソース：指定Commitの関連Module、Root、変数、Output、Caller、Helper、Stage、Handoffを照合。
- Version：候補版、固定Provider Sourceの版、Constraint、実導入版を区別。
- 方針：DEV、ca-central-1、M2a、Q3、既存Root、既存秘密取扱制約を維持。
- セキュリティ：秘密取得・保存、権限拡張、新Writer、Activation、Raw代替を認めていない。
- Producer／Consumer：既存Leafと未接続Producer、Helperと実Callerを分離した。
- 前回仕様との差異：Datadog Leafは現Commitで対応済み。旧版の固定trueを未修正として再計上していない。
- 未確認事項：Edition、正式Schema、実Authority、実データ、Credential使用を明示。
- 追加公開調査：固定ソースと公開一次資料だけで解消可能と特定できた対象内の重要事項は残していない。
- 禁止事項：対象Repository実行、テスト、変更、実環境操作は実施していない。
16. Errors and Deviations

Errors
- 一部の推定ファイルパスでは対象ファイルを取得できなかった。固定CommitのTreeから正しいPathを特定し、関連Blobを取得した。
- 一部の公式ページへの直接参照で取得制限があり、対応する公式GitHub Source等を参照した。
Unavailable Sources
- Splunkの選定Edition固有の完全なFA／ES Automation契約。
- Sumo Dedicated Amazon Security Lake Sourceの正式なVersion固定JSONとEndpoint管理契約。
- Datadog対象TenantのNative Inbound MappingとCredential実使用の独立証明。
- 実装時Checkout、承認済み非機密Baseline、独立Authorityの実Host接続記録。
Unverified Information

実際のVendor Edition、License、Site、採用Provider Patch、配備済みRule、実際の権限、実際の配信・Credential使用。これらは§3でそれぞれ外部契約、環境確認、Runtime Evidenceへ分類済み。

Deviations from Instructions

調査対象の変更、実装、実行、外部環境操作による逸脱なし。前回仕様書の指定Digestについて独立した原本バイト列検証は未実施。設定の実適用確認・使用量調査は実施していない。

Limitations

公開仕様に記載が確認できないことは、Vendorによる正式な非対応宣言を意味しない。今回の調査は指定Commitと確認できた公開資料に限定し、非公開契約や実Tenantへのアクセスを行っていない。

17. Final Research Status

§3の39項目を重複なく集計した。
Classification	Count
ALREADY_SATISFIED	10
SOURCE_READY	3
OWNER_DECISION_REQUIRED	4
EXTERNAL_CONTRACT_REQUIRED	12
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	0
合計	39
UNVERIFIEDが0件なのは、未取得情報を確認済みとみなしたためではない。未確定事項を、必要となるOwner判断、正式外部契約、環境確認、実測Evidenceに具体的に分類できたためである。

追加の公開情報調査と固定ソース調査だけで解消できると特定した重要課題の残存：なし。

独立して具体化できた変更はSR05-01～SR05-03。R01・R02のNative契約不足、R03のNative Rule ProducerとNotificationの独立関連証明は残存する。

B11B-V01は外部契約待ち、B11B-V03とB11B-V04は部分充足のまま。Native Integration全体のSource完成、Runtime受入れ、Activation、Batch 12移行を認定する根拠はない。
T01 / SA01 — X01 Independent Authority / Trusted Host / Vendor Operations

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-01
Task ID	T01
Subagent ID	SA01
Assigned Scope	X01、I05-A/B、関連I08入力
Execution Status	READ_ONLY_RESEARCH_COMPLETED_WITH_OPEN_CONTRACTS
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Branch指定	claude/preimpl-option-c-20261211
Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
Tree	ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
Parent	3851c3f6b6ff63f216780f6247ea702ced2748ae
固定ソース取得	成功。recursive tree 2,138 entries、truncated=false。主要5ファイルすべてmode 100644
調査日	2026-12-15 Toronto / 2026-12-16 UTC
実環境	RUNTIME_NOT_VERIFIED
変更・実行	なし
参照資料：
- M：AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf、特に§03、04B、06。
- P：Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md、2,553行取得。Part I §0、§2、§4 U05/U06、§5、§6、Appendix B/D/G/H、Part II §10.3–10.4、Appendix D §3、E2 §2。
- 前回仕様書の指定SHA-256は 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。指定Library資料を直接取得したが、原本バイト列のSHA-256再計算は実施していない。
- 固定Repository (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb) と§12の公式資料。
取得できなかったもの：実TenantのVersion、管理主体、権限、独立認証チャネル、実Hostの永続性・排他性、実際の発行済みReceipt。今回の禁止事項に従い取得していない。

2. Executive Summary

I05-A/Bは引き続きPARTIAL_COHERENT。13操作の定義は存在するが、独立認証済みの正規実行経路が成立することは確認できない。

前回から確認できた成果：
1. 共通Journalの単回消費、13目的の制限、送信直前再確認、SonarのProxy拒否、AppDynamicsの一操作制御、Sumo作成後IDによるGET対象生成、Datadogの同一Stage Contextは実装されている。
2. SonarSourceの前回参照5 blobsを同一の公式固定Commit上で再確認した。全件取得に必要なAPI、引数、実効Assignmentの解釈、権限と取得限界を具体化できた。
3. AppDynamics 25.11.0のPOST/PUT、Policy完全更新、Health Rule PUT 100 requests/minute、OAuthの失効上の制約を確認した。
4. SumoのGET対象は確定しているが、独立Readerそのものは実装確認できない。DatadogのStage別IAMとその証明限界も区別した。
追加発見：
- AppDynamicsが要求する APPD_CONTROLLER_URL はTrusted Hostの _offline_environment() が許可しない。現在の環境入力方式とHost再確認は同一プロセスで両立しない。
- Sonarの _selected_assignments と _compare_assignments は定義のみで、read_state / reconcile に接続されていない。
- Sonarの現行公式実装ではGate IDが主要API応答に存在せず、Gate作成時に標準条件が自動追加される。名前だけのIdentityや空Gate前提は不適切。
- Datadog Notificationの *_document 検証は前回仕様の文書参照方式と不一致。
- after_readback() の最終比較は _lease.require_postcondition(...) に依存する。独立した取得主体、証跡、期限・失効の実効検証を、当該呼出の存在だけから認定できない。
前回のSOURCE_INCOMPLETEを覆す根拠はない。一方、以下の6件の限定Source修正は、実CredentialやTenant操作なしで具体化できる。

3. Investigation Coverage

以下の30項目を独立集計する。判定は項目単位であり、操作全体の合格を意味しない。
ID	調査項目	調査結果	判定	Evidence ID
A01	13目的	指定の6+4+1+2	ALREADY_SATISFIED	H2,P
A02	Journal基本動作	同一namespace、単回claim、fsync、readback	ALREADY_SATISFIED	H1,L1
A03	Sonar限定送信	Proxy/redirect拒否、先頭操作のみ	ALREADY_SATISFIED	S1
A04	AppDynamics操作境界	POST/PUT、disabled、詳細再読、一操作	ALREADY_SATISFIED	A1,A2,AD1–2
A05	Sumo新規ID	ID新規性確認、独立GET対象構築	ALREADY_SATISFIED	U1,H4,SU1
A06	Datadog Stage	同一Context、Stage 1 Secret Clientなし、SDK一試行	ALREADY_SATISFIED	D1,D2,AW4
S01	AppD Origin矛盾	認証済みHostから取得	SOURCE_READY	H3,F,A1,AD3
S02	Sonarページ解析	固定形式と拒否条件を確定	SOURCE_READY	S1,SQ1–3
S03	DD文書参照	raw/canonicalの個別照合に修正	SOURCE_READY	H2,H3,P
S04	Evidence期限	各catalog expiryを実効期限へ反映	SOURCE_READY	H3,H4,C
S05	AppD Policy完全性	既存の空配列を保持し不明設定は拒否	SOURCE_READY	A2,AD2
S06	DD Secret version	承認VersionIdとAWSCURRENTの同時指定	SOURCE_READY	D2,AW3
E01	承認・Credential発行	実発行者、認証チャネル未供給	EXTERNAL_CONTRACT_REQUIRED	H3,P
E02	独立Reader・Verifier	実取得・検証チャネル未供給	EXTERNAL_CONTRACT_REQUIRED	H3,H4
E03	外部Writer排他	実効fencingまたは管理排他未供給	EXTERNAL_CONTRACT_REQUIRED	H3,L1
E04	Journal rollback	独立した耐復元保証未供給	EXTERNAL_CONTRACT_REQUIRED	H1,L1
E05	Sonar完全Visibility	実版、安定Gate ID、独立母集団不足	EXTERNAL_CONTRACT_REQUIRED	S1,SQ1–5
E06	AppD集約Rate	全対象Clientの強制契約不足	EXTERNAL_CONTRACT_REQUIRED	A1,AD1
E07	Sumo補完Source	独立ReaderとE112非重複契約不足	EXTERNAL_CONTRACT_REQUIRED	U1,B,R,X
E08	DD別承認・実効証明	認可供給、Notification関連付け不足	EXTERNAL_CONTRACT_REQUIRED	D1,D2,AW1–3
C01	実装Checkout	実装時の新規確認が必要	ENVIRONMENT_CHECK_REQUIRED	G,O
C02	実効Writer	限定変更権限は既に終了	ENVIRONMENT_CHECK_REQUIRED	O,G,P
C03	Host接続	固定Source外の実在確認が必要	ENVIRONMENT_CHECK_REQUIRED	H3,W
C06	正式非機密入力	承認済みManifest等の確認が必要	ENVIRONMENT_CHECK_REQUIRED	P
R01	認証・失効	実発行・Scope・期限を独立証明	RUNTIME_EVIDENCE_REQUIRED	H3,AD3,SU3
R02	Lease・Journal	世代、全Writer、耐復元性を独立証明	RUNTIME_EVIDENCE_REQUIRED	H1,H3
R03	Sonar	全件性、所有権、変更後の独立比較	RUNTIME_EVIDENCE_REQUIRED	SQ1–5
R04	AppD	実版、Application、Rate、Detail	RUNTIME_EVIDENCE_REQUIRED	AD1–5
R05	Sumo	Collector、Coverage、実ID詳細	RUNTIME_EVIDENCE_REQUIRED	SU1–3
R06	Datadog	Caller、IAM、Subscriber、Secret使用	RUNTIME_EVIDENCE_REQUIRED	AW1–4
4. Detailed Findings

T01-01 — X01 / I05-A/B / B11B-A01、A02、A03、V06
4.1 共通Authority契約
前回承認済みD2-01/02を維持する。
- 承認者：既存の独立Approval Authority。Ownerの実装承認とは別のRuntime承認。実際の発行者IDは未供給。
- 認証主体：Reader、Verifier、Approval Authority、専用Writer、既存Clientを論理分離。少なくともReaderとWriterを同一Credentialにしない。
- Credential発行：既存の認証済みCredential Providerを通じた用途・Tenant・Origin・Principal・Scope・Version限定のメモリ内供給。Hostが受け取る値を自己承認に使わない。
- Operation Identity：purpose + operation_id + scope + consumer_commit/tree + selection/profile/dependency/security digests + vendor/tenant/api_version/origin + target + owner/current/desired/action digests + evidence_refs + authority_identity。既存 vendor-operation-runtime-v1 を維持。
- Target Identity：実際のTenant、親Resource、Resource ID、作成時の排他的namespace、旧状態と新状態を固定。作成前のIDは確認済み不在の場合のみnull。
- Approval：approval_id,status,subject,issued_at,expires_at の完全一致。APPROVED、TTL 1–900秒、独立raw anchor、再取得時同一性、失効なし。
- 認証前：承認済み固定Host、選択・Scope・Origin・対象ID・独立Reader権限・Credential権限・現在のLeaseを検証。OAuth、SDK初期化、認証付きGETも対象。Read自体はMutation承認を消費しない。
- 送信直前：待機・OAuth更新・SDK準備を先に完了。独立再取得による同一preimage、対象、Credential、送信パラメータ、権限、Lease、期限を確認。Journal消費後に再確認し、各Contextで一度だけ送信する。
- Postcondition：別PrincipalのReaderが再取得した実状態をVerifierが承認済みの期待差分および不変部分と比較する。Writerのレスポンスは補助資料。
- 実効期限：承認、Credential、Lease、関連Evidence、Observation、Contextの最短期限。Clockの巻戻しや時刻の不確実性も拒否対象。各Credentialの製品固有期限を一律900秒とみなさない。
4.2 13操作Authority対応表
全行に上記の承認・期限・失効・認証前・送信前・Postcondition条件を適用する。以下のReader/Writerは必要な役割であり、実際に発行された主体ではない。
#	Purpose / Writer操作	Tenant・Origin・Target	Credential発行元 / 必要Scope	独立Reader・Postcondition
1	sonar.project.create POST api/projects/create	固定Server、未使用key/name、private、main	SonarQube User token、Create Projects	管理Inventory、Project UUID、key/name/visibility、main branch
2	sonar.gate.create POST api/qualitygates/create	同Server、未使用Gate名	同、Administer Quality Gates	list/show、自動生成条件、所有権、非標準・非default
3	sonar.condition.create POST api/qualitygates/create_condition	所有Gate、未存在metric	同、対象Gate編集権限	show、生成Condition ID、metric/op/error、他条件不変
4	sonar.condition.update POST api/qualitygates/update_condition	同Gate、既存Condition ID/metric/旧値	同、対象Gate編集権限	同じCondition ID、承認差分のみ
5	sonar.gate.select POST api/qualitygates/select	所有ProjectとGate、以前の割当	同、Administer Quality Gatesまたは対象Project Administer	get_by_projectのname/default=false、全assignment差分
6	sonar.new-code.set POST api/new_code_periods/set	所有Project、旧type/inherited	同、対象Project Administer	show、PREVIOUS_VERSION、inherited=false
7	appd.health-rule.create POST health-rules	Controller account/application ID、未使用名	Controller API Client OAuth、Configure Health Rules	全一覧＋新規ID detail、disabled
8	appd.health-rule.update PUT health-rules/{id}	同Application、所有正整数ID	同上	同ID、完全Rule、disabled
9	appd.policy.create POST policies	同Application、未使用名	OAuth、Configure Policies	新規ID detail、2 Rule参照、承認済みEMAIL Action、disabled
10	appd.policy.update PUT policies/{id}	同Application、所有正整数ID	同上	既存設定保持、同ID、disabled
11	sumo.cloudtrail-source.create POST sources	承認済みDeployment・Org・Hosted Collector ID、未使用名	Sumo独立Service Account Access Key、Writer manageCollectors	別主体 viewCollectors、返却IDのGET、全管理設定とpaused=true
12	dd.lake.subscriber.create POST CreateSubscriber	DEV AWS account、ca-central-1、Lake、Subscriber名、source pairs	専用AWS一時Session、CreateSubscriber、付随TagResource等	別Reader List/Get/Tags、生成UUID/ARN/role、sources、bucket、所有権
13	dd.lake.notification.create POST CreateSubscriberNotification	同Lake、所有READY Subscriber ID/ARN、通知不在、承認済みDatadog Site	別承認のAWS一時Session、CreateSubscriberNotification、限定PassRole、承認済みSecret取得	別Readerで通知構成・Role・実使用Version照合。不足時NOTIFICATION_CREATED_UNVERIFIED
SonarのCredentialは分析用Scanner Tokenと別。AppDでは Configure Health Rules と Configure Policies が削除権限も含むため、Roleの存在だけで許可13操作に限定されたことにならない。Sumoの manageCollectors も作成専用ではない。既存Clientの限定操作と外部管理排他が必要。

DatadogのAPI Originは https://securitylake.ca-central-1.amazonaws.com。通知先 https://{approved-site-host}/api/intake/aws/securitylake は別Origin。STS、Secrets Managerも個別の固定regional endpointを要求する。
4.3 Producer / Consumer / Caller
Producer	Consumer / Caller	固定Sourceで確認した範囲
既存独立Launcher	TrustedVendorOperationHost(...).bind(target)	H3に受入口あり。認証済みLauncherからの実呼出未確認
read_observation	_observe_vendor → _anchored → _vendor_preimage → lease.require_current	Raw、Hash、Scope、時刻、Commitを比較。発行元・認証を供給する実装は別途必要
read_approval	_approve → _claim_approved_operation → _check	独立raw/anchor形式あり。真正性と即時失効の取得方法は未供給
exclusive_writer	bind → require_current / require_inventory / require_postcondition	Lease interfaceあり。外部実効制御と独立GET実装は未確認
credential_provider	credentials → Sonar/AppD/Sumo Client、DD _Stage	Host内で対象を比較。実際に発行したCredentialの主体・権限・期限の対応は外部依存
project-config.json	desired → read_state → plan_calls → reconcile → Client.call	先頭一操作のみ。CLI apply拒否。Workflow候補はScannerのみ
controller-config.json	build_desired → reconcile → resource → _send → _exchange	構成値は未充足。Host注入なしのCLIは閉鎖
audit_service_reference_candidate	E112 → sumologic.cloudtrail → cloudtrail_source_candidate → configure_source.py	E112の非重複証明未成立、Root側も抑止。実Handoffなし
security_lake_ingestion_candidate	configure_datadog_subscriber.py のStage別入力	出力はNOT_READY。実Subscriber設定を生成・認証する供給経路ではない
trusted_context	clients(...,context=...) → create_subscriber または create_notification	同一Context維持。CLIにはTrusted Hostなし
各Writerの応答	after_readback / _lease.require_postcondition	独立取得の保証はない。DD Notificationはこの経路に未接続
固定Treeから主要ファイル以外の関連候補60ファイルを静的文字列照合し、さらにIssuer候補、Terraform、Binder、Guardを個別確認した。呼出関係を確定できた範囲では、正規の TrustedVendorOperationHost 生成・認証・Lease供給・運用終了を一貫して担う実装は見つからなかった。Repository外の既存Hostの不存在までは断定しない。

ops/lambdas/m2a_approval_contract.py は別目的のOffline契約、m2a_runbook_journal.py はRB-07向けであり、既存Vendor Authorityの代用にしない。
T01-02 — External Writer Exclusion / I05-A

既存 bind は target-<canonical SHA-256> をローカルでlockし、その後 _exclusive(purpose,target) による外部Lease取得を期待する。

必要な外部契約：
1. authority_id,reader_principal_id,writer_principal_id,target_sha256,lease_id,lease_epoch,issued_at,expires_at,authority_receipt_document を独立照合。
2. 競合範囲を同じResource IDだけに限定しない。SonarのGate名・Condition・Project Assignment、AppDのApplication内の名前と参照関係、SumoのCollector/Source名、DDのLake/Subscriber/Notificationを重複操作から保護。
3. 異なる操作名、異なる形式のTarget、作成前null IDと作成後IDでも同じ競合範囲を共有すること。
4. 有効なWriter Sessionが初期取得からPostcondition確認まで継続。Lease更新・epoch変更・所有者交代・剝奪・期限切れを検出したら送信拒否。消費済みは再利用不可。
5. 送信後にLeaseを失った場合は結果不明として独立再照合。新Writerも未解決Operationを解消するまで同一対象へ送信しない。
6. 既存の製品側条件付き更新が利用可能なら、それを正式契約と照合する。対象13操作について一律のremote fencing機能は確認できない。SumoのIf-MatchはPUT更新用で、今回の作成POSTへの適用根拠ではない。
よって既存の専用Writerと管理された排他境界を、利用可能な全変更経路について証明する必要がある。Local flock、直前GET、単一プロセス、Lease番号だけでは不十分。

新規分散Lock、新Daemon、新Authority Serviceは今回の承認範囲外。既存基盤で排他を提供できなければ該当操作は保留する。

T01-03 — Journal Rollback Protection / I05-A

既存保証：
- Linux、絶対パス、禁止領域除外、親Directory、所有UID、0700 Directory、0600単一リンクRegular File、FD/実体の同一性。
- journal.lock、LOCK_EX|LOCK_NB、O_NOFOLLOW、Markerの`O_CREAT|O_EXCL`。
- ap-<SHA256(approval_id)> と op-<SHA256(operation_id)>。Handoff・Vendor共通の名前空間。
- Approvalの事前・lock内・消費後再取得。Marker 2個のファイルfsync、Directory fsync、inode・サイズ・全バイト再読。
- 書込み開始以降の失敗は journal_ambiguous、自動削除なし。消費前拒否は journal_refused。
限界：
- 同一の現存Storeに対する協調処理の単回消費であり、旧Snapshot、別Host、別Directory、破損から復元されたStoreを検知する独立世代証明はない。
- Marker 2個の作成は単一の原子的Transactionではない。片方のみ、破損、更新途中で停止した場合は隔離が必要。
- Approval期限切れはMarker削除条件ではない。期限経過後も再利用禁止。
- 処理結果をMarkerに追記していない。Markerのみでは未送信・送信済み・成功・失敗を識別できない。
- _claim_approved_operation 内の不明状態は例外で通知されるが、全Workerに共通するQuarantineの永続的な実効性までは証明されない。
必要な最小条件は、既存Host管理者による同一Storeの不変Identityと全Worker共用、巻戻しを検出または拒否する独立した世代・復旧保証、旧Host隔離、障害復旧時のMarker完全性・未解決claim再照合。単なる同一Store内の追加Hashや時刻では不十分。新Journalは作成しない。
状況	判定・処置
完全一致NOOP	NO_CHANGE、承認消費なし
認証、権限、期限、初期比較不成立	送信・消費拒否
既存AP/OP Marker	再利用拒否
片側確保、fsync/readback失敗、Store世代不明	journal_ambiguous、隔離、送信禁止
消費後・送信前の失効	使用済みを維持。自動再送不可
送信後のTimeout、5xx、不正JSON、ID矛盾	RECONCILIATION_REQUIRED、独立再取得
API受理、独立Postcondition未成立	ACCEPTED_UNVERIFIED または製品固有未検証状態
有効な独立Postcondition成立	VERIFIED
状態再照合後にも変更が必要	新Operation IDと新Approval。未解決のまま再送しない
T01-04 — SonarQube / I05-B / B11B-A01

SonarSource公式Commit 4df9bb35b04e68a6685c56ac6338df90a0dd2776 を固定。P H4指定のSearchAction、GetByProjectAction、ShowAction、QualityGatesWsParameters、ProjectQgateAssociationQuery全5 blobと一致した。

全件Visibility契約：
1. 実Serverの製品種別、Edition、build、対象APIの公開契約、認証主体を確定。SonarQube Cloudへの互換性は認定しない。
2. GET api/projects/search を、対象キー・文字列検索・可視性・最終分析日等で絞らず、Project母集団として全ページ取得。公式実装の通常Pagingは p/ps。管理権限と別の承認済み組織Inventoryを照合する。projectUuid は公式Changelog上2025.6追加。該当実装では projects が2026.3からdeprecated。
3. GET api/qualitygates/list と GET api/qualitygates/show?name=... を照合する。実在する対象Gateは isBuiltIn=false かつ isDefault=false 必須。404だけで作成可能とはしない。実装ではshowの404は拒否されるため、正規の不在証明を伴うGate作成はまだ成立しない。
4. GET api/qualitygates/search に gateName, selected=selected, page=1..., pageSize=100。query は完全に省略。付与するとmembershipがallになる。p/psへの置換不可。
5. paging.pageIndex,pageSize,total および results[].key,selected を検査。安定した総数、順序、終端、重複なし、全行selected=true。公式実装では認可済みProjectに絞った後の件数がtotalとなる。
6. 独立Inventoryの全Projectについて GET api/qualitygates/get_by_project?project=... を照合。qualityGate.default=true は明示割当なしの継承、falseは明示割当。対象Gateの明示割当集合と、検索全ページ・独立管理Inventory・承認済み所有集合を照合。他Projectの利用、Unknown、未可視Project、変動は拒否。
7. api/new_code_periods/show は単なるBrowseで十分とは限らない。確認したSourceではProject Scan/AdminまたはGlobal Scan。作成後のmain branchは api/project_branches/list の isMain と名前を独立比較する。
8. 一つのMutationごとに再取得。Gate作成時、公式 CreateAction は4種類のCAYC標準条件を追加する。project-config.json の4 metricと重なる。作成前に組み立てたCondition作成リストをそのまま送信しない。
9. show/get_by_project/list/create ではGateの応答IDが10.0から削除されている。ConditionのIDと混同不可。show.isDefault は10.3追加。固定Sourceの current.gate_id を、Gate名のhashまたはCondition IDで捏造しない。実版で利用可能な所有・世代付き識別子契約が必要。
Client.call はBearer、ProxyHandler({})、redirect拒否、30秒、2 MiB。read_state は要求されたProjectだけを検索する。_selected_assignments / _compare_assignments に実Callerなし。reconcile が先頭提案のみ処理する点は正しい。

公式 search-example.json の古い補助フィールド aiCodeAssurance と現在の SearchAction の containsAiCode は異なる。実版未確定のまま例示JSON全体を実データSchemaとしない。必要なPaging/Key/selectedを限定比較する。

ServerのUser token発行者と有効な権限を確認し、期限・失効を独立管理する。API応答のToken Expiration headerは補助情報であり、認証前の失効証明ではない。Enterprise以上で設定可能な最大Token寿命を、未確認Editionに仮定しない。

Administer SystemやAdminister権限を保有するReaderが本当に変更不能かは別問題である。既存管理主体が発行する限定Read経路等の実効的な分離が必要。権限追加を前提としない。
T01-05 — AppDynamics / I05-B / B11B-A02

対象はController SaaS 25.11.0候補。固定Sourceは credentials 内で同Version文字列を要求する。READMEの26.x資料は当該TenantのVersion証明ではない。
- GET /controller/rest/applications?output=JSON。SaaSでは時間範囲を指定すると対象が変わるため付与しない。Application ID/NameとAccountの独立照合が必要。
- 基点 /controller/alerting/rest/v1/applications/{applicationId}/。
- health-rules / policies はGET一覧、POST作成、/{positive-id} はGET詳細、PUT更新。一覧から完全な変更内容を決定しない。
- 公式Response表では作成201、取得200。現在のPUT判定は200＋完全なIdentity/detail比較を要求する保守的契約。PUT固有の全成功応答を保証するものではない。
- Rule/Policyの`id`はreadOnly。enabled は明示的なfalseを必須とする。Health RuleのMetric Pathは作成APIが妥当性を確認しないため、承認済み実Metric、単位、対象BT集合が必要。
- 既存Ruleはerror-ratio 5%、p95-latency 1000ms、10分評価、5分待機、通知Policyは既存EMAIL Actionと2 Ruleへの参照。実ApplicationやActionの存在・宛先は未確認。
- Policy更新では詳細GETに基づく完全な書込み可能JSONが必要。events.anomalyEvents がnullまたは空配列の場合のみ省略可能。既存実装はpopulated値を拒否する一方、比較器が許容した otherEvents=[] / customEvents=[] を新しいpayload生成時に保持していない。S05で補正する。
- 既存の`_RATE_LOCK`と`_NEXT_CALL`はプロセス単位の1秒間隔。_exchangeで最後にHostを確認する設計は維持する。
- OAuth発行前、更新前、認証付きRead前も独立権限が必要。client_id=client@account のaccount名と実Account ID、Applicationの正式な対応をCredential Authorityで証明。expires_inの実値を使用する。文書上の既定5分を固定値にしない。
- 公式資料では再生成しても古いTokenが自動失効せず、Default API-generated Tokenの個別取消に制約がある。更新済みという事実だけで過去Credentialの失効を認定しない。
- OTISはDEV、2027-04-01T00:00:00Zより前という固定制約。OTIGは別経路でありController APIの代替ではない。
集約Rate成立条件：

公式25.11.0のUpdate a Health Ruleが示す上限は該当endpointに対する100 requests/minute。集計境界が個別Rule、Application、Client、Tenantのいずれかを文書だけで断定しない。

保守的な採用候補は、同一Controller契約下の全Health Rule PUTを共通枠で扱い、全Client・Worker・並列ジョブの直近60秒の送信試行数を100以下にする方式。100件目以降の予約を競合なく制御し、未確定結果も送信試行に算入する。既存の全Client固定排他を証明できる場合は、既存1秒間隔を全Clientに強制する方式でも安全側に収まる。

Rate待機後にOAuth、再取得、承認・Leaseの再確認を完了し、最終送信判定後には待機しない。外部Clientを除外できない、Rate履歴が欠落、時刻不明、枠の有効性が送信時に失われた場合は拒否。429、Timeout、応答不明等を理由に自動再送しない。新規Rate Serviceの導入は承認されていない。

T01-06 — Sumo / Datadog / I05-B / B11B-A03、V03、V04

Sumo補完Source

configure_source.py では承認済み既存CollectorのID、名前、Hosted種別、Source一覧と未使用名を検査し、作成後に既存ID集合と重複しない新IDを取得する。handoff.py はそのIDを使用して以下の独立GET対象を構築する。

GET /api/v1/collectors/{collectorId}/sources/{sourceId}

この操作に download=true は不要。既存Writer Credentialを再利用しない。_lease.require_postcondition が返す内容に対して、ID、Polling、paused=true、管理対象全項目を比較する。

ただし独立Readerの実体は取得した固定Source上で確認できない。Collector/Orgの実対応、Sourceリストの全件性、実際のBucket/Path/Role/Parserと非重複性、Redactionされた必須値の独立証明が必要。url は取得結果を表示・保存・証拠化しない。

AWSLogs/{account}/CloudTrail/ という広いPrefixだけではNative経路との非重複を証明できない。Binder _audit_service が audit-complementary-route-pending 等を返す状態と、Rootの cloudtrail == null 制約を維持する。paused=true はS3 scanner停止であって、全通知経路が存在しないことの証明ではない。

公式Source APIの利用上限はユーザー単位4 requests/second、Access Key単位10 concurrent requests。Access Key無効化直後の認証キャッシュにも注意。成功応答だけで失効確認を代替しない。

Datadog Stage 1
- Stage専用の新しいHost、Operation ID、Approval、AWS Session。
- CreateSubscriber とタグ付けの必要権限。ListSubscribers 全ページ、GetSubscriber、ListTagsForResource は独立Readerでも検査する。
- GetCallerIdentity のAccount/Arn/UserIdは主体識別であって実効許可の証明ではない。
- Source Version 2.0、source pairs、Lake、Bucket、Subscriber名、Principal、External ID、Tags、Subscriber Roleを固定。他Subscriberの承認と非重複を確認。
- Secrets Manager Clientなし。承認済み既存Subscriberの一致確認と新規作成の不在条件を混同しない。Host _vendor_preimage はStage 1で全owned項目nullを要求するため、OWNED_SUBSCRIBER_MATCH の既存対象確認は作成用Contextだけでは整合しない。別途認証済みRead-only経路で扱い、作成条件は緩和しない。
Datadog Stage 2
- Stage 1の承認・Operation・Contextを流用しない。
- 実所有Subscriber、READY、独立した通知不在、実Target Role、iam:PassRole の対象と events.amazonaws.com への制限を確認。
- read_key は承認済みSecret ARN、VersionId、AWSCURRENT、専用Secrets Clientでのみ実行できる契約。実値を証跡に含めない。
- create_notification は不在とRoleを読取前および送信前に再確認している。ただし read_key 自身の前提証明は authority.require_secret_access 実装に依存する。直接呼出でも最新の前提を必要とする。
- _compare_notification_route は比較Helperであり、このファイルには実呼出がない。create_notification はendpoint一致後も NOTIFICATION_CREATED_UNVERIFIED を返す。これは維持する。
- AWS Source SecretとConnection-managed Secretは別物。DescribeSecretのVersion labelは値の存在・実使用の証明にならない。Stage 2の最終証明はSA05の関連付け契約が必要。
- 公式APIの一部ConflictExceptionに対する一般的な再試行推奨よりも、今回の単回操作・再照合契約を優先する。
5. Confirmed Source Implementation Contracts

次の6件は限定的なSource修正として確定できる。いずれも本調査による変更許可ではない。

共通条件：既存ファイル、既存Writer、既存Guardの範囲のみ。CLI、Offline plan、Activation=false、13目的、既存Journal、Secret非保存を保持。未確認の取得経路を補うためのFixture、任意Callback、新Config、環境変数Fallbackは禁止。欠落・矛盾は既存の固定拒否または送信後の結果不明として処理する。

S01 — AppDynamics Originの取得元統一
- 対象：H3 TrustedVendorOperationHost とA1 Client.__init__。
- 現状：A1:218は os.environ["APPD_CONTROLLER_URL"] を読む。H:476–480、F:216–219はこの環境変数を許可せず、H:985の再確認と衝突。
- 変更：既存Host内にAppD専用の読取Accessorを設ける。引数は必須の正整数application_id。正規Host、bind済み、未消費・未送信、AppDの目的、認証済み観測のVersion 25.11.0、current.application_id、originの一致を _fresh と既存 _endpoint で確認してから doc.origin の文字列のみ返す。
- A1は _operator(host) を先に確定し、この値のみを既存 origin() で検査して self.origin に保持。その後 credentials(self,"appd",self.origin,self.app_id) に渡す。Credential発行前と更新前のチェックは維持。
- Hostが認める既存の小文字HTTPS Originの範囲を広げない。別Port、Path、Proxy、Redirect、環境変数へのFallbackを追加しない。
- P/C/Caller：認証済みHost観測 → Client初期化 → _send/_exchange。HとAを同一変更単位とする。preflight.py は変更しない。
- 受入：許可された最小環境でOriginの入手先が一意。未認証・別目的・別ApplicationはToken取得前に拒否。
- 根拠：P U05/U06、H5、AD3。
S02 — Sonar Assignmentページの厳格な正規化
- 対象：S1 _selected_assignments、_compare_assignments。
- 現状：リクエスト生成と比較は別々。size == 100 に型検査がなく、independent_keys の型・重複を直接制限しない。
- 変更：GET結果を paging object、results listから (pageIndex,pageSize,total,rows) に変換する内部の限定処理。3数値はboolを除く厳密なint。pageIndex は要求値と一致、pageSize=100、total>=0。各行はobject、keyは既存`valid_key`、selectedは厳密なtrue。認可外キー、重複、型不一致、欠落、ページ飛び、総数変動、余剰ページ、行不足を拒否。
- 独立集合は具体的なlistまたはtupleの一意な有効キー列に限定。既存所有集合と対象Projectの明示割当集合との一致を保持。0件でも1ページ目の正規応答を必須とする。見えないために0件となった可能性を別途除外する。
- P/C/Caller：公式Server応答 → _selected_assignments → _compare_assignments。両Helperを同時に整合。既存 sonarqube-state/v1、Offline plan、他APIの`p/ps`は変更しない。
- 出力：既存比較成功または ConfigError。Visibilityの独立供給がないため、Helper成功をMutation許可に直結しない。実Callerへの接続はE05依存。
- 根拠：SQ1–3、P H4。
S03 — Datadog Notification文書参照の修正
- 対象：H2 _vendor_preimage、H3 _observe_vendor。
- 現状：current 内の *_document に対する canonical(value) in digests は、文書参照自身のHashを文書本文のHash集合と比較しており、前回の正式な三要素参照契約と一致しない。
- 変更：notification_absence_document,target_role_document,passrole_document,secret_metadata_document をOwner・Leaseの文書と同じ照合処理に含める。{evidence_ref,raw_sha256,canonical_sha256} 以外の形を拒否。参照先の存在・用途別一意性、authentic catalog、raw bytes、独立canonical、Scope、Subject、Issuer、時刻、期限を比較する。
- Producer：認証済みReaderの documents と context.evidence_catalog。Consumer：既存Host。_vendor_preimage の対象分岐で参照そのものを本文とみなす比較を廃し、呼出側で必ず全4件を検査する。既存の他の`*_sha256`検査を削除しない。
- 出力：正規Subjectの構築成功または固定拒否。文書内部の実効IAMや関連付けの意味検査を、この構造検査で代替しない。
- 受入：欠落、別対象、参照再利用、raw/canonicalのいずれかのHash不一致、期限切れはclaim前に拒否。
- 根拠：P Appendix D §2.3、§3、H2–3、AW1–3。
S04 — Evidence有効期限の一貫性
- 対象：H3 _observe_vendor、before_read、before_send、H4 after_readback。
- 現状：catalogの各 expires_at は取得時には検査するが _until に反映されていない。送信後は主に`_until`とLease Identityを参照する。
- 変更：各 evidence_catalog[ref].expires_at を既存 preflight.timestamp で厳密に読んで、 _until=min(既存上限,全catalog期限,全該当receipt.valid_until) とする。期限の再計算後、外部比較終了後、送信直前、Postcondition前後に now < _until を要求する。
- 既存Approvalのstart/end、TTL、失効チェックを保持し、_JournalHost 全般や既存Handoffの仕様は緩和しない。reader側の失効再取得は別契約。
- Producer：独立catalog/receipt。Consumer：既存のVendor Hostライフサイクル。必須UTC文字列、欠落・不正・期限境界一致は拒否。消費済みは保持。
- 受入：Leaseが有効でも、より短いEvidence期限の経過後は認証付き処理継続またはVERIFIEDを認めない。
- 根拠：P U05/U06、H3–4、C、F。
S05 — AppDynamics Policy更新時の空配列保持
- 対象：A2 reconcile、equivalent、既存 Client.resource 呼出境界。
- 現状：equivalent は events.otherEvents=[] / events.customEvents=[] を許容するが、既存detailから再構成せずdesiredだけを送る。
- 変更：所有確認済みPolicyのPUTだけを対象とする。GET詳細の正整数idは一致確認後に除外。enabled is False を要求。anomalyEvents は欠落、null、厳密な空listだけ許容し、送信時は除外。otherEvents と customEvents は詳細に存在した空listを送信payloadにも保持。未知の追加設定、非空追加イベント、余分なAction、設定欠落、型不一致は拒否する。未承認の設定を削除するための一般的なmergeは禁止。
- 既存desiredの管理対象だけを比較・更新。送信payloadの実際のJSON bytesとHashを一致させ、旧preimage・承認済み差分を検証。verify_inventory と after_readback では同一の管理対象正規化を使用する。POST、Health Rule、全体enable/disableは変更しない。
- Producer：所有済み詳細GET＋`policy()`。Consumer：reconcile → resource → _exchange。Output：完全な許容payloadまたは拒否。
- 受入：既存空配列が失われず、未知・非空設定は上書きされない。更新後も同ID、disabled、管理対象一致。既存の完全比較で表現できないTenant拡張は保留。
- 根拠：AD2、P H5。
S06 — Datadog Secretの取得Version固定
- 対象：D2 read_key と create_notification。
- 現状：VersionStage="AWSCURRENT" のみで取得後 authority.secret_version と比較する。
- 変更：独立承認済みの secret_version を取得前に固定し、AWS API契約のVersionId文字列長32–64、完全Secret ARN、Stage 2、同一Client、最新の通知不在・Target Role/PassRole・Secretアクセス許可を確認。SecretId=approved_arn, VersionId=approved_version, VersionStage="AWSCURRENT" を同時指定。
- 取得後は引き続きARN、VersionId、VersionStages内AWSCURRENT、単一`api_key`、SecretBinary不在を要求。取得後のVersionの再解決・自動再取得は禁止。送信前に同じ承認Version、失効なし、同一Subjectを確認。
- Producer：既存Credential Authorityの非機密Version情報。Consumer：Stage 2の read_key → create_notification。戻り値は既存のメモリ内限定。Stage 1への依存追加なし。本文・鍵値・鍵Hashを出力しない。
- 受入：Version rotation等の不一致で送信しない。成功してもNotificationの実使用Versionは別のRuntime証明を要する。
- 根拠：AW3、P U06/H3。
6. Existing Implementation Already Satisfied

A01–A06の限定事項は再実装不要。
- _VENDOR_ACTIONS の追加・変更不要。DELETE、Unpause、Helix Runtime、汎用HTTP executorを追加しない。
- 同一JournalのMarker構造、承認再取得、Handoff _begin の正規Bound Method制限を維持。
- SonarのProxy拒否、Gate built-in/default拒否、404単独拒否、先頭一操作を維持。
- AppDのメソッド区別、既存の1秒間隔、Token更新後の再確認、disabled制約を維持。
- Sumoの新規ID検査とGET対象構築、既所有Sourceの比較を維持。
- DDのStage別Context、一試行、Stage 1 Secret Clientなし、NOTIFICATION_CREATED_UNVERIFIED を維持。
過去仕様の記述と固定Commitの差異として、Sonar READMEの404説明、AppD/Sumo READMEの環境Credential説明、DD READMEの trusted_context 単純拒否説明は現在のSourceと完全一致しない。旧処理を復活させない。

7. Owner Decisions Required

新規技術判断として確定した必須項目：0件。

O-B11B3-D2-01～05による既存隔離Host、専用Writer、独立Reader、Helix Runtime分離、Datadog独立Readbackは再承認事項に戻さない。

以下は条件付きの将来判断であり、今回の件数には含めない。
- 既存基盤が外部排他・耐Rollback・集約Rateを提供できない場合、現状保留を維持するか、別途正式なArchitecture変更を審議するか。前者は既存方針・安全性を維持できるがActivation不可。後者は機能成立の可能性がある一方、追加Authority・運用・費用・Guard変更の審査が必要。今回の推奨は既存基盤での証明を優先し、それまでは保留。
- Sonarの安定Gate Identityが実際に取得不能と確定した場合、名称＋独立Lifecycle世代管理等の別Identity方式を採用するかは別Decision。Gate名単独への緩和は不可。現時点では正式な外部契約の供給を先行させる。
いずれも実効証明不足をOwnerの承認だけで解消しない。

8. External Contracts Required
ID	提供元と最小契約	解消条件・影響
E01	Host/Security Owner：既存Launcher、実発行者、Principal、Credential version、用途、Scope、期限、失効判定、認証済みチャネル、Clock	4つのcallableが同一発行主体の自己申告ではなく、目的別の実Credentialと結び付く。H/S/A/U/D全体
E02	Reader/Verifier Owner：認証済みRaw取得、独立anchor、証跡の発行者・対象・分類、Inventory取得範囲、取得失敗の扱い	Writer入力と別経路で実状態を取得し、正規文書と承認済み差分を検証。H3–4
E03	Vendor管理者：全変更主体のInventory、既存専用Writerの排他保証、競合単位、Lease発行・更新・失効・交代・復旧規則	対象全経路でWriter競合が実効的に排除され、旧世代送信が禁止される。H3
E04	Host/Storage Owner：同一Store Identity、復元世代、永続化保証、旧Worker隔離、Quarantine・復旧手順	復元・分岐後の使用済みAP/OP再承認を防止。H1
E05	Sonar管理者：実Server/Edition/build、対応Web API、全Project Inventory、Readerの実効権限、Gate安定Identity、全Assignment・所有権・不在証明	取得可能な公開API仕様とTenantの実構成を対応付ける。S1/H2。S02は先行可
E06	Controller管理者：25.11.0適合性、Application IDとAccount、独立Role、実Metric/Action、全Health Rule Writerの共通Rate管理、更新可能Schema	OAuth・一覧・詳細・変更内容・全Clientの上限を確認。A1–2。S01/S05は先行可
E07	Sumo/AWS Owner：Org・Deployment、Hosted Collector、別Read主体、新規ID詳細、Redaction補完、E112とNative非重複、旧Terraform所有権処置	既存Source APIを使った独立詳細照合と単一Writerを証明。U1/H4/B。Native Mappingは別
E08	AWS/DD Owner：Stage別Caller、Subscriber所有、承認主体、Role/PassRole、独立通知不在、Secret Version、Subscriber→Managed Rule、実Credential使用の正式Receipt	D1–2。S03/S06は先行可。Notification実効証明不足時は未検証維持
外部契約のうち、Issuer、Reader、Leaseの実装を任意の関数、型、Hash一致、固定成功値、CLI入力で代用しない。

9. Codex Environment Checks Required
ID	判定	実装時の確認対象・方法	合格／拒否
C01	ENVIRONMENT_CHECK_REQUIRED	実CheckoutでHEAD、Tree、Parent、Worktree、Remote、Branch、実効指示、Trigger、承認期限を再確認	次回正式指定値に一致。差異・不明なら書込み停止
C02	ENVIRONMENT_CHECK_REQUIRED	§13の5ファイルと依存箇所のBlob/Mode、Owner、Guard、許可された目的・Writerを新Decisionと比較	HはGUARD-01 EXCLUSIVE_MAIN_ONLY。4 Clientは未割当を無制限許可と扱わない。許可欠落時は該当変更保留
C03	ENVIRONMENT_CHECK_REQUIRED	既存隔離OperatorプロセスにおけるLauncher、Provider、Reader、Lease、Clock、cleanupの実在と接続を承認済み構成・Sourceで確認	固定Source内の受入口だけでは不合格。提供された実装参照と認証・分離境界が必要
C06	ENVIRONMENT_CHECK_REQUIRED	供給済み非機密Manifestから実Version、許可対象、Credential参照、Receipt Schema、Ledger/Store、基準Inventoryを照合	承認済みScope・Version・Generation・Ownerが一致。Sample、未入力、推測は不可
C04/C05	OUT_OF_SCOPE	Decoder Host・ArtifactはT06	未実施
C01/C02は次回実装時の鮮度と権限確認であり、今回確認した公開APIの再調査要求ではない。

10. Runtime Evidence Required

以下は将来の承認済み取得設計であり、今回は取得していない。
ID	発行元 → 独立取得主体	必要な証跡と取得時点	拒否条件
R01	組織認証・Approval・Credential管理者 → 隔離Host/Verifier	DEV Scope、Principal、Purpose、Target、Version、許可範囲、発行・失効・期限。認証前、更新前、送信直前	別対象、期限切れ、自己発行、失効未確認、Reader/Writer混同
R02	Writer/Storage管理者 → 独立Verifier	Store ID、復元世代、全Worker、Lease ID/epoch、排他的対象、AP/OP消費、未解決Operation。開始から終了まで	世代逆行、別Store、Lease交代・競合、曖昧Marker
R03	Sonar管理主体 → 認証済み独立Reader	実build、全Project・Gate・条件・明示割当、UUID対応、更新前後Snapshot	部分可視性、件数のみ一致、default混同、他Project利用、ID不明
R04	Controller管理主体 → 別API Client	account/application、全Rule/Policy、Detail、Action・Metric、Rate履歴と予約、Response ID、変更後disabled	不明設定、総量不明、異なるOrigin、権限不足、既存設定消失
R05	Sumo管理主体 → 別Read-only Service Account	Collector/Org、作成前ID集合、新規ID、Source詳細、Role・Prefix・Parser、E112非重複	未取得、Redaction未補完、別ID、同一Writer再読だけ、重複
R06	AWS/DD管理主体 → 別AWS Reader/Verifier	Stage別STS、IAM実効性、Subscriber一覧・Tags・Role、通知不在、秘密参照Version、送信後の関連付け・実使用証明	Endpointだけ、Version labelだけ、ConnectionとSource Secretの混同、権限未確定
全Receiptは対象Scope、取得主体、独立Issuer、観測時点、valid_until、失効状態、Operation/Target、Raw・Canonicalの同一性を必要とする。新鮮な観測と単なる過去の管理記録を区別し、欠落時に肯定判定しない。

11. Cross-Task Dependencies
Task	必要な入力	想定出力・不一致時の影響
T04 / SA04	Helix Runtimeの認証主体、継続権限、独立Reader、Generation、失効、Baseline	共通の安全原則のみ共有。Workstationの13操作や単回JournalをLambdaへ転用しない。Runtime未供給ならI04-B未解決
T05 / SA05	Sumo Native/補完の非重複、Collector・Source所有、DD Subscriber/Role/Notificationの正式関連付け	SA01は認証・承認・単回送信と独立Reader境界。Mappingと実効Notification証明が不足すればR02/R03を閉じない
T06 / SA06	TrustedHandoffHostの認証経路、独立Reader、LIVE分類、Reserved refs、Generation	既存Handoff API・Marker不変。E113はTransportに限定。読み取り証拠はMutation Approvalを消費しない
T03 / SA03	AWS実効Role、PassRole、CMK/Grant、Route・送信先制御	Credential取得成功だけで実効IAM・Networkを認定しない。B11B-V06、V04の前提
I08横断照合では、独立観測の取得元とVerifier、認証前の入口、Evidence分類、Writer排他、操作ごとの不変Identityを確認する必要がある。他担当の結論は未推定。
12. Official Reference Register

全資料のAccess Date：2026-12-15 Toronto / 2026-12-16 UTC。SQの公式Source参照は固定Commitに限定し、商用Tenantへの導入証明には使用していない。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
SQ1	SonarSource	SearchAction / Parameters	4df9bb35…	SearchAction.java (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/SearchAction.java#L65-L160)・Parameters (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/QualityGatesWsParameters.java#L39-L53)	define/handle	認可後のtotal、query例外、page/pageSize
SQ2	SonarSource	ProjectQgateAssociation	同上	Query (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-db-dao/src/main/java/org/sonar/db/qualitygate/ProjectQgateAssociationQuery.java#L32-L40)・Mapper (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-db-dao/src/main/resources/org/sonar/db/qualitygate/ProjectQgateAssociationMapper.xml#L6-L25)	membership / selectProjects	selectedは明示的関連、対象はTRK
SQ3	SonarSource	GetByProject / Show / Finder	同上	GetByProject (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/GetByProjectAction.java#L58-L107)・Show (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/ShowAction.java#L68-L147)・Finder (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-server-common/src/main/java/org/sonar/server/qualitygate/QualityGateFinder.java#L43-L82)	応答と実効Gate	default、built-in、Condition ID、Gate ID削除
SQ4	SonarSource	Project/Gate操作	同上	Project Search (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/project/ws/SearchAction.java#L86-L199)・Gate Create (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/CreateAction.java#L77-L124)・CAYC (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-server-common/src/main/java/org/sonar/server/qualitygate/QualityGateCaycChecker.java#L51-L64)・Branch List (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/branch/ws/ListAction.java#L68-L125)	権限、識別子、初期状態	管理Inventory、4条件、自動生成、main
SQ5	SonarSource	Server Web API / Tokens / Quality Gates	Server 2026.1参照	Web API (https://docs.sonarsource.com/sonarqube-server/2026.1/extension-guide/web-api)・Tokens (https://docs.sonarsource.com/sonarqube-server/2026.1/user-guide/managing-tokens)・Gate権限 (https://docs.sonarsource.com/sonarqube-server/2026.1/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates)・Project権限 (https://docs.sonarsource.com/sonarqube-server/2026.1/project-administration/setting-project-permissions)	Authentication/Permissions	Bearer、期限、実効権限の区別
AD1	Splunk	Health Rule API	SaaS 25.11.0	Health Rule API (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/health-rule-api)	Create/Get/Update、Property Details	PUT上限100/min、Metric未検証、readOnly ID
AD2	Splunk	Policy API	SaaS 25.11.0	Policy API (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/policy-api)	Update a Policy、Property Details	完全JSON、空anomalyEventsの処理
AD3	Splunk	API Clients	SaaS 25.11.0	API Clients (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/api-clients)	Generate/Using/Revoke	OAuth、期限、旧Token失効の制約
AD4	Splunk	Application Model API	SaaS 25.11.0	Application Model (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/application-model-api)	Retrieve All Business Applications	ID/name、時間指定による絞込み
AD5	Splunk	Application Permissions	SaaS共通、実版照合要	Permissions (https://help.splunk.com/en/appdynamics-saas/accounts/splunk-appdynamics-saas-user-management/manage-custom-roles-for-splunk-appdynamics/application-permissions)	Application Permissions	Configure Health Rules/Policiesには削除も含む
SU1	Sumo Logic	Source API	v1 Hosted	Source API (https://www.sumologic.com/help/docs/api/collector-management/source-api/)	GET/POST/Rate/PUT	ID詳細GET、Rate、PUT向けIf-Match
SU2	Sumo Logic	Hosted Source JSON	Polling	Hosted Sources (https://www.sumologic.com/help/docs/send-data/use-json-configure-sources/json-parameters-hosted-sources/)	AWS Log Sources / CloudTrail	path、roleARN、paused、生成URL
SU3	Sumo Logic	Roles / Access Keys	Hosted	Role capabilities (https://www.sumologic.com/help/docs/manage/users-roles/roles/role-capabilities/)・Access Keys (https://www.sumologic.com/help/docs/manage/security/access-keys/)	Collectors / Deactivate	Reader/Writer権限、失効反映の制約
AW1	AWS	Security Lake Subscriber APIs	v1 REST	CreateSubscriber (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriber.html)・ListSubscribers (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_ListSubscribers.html)・GetSubscriber (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_GetSubscriber.html)・Tags (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_ListTagsForResource.html)	Request/Response	作成、Pagination、確認範囲
AW2	AWS	Notification / Authorization	現行	CreateSubscriberNotification (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriberNotification.html)・Authorization (https://docs.aws.amazon.com/service-authorization/latest/reference/list_securitylake.html)・Prerequisites (https://docs.aws.amazon.com/security-lake/latest/userguide/prereqs-creating-subscriber.html)	HTTPS / dependent actions	Endpoint応答、TagResource、PassRole、別Role
AW3	AWS	Secrets Manager / EventBridge	現行	GetSecretValue (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)・DescribeSecret (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_DescribeSecret.html)・DescribeConnection (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeConnection.html)	VersionId/Stage、SecretArn	二重指定とMetadata証明限界
AW4	AWS	STS / Boto3 / Endpoints	現行、実SDK要確認	GetCallerIdentity (https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html)・Retries (https://docs.aws.amazon.com/boto3/latest/guide/retries.html)・Endpoints (https://docs.aws.amazon.com/general/latest/gr/securitylake.html)	Identity / total_max_attempts	主体識別、一試行、ca-central-1
L1	Linux man-pages	flock/open/fsync	Linux	flock (https://man7.org/linux/man-pages/man2/flock.2.html)・open (https://man7.org/linux/man-pages/man2/open.2.html)・fsync (https://man7.org/linux/man-pages/man2/fsync.2.html)	Description / Notes	協調Lock、排他的作成、Directory永続化
L2	IETF	RFC 9110	HTTP Semantics	§9.2.2 (https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)	Idempotent Methods	HTTP一般則と本案件の厳格な再試行禁止を区別
追加確認したSonarSource固定Commit内の対応実装：
- Create Project (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/project/ws/CreateAction.java#L88-L197)
- Condition作成 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/CreateConditionAction.java#L55-L98)・更新 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/UpdateConditionAction.java#L57-L98)
- Gate選択 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/SelectAction.java#L47-L104)・Gate一覧 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/ListAction.java#L65-L111)
- New Code設定 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/newcodeperiod/ws/SetAction.java#L96-L189)・取得 (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/newcodeperiod/ws/ShowAction.java#L68-L159)
13. Source Evidence Register

全行のRepositoryは takayuki-ishida-engineer/aws-terraform-portfolio、Commitは 53b654884e472e1f8029566f771d23cb9a6ff5fb。Blob列は主要5ファイルを完全表記、補助ファイルを先頭12桁で表記する。
ID	File Path	Symbol	Line Range	Blob	確認結果
H1	scripts/local-workflow/handoff.py	_JournalHost, TrustedHandoffHost, _claim_approved_operation	638–842	37a959abf2c87f428c6984d93c39a9c4bb6a0d3a	共通承認、Lock、Marker、再読
H2	同上	_VENDOR_ACTIONS, _vendor_preimage	846–901	H1	13操作、DD文書参照の不整合
H3	同上	TrustedVendorOperationHost, bind, _observe_vendor, credentials, before_send	476–507、904–1078	H1	最小環境、認証受入口、Lease、単回送信
H4	同上	after_readback, _consume, main	1080–1121、1687–1701	H1	独立取得への委任、比較、CLIはnetworkのみ
S1	cicd/sonarqube/configure_project.py	Client, plan_calls, _selected_assignments, _compare_assignments, read_state, reconcile, main	144–192、195–347、350–375	29ac5f1303ec507f7a49f4ab2d17192f7aaa0b2d	Helper未接続、対象限定、404拒否、一操作
A1	cicd/appdynamics/configure_controller.py	origin, Client.__init__, _send, _exchange, resource	173–311	caefd51f082fc8d31aa7bb97ac27fe33d2e926ae	環境Origin、OAuth、プロセスRate
A2	同上	health_rule, policy, equivalent, reconcile, main	108–170、314–428	A1	完全更新、空配列、disabled、詳細再取得
U1	cicd/sumologic/configure_source.py	build_desired, Client.request, reconcile	15–34、108–125、141–205、220–282	81e372c82575dfd2678628b28b0355a9b565dca2	固定Origin、作成、新規ID、既存ID比較
D1	cicd/security-lake/configure_datadog_subscriber.py	_Stage, trusted_context, clients, inspect_subscribers	122–170、184–319	678a0c3c9d8436aa7e2fdd6caade688b09ad248a	同一Context、STS、Scope、Pagination
D2	同上	create_subscriber, read_key, _compare_notification_route, create_notification, main	322–471	D1	2 Stage、未接続Helper、未検証維持
F	scripts/local-workflow/preflight.py	canonical, timestamp, _TF_HOST_ENV, git_identity	106–111、216–248、325–333	26575f77b29f	Canonicalと許可環境、Source Identity
B	scripts/ci/draft_interface_binding.py	_anchored, _audit_service, _sec_records, bind_security_runtime, bind_elastic_detection	94–99、345–377、1997–2038、4965–5011、5102–5149、5327–5361	48786dbf77ed	E112保留、OFFLINE比較、Activation不可
C	infra/catalog/interfaces/contracts.json	interface_trusted_context_schema	4794–4956、5148–5158、5516–5529	5f3876099895	Evidence class/status/expiry、reviewed trees
X	infra/services/dev/ca-central-1/external-services/main.tf	datadog, sumologic, Module、Output	72–139、229–268、603–620、667–691、833–871	d2898b2d6238	M2a、補完Source抑止、候補出力
X2	infra/services/dev/ca-central-1/external-services/technology-selection-input.tf	selection、blockers	44–76、116–119	e1ec0b85c735	非重複性とNative経路保留
R	infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf	audit_service_reference_candidate, security_lake_reference_candidate	295–365	bf19830f64f3	広いTrail Prefix、SQS候補
T1	infra/modules/sumologic_integration/outputs.tf	cloudtrail_source_candidate	16–32	85e834107f34	補完用非機密候補
T2	infra/modules/datadog_integration/outputs.tf	security_lake_ingestion_candidate	26–41	91ea88d6cdfc	Integration Role、NOT_READY
O	infra/catalog/ownership.json	writer_catalog	11–15、4422–4431	6699e321f6fa	設計上のWriter、GUARD-01
G	AGENTS.md	authority / control	3–43	f5fda22fc8c7	現行Owner指定方針、個別権限、競合停止
W	scripts/local-workflow/run.py	handoff import / call	63、539	c1a67780ab31	Vendor Launcherではない
W2	cicd/github-actions/image-supply-chain.workflow-candidate.yml	SonarScanner	118–130	15f270522ebb	Scannerと設定Writerは別
K	kubernetes/gitops/alternatives/credential-delivery/resolve_delivery.py	_route_blocker	161–175	1b448a34e35f	OTIS cutoff、OTIG保留
E	ops/lambdas/event_forwarder/forwarder.py	Helix authority入口	651–662	74e3a6cd2c65	Lambda Runtimeは別契約
SC	cicd/sonarqube/project-config.json	desired	4–24	8efda107c96f	3 Project、4条件
AC	cicd/appdynamics/controller-config.json	config	2–16	59ef334d7869	実Application等未入力
UC	cicd/sumologic/cloudtrail-source-config.example.json	config	2–14	c776e23a1ab8	実Collector等未入力
DC	cicd/security-lake/datadog-subscriber-config.example.json	config	2–20	c0a7e7b177f4	Fixture、実Identity非供給
14. Unresolved Issues and Blockers
Blocker	対象・未解決理由	取得済み根拠	最小解消条件 / Owner	先行可能
X01-B01	正規Launcherと独立Authorityの実装未確認	H3,H4,W,B,C	既存実装参照、発行元、実行境界、用途別認証契約 / Host・Security	S01、S03、S04
X01-B02	全変更経路の排他と復元耐性が未証明	H1,H3,L1	同一Storeの独立耐復元証明、全Writer制御、Lease失効・復旧 / Host・Vendor管理者	既存Journal保持
X01-B03	Sonar全件Visibility・安定Gate Identity不足	S1,SQ1–5	実版とEdition、独立母集団、全Assignment・安定管理Identity / Sonar管理者	S02
X01-B04	AppD実版、全集約Rateと実対象不足	A1–2,AD1–5	既存共通制御、実Application、Metric、Action、Role / Controller管理者	S01、S05
X01-B05	独立Sumo Reader・E112 Scope不足	U1,H4,B,R,X,SU1–3	Reader実装と非重複証明、旧所有権処理 / Sumo・AWS	新規ID対象生成は充足済み
X01-B06	Stage別IAM・通知関連付け・実Credential使用未証明	D1–2,H2,AW1–4	専用Session発行、独立Read権限、通知不在、実使用Receipt / AWS・DD	S03、S06
15. Self-Review and Verification Results
- T01-01～06、指定13操作、Producer/Consumer/Caller、承認・認証・排他・Journal・再照合を確認。
- 指定5ファイルだけでなく、Binder、Catalog、Terraform Producer、Workflow候補、Guard、関連HostとRuntime入口を確認。
- 前回仕様のH/G優先関係と、MASTER POLICY v19.1のPhase 02、安全・権限制約を適用。
- Sonarの公式Sourceと配布ServerのVersion、AppD 25.11.0とTenant、Writerの読取と独立Reader、通知Endpointと実Credential使用を分離。
- 公開仕様と固定Sourceだけで具体化できる限定変更を6件抽出した。外部Authorityの存在・実効性をSource_READYとはしていない。
- 公式情報の追加調査だけで解消できると特定した重要な未処理事項は、今回の担当範囲では残っていない。
- 実装、ファイル作成・編集、Source実行、テスト、Terraform操作、AWS/EKS/SaaS実環境、Credential、Secret、Token、Handoff、承認消費、外部への問い合わせは実施していない。
16. Errors and Deviations
- SonarSourceで商用配布Version名 2026.1.0.119033 を同名Git refとして取得する要求は404。実在する公式Commitと前回指定Blob一致を使用した。商用配布版への等価性は未確認。
- 一部の公式文書旧URL・候補Source Pathは404または本文未返却。該当する現行公式URL・固定Source Pathを再取得した。
- 一部READMEの説明が現在のSourceに追随していないため、前回確定仕様と指定Commitの処理を優先した。
- 固定Treeの取得と関連候補の静的照合は実施済み。動的なRepository外Host連携の存在・実効性は未確認。
- 前回仕様書の原本SHA-256独立再計算および実装用Checkout確認は未実施。
- 指定範囲を変更する代替実装、追加委任、実環境確認は行っていない。
17. Final Research Status
Classification	Count
ALREADY_SATISFIED	6
SOURCE_READY	6
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	8
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	0
Total	30
UNVERIFIED=0 は、取得不能な実環境情報がすべて確認済みという意味ではない。未充足の各項目について、必要な外部契約・環境確認・Runtime Evidenceの種類を特定できたことを示す。

T01調査結果：READ_ONLY_RESEARCH_COMPLETED_WITH_OPEN_CONTRACTS

I05-A：PARTIAL_COHERENT
I05-B：PARTIAL_COHERENT
Runtime：RUNTIME_NOT_VERIFIED

追加の公開情報・固定Source調査だけで解消可能と特定した重要課題は残っていない。残存項目は、既存の認証済みHost・外部契約の供給、正式な実装権限、実環境での独立証明に依存する。
T02 — SA02｜GitHub Publisher / JFrog / CI-CD Security 調査報告書

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-01
Task ID	T02
Subagent ID	SA02
Assigned Scope	X09・X10・OD-02 / I06-A・I06-B・I06-C
Execution Status	RESEARCH_COMPLETED_WITH_EXTERNAL_BLOCKERS
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
対象ブランチ	claude/preimpl-option-c-20261211
固定Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
固定ソース	調査対象Commit (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
調査日	2026-12-15 Toronto / 2026-12-16 UTC
適用範囲	Phase 02、DEV、ca-central-1、26 roots、6 KMS Domain、M2a、Q3、Kustomize=false
固定Commitのrecursive treeは2,138 entries、truncated=false。対象ファイルと関連Producer／Consumer／Callerを固定Commit指定で取得した。可変ブランチを代用していない。

参照資料：
- Pasted text(5).txt 全2,605行
- AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf v19.1、全11ページ
- Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md 全2,553行。特に§0.1、U07〜U09、Part I §5〜6、Part II §11、Appendix D・E2・Gを照合
- 前回仕様書の指定SHA-256：857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。本文取得済み。原本バイト列の独立再計算は未実施
- 公式資料は§12、固定ソースは§13に記載
取得できなかったものは、実際のGitHub設定、AWS IAM／ECR／CodeBuild／EKS状態、JFrog契約・Version・実応答、認証済みRunner／Verifier、実Artifact、Registry実効権限、承認済み独立Authorityである。これらは今回の実環境アクセス禁止対象または未供給契約である。

実装、ファイル作成・変更、テスト、CI実行、認証、Credential取得、実環境照会は実施していない。

2. Executive Summary

OD-02のAWS公式対応可否は解消した。 AWS IAMはGitHub Actionsの`repository_id`と`ref`をTrust PolicyのCondition Keyとしてサポートする。既存の`aud`・`sub`を維持し、独立取得したRepository IDと承認済みRefを対にして追加する設計が成立する。

ただし、固定ソースにはこの対を既存IAM ProducerとComparatorの双方へ独立供給する契約がない。現時点でTrust Policyを変更してはならない。

X09の主要BlockerはUsernameの供給契約である。 JFrog Platform Provider v2.2.11では、現行の`applied-permissions/groups:方式にtoken_spec.username`は適用されない。CLIがUsernameを出力できることは、REST Token Exchangeが同じUsernameを必ず返すことの証明ではない。現行拒否は維持すべきである。

X10では、既存比較処理の進展と認証済みEvidence取得経路の未成立を分離した。 前回指摘されたFlux引数欠落、JFrog JWT Subject Fallback、共通BundleのAnchor上書きは固定Commitで修正済みである。一方、実効権限、独立Verifier、署名済みProvenance、脆弱性Policy実評価、Bootstrap実効RBACは未成立である。

追加で重要な設計矛盾を特定した。
1. ECRの`IMMUTABLE`とCosign v2.6.6の逐次Legacy Attestation更新が衝突する。
2. EKS managed Argo CDのCluster ARN指定と現行RendererのHTTPS限定検査が整合しない。
3. Promotionの比較結果でcurrent v4必須条件とSecurity Blockerの集約が不足する。
4. ArtifactのRepository Generationと同一Bundle内の該当Producer Generationの直接一致検査が不足する。
5. BootstrapのCluster ARN・Issuerが、既に束縛されたE055／E057の実値と直接照合されていない。
独立して確定できるSource変更はS01〜S04の4件。I06-A/B/CおよびB11B-C01/C02/C03を完了へ昇格させる根拠はない。

3. Investigation Coverage
ID	調査項目	調査結果	判定	Evidence ID
A01	OD-02既存Trust	exact aud・sub、既存IAM Ownerを確認	ALREADY_SATISFIED	P01–03,O01–03
A02	選択済みECR権限	Application／Mirror分離、選択時StartBuildなし	ALREADY_SATISFIED	P01–05
A03	JFrog Fallback	JWT Subject由来Username推測を削除済み	ALREADY_SATISFIED	P06
A04	Build／Post／Bootstrap分離	_roles、_proof、同一raw Bundle比較を確認	ALREADY_SATISFIED	P07–08
A05	Flux引数・共通Anchor	Evidence引き渡し、Anchor分離済み	ALREADY_SATISFIED	P08–09
A06	Promotion側別参照	source_ref／target_ref、別Observation・Approvalの基本分離済み	ALREADY_SATISFIED	P07,P10
S01	Token応答最低限検査	HTTP 200、単一Object、非空String検査を追加可能	SOURCE_READY	P06,O07
S02	Artifact Generation	同一Rootの束縛済みGeneration照合を追加可能	SOURCE_READY	P07–08
S03	Promotion比較結果	v4必須、両側Security Blocker集約を追加可能	SOURCE_READY	P07,P10
S04	Bootstrap Cluster照合	E055／E057のARNとIssuer直接照合を追加可能	SOURCE_READY	P07–09,O18
D01	Attestation保存方式	Legacy逐次更新とImmutableの衝突	OWNER_DECISION_REQUIRED	P04–05,P11–13,O10–13
D02	managed Argo CD宛先	HTTPS限定とEKS登録Cluster識別子が不整合	OWNER_DECISION_REQUIRED	P14–16,O17
X01	Repository ID／Ref供給	公式取得元確定、承認済み対の既存経路不足	EXTERNAL_CONTRACT_REQUIRED	P01–03,P07,O01–05
X02	JFrog Username	現行Group MappingのREST Username保証なし	EXTERNAL_CONTRACT_REQUIRED	P06,P17–19,O06–09
X03	JFrog実効権限	全Mapping・Group・Permission・License契約不足	EXTERNAL_CONTRACT_REQUIRED	P17–19,O06–09
X04	Trusted Runner	外部Reader・Approval・Credential Broker契約不足	EXTERNAL_CONTRACT_REQUIRED	P03,P07,P11,P20,O04–05,O19
X05	Artifact Independent Verifier	署名／SBOM／Provenance／Policy Receipt不足	EXTERNAL_CONTRACT_REQUIRED	P07,P11–13,O11–15
X06	Promotion時系列	Copy前AuthorityとCopy後存在証明の別契約不足	EXTERNAL_CONTRACT_REQUIRED	P10,P21,O10–13
X07	Bootstrap実効RBAC	認証済みCluster・RBAC・Mirror・Policy Reader不足	EXTERNAL_CONTRACT_REQUIRED	P08–09,P14–16,P22,O16–18
X08	Release／Rollback／Render／APM	認証済み各Operation取得・引き渡し不足	EXTERNAL_CONTRACT_REQUIRED	P07,P14,P23–24
C01	Checkout統制	次回実装環境限定	ENVIRONMENT_CHECK_REQUIRED	G01
C02	Writer／Mode／Caller	実装時統制の確認が必要	ENVIRONMENT_CHECK_REQUIRED	G01,P01–24
C03	Authority接続	実際の接続確認が必要	ENVIRONMENT_CHECK_REQUIRED	G01,X01–08
C04	Worker Host	実Host未確認	ENVIRONMENT_CHECK_REQUIRED	G01
C05	Artifact Qualification	実Artifact未確認	ENVIRONMENT_CHECK_REQUIRED	G01
C06	承認済み非機密資料	正式な供給資料の確認が必要	ENVIRONMENT_CHECK_REQUIRED	G01
R01	GitHub・IAM実効Trust	実設定と実行時証跡が必要	RUNTIME_EVIDENCE_REQUIRED	O01–05
R02	JFrog Exchange／Entitlement	実Tenant証明が必要	RUNTIME_EVIDENCE_REQUIRED	O06–09
R03	Runner／CodeBuild	実行主体・Override・Credential経路証明が必要	RUNTIME_EVIDENCE_REQUIRED	O04–05,O19
R04	Artifact実在・Policy合格	独立取得・署名検証・評価が必要	RUNTIME_EVIDENCE_REQUIRED	O10–15
R05	Promotion両側	Authority・Copy・Target再取得が必要	RUNTIME_EVIDENCE_REQUIRED	O10–13
R06	Bootstrap／Argo／Release	実効権限・実体・選択状態が必要	RUNTIME_EVIDENCE_REQUIRED	O16–18
4. Detailed Findings

F01 — OD-02 GitHub Publisher Trust

関連：I06-A、B11B-C02/C03、A01/A02/X01/R01。

既存Producer：
- infra/services/dev/ca-central-1/registry/delivery.tf
- infra/modules/delivery_pipeline/main.tf
- aws_iam_role.publish
- aws_iam_role_policy.publish
固定ソースはGitHub OIDC Providerを作成または既存ARN参照し、sts:AssumeRoleWithWebIdentity、StringEquals、aud=sts.amazonaws.com、exact subを使用する。選択済みApplicationは`codebuild:BatchGetBuilds`のみで、Legacyの`application_registry == null`の場合と区別される。JFrog LaneはECR書込みGrantを除外する。github_publish_role_arnはJFrogでnullとなる。

現行の`github_oidc`入力には`existing_provider_arn`と`subjects`があるが、Repository IDと承認済みRefの対はない。_build_securityは`repository_id`を正整数文字列として検査するだけで、GitHub独立Readerの結果と直接照合していない。refs/heads/mainは現行候補値であり、Owner承認記録の代用にならない。
OD-02正式実装契約
AWS公式のGitHub Condition Key表で、repository_idと`ref`はTrust評価時に利用可能、Sessionへの引継ぎは不可。

各承認済みTupleにつき、既存`Principal`・`Action`・`Effect`を維持し、次の4条件を同じ`StringEquals`に置く。
Key	値
token.actions.githubusercontent.com:aud	sts.amazonaws.com
token.actions.githubusercontent.com:sub	既存の承認済みexact Subject
token.actions.githubusercontent.com:repository_id	独立取得した`^[1-9][0-9]*$`の文字列
token.actions.githubusercontent.com:ref	独立承認された完全なGit Ref
複数Tupleは組合せを崩さない独立Statementとする。同一Condition Keyの複数値はORであり、Subject一覧とRef一覧を独立配列にすると未承認組合せが生じる。Wildcard、IfExists、部分一致、空値、暗黙のDefault、作業ブランチの流用は禁止。

取得元：
1. GitHub REST GET /repos/{owner}/{repo}の数値`id`を正規化した10進文字列。node_id、Repository名、Caller申告、Workflow変数は代用不可。
2. full_name、owner.idと承認済みRepositoryとの一致。改名・Transfer・削除後の再作成は再照合対象。
3. RefはOwnerの署名または独立認証された承認記録が正本。Git Referencesの対象SHA、Git Commitのtree SHAを取得し、承認対象と照合。
4. Workflowの`workflow_ref`、workflow_sha、当該CommitのWorkflow実バイト列のSHA-256、実行Run ID／attempt、Checkout Commit／Tree、Workspaceの清浄性を別々に照合。job_workflow_refはReusable Workflow用であり、一般Workflowの`workflow_ref`と同一視しない。
5. image-publishのEnvironment Protection、許可Branch／Tag、Reviewer、自己承認制限、管理者Bypass設定、実際の承認履歴を独立取得する。
GitHub.comでは2026-07-15より後に作成されたRepositoryやImmutable Subjectへ移行したRepositoryで、Owner ID・Repository IDを含むSubjectが使用される。現行Subject形式と異なる可能性がある。既存正規表現は`@`を含む形式を許容しない。実際のSubject形式未確認のまま書換え、移行、両形式許可を行ってはならない。

IAM Readerは`GetRole`、Provider、Inline／Attached Policy、Permissions Boundary、Session制限、Repository Policy、SCP／RCP等の適用範囲を確認する。URLエンコードされたPolicyはSDKの既処理状態を確認し、二重Decodeを禁止。Provider URLのAPI表現と完全Issuer URIを明示的に対応付ける。

結論： 条件の技術仕様は確定。既存ProducerとComparatorへの承認済みTuple注入経路は未確定。OD-02の再承認ではなくX01の解消が必要。現Trustを維持する。

F02 — X09 JFrog Authentication

関連：I06-A/B/C、B11B-C02/C03、A03/S01/X02/X03/R02。

固定ソース上の契約：
項目	値
Provider	<project>-dev-github
Issuer	https://token.actions.githubusercontent.com
GitHub OIDC Audience	jfrog-<project>-dev
Permissive	false
Mapping	<project>-dev-publish、priority 1
Subject	repo:<reviewed_repo>:environment:image-publish
Workflow	<reviewed_repo>/.github/workflows/image-supply-chain.yml@refs/heads/main
Group	<project>-dev-ci-publish
Token Scope	"applied-permissions/groups:""<project>-dev-ci-publish"""
Token Audience	jfrt@*
Lifetime	300〜3,600秒、既定3,600秒
Repository	<project>-dev-docker-local
Include	**
Actions	READ、WRITE、ANNOTATE
Auto-join／Admin	false／false
**はRepository全体の許可であり、synthetic-appと`dbt`のパス分離を証明しない。Mirror、Read、Promote、Cluster Pullは別Identityとして維持する。

oidc.shのCLIはJFrogの3引数だけを受け付ける。内部`jfrog_login`は追加の承認済みURL・Provider・Audience・UsernameがなければGitHub Token要求前に停止する。これは意図された安全側の停止であり、単なる引数追加で解除してはならない。

JFrogのREST APIは`POST /access/api/v1/oidc/token`、Token Exchange Grant、ID TokenのSubject Token Type、subject_token、provider_nameを定義する。しかし現行Group Mappingで必ず非空Usernameが返る保証を確認できない。

JFrog Platform Provider v2.2.11は、Group Scopeでは`token_spec.username`が適用対象外であることを明記している。またGroup ScopeのMappingはProject ScopeではなくGlobalとなる。

CLIのUsername出力仕様、CLI内部の処理、REST応答契約は区別する。JWT Subject解析、Token内部情報、GitHub actor、Group名、Provider名からUsernameを組み立てない。
認証拒否解除の最小条件
- 正確なArtifactory／Access Version、Edition、SaaS／Self-managed、使用License。
- 現行Group ScopeでのDocker Registry認証Usernameが、正式なREST応答または別の承認済み公式Identity Readerから一意に取得できること。
- 正式な応答Schema、HTTP Status、フィールド型、UsernameとAccess Tokenの同一主体への結合、Lifetime、Revocation条件。
- 全Mapping・優先順位・Claims・Group・Permission Target・Project権限・追加Entitlementの独立Readback。
- 認証済みCallerから、現行許可経路だけで上記審査済みIdentityを供給すること。
- TLS／CA、承認済みFQDN、O23経路、Direct NAT／Public Fallback禁止を満たすこと。
jfrog/platform ~> 2.2.11、jfrog/artifactory ~> 12.11.14はTerraform Provider制約であり、導入済みServer Versionではない。確認したProvider基準Versionと実際の解決Versionも同一とは限らない。

Cluster Pull側の`registry-pull-credentials.template.yaml`も別途Username取得保証が必要である。PublisherのCredentialやMappingで代用してはならない。
F03 — X10 Trusted Runner／CodeBuild

関連：I06-A/C、B11B-C03、X04/R03。

Workflow Candidateは`ubuntu-24.04`、固定Checkout Action、persist-credentials: false、image-publish、id-token: writeを使用する。これらは候補設定であり、Runnerの独立認証や実効承認ではない。

_build_securityのRunner ReadbackにはRepository、ID、Environment、Ref、Workflow、Checkout、Transportがあるが、保護設定・Workflow・Transport等のHash参照だけでは実効性を証明できない。

image-staticは既存v2比較、image-buildはE104、JFrog時のみE093である。Pre-buildにE056、E135、将来のArtifact Digest、Cluster／Pull Credentialを追加しない。

CodeBuildは`NO_SOURCE`、NO_ARTIFACTS、privileged_mode=false、固定buildspec、専用Service Roleである。JFrog時はSecrets Manager参照のEnvironment Variableがあるため、buildspec内の停止処理だけではCredential取得前の拒否を証明できない。

AWS StartBuildはbuildspec、Environment Variables、Image、Service Role、Source、Artifacts等のOverrideを持つ。実効設定はProject定義だけでは確定しない。codebuild:source.buildspecのConditionのみでは他のOverride全体を統制できない。

必要なTrusted Runner契約：
- 独立したRunner認証主体、Job／Run／Attempt／Runner ID、承認済みRunner GroupまたはHosted Runnerの検証可能な実体。
- 別主体によるApproval、実際のEnvironment保護・Review履歴。
- 実行対象Commit、Tree、Workflow、Action、Build Input、Tool Image Digestの事前固定。
- Credential Brokerは承認済みOperationのみに、最短有効期限・最低権限で発行。
- Artifact Reader、Evidence発行者、Verifier、Approverを自己証明関係から分離。
- CodeBuildについてProject設定、実際のBuild Request、実行結果の`BatchGetBuilds`、Service Role、非機密Override一覧を照合。承認されていない差異は拒否。
- Cancellation、Revocation、再実行attemptの変更、Review失効、Generation変更を再評価する。
既存`TrustedHandoffHost`の存在だけではCI Runnerの認証経路成立と判定できない。

F04 — X10 Artifact Security／Independent Verifier

関連：I06-B/C、B11B-C01/C02/C03、A04/S02/D01/X05/R04。

現行経路：
Function	確認済み	不足
_build_security	Selector、Role、Trust、Inline Policy、JFrog基本設定	独立Identity、実効権限、各Hashの完全な意味検査
_artifact_security	Repository、Digest、Manifest、Descriptor基本型、署名Identity、2種Receipt	実Descriptor Content、署名済みProvenance、Policy合否
_bootstrap_security	E056、E057、Inventory、Ownership	実Cluster対応、RBAC実効性、実Mirror内容
_proof	raw SHA、Approval、Evidence集合、期限、Subject	独立発行元の真正性、各下位文書の完全な意味
_current_phases	選択Root、同一Root前提、Companion再帰	認証済み選択・Route入力、関連権限の実在
_operation_bundle	DEV、正確なPhase集合、同一Context、側別E135	認証済みBundle供給元
bind_security_runtime	元raw Bundle再束縛、Purpose ID、Generation、Security Blocker	実Reader、全目的の実効権限・Credential証明
_proofでは個別文書4,000,000 bytes、合計16,000,000 bytesの制限、raw SHAとOFFLINE／VERIFIED Recordの照合がある。これらは維持する。暗号学的Verifierの代用ではない。

_artifact_securityのReceiptは現在、artifact_digest、repository、predicate_type、issuer、certificate_identityの5項目比較である。Receiptの存在だけでは署名検証、Predicate内容、脆弱性Policy合格を保証しない。
必要なArtifact判定契約
1. 選択済み実Application Repositoryから独立ReaderがDigest指定でManifest原本を取得。sha256(raw bytes)と参照Digestを一致させる。
2. OCI Manifest／Indexまたは許可済みDocker形式のDescriptorについて、参照実体のMedia Type、Size、Digest、Platform、全選択対象の閉包を照合。不完全なIndexや未確認Layerは不合格。
3. Signatureと各Attestationの実署名、Identity、Issuer、証明書、署名時刻、Trust Root、Transparency Evidence、対象Digestを独立検証。
4. CycloneDX Predicateは`https://cyclonedx.org/bom`、Vulnerability Predicateは`https://cosign.sigstore.dev/attestation/vuln/v1`。内部Aliasだけで判定しない。
5. ProvenanceはBuilder Identity、Invocation、Repository、Source Commit／Tree、Materials、Build Input、Output Digestを署名された実証跡で結合。SLSA v1.2は参照モデルであり、SLSA Level達成を認定しない。
6. SBOMはSchema Version、対象Components、対象Platform、完全性、実Digestとの対応を確認。
7. Vulnerability PolicyはPolicy ID／Version／SHA-256、Scanner Version、DB Version／更新時刻、対象範囲、Severity、例外ID／承認／期限、実評価結果を独立発行する。現在のHIGH／CRITICAL、ignore-unfixed=false、期限付き例外契約を維持する。
8. Verifierが承認済み実体を取得して評価し、同一Digest・Policy・Generationに対する明示的PASSを発行するまで拒否する。単なる`verified=true`を受け入れない。
9. Artifact Generationは既存の`reviewed_commits`、reviewed_commit_trees、LOCAL state registryに加えて、同一Bundleの当該Producer Generationと一致させる。
WorkflowのPre-push TrivyはローカルTagと`trivy.yaml`を使用する。一方、Post-pushのCycloneDX／cosign-vuln生成はDigest参照だが同じ`--config`を指定していない。生成結果が同一Policyを通過した証明ではない。Trivy v0.77.0のcosign-vuln出力だけではDBの実体・鮮度を十分に証明できない。
新規重大Finding：Legacy AttestationとImmutable Repository
aws_ecr_repository.thisは全対象で`image_tag_mutability="IMMUTABLE"。DEV Registryのnew_purposes`は現在空集合を強制するためApplication Repository自体も未登録である。

CandidateではCosign v2.6.6でCycloneDX、次にVulnerabilityの2回の`cosign attest`を実行する設計となっている。

同Versionの公式Sourceでは新Bundle形式の既定値はfalseで、Legacy Attestationは同一Subjectの`.att`タグを使用し、既存集合に追加したManifestを書き戻す。ECR IMMUTABLEは同一Tagの異なるManifestへの更新を拒否する。

したがって、現在の逐次方式はApplication Repositoryが登録された後も、そのままでは両Attestation保存を保証できない。ECRのMutable化、例外追加、削除許可付与による回避は推奨しない。

JFrogでもDELETE／Overwrite権限を明示付与していないため、同様の更新が成立する前提を置けない。ただし実Tenantでの同一挙動は未確認。
F05 — Promotion

関連：I06-B/C、B11B-C01/C02/C03、A06/S03/X06/R05。

promote.pyは環境順序、Registry、Project、Purpose、Digest、Signer Identityを検査し、promotion-sourceと`promotion-target`を分けている。_artifact_securityおよび`_operation_bundle`も側別参照を使用する。

残存する問題：
- inspect_promotionは比較成功Statusと非活性だけを見ており、current v4の`comparison_kind`を明示確認しない。
- 一方がBLOCKEDの場合、他方で取得済みのSecurity Blockerを結果に残さない。
- _requestsの側間参照検査はOperation・Security・ArtifactおよびDocument Key中心であり、Profile／Selection／Bundle内全参照の統一した側間分離を保証する契約が不足。
- ECR／JFrogのPromotion PlanはSignatureとCycloneDX検査を含むが、Vulnerability AttestationおよびPolicy再評価が揃っていない。
- Cosign v2.6.6の`copy`に渡すTargetが裸のRepositoryである。標準Tag解決とDigest指定のTarget Authorityは別問題であり、実コピー対象を再確認する必要がある。
- Legacy Signature／AttestationのコピーとOCI Referrersの完全移送を同一視できない。Missing対象の扱いを含め、コピー成功だけでは全証跡移送の証明にならない。
必要な時系列：
段階	必須条件
Source比較	実在するSource Artifact、Digest、全証跡、Source Approval
Copy前Target	Target Repository、Owner、書込み主体、許可範囲、競合防止、Target Approval。未コピーArtifactの存在は要求しない
Copy	独立した監査可能なOperation ID、固定Plan、対象Digest、移送対象集合
Copy後Target	Targetから再取得したManifest・Descriptor・Signature・Attestation・Provenance、独立Verifier評価
Release	Target Evidenceと独立承認の成立後のみ判定
既存Subjectの意味を変更せず、新しいCopy前AuthorityとCopy後Evidenceの契約を別途承認する必要がある。STG／PRODは非活性のまま維持する。

F06 — Flux／Bootstrap／Argo／Release

関連：I06-B/C、B11B-C01/C03、A05/S04/D02/X07/X08/R06。

render_flux_tenancy.pyは`evidence_documents=None`を受領し、同一Objectを`sc.require_trusted_selection`へ渡す。Appendix G1の引数欠落は解消済み。

flux-tenancyはE102、E055、E056、E057等の該当前提を使い、Application指定を拒否する。E135／Application Artifact／Pull CredentialをBootstrapへ混入させない。

現行`_bootstrap_security`ではCluster ARNのPrefix、IssuerのHTTPS、Cluster UIDの非空性を確認するが、E055／E057の値との完全一致検査が不足する。S04で独立解消可能。

E056は`locked_repositories`の実値をSelectorから取得する一方、inventory_sha256はPayload由来の値を引き継ぐ。_sec_registryの`digest(repos)`と、独立したImage Lock全体の正当性・実Image完全性は別である。

固定Image LockのLegacy Mirror対象は`istio-pilot`、istio-proxy、lbc。他のAddonやApplicationのMirror所有権をこれだけで認定しない。
Bootstrap実効RBAC証明条件
- EKS Cluster ARN、Endpoint／CA Identity、OIDC Issuer、作成Generation、独立したCluster識別情報。
- 通常のEKS Clusterで`Cluster.id`を普遍的なUIDとして仮定しない。公式APIでは同Fieldに適用範囲制約がある。
- Namespaceの実名、UID、Owner、PSA、Policy、Quota、LimitRange。
- ServiceAccountの実名、Namespace、UID、Token Mount設定。
- RoleとRoleBindingの完全なRules、roleRef、Subjects、対象Namespace。
- ClusterRole／ClusterRoleBinding、集約Role、Group所属、EKS Access Entry／Access Policy等を含む加算的権限全体。
- Flux Controllerの実Image Digest、引数、--no-cross-namespace-refs、--default-service-account、実際のImpersonation先。
- Platformの`kustomize-controller`、Application／Data Reconciler、Release Reconcilerの分離。
- flux-unprivilegedの無権限性、保護されたBootstrap Writer、Controller側の広い権限をWorkloadが利用できないこと。
- Mirror Owner、実Digest、実Content、Admission Policy、例外、対象Namespaceの一致。
Flux chart 2.20.0のCandidateは`multitenancy.enabled=true`であるが`privileged=true`も維持する。Controllerの広い権限が消滅するわけではない。Release Reconcilerには`flux-system`内ConfigMap権限があり、名称単位の制約を現状から推定できない。

現行M2a／Kustomize=falseではFluxの活性化不可。sample-apiのRenderもKustomize要件で拒否される。すべての`dbt`操作に同じ制約を無条件適用することは適切でない。
Argo CD
現行RendererはAppProjectに完全な`sourceRepos`、sourceNamespaces、Namespace別Destination、Cluster Resource禁止、ConfigMap／Service／Deploymentの許可、手動Syncを設定する。Bootstrap WriterとWorkload Sync Writerの出力も分離されている。

しかし、render_workloads.pyと`selection_contract.py`の双方がCluster指定をHTTPSに限定する。EKS managed Argo CDの公式契約は登録済みCluster名の`destination.name`、またはEKS Cluster ARNの`destination.server`である。通常のKubernetes API HTTPS URLをそのまま許可する設計とは整合しない。

さらに登録Namespace、E058、E059、E060、実Access Policy、Repository Accessが未成立。argocd_capabilityは現在Fixture限定であり、実環境承認の証拠ではない。
Release／Rollback／APM
release_lock.pyの`record`、rollback、candidate_change、_release_inputs、_mapping、require_apm_materializationと各Rendererは既存Guardを維持する。

必要な追加契約は、Operation別の独立Observation、Lock原本Hash／Object Hash、現行履歴、実際の選択Artifact、Render Inventory、対象Commit、許可された変更Path、APMの別Approval・Route Evidenceである。

Rollbackは履歴上のDigestであることだけでは不足する。現在の失効、Trust、Vulnerability Policy、Artifact実在性を再評価する。過去の合格Receiptを無条件で再利用しない。

F07 — Producer／Verifier／Consumer／Caller対応表
Stage	Producer／取得主体	独立Verifier／Authority	Consumer／Caller	状態
GitHub Trust	GitHub REST、Owner承認記録	GitHub Security Reader	registry/delivery.tf → delivery_pipeline → _build_security	ID／Ref供給不足
ECR Permission	IAM／ECR API	AWS Security Reader	_build_security	実効性未証明
JFrog Identity	Access OIDC／Mapping	JFrog管理Reader	jfrog_login、_build_security	Username未確定
Static	Selection／Profile	承認済みSource Reader	inspect_operation	比較限定
Build	Trusted Runner／Registry Producer	CI Approval Authority	_proof → _build_security	Reader未接続
Post Artifact	Registry独立Reader	独立Verifier	_artifact_security	実証跡不足
Security	Security／Credential Reader	Security Authority	bind_security_runtime	比較限定
Promotion	Source／Target別Reader	両側別Approver	_requests → inspect_promotion／`execute`	非活性
Bootstrap	EKS／Mirror／Policy Reader	Platform Security Authority	_bootstrap_security → Flux Renderer	実効RBAC不足
Release	Lock／Git／Registry Reader	Release Approver	candidate_change、_mapping、render	非活性
APM	選択済みAPM／Route Reader	APM／Network Authority	require_apm_materialization	未接続
Argo	登録Cluster／AppProject Reader	Platform Owner	render_workloads.render	宛先契約不整合
5. Confirmed Source Implementation Contracts

以下は追加の外部調査を必要としない防御的な比較強化である。変更権限、実行権限、環境適合性は含まない。

S01 — JFrog Token Exchange応答の最低限の型・Status検査

対象： cicd/github-actions/scripts/oidc.sh、jfrog_login、L59–79。

現状は`curl --fail`と`jq -er '.access_token'`で、HTTP 200以外の成功応答、非Stringの値、空文字列等の拒否が十分でない。

変更契約：
- 既存CLIの3引数制限、独立承認済み引数照合、TLS制約、URL制約、既存POST先を維持。
- 既存`curl`でBodyと実HTTP Statusを分離して取得し、Statusが厳密に`200`の場合のみ次へ進む。通信失敗、Redirect、204、4xx、5xxは拒否。
- 既存`jq`のSlurp入力でJSON値が厳密に1個かつObjectであることを検査。
- .access_token、.usernameは必須String。空文字列、空白、制御文字、改行を含む値を拒否。usernameは既存`approved_username`と完全一致。
- 両値の検査完了前に`export_masked`を呼ばない。
- 失敗時は非機密の固定理由だけをstderrへ出し、非ゼロ終了。応答、Token、Username、JWT、Authorization Headerの出力禁止。
- CLI追加、JWT Decode、Username補完、別Endpoint、Fallback、Credential保持期間変更は禁止。
Producerは現行REST応答、Consumerは既存`export_masked`、Callerは同Scriptの`jfrog`分岐。Writerは既存CI Script Ownerだけ。依存は既存`curl`／`jq`。同時変更必須ファイルなし。

受入条件：欠落、null、数値、真偽値、Object、配列、空白、複数JSON値、Username不一致、非200をすべて拒否。承認済み値が未供給なら現在と同じくToken要求前に拒否する。

これは応答の最低限検査であり、重複JSON Keyの完全検出、正式なUsername契約、外部応答の真正性はX02に残る。根拠O06–09、P06。

S02 — Application Artifact Generationの同一Bundle直接照合

対象： cicd/promotion/selection_contract.py、_artifact_security、L577–583。

現在の`_registry_generation`はReviewed Commit／Tree／LOCAL Stateを確認するが、同一Bundleの該当Root Generationとの直接照合がない。

変更契約：
- _registry_generationの戻り値が`registry`なら`bundle["edges"]["E056"]`、artifactoryなら`bundle["edges"]["E135"]`を用いる。
- 対象Edgeは必須Dictionary、status == "READY_OFFLINE"、producer.rootが当該Rootであること。
- source_commit、source_treeを完全一致、state_identityを既存`binder.digest`で正規化一致させる。
- 既存の`repository_generation`の型、Selector、Reviewed Commit／Tree、LOCAL State検査を残す。
- E056はRegistry Generationの比較にのみ利用し、Application Repository証明には使わない。異なるSelectorのSnapshot Hash同士を一致させない。
- JFrogでE135欠落、ECRでE135混入、Generation差異、対象不明、型不正は拒否。
Producerは`_bind_bundle.record`、Callerは`_proof`、Consumerは既存`repository_generation_sha256`を含むSubject。戻り値、Schema、Subject名、Status、Evidence Refは変更しない。WriterはI06の既存Selection Owner。Binderは参照のみで同時変更不要。

受入条件：同じRootでレビュー済みだが異なるCommit／Tree／Stateの混在を拒否し、同一GenerationでSelectorだけ異なる正当な比較は既存検査を継続。E056／E135の役割を交換しない。根拠P07–08、G01、O14–15。

S03 — Promotion current v4必須化とBlocker伝播

対象： cicd/promotion/promote.py、inspect_promotion、L171–186。

変更契約：
- _requestsが返すSource／Target両要求を従来どおり別々に`sc.inspect_operation`へ渡す。
- 各比較結果はDictionary、status == "SELECTION_BOUND_OFFLINE"、activation_permitted is False、comparison_kind == "selection-operation-offline-v4"をすべて必須とする。
- operationは各側の`promotion-source`／`promotion-target`と一致させる。
- blockersはStringのListであることを確認し、両結果から取得できたBlockerを重複排除・昇順化したListとして集約する。
- 不完全、例外、v2／v3、片側欠落、非DEVの現行拒否は`status="BLOCKED"、activation_permitted=False`。安全に取得済みのBlockerは捨てない。
- 比較が両側成立した場合だけ既存`source`／`target`結果を返し、集約`blockers`を付加する。実行許可は常にfalse。
- コマンド列、生Evidence、Credential、例外詳細は返さない。
Producerは既存`sc.inspect_operation`、Consumerは`inspect_promotion`利用者。executeは既存の`require_trusted_selection`を維持する。I06 Promotion Ownerのみ。依存P07、同時変更必須なし。

旧v2／v3の個別比較機能を削除せず、現在のPromotion成立根拠としてのみ拒否する。plan_sha256、Source／Target Subject、Ref、Registry、環境順序を変更しない。

受入条件：v3片側成功をcurrent成功としない。片側拒否時も他方の`M2A_PENDING`、Q3_ACTIVATION_PENDING等が消えない。STG／PRODのExecutionは引き続き不可能。根拠G01、P07、P10。

S04 — BootstrapのE055／E057直接照合

対象： cicd/promotion/selection_contract.py、_proof L739–746、_bootstrap_security L635–661。

変更契約：
- _proofから`_bootstrap_security`へ、既に`_operation_bundle`が比較した`obs["dependency_bundle"]["observation"]`を内部引数でそのまま渡す。新規公開Inputを追加しない。
- E055・E057の両Edgeに`READY_OFFLINE`を要求。
- observation["roots"]["platform-addons"]["envelopes"][eid]の元Bytesを、既存`binder._strict(..., 4_000_000)`で再取得。
- 各Envelopeについて既存Edgeの`envelope_raw_sha256`と元BytesのSHA-256、および`payload_sha256`と`binder.digest(payload)`を一致させる。
- cluster_identity_document.cluster_arn、E055の`cluster_arn`、E057の`cluster_arn`を完全一致させる。
- 対象は`arn:aws:eks:ca-central-1:<scope.account_id>:cluster/<scope.project>-dev-eks`。E055の`cluster_name`とも一致させる。
- E055の`oidc_provider_arn`から、検証済みの`arn:aws:iam::<scope.account_id>:oidc-provider/`だけを除いたIssuer Host／Pathに`https://`を付与し、Cluster Documentの`issuer`と完全一致させる。
- 欠落、別Account、別Region、同Prefix別Cluster、別Issuer、型不正、Hash不一致は既存`check`経由で拒否。
既存Namespace／RBAC／Policy／Ownership／E056検査を維持。新規Cluster Reader、E135、Application、Pull Credentialを追加しない。

Producerは既存E055／E057 Bundle、Callerは`_proof`、ConsumerはBootstrap比較Subject。I06 Selection Ownerのみ。同一ファイル内2関数を同時変更。Binder、Flux Rendererの変更不要。

受入条件：Prefixだけ一致する別Cluster、別OIDC Issuer、別GenerationのEnvelopeを拒否。元の非活性・期限・Ownership条件は維持。実UID／Endpoint／RBAC証明はX07に残す。根拠P07–09、O18。
6. Existing Implementation Already Satisfied
ID	変更不要の範囲
A01	aws_iam_role.publishとOIDC Providerの所有者、現在のexact aud・sub
A02	Application／Mirror Repository ARN分離、選択済みPublish RoleのStartBuild除外、JFrogでのECR書込みGrant除外
A03	JWT Subject Fallback削除、独立承認済みMapping欠落時のToken要求前拒否
A04	BuildとPost-artifactの分離、v4での同一raw Bundle再束縛、SecurityのPurpose・Digest・Blocker伝播、歴史的比較の分離
A05	Flux evidence_documents引き渡し、context_anchorと`prerequisite_anchor`の分離
A06	Promotionの側別Repository／Digest指定、個別Observation、基本的なApproval／Evidence再利用拒否
前回仕様書で候補となっていたRegistry Rootの`github_oidc_provider_arn`およびArtifactory Rootの`identity_mappings`も固定Commitで既に出力されている。再追加不要。

以上は限定されたSource条件の成立であり、実効性、完全なSecurity Acceptance、Runtime Authorizationを意味しない。

7. Owner Decisions Required

D01 — Attestation保存方式

判断理由：ECR IMMUTABLEとLegacy .attの逐次更新が衝突するため。
案	利点	欠点・影響
A：Legacy Signatureを維持し、Attestationのみ対応済みBundle／OCI Referrersへ協調移行	Immutableを維持し、個別Attestation追加に対応可能	Publisher、Verifier、Admission Policy、Promotionの同時変更、Registry・Version確認が必要
B：Legacy形式で複数Attestationを単一Manifestへ原子的に発行する正式設計	既存Readerとの互換性を維持できる可能性	現行逐次CLIでは保証できず、新しいPublisher契約・検証・承認が必要
C：現構成のまま非活性継続	新規権限・変更なし	Artifact発行経路は完成しない
推奨はAの適合性審査。Cosign v2.6.6で新Bundle形式はOpt-inであり、Policy Controllerの対応範囲もAttestationと通常Signatureで異なる。単独のFlag変更やCosign v3への一括移行を承認済みと扱わない。既存Mirror専用v3.1.6をPublisherへ流用しない。

判断後もECR／JFrog実Version、Registry Referrer API、全証跡移送・Admission適合性、正式なArtifact Qualificationが残る。

D02 — EKS managed Argo CDの登録Cluster表現
案	利点	欠点・影響
A：既存`destination.server`にexact EKS Cluster ARNを使用	既存E055／E057との照合が明確。既存server構造を維持	HTTPS限定検査2箇所、Subject入力仕様、登録証跡の整合が必要
B：登録済み`destination.name`を使用	AWS推奨の読みやすい形式	登録名とARNの独立対応表、SchemaおよびAppProjectの協調変更が必要
C：非活性維持	現行Guardを変更しない	実用的なmanaged Argo CD宛先が成立しない
推奨はA。Repository URLのHTTPS制約は保持し、Clusterだけを別契約にする。汎用URL／任意ARNの追加許可は不可。判断後もE058／E060、登録実態、Namespace、Access Policy、実効RBAC確認が必要。

OD-02のTrust厳格化、M2a、Q3、DEV限定、Kustomize=false、既存権限非拡張は再承認事項に戻さない。

8. External Contracts Required
ID	必要な提供元・正式契約	最小解消条件	影響Source／先行可能範囲
X01	GitHub Owner／Security Owner。Repository・Ref・Subject承認Tupleと独立Reader	API取得ID、Owner ID、full_name、exact Ref、Subject形式、Workflow／Checkout／Environment証明、署名済み承認、既存Producer／Comparatorへの許可された同一供給経路	P01–03,P07。Trustは不変更。S01–04は独立
X02	JFrog Owner／Vendor。Access Token ExchangeのVersion別正式応答	Server・Access・Edition、REST成功Schema、Group Scope時のUsername保証、Tokenとの同一Identity証明、失効契約	P06,P17–19。S01のみ先行可能
X03	JFrog管理者。Global／Project権限の完全Readback契約	OIDC Provider、全Mapping／優先順位、Group Details、全Permission Target、追加Group／Role／Admin／Auto-join、Repository設定、License比較	P07,P17–19。既存比較を維持
X04	CI／GitHub／AWS Security Owner。Trusted Runner・Approval・Credential Broker	Runner証明、実Run／Job ID、独立Clock、Approval、Credential Scope／TTL、CodeBuild Overrideと実効Buildの非機密Readback	P03,P07,P11,P20。Guardを維持
X05	Security／Artifact Owner。認証済みVerifier Receipt Schema	Signature・Attestation・Provenance・SBOM・Policy評価の署名済みReceipt、Verifier ID・Trust Root・Revocation・Generation・対象Digest、各Version	P07,P11–13。S02先行可能
X06	Release／Registry Owner。Promotion二段階Authority	Copy前Repository AuthorityとCopy後Artifact証拠の別Subject、両側独立承認、全Ref分離、Receipt移送、対象Scope登録	P10,P21。S03先行可能
X07	EKS／Platform Security Owner。Bootstrap Readback Schema	Cluster実体、OIDC、Namespace、RBAC全体、Controller Flags、Protected Writer、E056 LockとMirror実体、Admission Policy	P07–09,P14–16,P22。S04先行可能
X08	Release／APM Owner。Caller別Evidence Delivery	Operation別原本、承認・Evidence・期限、Lock履歴、Rendered Inventory、APM経路と独立供給主体	P07,P14,P23–24。既存Guard維持
JFrogの具体的な取得候補はProvider設定、Identity Mapping一覧／詳細、Group一覧／詳細、Permission一覧／詳細の公式APIである。Permission v2の版別機能差を考慮し、対象VersionでFilterや展開が保証されない場合は全件と個別詳細の完全性証明が必要となる。

OIDCのOrganization／Permissive設定について公式資料にArtifactory 7.110.1以降の条件がある。必要なAPIや管理権限を実契約で利用できることは未確認。管理Readerの権限をCI Publisherに付与してはならない。

現行のGroup MappingでUsername保証が得られない場合も、User Scopeや新Identityへ無断移行しない。Entitlement変更を伴う別判断に戻す。
9. Codex Environment Checks Required

すべて次回の適切な権限下での確認事項。今回、C04／C05の実環境確認は実施していない。
ID	確認環境・具体値・方法	合格／不合格	Work Unit・残件
C01	実装Checkoutで承認済みBranch、HEAD、Remote、Worktree、変更権限、統制状態を非破壊照合	承認済みBaseと清浄性・権限一致のみ合格。差異は停止	I06-A/B/C。調査Baseは確認済み、次回Baseは未確定
C02	実装Checkoutの対象Path、Blob、100644、Symlink、Ownership、GUARD-01、CI-INT、PR-A/A6、PR-C/C3、Callerを確認	許可された既存Writerと変更目的のみ合格。保護対象・競合は停止	I06-A/B/C。固定Sourceの所有関係は§13で確認済み
C03	承認済みCI環境で独立Reader、Runner、Approver、Credential Broker、VerifierのIdentityと信頼経路を非機密情報で照合	自己申告、共通主体のみ、未署名・失効は不合格	I06-A/B/C。実接続が残る
C04	指定Worker Hostの隔離、ABI、実行Image Digest、権限、Resource Control、Network、Credential分離	事前承認済みBaselineとの一致のみ合格	I06-B/C。実Host未確認
C05	指定Artifact環境でTool・Application・Verifier実体、Digest、署名、Provenance、SBOM、DB、Qualification記録を照合	完全な独立証明のみ合格。Tagのみ、期限超過、欠落は拒否	I06-A/B/C。実Artifact未確認
C06	提供済み承認済み非機密Schema、Manifest、Policy Baseline、Issuer、Version、Owner、期限を照合	承認済み原本・Version一致のみ合格。未提供・推測値は拒否	I06-A/B/C。X01–08の正式資料が残る
AWS Condition Key対応、JFrog Provider Group Scope制約、現行Sourceの引数・Generation・Status欠落等は今回の調査で確定済み。これらを未調査扱いでCodexへ戻す必要はない。

10. Runtime Evidence Required

以下は将来の取得設計であり、実取得済みではない。
ID	発行元／独立取得主体	取得時点・識別子・比較対象	合格／失効・欠落時
R01	GitHub・AWS IAM／別Security Reader	承認直前とAssumeRole時。Repository ID、Owner ID、Ref、Commit／Tree、Workflow SHA、Run／Attempt、Environment Approval、Role ID、Provider ARN、Policy Version	正式承認Tupleと実効権限一致。再実行・変更・失効時は再取得
R02	JFrog Access・Artifactory／独立管理Reader	Exchange前後。Provider、Mapping、Group、Permission、Repository、Tokenの非機密識別子・有効期限	正式Username対応、実効権限、Scope一致。認証情報自体は証跡化しない
R03	GitHub Actions・CodeBuild／CI監査Reader	Job開始前、Credential発行前、Build開始・完了。Run ID、Job ID、Runner ID、Build ARN、Request ID、Service Role、Override、Image Digest	署名済み実行主体・承認済み実効設定のみ。取消・別Attempt・Override差異を拒否
R04	Registry、署名基盤、Scanner、独立Verifier	Push後・Promotion前・Release前。Repository、Digest、Manifest、Descriptor、SBOM、Predicate、Provenance、Policy／DB Version、署名時刻	全証跡・実Policy PASS。失効、古いDB、対象不一致、不完全なPlatform範囲は拒否
R05	Source／Target Registry、別Approver	Copy前、Copy完了後、Target再取得後。各Scope、Approval、Plan Hash、Operation ID、Digest、移送対象集合	Source証明のTarget流用禁止。未実在Targetの事前捏造禁止。不完全移送を拒否
R06	EKS、Git、Flux／Argo、Policy Controller、Release Reader	Bootstrap・Render・Release・Rollback直前。Cluster ARN、Issuer、Namespace／Resource UID、実RoleBinding、Controller Digest、登録Cluster、Lock SHA、Revision	実効権限・保護境界・現行Artifactが一致。Drift、失効、未確定Namespaceは拒否
共通条件：
- 信頼された取得時刻と独立した現在時刻を使用。
- 現行`_fresh`の`checked_at <= now < valid_until`、取得後30分以内を満たす。より短い失効期限があればそちらを優先。
- 永続識別子と対象Generationを結合し、Approval、Evidence、Operation、Profile、Bundleの許可されていない参照再利用を拒否。
- 実際の失効情報、承認取消、主体変更、証明書Trust変更を評価する。短期間Tokenが常に個別失効可能とは仮定しない。
- Credential、JWT、Cookie、Token、秘密鍵、Secret値をEvidenceへ記録しない。
- 既存OFFLINE EvidenceをLIVEへ昇格させない。
11. Cross-Task Dependencies
Task／Subagent	必要な入力	想定出力	不一致時の影響
T03／SA03	IAM Principal、Role／Provider ARN、Boundary、Session、Repository Policy、KMS、O23、E138–E140等の適用範囲	Publisher／Reader／CodeBuildの実効権限・経路・暗号化の正式契約	_build_security、Registry、Verifier、Credential経路を完了できない
T06／SA06	Evidence Class、Raw／Canonical Digest、署名済みProvenance、独立Witness、Verifier Identity、失効・期限・Reader契約	認証済み非機密Receiptの共通規約、OFFLINE／LIVE境界	_proofのHash一致を真正なVerifier証明として扱えない
メインAstraのI08照合事項：
- 既存Access Owner・Registry Owner・CI OwnerのWriter境界。
- E056とE135、E118と他Service専用経路の非混同。
- Runtime Evidence Classと独立Verifierの真正性。
- Build、Post-artifact、Bootstrap、Promotion、Releaseで異なるGeneration／Subject／Approvalの分離。
- 新規依存・新規入力経路・Guard緩和を伴う提案の除外または明示的な別判断。
他担当の最終結論は推測していない。
12. Official Reference Register

確認日：2026-12-15 Toronto／2026-12-16 UTC。継続更新される公開資料は確認時点の仕様であり、実Tenantの採用Version・Editionを認定するものではない。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
O01	AWS	IAM and AWS STS condition context keys	Current	IAM Condition Keys (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html)	GitHub	repository_id・ref対応、Session非引継ぎ
O02	AWS	Conditions with multiple context keys or values／Policy evaluation logic	Current	Condition (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-logic-multiple-context-keys-or-values.html)・Evaluation (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)	AND／OR、Permissions	Tuple分離・実効性評価
O03	AWS	GetRole／GetOpenIDConnectProvider	IAM API	Role (https://docs.aws.amazon.com/IAM/latest/APIReference/API_GetRole.html)・Provider (https://docs.aws.amazon.com/IAM/latest/APIReference/API_GetOpenIDConnectProvider.html)	Response	Policy／Provider Reader
O04	GitHub	OpenID Connect reference／Configuring OIDC in AWS	GitHub.com	OIDC (https://docs.github.com/en/actions/reference/security/oidc)・AWS (https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)	Claims、Immutable Subject	Subject形式、repository_id、workflow、ref
O05	GitHub	REST API and deployment environments	GitHub.com	Repositories (https://docs.github.com/en/rest/repos/repos#get-a-repository)・Refs (https://docs.github.com/en/rest/git/refs)・Commits (https://docs.github.com/en/rest/git/commits)・Runs (https://docs.github.com/en/rest/actions/workflow-runs)・Jobs (https://docs.github.com/en/rest/actions/workflow-jobs)・Environment (https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)	Repository ID、Commit、Protection	独立取得候補と適用制約
O06	JFrog	Terraform Provider Platform	v2.2.11	Mapping (https://raw.githubusercontent.com/jfrog/terraform-provider-platform/v2.2.11/docs/resources/oidc_identity_mapping.md)・Configuration (https://raw.githubusercontent.com/jfrog/terraform-provider-platform/v2.2.11/docs/resources/oidc_configuration.md)・Permission (https://raw.githubusercontent.com/jfrog/terraform-provider-platform/v2.2.11/docs/resources/permission.md)	Token Spec、Scope	Group Scopeのusername非適用
O07	JFrog	OIDC Token Exchange／JFrog CLI	REST、CLI 2.105.0以降の該当出力仕様	REST (https://docs.jfrog.com/administration/reference/oidctokenexchange)・CLI (https://docs.jfrog.com/integrations/docs/jf-exchange-oidc-token)	Request／Response	RESTとCLI保証を分離
O08	JFrog	OpenID Connect Integration／Access Tokens	Edition・Version依存	OIDC (https://docs.jfrog.com/administration/docs/openid-connect-integration)・Tokens (https://docs.jfrog.com/administration/docs/access-tokens)	Claims、Token、Revocation	実Version・失効条件確認が必要
O09	JFrog	OIDC・Groups・Permission APIs	Access API	Configuration (https://docs.jfrog.com/administration/reference/getoidcconfiguration)・Mappings (https://docs.jfrog.com/administration/reference/getoidcidentitymappings)・Group (https://docs.jfrog.com/administration/reference/getgroupdetails)・Permission (https://docs.jfrog.com/administration/reference/getpermissiondetails)	管理Readback	独立管理Readerが必要
O10	AWS／JFrog	Tag mutability／Referrers／OCI Repositories	ECR Current、JFrog版依存	ECR (https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)・Referrers (https://docs.aws.amazon.com/AmazonECR/latest/APIReference/API_ListImageReferrers.html)・JFrog OCI (https://docs.jfrog.com/artifactory/docs/oci-repositories)	Immutable、Referrer	上書き禁止、移送完全性は別確認
O11	Sigstore	Cosign Attestation implementation	v2.6.6	Options (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/cmd/cosign/cli/options/attest.go)・Attest (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/cmd/cosign/cli/attest/attest.go)・Remote (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/pkg/oci/remote/options.go)・Write (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/pkg/oci/remote/write.go)	NewBundleFormat、AttestationTagSuffix	Legacy .att、既定false
O12	Sigstore	Copy／Attach／Verify	v2.6.6	Copy (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/cmd/cosign/cli/copy/copy.go)・Attach (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/cmd/cosign/cli/attach/attach.go)・Verify (https://docs.sigstore.dev/cosign/verifying/verify/)	Copy、Attestation、Identity	全証跡移送やPolicy合格は別証明
O13	Sigstore	Policy Controller	v0.13系	Policy Controller (https://docs.sigstore.dev/policy-controller/overview/)	Attestation／signatureFormat	Bundle対応範囲に制約
O14	OCI／SLSA	OCI Descriptor／Build Provenance	v1.1.1／v1.2	OCI (https://raw.githubusercontent.com/opencontainers/image-spec/v1.1.1/descriptor.md)・SLSA (https://slsa.dev/spec/v1.2/build-provenance)	Digest、Size、Builder、Materials	実ContentとProvenanceの判定基準
O15	Aqua／Sigstore	Trivy Vulnerability Predicate／Attestation	v0.77.0／v2.6.6	Trivy (https://raw.githubusercontent.com/aquasecurity/trivy/v0.77.0/pkg/report/predicate/vuln.go)・Cosign (https://raw.githubusercontent.com/sigstore/cosign/v2.6.6/pkg/cosign/attestation/attestation.go)	Scanner Result、Predicate	DB・Policy実評価を別途要求
O16	Flux／Kubernetes	Multi-tenancy／RBAC	chart 2.20.0、Kubernetes Current	Flux (https://fluxcd.io/flux/installation/configuration/multitenancy/)・Chart (https://raw.githubusercontent.com/fluxcd-community/helm-charts/flux2-2.20.0/charts/flux2/templates/kustomize-controller.yaml)・RBAC (https://kubernetes.io/docs/reference/access-authn-authz/rbac/)	Impersonation、RoleBinding	実効権限は加算的に評価
O17	AWS	EKS Argo CD Capability	Current	Register (https://docs.aws.amazon.com/eks/latest/userguide/argocd-register-clusters.html)・Applications (https://docs.aws.amazon.com/eks/latest/userguide/argocd-create-application.html)・Projects (https://docs.aws.amazon.com/eks/latest/userguide/argocd-projects.html)	Destination、sourceNamespaces	登録名／ARN契約
O18	AWS	EKS Cluster／Access Policies	Current	Cluster (https://docs.aws.amazon.com/eks/latest/APIReference/API_Cluster.html)・Access Policies (https://docs.aws.amazon.com/eks/latest/userguide/access-policies.html)	ARN、Identity、Access	Cluster UIDの適用限界、実効権限
O19	AWS	CodeBuild StartBuild／BatchGetBuilds／Context Keys	Current	StartBuild (https://docs.aws.amazon.com/codebuild/latest/APIReference/API_StartBuild.html)・BatchGetBuilds (https://docs.aws.amazon.com/codebuild/latest/APIReference/API_BatchGetBuilds.html)・Keys (https://docs.aws.amazon.com/codebuild/latest/userguide/action-context-keys.html)・Buildspec (https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)	Override、Environment precedence	Projectと実Buildの双方を確認
13. Source Evidence Register

全行のRepository／Commitは§1の固定対象。Blob欄は取得したGit Blob SHAの先頭10文字。複数ファイルは記載順に対応する。

略記：
- REG = infra/services/dev/ca-central-1/registry
- ART = infra/services/dev/ca-central-1/artifactory
- DEL = infra/modules/delivery_pipeline
- JFO = infra/modules/jfrog_platform_oidc
- GHA = cicd/github-actions
- PRO = cicd/promotion
- KPB = kubernetes/platform-bootstrap
- KFL = kubernetes/gitops/flux
- SPB = scripts/platform-bootstrap
Evidence ID	File Path	Symbol	Line Range	Commit／Blob	確認結果
G01	前回確定仕様書v1.0	OD-02、U07–09、G1、G3	16,112–124,156–158,785–788,1367–1385,2229–2262,2376–2402,2521–2531	指定SHAは§1	変更・Authority境界
P01	REG/delivery.tf	delivery、module.delivery、output.delivery	13–19,67–151	d81aaa2fc5	null Guard、Provider／Role出力
P02	DEL/variables.tf、DEL/outputs.tf	github_oidc、Role／Provider出力	26–50,1–23	1a8cc71c02／ed3e8c56a9	ID・Ref入力不足、Lane分離
P03	DEL/main.tf	aws_iam_role.publish、aws_iam_role_policy.publish、aws_codebuild_project.deploy	31–99,103–198,251–354	4be0e2dbed	exact Trust、権限・Credential境界
P04	REG/main.tf、REG/outputs.tf、REG/purpose_candidates.tf	repositories、artifact_reference_candidate、new_purposes	11–25,33–45,1–57	59e3bf424d／e957300096／4c2041ff01	Mirror／App分離、登録停止
P05	infra/modules/ecr_repository/main.tf	aws_ecr_repository.this	11–32	2db48d681d	IMMUTABLE、暗号化、Scan設定
P06	GHA/scripts/oidc.sh	github_token、export_masked、jfrog_login、CLI	29–44,59–79,111–117	79997c10cd	Fallback削除、CLI供給なし
P07	PRO/selection_contract.py	_roles、_validate_inputs、_registry_generation、_build_security、_artifact_security、_bootstrap_security、_proof、_current_phases、_operation_bundle、_compare、inspect_operation、require_trusted_selection	118–134,244–267,322–356,406–423,453–1033,1082–1102	1a1a8a9204	Current比較・非活性・意味検査不足
P08	scripts/ci/draft_interface_binding.py	_source_snapshot、_bind_bundle、_sec_registry、bind_security_runtime	178–180,233,1799–1803,3232–3263,3340–3376,4477–4638,4934–4962,5102–5151	48786dbf77	Anchor修正、Generation、同一raw比較
P09	SPB/render_flux_tenancy.py	render	59–124	377148befe	Evidence引き渡し・Role生成
P10	PRO/promote.py	plan、_verify_steps、plan_artifactory、_requests、inspect_promotion、execute	49–109,114–205	ce4a3f332e	側別比較、v4とBlocker不足
P11	GHA/image-supply-chain.workflow-candidate.yml	static、build-scan-sign、deploy、promotion	85–169,213–265,275–329	15f270522e	Tool実行候補、逐次Attestation、停止
P12	cicd/tool-images.lock.json、cicd/trivy/trivy.yaml	cosign、cosign_v3、trivy、severity	6–30,1–15	22b047707a／81b8c4556e	Version固定、Policy
P13	KPB/security/clusterimagepolicy.template.yaml、KPB/security/clusterimagepolicy-artifactory.template.yaml	issuer、predicateType	51–90,48–74	20203248dd／24e2efb040	実Predicate URI、別Mirror契約
P14	SPB/render_workloads.py	render、render_bootstrap	122–183,185–252	e0eb77d2a4	HTTPS制約、AppProject、APM、Writer分離
P15	infra/services/dev/ca-central-1/platform-addons/main.tf.json、infra/modules/argocd_capability/main.tf.json	E058、argo-readiness、approved_access	116–193,16–55	26708bcb13／7f17d9cda4	BLOCKED／Fixture限定
P16	kubernetes/gitops/projects/m2a-workloads.json、KPB/inventory.json、KPB/policies/m2a-bootstrap-boundary.json	Project、workload_resource_kinds、Boundary	冒頭・対象定義、7–10	89f69be1a7／4f7e8f8073／f07d316b1b	Namespace・Kind境界
P17	JFO/main.tf	github_identities、permissions、platform_oidc_configuration、platform_oidc_identity_mapping	25–105,108–185	24934128bc	Group Mapping、Priority、Scope
P18	JFO/variables.tf、JFO/outputs.tf	token_lifetimes、identity_mappings	78–91、出力定義	2b4812b687／27ce6601ce	TTL・Mapping出力
P19	ART/main.tf、ART/versions.tf	artifactory_oidc_candidate、required_providers	47–74,100–121,4–15	2be9103aa5／73110bb30b	Root mapping、Provider制約
P20	DEL/buildspec-deploy.yml	env、install、verify、deployment	13–39,56–112	6940ad4dbb	Placeholder、早期拒否、後続検査
P21	DEL/promotion.tf、DEL/release.tf、DEL/mirror.tf	promote、release、mirror Roles	promotion 14–158、各Role定義	9b97b90b6a／c6082964af／e59da715b2	役割分離、DEV Promotion未選択
P22	KFL/chart.candidate.json、KFL/values.template.yaml、KFL/kustomizations.template.yaml、KFL/tenancy.parameters.json	chart、multitenancy、serviceAccountName、verbs	1–13,9–45,16–161,5–38	5df20ff69d／ab7d1bc136／f8aa7db6f9／5fbb41372e	Controller権限・Impersonation
P23	PRO/release_lock.py	record、rollback、require_apm_materialization、_release_inputs、_mapping、candidate_change	193–245,476–502,635–717,867–956	9baea56fb7	Lock・履歴・別APM Observation
P24	GHA/release-lock.workflow-candidate.yml、GHA/image-mirror.workflow-candidate.yml、kubernetes/images.lock.json、KPB/security/registry-pull-credentials.template.yaml	release／rollback、mirror、lock、pull-refresher	128–194,91–188,1–61,45–143,245–268	60ff329b36／bc5d4bed66／dcd7e9d5a3／649a9fafb7	Candidate、Mirror、取得主体の分離
14. Unresolved Issues and Blockers
Blocker ID	対象・取得済み根拠	未解決理由・最小解消条件	必要なOwner・影響・先行作業
B02-01	OD-02、O01–05/P01–03	公式Condition対応済みだが承認済みTupleの既存供給経路なし。X01の正式契約が必要	GitHub／IAM Owner。I06-A。Trust不変更
B02-02	JFrog、O06–09/P06,P17–19	Group ScopeでUsernameを構成できず、REST保証なし。X02／X03が必要	JFrog Owner。I06-A/B/C。S01先行
B02-03	Runner、O19/P03,P11,P20	Credential発行前の認証、実Override、独立Approvalが不足	CI／AWS Owner。I06-A/C。Guard維持
B02-04	Artifact、O10–15/P07,P11–13	発行方式衝突、Verifier・Policy・Provenance不足	Artifact／Security Owner。D01、X05、S02先行
B02-05	Promotion、P10,P21	Copy前後Subject・Target実在性・全Ref分離不足	Release Owner。X06、S03先行
B02-06	Bootstrap、O16–18/P08–09,P22	Actual RBAC、Mirror Identity、Controller実体不足	Platform Owner。X07、S04先行
B02-07	Argo、O17/P14–16	HTTPS限定と登録Cluster契約矛盾、Fixture／BLOCKED	Platform Owner。D02、X07
B02-08	Release／APM、P07,P14,P23–24	Operation別認証済みEvidence取得経路なし	Release／APM Owner。X08、既存非活性維持
Historical Findingへの影響：
- B11B-C01：PARTIAL_COHERENT維持。 同一raw Security比較と基本Blocker伝播は進展。Artifact・独立Reader・Release Callerが未完了。
- B11B-C02：PARTIAL_COHERENT維持。 JFrog Fallback除去、Mirror／Application分離は成立。実効権限・Username・Artifact証明が不足。
- B11B-C03：PARTIAL_COHERENT維持。 Flux引数修正、Candidate Guardは確認。Trusted Runner、Build／Promotion／Admissionの整合と実効性は未成立。
B11B-T02等、他担当のHistorical Findingを本報告で変更しない。
15. Self-Review and Verification Results
- T02-01〜06の必須調査事項を確認した。
- 固定Commitの実Producer・Consumer・Callerと関連Terraform、Workflow Candidate、Binder、Rendererを照合した。
- AWS Condition対応と、承認済み入力経路の不足を分離した。
- JFrog REST、CLI、Terraform Provider、実Server契約を分離した。
- Cosign v2.6.6、Trivy 0.77.0、Flux chart 2.20.0等の固定Versionを公式実装と照合した。
- Legacy AttestationとImmutable、EKS managed Argo CDとHTTPS限定の設計矛盾を調査した。
- Helper、Hash、OFFLINE Label、閉じたGuardだけでAcceptanceを認定していない。
- SOURCE_READYを既存非活性比較の限定された4件に分離した。
- C04／C05と実Tenant・実Artifact・実権限は未確認であることを明示した。
- 実装、権限拡張、Activation、Credential取得、外部Serviceへの実操作、他担当の結論推測を行っていない。
16. Errors and Deviations

Errors： 公式資料の一部はURL表記・リダイレクト・公開ドキュメント構成の差異があり、到達できた公式API Referenceまたは対象Versionの公式Sourceで再照合した。到達不能な推測URLは結論の根拠に採用していない。

Unavailable Sources： 実Tenant Version／Edition／License、実GitHub保護設定、承認済みPublisher Tuple、独立Runner・Verifier契約、実AWS／EKS状態、実Artifact。

Unverified Information： JFrog Group Mappingでの実REST Username、実効Entitlement、OCI Referrersの対象Docker Repositoryでの利用可否、実Cluster／RBAC、実際の署名・SBOM・Policy合否、実Workflow／Runner設定。前回仕様書原本Hashの独立再計算も未実施。

Deviations from Instructions： 担当技術調査の禁止事項に抵触する操作なし。

Limitations： Sourceの静的比較および公開一次資料の調査である。Terraform plan、Workflow、Build、Registry操作、実行時検証、変更後テストは行っていない。実装済み、動作保証、実環境Acceptanceを意味しない。

17. Final Research Status

§3の独立論点32件を集計した。
Classification	Count
ALREADY_SATISFIED	6
SOURCE_READY	4
OWNER_DECISION_REQUIRED	2
EXTERNAL_CONTRACT_REQUIRED	8
ENVIRONMENT_CHECK_REQUIRED	6
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	0
Total	32
UNVERIFIED=0は未確認の実環境事項が存在しないという意味ではない。未確認事項を、必要なOwner判断、正式な外部契約、指定環境確認、Runtime Evidenceへ具体的に分類できたことを意味する。

担当範囲について、追加の公開一次資料調査と固定ソース調査だけで独立解消できる重要論点は残っていない。

OD-02のCondition仕様、JFrog Group ScopeのUsername制約、既存比較の差分、Source変更4件、Attestation保存方式とArgo宛先の判断事項を確定した。

I06-A／I06-B／I06-Cは引き続き`PARTIAL_COHERENT`。Batch 11Bの`SOURCE_INCOMPLETE`および`RUNTIME_NOT_VERIFIED`を変更する根拠はない。
SA03／T03 — AWS Effective Policy・KMS・O-23・EventBridge Pipes 調査報告

1. Execution Information
- Order ID：B11B-POST3-RESEARCH-01
- Task ID：T03
- Subagent ID：SA03
- Assigned Scope：X03・X04、I03-A/B/C/D、関連するB11B-T02/T03/V05/V06
- Execution Status：RESEARCH_COMPLETED_WITH_BLOCKERS
- Repository：takayuki-ishida-engineer/aws-terraform-portfolio
- 指定Branch：claude/preimpl-option-c-20261211
- 調査対象Commit：53b654884e472e1f8029566f771d23cb9a6ff5fb
- 固定ソース (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- 固定ソース取得状況：Commit指定のGitHub TreeおよびBlobを取得。再帰Treeは非切詰め、1,674 Blob。指定3ファイル全文、DEV 26-root、関連Module、Binder、契約、選択Resolver、IAM、Network、Credential、Delivery関連ソースを静的調査した。可変Branch先端による代替なし。
- 参照資料：
  - 今回の指示原文 Pasted text(5).txt 全2,605行。
  - AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf 全11ページ。
  - Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md 全2,553行。Part I §0/4/5/6、Appendix B/C/D/F/G/H、保持されたPart IIのI03、関連Technical Appendixを参照。
  - 指示記載の前回仕様書SHA-256：857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。本文取得済み。配布元ファイルのバイト単位再計算は未実施。
  - AWS公式Developer Guide/API Reference、HashiCorp AWS Provider v6.72.0、Terraform Plugin SDK v2.40.1、ベンダー公式資料。詳細は§12。
- 調査日：2026-12-16 UTC。
- 取得していない資料：実AWSアカウントのResource/Policy/Grant/CloudTrail、実EKS・SaaS Tenant、外部所有Roleの実効Policy、独立承認基盤、実装用Checkoutの現在状態。今回の禁止範囲または未供給資料である。
- 本報告の範囲：Phase 02、DEV、aws、ca-central-1、既存26-root、6 KMS Domain、M2a、Q3、Kustomize=false。実装・変更・起動権限を含まない。
2. Executive Summary

I03-A/B/C/Dはいずれも、現時点で完全充足とは判定できない。 ただし、前回の不足事項の一部は既に固定Commitで解消されており、さらに独立して実装内容を確定できる比較処理・Source修正を特定した。

解消済み・再実装不要
1. Classic EventBridge BusとArchiveの個別CMK設定、Archiveの実Resource Output、Classic専用のKMS Statement分離。
2. 主要14 Purposeの基本選択条件、6 DomainのKey ARN・Alias一意性。
3. Helix専用Queueの185秒、その他180秒、Helix DEVのDynamoDB削除保護、停止されたEventBridge RulesとLambda Mapping。
4. Access既存Writerによる`ops_helix_bus_forward`のTrust条件・対象Bus限定PutEvents。
5. E140 HelixとE118 PagerDutyの比較入口分離、Pipesの`STOPPED`。
追加調査による重要な新規発見
- _notification_keysは一部のDomain集約を実装済みだが、Grantの期待Table集合が現在のEdgeのBindingだけから生成される。共有ops CMKに別Rootの正当なGrantが存在すると誤拒否し得る。一方、Grant Principal・Retiring Principal・Operations・Constraint種別を十分に固定していない。
- KMS Writerは`ops.notification-topic`のHelix障害Alarm集合を生成するが、obs.alarm-topicのPrimary Composite Alarmを生成できない。Binderの期待集合とWriterが一致しない。
- AWS KMSは`default`に加え、AWS RAM共有時に`AWS_RAM` Key Policyを持ち得る。GetKeyPolicy(default)だけでは完全性を証明できない。
- AWS Provider v6.72.0では`kms_master_key_id`と`sqs_managed_sse_enabled`が相互にConflictsWith。 現在のAdapterはCMK指定時に後者へ明示的な`false`を設定している。SDK実装上、既知の`false`は未指定ではない。CMK分岐だけ`null`にする修正内容を確定した。Schedule Controllerにも同型がある。
- Helix障害用4 Alarmは`actions_enabled`未指定。Providerの既定は`true`。停止された主要信号やRuleと同一視できない。現在はM2aで閉じており、稼働中との認定ではない。
- O-23の実装と比較契約がMulti-AZで矛盾する。 VPCは全Public Subnetで同じ`aws_route_table.public[0]`を利用するが、Binderは異なるAZ間で`nat_route_table_id`も異なることを要求する。またPublic Route TableのInline RouteとStandalone Routeを混用しており、Provider公式の禁止構成に該当する。
- Pipes公式資料の複数形・単数形の矛盾は解消されていない。_pipe_key_contextは比較Helperのみで、実取得・独立承認・Policy Writerへの接続は確認できない。
- AMPにも公式本文`aws:amp:arn`と公式例・記録例`aws:aps:arn`の不一致がある。観測なしの単純確定は不可。
- 23経路は選択条件と必要証拠を個別化できるが、実際の選択・配置・Tenant・有効経路は固定ソースからは証明できない。
結論

Source比較の先行実装と実権限の受入れを分離すること。現在の`SOURCE_INCOMPLETE`、RUNTIME_NOT_VERIFIEDを変更する根拠はない。前回の変更権限はCLOSEDであり、今回の結果は次回仕様書の技術入力である。

3. Investigation Coverage

判定は各行の限定された論点に対するもの。基本PurposeやServiceの関連証拠は§4、実装契約は§5、外部契約は§8、実環境証明は§10に分けた。
ID	調査項目	調査結果	判定	Evidence ID
A01	6 Domain・14基本Purpose	基本導出・Alias・重複Key検査あり	ALREADY_SATISFIED	S01–S04
A02	Classic Bus・Archive	Provider属性、個別鍵、3 Statementあり	ALREADY_SATISFIED	S05–S07,F01–F05
A03	SNS Resource Policy	PrimaryとHelix障害Publisherを分離	ALREADY_SATISFIED	S08–S10,F06–F07
A04	Queue・DLQ・Mapping・D1-03	OD-01、削除保護、停止設定あり	ALREADY_SATISFIED	S09–S12
A05	Forward Role	Trust・SourceArn・PutEvents限定あり	ALREADY_SATISFIED	S13,F08
A06	Pipes停止設計	desired_state=STOPPED	ALREADY_SATISFIED	S06,F15
A07	E118/E140境界	別Selector・比較入口あり	ALREADY_SATISFIED	S19–S21
S01	Domain Policy比較補強	固定Template・全選択集合・Generation比較	SOURCE_READY	S01–S05,F17–F20
S02	DynamoDB分類比較	Root横断Table集合・厳密な候補Grant比較	SOURCE_READY	S03,S09,S14,F10–F13
S03	SNS Writer差分	Primary Alarmの型付きIntentと集合生成	SOURCE_READY	S03,S05,S08–S10
S04	Transport比較補強	ARN・Policy・Redrive・Role・全関連付け	SOURCE_READY	S03,S06–S13,F08–F09
S05	SQS Provider競合	CMK時のみ明示falseをnullへ	SOURCE_READY	S09,S15,F33–F35
S06	Pipes比較補強	対象固定・観測対・承認整合拒否条件	SOURCE_READY	S03,S06,S07,F14–F17
S07	AWS Resource比較補強	Archive、Table、SFN、Logsの既知属性	SOURCE_READY	S03,S06,S09,S11,S14–S16
D01	O-23 Route Table所有方式	Multi-AZ・混在Writerの解決方式選択	OWNER_DECISION_REQUIRED	S20–S22,F29–F32
X31	独立実効Policy Authority	供給元・承認・失効契約不足	EXTERNAL_CONTRACT_REQUIRED	S03,F17–F20
X32	追加Consumerと有効Inventory	選択別の正式な所有・Projection不足	EXTERNAL_CONTRACT_REQUIRED	S01,S03,S16–S18
X33	Grant取得・追加Class	複数Serviceの完全なGrant分類契約不足	EXTERNAL_CONTRACT_REQUIRED	F10–F13,F23–F27
X34	Publisher KMS条件	実際の要求条件・権限証明契約不足	EXTERNAL_CONTRACT_REQUIRED	F06–F09
X35	追加Service・外部Role	Provisioner／Reader／Grant契約不足	EXTERNAL_CONTRACT_REQUIRED	S14–S18,F21–F28
X41	Pipes独立取得・承認	適用Authority・署名・接続先不足	EXTERNAL_CONTRACT_REQUIRED	S03,F14–F17
X36	O-23 Route Evidence	正式な配置・Tenant・Reader・版不足	EXTERNAL_CONTRACT_REQUIRED	S19–S26,F29–F32,V01–V13
C01	実装Checkout	次回実装直前の鮮度確認	ENVIRONMENT_CHECK_REQUIRED	P01
C02	Path・Writer・Blob	固定ソース調査済み、次回許可範囲との照合	ENVIRONMENT_CHECK_REQUIRED	P01,S01–S26
C03	Authority接続	実際の既存Reader・承認経路確認	ENVIRONMENT_CHECK_REQUIRED	P01,S03,S19
C06	非機密正式入力	提供済み承認資料の存在・版確認	ENVIRONMENT_CHECK_REQUIRED	P01
R31	Domain実効Policy	現行完全Policy・全権限経路未取得	RUNTIME_EVIDENCE_REQUIRED	F17–F20
R32	SNS実効Publisher	Alarm・Topic・CMKの実関連付け未取得	RUNTIME_EVIDENCE_REQUIRED	F06–F07
R33	SQS/Lambda実効権限	Queue、旧鍵、Rule、Consumerの証明未取得	RUNTIME_EVIDENCE_REQUIRED	F08–F09
R34	DynamoDB全Grant	ページ、来歴、実Table証明未取得	RUNTIME_EVIDENCE_REQUIRED	F10–F13
R35	追加AWS Service	実選択・実Role・Grant・Resource未取得	RUNTIME_EVIDENCE_REQUIRED	F21–F28
R41	Pipes CloudTrail	既存成功観測対・承認未取得	RUNTIME_EVIDENCE_REQUIRED	F14–F17
N01	Datadog Agent	VPC Agent経路の証明未取得	RUNTIME_EVIDENCE_REQUIRED	S23,V01
N02	Datadog OTLP Relay	Agentと別のOTLP経路	RUNTIME_EVIDENCE_REQUIRED	S23,V02
N03	Datadog SIEM	Managed HTTPSとSubscriber経路	RUNTIME_EVIDENCE_REQUIRED	S24,V03
N04	Dynatrace	Tenant固有DynaKube経路	RUNTIME_EVIDENCE_REQUIRED	S23,V04
N05	New Relic Kubernetes	地域別OTLP経路	RUNTIME_EVIDENCE_REQUIRED	S23,V05
N06	New Relic AWS Metric Stream	Managed Firehose経路	RUNTIME_EVIDENCE_REQUIRED	S24,V06
N07	Splunk Observability	Realm別Agent経路	RUNTIME_EVIDENCE_REQUIRED	S23,V07
N08	Splunk HEC	Managed HECと失敗保存	RUNTIME_EVIDENCE_REQUIRED	S24,F28
N09	Splunk Native ES	S3/SQSと外部製品契約	RUNTIME_EVIDENCE_REQUIRED	S17,V08
N10	AppDynamics OTIS	期限付き直接送信	RUNTIME_EVIDENCE_REQUIRED	S23,V09
N11	AppDynamics OTIG	Gateway配置契約未供給	RUNTIME_EVIDENCE_REQUIRED	S23,V09
N12	Elastic Logs	Private ECKのLogs権限	RUNTIME_EVIDENCE_REQUIRED	S25,V10
N13	Elastic Security	Private Fleet・S3・SQS	RUNTIME_EVIDENCE_REQUIRED	S17,S25,V10
N14	Elastic AI	独立Query経路	RUNTIME_EVIDENCE_REQUIRED	S25
N15	Sumo Native	専用Security Lake Source	RUNTIME_EVIDENCE_REQUIRED	S24,V11
N16	Sumo Complementary	収集範囲非重複・配置未証明	RUNTIME_EVIDENCE_REQUIRED	S23–S24,V11
N17	SolarWinds	地域別OTel・Hybrid配置	RUNTIME_EVIDENCE_REQUIRED	S23,V12
N18	PagerDuty Adapter	E117/E118経路	RUNTIME_EVIDENCE_REQUIRED	S19,S23,V13
N19	PagerDuty Alertmanager	別Credential・排他的経路	RUNTIME_EVIDENCE_REQUIRED	S19,S23,V13
N20	Helix	E138/139/140・同一Origin	RUNTIME_EVIDENCE_REQUIRED	S09–S13,S19,V14
N21	JFrog Publisher	Runner側OIDC・Publish経路	RUNTIME_EVIDENCE_REQUIRED	S26,V15
N22	JFrog Pull	Cluster OIDC・Image Pull経路	RUNTIME_EVIDENCE_REQUIRED	S26,V15
N23	JFrog CodeBuild	VPC Build、許可されたHTTPS経路	RUNTIME_EVIDENCE_REQUIRED	S26,F32
U41	Pipes単一Raw Key	公式同一ページで表記矛盾	UNVERIFIED	F14
U31	AMP単一Raw Key	公式本文と例で表記矛盾	UNVERIFIED	F25
4. Detailed Findings

T03-01／X03／I03-A・I03-B／B11B-T03 — Domain Inventory
4.1 基本定義
以下を使用する。
- A：承認済み実Account ID。
- R：ca-central-1。
- P：<project>-dev。
- K[d]：E033/E035の同一Producer GenerationのDomain別実Key ARN。
- H：認証済み`selection.optional.bmc_helix == true`。
- E：operations_design.events != null。
- T：operations_design.tables != null。
- W：operations_design.readback_workflow != null。
_source_keysが要求する6 Domainは次のとおり。
Domain	基本Purpose	既存の追加Consumer・接続先	受入境界
logs	obs.helix.function-logs	CloudTrail、Config、audit、delivery-failures、API Logs、CloudWatch Logs、Detector、AMP/Grafana候補、Firehose Logs	B08B2等の既存Statementを保持。追加Workspace等は実関連付け必須
data	なし	app-data、data-raw、data-processed、data-artifacts、RDS、Redshift、Streaming、Warehouse、EBS、対象ECR	B08F3、既存Data経路を保持。Legacy ECR 3件のAES256を変更しない
ops	下表13件	Backup通知、Karpenter Queue、Schedule Queue、Scheduler、Pipes、MWAA関連SQS、他Adapter	同一CMKの全Purposeを合成。Topic由来のKeyだけで代替不可
security	なし	mTLS truststore、DB Secret、Redshift Admin Secret等	SecretのKeyは実ARNで照合。一律security推定不可
backup	なし	Backup Vault、該当S3 Recovery Point	Source KeyとRecovery Keyを区別
eks-secrets	なし	EKS Kubernetes Secret暗号化候補	cluster_kms_key_arnの実関連付けを確認。ARN型だけでDomain確定不可
Aliasは全て`alias/P-kms-<domain>`、実Key ARNは6件重複なし。同じDomainの複数Consumerは同一Key ARNを参照するが、異なるDomain間でのKey共用は拒否する。

infra/catalog/capabilities.jsonの`OPEN`は15 Root。うち`observability`と`ops-automation`が今回の対象。残る13は`api, backup, data-streaming, data-warehouse, database, ec2-service, edge, network, network-protection, platform, platform-addons, security-baseline, serverless-api`。registryは別の`NEW_PURPOSES_ONLY`。今回これらを一括解消した扱いにしない。
4.2 14基本Purpose
Purpose	Root／選択条件	Domain	実ResourceとConsumer
obs.alarm-topic	observability／`sns`選択	ops	alarm_topic_design.topic_name。Primary Composite Alarm専用
obs.helix.events	observability／H	ops	P-sqs-helix。Dispatch送信、Lambda消費
obs.helix.processing-dlq	observability／H	ops	P-sqs-helix-dlq。Events QueueからのRedriveのみ
obs.helix.lifecycle	observability／H	ops	P-dynamodb-helix。Forwarderの状態管理
obs.helix.function-logs	observability／H	logs	/aws/lambda/P-lambda-helix
ops.event-bus	ops-automation／E	ops	event-bus/P-eventbus-ops
ops.event-archive	ops-automation／E	ops	archive/P-eventbus-ops
ops.transport-dlq	ops-automation／E	ops	P-eventbus-ops-dlq。Forward/Dispatchの送信障害
ops.notification-topic	ops-automation／E	ops	P-eventbus-ops。H時のみ指定障害Alarm
ops.table.findings	ops-automation／T	ops	ops-findings
ops.table.operations	ops-automation／T	ops	ops-operations
ops.table.analysis	ops-automation／T	ops	ops-analysis
ops.table.idempotency	ops-automation／T	ops	ops-idempotency
ops.readback-workflow	ops-automation／W	ops	P-sfn-approval-readback、外部`ops_readback` Role
この14件は最大基本集合であり、毎回14件を要求する契約ではない。未選択リソースを勝手に追加せず、選択された追加Consumerを14件の外へ落としてもならない。

E066は既存Guardどおりevents、tables、policy_store、readback_workflowの依存を要求。policy_storeはAppConfig Application、Environment、Configuration Profileの3個のメタデータを対象とする。Hosted Configuration VersionやDeploymentの不存在は別の完全Inventoryで証明する。location_uri="hosted"だけではContent不存在を証明できない。
4.3 実際の処理経路と不足
bind_selection_profile → _notification_inventory → _predicate_status → _source_profile／`_source_leaf` → _notification_documents → _notification_keys → _source_records → _source_consistencyの順で比較される。
- _notification_inventoryはv2計画、Root、Configuration Projection、State Identity、Commit/Tree、Purpose集合を確認する。
- 他Adapter、旧`configuration`、Addon、AMP Identity、Grafana、AOSS、Log Forwarder、SSM Runbooks、Schedule、Maintenance、Pipesが存在すると`False`を返す。
- bind_selection_profileはこれを`TYPED_KEY_CONSUMER_UNSUPPORTED`としてProfile全体で拒否する。個別Laneの理由と依存範囲を保持できていない。
- _notification_keysが現在認めるのはBus、Archive、Logs等の一部。SNS、SQS、DynamoDB、SFNは`unavailable`に残る。
- _source_consistencyはE033/E035のKeys、共有するPolicy/Metadata/Grants本文を比較するが、前段で拒否されたLeafを後段で救済することはできない。
- _notification_documentsの埋込`raw_sha256 == digest(doc)`は、前回仕様書のCanonical Standalone Record契約には合致する。これを実AWSレスポンスの生バイト取得済みとは扱わない。
- effective_allowance_receiptsが空でないことは、要求Principal・Action・Resource・Conditionの成立や失効確認を証明しない。
判定： A01、S01、X31、X32、R31。
4.4 完全なPolicy比較条件
Domain dごとの期待Policyは以下の1件。

ApprovedBase[d] + ExistingOwnedAdditions[d] + SelectedPurposeTemplates[d]

正規化したStatement配列を比較する際の必須条件：
1. ApprovedBaseは実測Policyから自己導出せず、独立承認した先行Baselineを使用する。Base Digest、Writer、対象Key、版、Scope、Generationを固定する。
2. logsのB08B2、dataのB08F3、既存管理Statement・Deny・Storage Delivery条件を保持する。
3. ListKeyPoliciesの全結果を確認。defaultは必須。AWS_RAMが存在した場合は、その読戻しと共有契約が承認されない限り拒否する。
4. Domain・Key ARN・GenerationにつきPolicyを一度合成し、各Purposeは当該Policyへの関連付けを持つ。個別Purposeだけの部分Policyを完全Policyとして認めない。
5. 既存`Version`、Id、Statement順序に関する既存Canonical契約を維持する。Action・Resource・Principalの集合化は意味が確認できた箇所だけ。重複JSON Key、追加Templateの空Sid、重複Sid、重複実質許可、未承認の`NotAction`、NotResource、IfExists、条件緩和、未知構文を拒否。
6. Baseに既存の特殊構文がある場合は、削除や書換えではなく元の完全一致を確認する。意味を評価できなければ実効比較は保留。
7. Key Policyの`Resource="*"`は当該Key上のStatement限定。IAM Role Policyでは実Key ARNを固定する。
8. PrincipalはService Principal、Role ARN、Role ID、AssumedRole Session、Account Principalの違いを保つ。文字列一致だけでARN再作成によるPrincipal ID変更を無視しない。
9. Trust、Inline、Managed Policy全件・Default Version、Boundary、Session Policy、SCP/RCP、Endpoint Policy、Resource Policy、Grant、明示Denyを対象にする。単純なAllowの存在やIAM Simulatorだけでは十分でない。
10. 余分なConsumer、権限不足、未分類Grant、余分なGrant、別世代の同名Resource、追加Publisher/Subscriber/Rule/Targetのいずれも拒否する。
11. KMS Policyの最大32,768 bytesを超える場合は拒否し、Statement削除・条件集約によって通過させない。
12. 現状の6 Domain全体が証明されたわけではない。未解決Domainの影響を、それと鍵を共有する全選択依存Laneへ伝播させる。
追加注意： Classic ArchiveのStatementはBusと同じEncryption ContextでGenerateDataKey/Decryptも許可する。Bus用Statementに`aws:SourceArn`があっても、Archive側Statementが同一要求に適用できる場合、実効権限の和ではSourceArn制約が必ずしも残らない。D1-01の既存Templateを勝手に変更せず、この重複を実効評価対象とする。
T03-02／X03／I03-B／B11B-T03 — EventBridge
4.5 Classic BusとArchive
現行Resourceは`aws_cloudwatch_event_bus`、aws_cloudwatch_event_archive。AWS Provider v6.72.0は`KmsKeyIdentifier`をCreate、Read、Updateで扱う。
主体	対象	必須契約
events.amazonaws.com	Classic Bus	kms:GenerateDataKey,kms:Decrypt、kms:EncryptionContext:aws:events:event-bus:arnと`aws:SourceArn`は実Bus ARN
events.amazonaws.com	Archive	kms:GenerateDataKey,kms:Decrypt,kms:ReEncrypt*、ContextはArchive ARNではなくSource Bus ARN
events.amazonaws.com	Metadata	kms:DescribeKeyをCrypto Contextと分離
Provisioning Caller	Bus Create/Update	GenerateDataKeyWithoutPlaintext,Decrypt,Encrypt,ReEncryptFrom,ReEncryptTo,DescribeKey。Service権限と混同しない
Independent Reader	暗号化Bus設定	DescribeEventBus,DescribeArchive,ListArchives,ListRules,DescribeRule,ListTargetsByRule等。必要なAPIには別途KMS Decrypt
Forward Role	Rule→Bus	events:PutEventsを対象Busだけに許可。Provisioner権限を転用しない
既存3 Sidは`B11BNotificationBusCrypto`、B11BNotificationArchiveCrypto、B11BNotificationBusDescribe。再実装不要。

Archiveでは実ARN、Source Bus、Key ARN、state=ENABLED、Retention、Patternの`account=[A],region=[R],source=sorted(sources)`を個別に確認する。Replay権限は許可しない。

AWSはArchive作成時に管理Ruleを生成する。ListRules全件と`ManagedBy`、Pattern、Target、Archive関連付けを照合し、正当な管理Ruleを未承認Ruleと誤分類しない。同時に、管理Ruleという理由だけで任意の追加Ruleを許可しない。

ClassicのAWSサービス起源イベントにはAWS owned keyによる暗号化の扱いがある。CMKが全イベント・Metadataを例外なく暗号化するとは主張できない。実Resourceごとの暗号化仕様と区別する。
4.6 EventBridge v2との差
v2のCustom Event Busは`event-busv2/...、aws:events:event-busv2:arn`、Branch Key、同期Caller経路と非同期Service経路等の別契約を有する。これらは現行Classic Resourceに適用しない。

判定： A02、S07、R31。Classicとv2の区別自体は公開資料・Provider Sourceで確定。

T03-03／X03／I03-A/B/C／B11B-T02/T03 — SNS・CloudWatch Alarm
4.7 PublisherとTopic
- Primaryは`arn:aws:cloudwatch:R:A:alarm:<signal.name>-composite`のみ。Metric Alarmからの直接通知を追加しない。
- Primary Topicは`telemetry_sources.alarm_topic_design.topic_name`。P-eventbus-opsと異なる。
- Primary Compositeは`alarm_actions`と`ok_actions`に選択されたTopic、insufficient_data_actions=[]、actions_enabled=false。
- 障害通知は`P-alarm-helix-{dlq,backlog,errors,permanent}`の4件だけ。対象は`arn:aws:sns:R:A:P-eventbus-ops`。
- 障害用TopicからHelixへ戻るSubscriptionは禁止。Primary SNSからのHelix重複Ingressも禁止。
- Adapterの4 Alarmは既存SourceでALARM/OK Actionを設定し、actions_enabledは未指定。Provider既定値`true`を踏まえ、Primaryと同じ停止状態だと認定してはならない。M2aが閉じていることとResource属性は別問題。
- Watchdogの直接SNS PublishやSchedule Alarmも別Consumer候補。同一Topicである証明なしに障害用Topicの正当なPublisherへ追加しない。
SNS Resource Policyは`cloudwatch.amazonaws.com`／`sns:Publish`／実Topic ARN／`ArnEquals aws:SourceArn`／`StringEquals aws:SourceAccount=A`。Transportの`DenyInsecureTransport`も保持。

CMK側の承認済み候補は以下。
- Sid：B11BNotificationAlarmTopicCrypto
- Effect：Allow
- Principal.Service：cloudwatch.amazonaws.com
- Action：kms:Decrypt,kms:GenerateDataKey*
- Resource：当該ops CMKのKey Policy内`*`
- StringEquals：aws:SourceAccount=A
- ArnEquals：aws:SourceArn=sort(選択されたPrimaryと障害Alarmの正確な和集合)
AWS SNSのEventBridge→暗号化Topicに関する条件制限を、CloudWatch Alarm→SNSの全経路へ誤適用しない。一方、Topic Policyに存在する条件がKMS要求にも伝播すると推測しない。

WriterにはPrimary用Intentがなく、BinderはPrimaryを含めるため、sns選択時に不一致となる。詳細はS03。

判定： A03、S03、X34、R32。

T03-04／X03／I03-C／B11B-T02/T03/V05 — SQS・DLQ・Lambda
4.8 正確なTransport
F=arn:aws:events:R:A:rule/P-rule-helix-forward

D=arn:aws:events:R:A:rule/P-eventbus-ops/P-rule-helix-dispatch
要素	確定条件
Forward Rule	Default Bus、F、DISABLED、Target ID helix-bus、E138実Bus、E036の`ops_helix_bus_forward`
Dispatch Rule	Custom Bus、D、DISABLED、Target ID helix-queue、E139実Events Queue、RoleArn=null
Event Pattern	source=`aws.cloudwatch`、detail-type=`CloudWatch Alarm State Change`、Account/Region、実Primary Composite ARN、state.value=`ALARM/OK/INSUFFICIENT_DATA`
Retry	両方ともmaximum_event_age_in_seconds=86400、maximum_retry_attempts=185。Queue Visibilityとは別値
Payload	input,input_path,input_transformer全てnull
Transport DLQ	P-eventbus-ops-dlq。Forward/Dispatchの両Ruleにのみ送信許可。実Retentionは承認Baselineを使用
Events Queue	P-sqs-helix。Dispatchのみ。Visibility=185、Retention=345600、WaitTime=20、maxReceiveCount=5
Processing DLQ	P-sqs-helix-dlq。Retention=1209600、RedriveAllowPolicyの`byQueue`対象はEvents Queueだけ
Lambda Mapping	Disabled、batch_size=10、window=5、ReportBatchItemFailures、maximum_concurrency=2
Lambda	Python 3.13、arm64、timeout=30、実Version・Artifact Digest・Role・VPC・SG・Log Groupを固定
3 Queue ARNは相互に異なる。既存`var.helix_route != null ? 185 : 180`と削除保護判別を維持する。

EventBridgeのRule Target DLQとEvent Bus自体のDLQは別仕様。現行はRule Target DLQであるためSourceArnはF/D。Bus ARNへ置換しない。
4.9 PolicyとKey履歴
Events Queueは`HelixDispatchOnly`、Principal Service=`events.amazonaws.com`、Action=`sqs:SendMessage`、Resource=実Events Queue、ArnEquals aws:SourceArn=D。Transport DLQは同じ送信主体とActionでSourceArn=[F,D]。Processing DLQはEventBridge Allowなし。DenyInsecureTransportの条件は既存各Writerどおり比較し、AWS Service除外条件の有無を勝手に統一しない。

KMS要求は別経路。
- ProducerであるEventBridge：kms:GenerateDataKey,kms:Decrypt。正当な条件の実伝播は未確認。無条件許可・Accountだけの代替不可。
- Lambda Consumer：実Events Queueに対する`ReceiveMessage,DeleteMessage,GetQueueAttributes,ChangeMessageVisibility`、対応Keyへの`kms:Decrypt`。Transport DLQ/Processing DLQへの任意送信、Replay、広範なKey操作は許可しない。
- Adapterの`TableKey`には`kms:Decrypt,GenerateDataKey`がある。QueueとTableは同じops CMKなので、Statement名を分けても実効権限が用途別に分かれるわけではない。実効PolicyとDynamoDB経由条件を別途照合する。
- Lambda Role上のMutation SecretとVisibility Secretの権限は別Statementだが、同じ実行Roleという事実は変わらない。別Subject、用途、Version、Tenant、権限証明を必要とする。
- SQSは鍵変更後も旧鍵で暗号化されたMessageが残り得る。Source Queue、Processing DLQ、Transport DLQのKey履歴・滞留期間・再暗号化状況を区別する。旧Keyの停止・削除・Grant取消を今回の修正手段にしない。
_notification_source_inputはTarget IDの値、Mapping、Retention等を一部比較済みだが、Rule ARN固定、Target MapのKey、RedriveAllowPolicy、maxReceiveCount、各Queueの完全Policy、全経路の追加Consumer不在について不足がある。

_source_consistencyはE138/E139のTransport InventoryとE139/E140のFunction Documentを結合する。これにE033/E035の同一Resource Observationの照合を加える必要がある。

判定： A04/A05、S04/S05、X34、R33。

T03-05／X03／I03-A/B — DynamoDB Grant
4.10 ドキュメント上の候補Class
Field	承認候補
Key	当該Tableの実`K[ops]`
Grantee Principal	dynamodb.ca-central-1.amazonaws.com
Retiring Principal	dynamodb.ca-central-1.amazonaws.com
Constraint type	EncryptionContextSubset
aws:dynamodb:tableName	実Table Name、完全一致
aws:dynamodb:subscriberId	Account ID A。Security Lake Subscriber IDではない
Operations	Decrypt,DescribeKey,Encrypt,GenerateDataKey,ReEncryptFrom,ReEncryptTo,RetireGrantの完全な集合
Provenance	対応するCreateGrant、GrantId、対象Key、承認されたProvisioner、Region、時点
AWS公式例は一つのService-managed Grantパターンであり、全用途・全状態でGrantが必ず一件ずつ存在する保証ではない。
4.11 取得・正規化・分類
1. DomainごとのKey ARNを指定し、PrincipalやGrantIdで絞り込まない`ListGrants`全ページを観測する。
2. Truncatedと`NextMarker`を辿り、繰返しMarker、途中欠落、異なるKey、重複GrantId、矛盾するページを拒否。
3. 最終整合性を考慮し、同一承認Window内の完全再読戻し、または同等の独立Snapshot整合性証明を必要とする。
4. CloudTrail側の`constraints.encryptionContextSubset`とAPI正規形`Constraints.EncryptionContextSubset`を区別する。任意のキーのValueだけを取り出す比較は禁止。
5. GranteePrincipalと`GranteeServicePrincipal`の表現差、AWS Service代理、Role ID、Retiring Principalの有無はAPI原文を保存した独立Projectionで検証。文字列の省略・推測による同一視は拒否。
6. 正規化したGrantをKey、Service、Table ARN/Name、Account、Constraint Type、Principal、Operations、作成来歴で分類する。
7. 別Tableの正当なGrantは同じDomain集合に含める。未所属、未承認追加Class、重複実質Grant、広すぎるOperations、Constraint欠落、異なるAccountは拒否。
8. 追加ClassはService別の承認済みMultiplicityと作成主体の契約が必要。GrantをTerraformで重複作成、取消、整理しない。
TableのResource比較は全て`PAY_PER_REQUEST`、SSE KMS enabled、削除保護true。
- ops-findings/operations/analysis：PK=`PK`、SK=`SK`、いずれもS型。
- ops-idempotency：PK=`PK`のみ。
- Ops4件はTTL無効、PITRは承認済み1–35日。
- Helix：PK=`dedupe_key`、SK=`status`、いずれもS型。TTL=`expires_at`、PITR有効。明示されていないPITR日数を推定しない。Watermarkの永続性は項目のTTL非設定による別契約。
判定： S02、S07、X33、R34。

T03-06／X03／I03-A/B/D — Additional AWS Consumers
4.12 Service別実効権限契約
各行は選択され実Resourceが存在する場合のみ適用する。Provisioner、Execution/Service、Readback、Grantを同一Roleにまとめない。
Service	Sourceの現状	Provisioner／Execution	Readback／Grant・残存条件
Step Functions	STANDARD、CMK、300秒、外部`ops_readback`	Create/Update CallerはDescribeKey・GenerateDataKey。実行RoleはDecrypt・GenerateDataKey	DescribeStateMachineの完全DefinitionにはDecrypt。Metadata-onlyでは不可。AllowOpsReadbackWorkflowCrypto、実Key ARN、kms:EncryptionContext:aws:states:stateMachineArn完全一致。実行RoleにViaServiceを類推追加しない
Scheduler	DEV Start/Stop、DISABLED、既存Schedule Group	CallerはDescribeKey・GenerateDataKey・Decryptと必要なPassRole。Execution RoleはSchedule復号用Decrypt	aws:scheduler:schedule:arnは実Schedule ARN。SQS送信用ViaService権限はSchedule復号の代替でない。Schedulerは一時Grantをサポートしない
Security Lake	現行ModuleのCreate側はFixture制約。Subscriberは既存S3/SQS分岐	Single-Region CMK。作成主体にCreateGrant・DescribeKey・GenerateDataKey等、ETLの鍵利用を限定	Data Lake設定、ETL用Grant、S3 Access、通知SQS、Lambda用権限を分離。Lake Formation Queryは別Role・別契約。Security Lake全体に一律Decryptを付与しない
CloudWatch Logs	Lambda側はSTANDARD、Bare ARN、削除保護既定true	logs.ca-central-1.amazonaws.com、Encrypt/Decrypt/ReEncrypt*/GenerateDataKey*/Describe*、aws:logs:arn完全一致	実Group Key、Retention、削除保護、Caller ViaService等。過去Keyで暗号化されたLogsも分離
Anomaly Detector	旧Fixture側に`kms_key_id`	Regional Logs Service、通常CryptoとReEncrypt用条件を分離	aws:logs:arnと`aws-crypto-ec:aws:logs:arn`、SourceAccount/SourceArn、DescribeKeyを区別。Group ARNとDetector ARNを取り違えない
Synthetics	start_canary=false、VPC、既存CMK指定なし	Lambda環境用`kms_key_arn`とArtifact用`artifact_config.s3_encryption.kms_key_arn`は独立	Artifact書込はGenerateDataKey/Decrypt等、閲覧者はDecrypt。環境用Key、Artifact Key、Code Bucket、Execution Roleを個別確認。指定なしをCMK充足としない
AMP	configuration.amp_workspaceはFixture。Ingest/Query Identityは別	Workspace作成時にService-managed Grant。Ingestion・Query RoleをKey Writerとしない	AWS公式は3 Grant。本文`aws:amp:arn`と例`aws:aps:arn`に矛盾。実Grant/CloudTrail・承認なしにどちらも認定しない
Managed Grafana	kms_key_id=var.logs_key_arn、既存Workspace Role	Workspace ProvisionerとData Source Query Roleを分離	aws:grafana:workspace-id、Grant条件・Principal・Operations。公式Policy例とCreateGrant例のOperations差を一律許可へ拡大しない
OpenSearch Serverless	Logs/AIで異なる選択・Collection	Encryption PolicyのKmsARN、必要なCreateGrant/DescribeKey	実Collection ID、Security Policy、Service Grant、GenerateDataKey/Decrypt、Network/Data Access Policy。LogsとAIの認可を混用しない
CloudWatch Add-on	選択依存の追加子Resource	Add-on自体を自動的な直接Key Consumerとしない	実生成Logs/Streams、Workspace、Pod Identity等を列挙して個別照合
Log Stream Forwarder	Splunk/AOSS、Firehose、Backup S3、Log Group、Secrets Manager	Caller、Firehose Delivery Role、S3、Destination Secret、CloudWatch Logsを用途別に分離	Stream暗号化、S3 Bucket Key、Failure Prefix、SecretARN、Logs Contextを別々に照合。Firehose内部Contextを固定値と推測しない
SSM Runbooks／Maintenance	Runbooks参照、Maintenance無効	Document所有者、Automation Role、Target Execution Roleを分離	Artifact・Output S3・Logs・参照Secret・復号対象を追跡。直接Key Consumerと一律認定しない
他Adapter	非Helix経路は現在Inventory拒否	SNS Producer、Queue Consumer、Table Role、Secret Reader	各InstanceごとにEvents、DLQ、Table、Logs、Secretの実関連付け。Helixの設定を転用しない
Pipes	STOPPED、外部`ops_event_pipe`	§4.13	SQS Source鍵・Pipe鍵・Logs鍵を分離
Schedule Controller	Queue、DLQ、Watchdog、SNS、EC2関連権限	Schedule TargetのSQS送信、Watchdog Publish、EC2 Grantを分離	Schedule鍵のDecrypt、SQS SSE、通知Topic、実Roleの完全性を確認
Syntheticsについては、確認したAPI Referenceの一部表示とCLI・Provider Sourceで公開属性の見え方が異なる。Provider v6.72.0のLambda環境用`KmsKeyArn`とArtifact用`KmsKeyArn`の別個の処理は確認済み。未指定時の実際の環境鍵を断定しない。

判定： S05/S07、X32/X33/X35、R35、U31。
T03-07／X04／I03-B — EventBridge Pipes
4.13 公式資料の矛盾
AWS公式`Encrypting EventBridge Pipes data with AWS KMS keys`の同一ページに次が併存する。
箇所	表記
Encryption Context説明例	kms:EncryptionContext:aws:pipes:arn
Key Policy例	kms:EncryptionContext:aws:pipe:arn
kms:EncryptionContextKeysの例	aws:pipe:arn
Raw CloudTrail候補は`aws:pipes:arn`または`aws:pipe:arn`であり、kms:EncryptionContext:接頭辞はIAM Policy側だけに付く。Vended Logsの`SourceArn`は別用途。

正式に単一候補を確定できる追加の公式根拠は確認できなかった。文書の一箇所を優先するだけでは不十分。
4.14 既存処理と未接続箇所
_pipe_key_contextは以下を比較済み。
- 候補Keyが二者のいずれか。
- Windowの順序、2 Event、別Event ID。
- kms.amazonaws.com、Account、Region、AssumedRole、SessionIssuer ARN。
- 成功した`GenerateDataKey`と`Decrypt`。
- requestParameters.keyIdと単一Context Map。
不足：
- Pipe ARN・Role ARNはPrefix確認のみ。実`P-eventbus-ops-pipe`と`ops_event_pipe`への完全照合がない。
- approved_keyは引数であり、独立承認の証明ではない。
- Event IDは空でない文字列にとどまる。
- 独立した取得者、監査ログの真正性、Window全体での矛盾記録、失効確認、実Role ID、DescribeKeyの別証明がない。
- 調査した固定ソース内に本Helperの実Callerを確認できなかった。
- _notification_inventoryはPipe非nullを先に拒否する。kms_keyのNotification IntentにもPipes専用Templateがない。Helper→Approval→Policy生成という実接続は存在確認できない。
- aws_pipes_pipe.operations.desired_state="STOPPED"は設定値。Outputの`desired_state`もLiteralであり、既存実Resourceの`CurrentState`証明ではない。
4.15 提案する閉じたObservation／Approval Schema
以下は次回利用する非機密の比較仕様。既存の独立Authorityに接続するための候補であり、署名サービスの存在や正式採用を意味しない。

共通型：Hash=64桁lowercase hex、Timestamp=timezone付きUTC、UUID=正規化UUID。全Field必須、明示したnullable以外のnull禁止。未知Key、重複Key、欠落を拒否。

pipe-kms-observation-v1
- schema_version:1
- kind:"pipe-kms-observation-v1"
- scope:{project,environment,partition,account_id,region}
- selection_payload_sha256,profile_binding_sha256,source_generation_sha256:Hash
- pipe:{arn,name,source_arn,target_arn,role_arn,role_id,kms_key_arn,desired_state,current_state,configuration_sha256}
- window:{start,end,observed_at,valid_until}
- reader:{authority_ref,principal_arn,principal_id,source_id,source_generation,integrity_evidence_ref,revocation_ref}
- events:list[2]。各要素は`event_id,event_time,event_source,event_name,aws_region,recipient_account_id,identity_type,identity_account_id,session_issuer_arn,session_issuer_id,key_arn,encryption_context,raw_event_sha256,evidence_ref`。
- describe_key:{key_arn,caller_arn,caller_id,metadata_sha256,authorization_evidence_ref,observed_at}
- coverage:{source_scope_sha256,window_sha256,complete,conflicting_event_ids}
- manifest_sha256:Hash。自己参照を除く明示済みCanonical ProjectionのDigest。
Readerは成功原文から`errorCode/errorMessage`なしを確認し、元のEventと正規化記録の結合を保証する。取得した監査証跡に署名付きDigestが存在する場合は、Log File、Digest、公開鍵、連鎖を独立検証する。単なる`complete=true`は無効。

pipe-kms-approval-v1
- schema_version:1,kind:"pipe-kms-approval-v1"
- scope,selection_payload_sha256,profile_binding_sha256,source_generation_sha256
- observation_raw_sha256,observation_sha256,manifest_sha256
- pipe_arn,role_arn,role_id,key_arn
- event_ids:list[2]、event_hashes:list[2]
- window_start,window_end
- raw_context_key：二候補のうち承認した単一値。
- context_value：実Pipe ARNと完全一致。
- operations:["Decrypt","GenerateDataKey"]
- describe_key_evidence_ref
- approver_authority_ref,approver_principal_id,approval_id,issued_at,valid_until,revocation_ref,signature_ref
受入条件
1. scopeがDEV/R/A。pipe.arn=arn:aws:pipes:R:A:pipe/P-eventbus-ops-pipe。実際のSource Queue、E138とは別に確認したTarget Bus、既存外部Role、ops実Keyと一致。
2. DesiredState=CurrentState=STOPPED。起動中・遷移中・欠落を拒否。
3. 既存の成功イベントで`GenerateDataKey`と`Decrypt`各1件、異なるEvent ID、同一の対象Generation、Role ID・ARN、Account、Region、鍵、Windowを要求。
4. requestParameters.encryptionContextは厳密に`{単一Raw Key:実Pipe ARN}`。両候補同時、別Key、余分なKey、空Map、Logger、Source Queue等の別用途を拒否。
5. DecryptはAWS API上KeyId省略可能な場合があるが、本プロジェクトの明示Key同定要件を緩和しない。Key ARNが証明できなければ不採用。
6. DescribeKeyは別の権限・観測。暗号操作用Context条件を付けない。
7. 承認はObservation発行後、権限ある独立承認者が対象PairとWindow、全Digestを拘束する。Collector、実行Role、Policy Writerの自己承認不可。失効・期限切れ・Generation変更を拒否。
8. 独立取得元と全Windowの完全性が証明できなければ、整合する2件だけを抜き出しても不合格。
将来のPolicy Projection

承認後に既存KMS Writerだけが、実Execution Roleに対し、対象Key上の`kms:GenerateDataKey`,kms:Decrypt、StringEquals kms:EncryptionContext:<承認Raw Key>=実Pipe ARN、ForAllValues:StringEquals kms:EncryptionContextKeys=[承認Raw Key]を生成する。値の存在は前者で必須化し、後者だけで空集合を認めない。kms:DescribeKeyは別Statement。

両候補OR、Wildcard、Prefix一致、ログ用Contextの代用は禁止。承認前のPolicy生成・実接続・Pipe起動・Traffic Generationは禁止。

判定： A06、S06、X41、R41、U41。単一Raw Keyの確定は保留。
T03-08／X03／I03-D／B11B-V05/V06 — O-23全経路
4.16 共通分類
technology_selectionのDEV既定はAPM=`cloudwatch_application_signals`、Registry=`amazon_ecr`、Logs/SIEM/AI=`unselected`。これは実運用の選択証拠ではない。以下の各Laneは認証済みSelection、実構成、実配置から導出する。
- V：VPC Workload。各実ENI/Pod・Node・Lambda・Build ProjectのVPC、Subnet、AZ、SG、NetworkPolicy、DNS、IPv4/IPv6、Endpoint、Route Table、NACL、戻り経路を確認。
- M：AWS/外部Managed Service。サービス側Delivery設定、Destination、Role、Tenant、Credential、接続APIを確認。顧客VPCを経由しない通信に偽のSubnet/NAT証拠を要求しない。
- I：Private/Internal。ECK、Cluster API、Private AWS Endpoint等。実Service、CA、NetworkPolicy、IRSA等を確認。別途外部に出る通信だけV契約を適用。
- E：外部Runner/Operator。実Runner配置、OIDC、TLS、Destination、Egress統制を確認。顧客VPC上ならVも必要。
V経路の期待形：

実Private Subnet → 同一AZ Firewall Endpoint → Firewall Subnet Route Table → 同一AZ NAT Gateway → Public Route Table → IGW → 承認FQDN

戻りは`IGW → NAT → 対象Private CIDRの同一Firewall Endpoint → Private Subnet`。実効最長一致Route、より具体的な経路、Main Table、伝播Route、TGW/Peering、追加ENI、別NAT、Proxy、IPv6 ::/0、Egress-only IGW等を確認し、迂回を許可しない。現設計はIPv6代替なしが受入条件。

Firewallは実Attachment、READY、AZごとのEndpoint READY、HOME_NET、TLS_SNI、Strict Order、所定のDrop/Alert、Stateless forwarding、Rule Group Priority、Stream Exception Policyを確認する。SGの443許可またはSNI一致だけではTLS Certificate、Tenant、最終Destinationの証拠にならない。
4.17 23経路のRoute Inventory
以下のRoute IDは新しい比較専用契約の候補識別子で、現行Catalogに全件存在するという主張ではない。SelectionがFalseなら当該Readback自体を認めず、TrueだがPlacement等が未確定ならBLOCKED。
ID／Route ID	Selection／経路	Destination・Credential・独立Readback
N01 datadog-agent	or.apm=datadog／V	承認SiteのAgent用FQDN群。datadog/datadog-secretの`api-key,app-key`。Agent/Operator設定、実SA、Site、実送信先、Credential世代
N02 datadog-otlp-relay	同上／V	https://otlp.<datadog_site>、OTLP HTTP trace。<project>-observability/datadog-secretの`api-key`のみ。Agentと別SA・Namespace・配置、Traceのみ、Logs二重送信なし
N03 datadog-siem	or.siem=datadog_cloud_siem／M	Security Lake S3とManaged EventBridge API Destination。承認Siteの`/api/intake/aws/securitylake`、POST、DD-API-KEY。Subscriber、Rule/Target、Connection、Secret Version、Integration Roleを独立結合
N04 dynatrace	or.apm=dynatrace／V	https://<environment_id>.live.dynatrace.com/apiと実際の追加通信先。dynatrace/dynakube-tokensの`apiToken,dataIngestToken`。DynaKube・Operator・Tenantを照合
N05 newrelic-kubernetes	or.apm=new_relic／V	承認US/EUの`otlp.nr-data.net`または`otlp.eu01.nr-data.net`。newrelic-license/license-key。Collector/Cluster設定と地域一致。公式にある他地域を勝手に追加しない
N06 newrelic-metric-stream	同APM、実Metric Stream構成／M	US aws-api.newrelic.com、EU aws-api.eu01.nr-data.netの`/cloudwatch-metrics/v1`。License Secret、Firehose Role、Delivery、E116 nr-metrics失敗保存。K8s経路とは別
N07 splunk-observability	or.apm=splunk_observability_cloud／V	承認RealmのIngest/API、splunk-otel-collector/splunk_observability_access_token。Collector設定、組織、Realmを照合。Legacy/Newドメインを自動で両許可しない
N08 splunk-hec	or.log_analytics=splunk／M	E114の承認HEC Endpoint、Token Secret、HEC ACK・Delivery設定、E115 logs失敗保存、Role・Key。Observability/ESと混用しない
N09 splunk-native-es	or.siem=splunk_enterprise_security／Mまたは実Collector配置	Security Lake S3/SQSのSubscriber、Identity、Subscription、Splunk製品・Edition・入力・Index・Normalizationを別証明。Federated Analytics公式例だけでは採用ES Connectorを確定不可
N10 appdynamics-otis	or.apm=splunk_appdynamics＋`otis_direct`／V	承認済みRegional OTLP Endpoint、Controller Account、<project>-appdynamics-otel/x-api-key。DEVかつ2027-04-01T00:00:00Z未満、時刻証拠30分以内。公式EOLは2027-05-31だが内部期限を延長しない
N11 appdynamics-otig	同APM＋`otig_gateway`／I/V	Customer-hosted Gateway。Package版、受信CIDR/Port、CA、Credential、Gateway→Controller経路を別々に証明。現行Resolverは外部契約待ち。OTISへの暗黙Fallbackなし
N12 elastic-logs	or.log_analytics=elastic_stack／I	同一Private ECKのLogs Endpoint、CA、専用Publisher/Index権限。Security/AI Identityとの共用不可
N13 elastic-security	or.siem=elastic_security／I＋実AWS経路	Fleet Server、Security Lake Agent、専用SA、S3/SQS、IRSA、Regional STS、E113。Private Endpointまたは実経路、Package 2.10.1、対象Namespaceを結合
N14 elastic-ai	or.ai_search=elasticsearch／I	同一ECKの独立Query Endpoint、CA、AI専用Identity、対象Index。Logs/Analyst権限を転用しない
N15 sumo-native	or.siem=sumo_logic_cloud_siem／M	Dedicated Amazon Security Lake Source、Hosted Collector、承認Deployment、S3 Subscriber、Subscription HTTPS Endpoint、Role。旧Polling SourceをNative代替にしない
N16 sumo-complementary	同SIEM＋実Complementary Source、Collectorなら`sumologic_collector=true`／MまたはV	Audit/S3 PollingとNativeのBucket/Prefix/Source範囲非重複。K8s Collectorなら`sumo-api-secret`の`SUMOLOGIC_ACCESSID,SUMOLOGIC_ACCESSKEY`、承認Namespace・Deployment・実送信先が必要
N17 solarwinds	optional.solarwinds_observability=true＋`solarwinds_hybrid=true`／V	地域別`otel.collector.<region>.cloud.solarwinds.com`等を承認済み配置から導出。solarwinds-api-token/SOLARWINDS_API_TOKEN、Collector Namespace/SA、Hybrid実配置。未決定のNamespaceを生成しない
N18 pagerduty-adapter	and.pagerduty=true、Alertmanager直接経路なし／V	E117/E118、https://events.pagerduty.com/v2/enqueueのみ。Lambda、Secret、SG、Firewall、実Routing Integrationを照合
N19 pagerduty-alertmanager	同選択＋`pagerduty_alertmanager=true`／V	monitoring/pagerduty-routing-key/routing-key、AlertmanagerConfig、実Receiver・Endpoint・SA。E117/E118を同一送信元で併用しない。Adapterの証拠を流用不可
N20 helix	H＋`eventbridge`／V	E138/E139/E140。単一承認Hostの`/events-service/api/v2.0/events`、同一OriginのVisibility API、別Secret・Tenant・実Lambda ENI。Wildcard/Suffix/Redirect/Proxyなし
N21 jfrog-publisher	or.artifact_registry=jfrog_artifactory＋対象Publisher／E	既存GitHub OIDCと`/access/api/v1/oidc/token`、実Docker Registry/Repository、Immutable Repository ID、Ref、Audience、Subject、Runner Egress。E056 ECR Mirrorは保持
N22 jfrog-pull	同Registry＋対象Cluster／V＋I	Cluster OIDC交換、専用SA、Registry Pull Secret更新先、実Node又はRuntimeのDocker Pull経路を別確認。E135 App Repository、E056 Mirror、TLS、Namespace限定
N23 jfrog-codebuild	同Registry＋対象Delivery Project／V	CodeBuild VPC、実SG、Subnet、Registry Host、Read Token Secret ARN、実Role、Prefix List/Private Endpoint/承認済みFirewall経路。allow_internet_https=falseを保持、接続未証明ならBLOCKED
4.18 固定ソースの重大な経路不整合
1. infra/modules/vpc/main.tf:191–216はPublic Route Tableを1件だけ作成し、全Public Subnetを関連付ける。
2. inspection.tf:137–143はその同じTableにStandalone aws_route.public_returnを追加する。
3. 同じTableにはIGWへのInline Routeがある。Provider v6.72.0の公式仕様はこの混用を禁止している。Route競合・上書きリスクがある。
4. _o23_paths:2653–2657は別AZで`nat_gateway_id,nat_subnet_id,firewall_route_table_id,nat_route_table_id`の全要素が異なることを要求する。共有Public Tableの構成と一致しない。
5. routing.tfの保護対象AZから直接NAT Routeを除外する処理は正しい。これを解除して矛盾を回避してはならない。
6. network-protection/network-firewall-rule-group.tfは13の適格Selectorを持つが、Selector所属だけで全23 Laneの証拠は成立しない。ECK内部3経路をむやみに外部SaaS許可に追加しない。
7. _o23_domainsはDomainを全Routeで一意に要求する。複数のJetty/Agent/Publisher/Pull等が同一承認Hostを正当に共有する場合、Firewallの共通Domain Recordと、Lane別Credential/Owner/Readbackの証拠を分離すべきである。既存一意性検査を単に削除することは不可。
8. _helix_egressのSG比較はTCP443・IPv4 0.0.0.0/0を期待する。これは既存SG形状の一致であり、任意Destinationへの到達許可を承認するものではない。Firewall経由性が欠ければ拒否する。
9. registry/delivery.tfはCodeBuildの`allow_internet_https=false`を要求する。現SGはVPC CIDR、指定Prefix List等の条件に依存しており、一般の公開JFrog Hostへの到達は証明できない。trueへの変更は解決策としない。
4.19 Route Evidenceの実装先
既存`bind_security_runtime`は`version=1`の閉じた`identity_readbacks,credential_readbacks`を検証する。selection_contract.pyが呼び出す。_sec_inventoryは承認済みResolverとCredential Catalogから候補を導出するが、実Network Readbackは発行しない。

推奨は既存AuthorityとBinder内の比較専用`version=2`として`route_readbacks`を加える方式。第二の承認サービス、別Binder、暗黙のDeployment依存を作らない。

route_readbacksのMap KeyはN01–N23の候補Route IDからSelection・構成に対応する集合だけとする。各Recordの必須Field候補：

route_id,selection_id,source_owner,source_generation_sha256,transport_kind,workload_identity,tenant_identity_sha256,destinations,credential_refs,configuration_sha256,readback_ref,observed_at,valid_until,approval_ref,revocation_ref
- destinations[]：scheme,host,port,path,region_or_realm,tls_identity_sha256,domain_review_ref。Pathが適用不能な通信だけ明示null。
- credential_refs[]：purpose,owner,backend,resource_ref,version_ref,subject_ref,permission_receipt_sha256。秘密値なし。
- V：vpc_id,subnet_ids,availability_zones,security_group_ids,eni_or_workload_ids,rule_group_arn,firewall_arn,policy_arn,endpoint_ids_by_az,route_paths_by_private_subnet,ipv6_inventory,alternate_paths,domain_inventory_sha256。
- M：service,resource_arn,delivery_configuration_sha256,role_arn,endpoint_identity,connection_ref,failure_destination_ref。
- I：cluster_identity,namespace,service_account,service_identity,ca_sha256,network_policy_sha256,aws_access_refs。
- E：runner_identity,execution_owner,egress_policy_sha256,issuer,audience,subject,repository_id,ref。非OIDC経路は該当しないFieldを型別に除外。
Evidence Subjectは`o23-route-readback-v1`として、Scope、Selection、Profile、Route ID、Transport Kind、実Owner Generation、Record Raw/Canonical Digest、承認期限を拘束。既存`o23-domain-review-v1`はFQDNの証拠として保持する。複数Laneの実配置が一つの論理Route内にある場合は、区間ごとにV/M/I/Eを分離する。

現行v1をv2の代用として承認しない。E118/E140の独立Approvalを統合しない。Reader・Catalog変更権限・承認済み版・実Placementの供給なしに正式な受入れへ移行しない。

判定： A07、D01、X36、N01–N23。

5. Confirmed Source Implementation Contracts

以下は追加の公開仕様選定を必要としない、独立して先行可能な最小変更。未供給の実効権限・Observationを補完したとみなす変更は含まない。

共通ルール：
- 固定Source上の既存Writerのみ。今回の調査から変更権限は生じない。
- 比較対象はStrict JSON。Requiredの各Fieldを検証し、Nullableは既存契約で認める箇所だけ。BooleanをIntegerとして認めない。
- require、_sec_shape、_sec_exact、digest、既存`_boundary`／`_profile_blocked`を使用。例外を成功扱いにしない。
- 現行v1、v2の既存Raw/Catalog/Subject/Generation Anchors、128 Documents、_lake_documentの131072 bytes等の既存上限を緩和しない。
- 各比較の成功結果は既存の`COMPARED`または比較内部の正常終了まで。READY_OFFLINEからActivationや適用権限を追加しない。
- 各S項目のAcceptanceはSource比較の成立条件であり、実テストを今回実行したという意味ではない。
S01 — Domain Policy・関連付け比較
- File/Symbol：scripts/ci/draft_interface_binding.pyの`_notification_keys`,_source_consistency、関連`_notification_documents`。
- 現状：Domain別追加Statementを一部生成済み。Base自己申告、重複・共有証拠・追加Grantの厳密性不足。
- Producer：既存Inventory、KMS Key/Policy Readerの正規化Document。
- Consumer/Caller：_source_leaf、_dependent_source_edge、_source_consistency。
- Input：現在の`info,docs,data,inventory,scope`、全Rootの`resource_purposes:list[str]`、6件`keys:map`、Policy Document、Key Metadata Document。既存必須Fieldを保持する。
- Change：
  1. inventory["roots"]全体からDomain→選択Purpose集合を先に構築。
  2. Bus/Archiveは同時選択のみ。既存3 Template、Alarm集合、Logs Templateを固定順序で一度だけ生成。
  3. 同じSidを発生させる共有Purposeは同一内容の場合のみ1件化。異なる内容、空・重複の追加Sid、重複追加Statement、別Resourceの取り違えを拒否。
  4. Domainごとの`base_policy,expected_policy,actual_policy,statement_digests`、Key Metadata、Grantsを同一Generation内で相互比較。
  5. E033/E035が双方ある場合、同一`(kind,key_arn)`について本文だけでなくOwner、Source Commit/Tree、State Identityも一致させる。別EdgeのApproval Ref自体を同一にする必要はない。
  6. 独立Baseの真正性が存在しない場合は、比較可能部分を通過しても既存のTrust Blockを残す。
- Output：矛盾なしの場合のみ既存後続比較へ進む。Unknown Policy、未分類Consumer、証明不足は不合格。
- Writer/Dependencies：既存Binderのみ。kms_keyのPolicy構成順との一致が必須。B08B2/B08F3の再生成Writer追加禁止。
- 互換性・禁止：未選択のPurpose、無関係13 OPEN、Registry例外、AWS-managed分岐を変更しない。
- Acceptance：E033のみ、E035のみ、両方のいずれでも対象Domainの期待集合が一致。同じPurpose別表現でPolicyが変わらず、余剰権限・欠落・別世代の混合を拒否。
- 根拠：P01、S01–S05、F17–F20。
S02 — DynamoDB候補Grantの厳密分類
- File/Symbol：scripts/ci/draft_interface_binding.py::_notification_keysのTable集合とGrantループ。
- 現状：tablesをローカルBindingから構築し、constraints.values()で種別を失い、PrincipalとOperationsは非空だけ。
- Producer：KMS Readerの`kms-grants-v1`、全Rootの認証済みPurpose集合。
- Consumer/Caller：E033/E035 _source_leaf。
- Input：grant_id:str,grantee_principal:str,retiring_principal:str|null,operations:list[str],constraints:object、実Key ARN、Account、選択Table名。DynamoDB候補ではRetiring Principalは必須非null。
- Change：
  1. selectedから5候補中実選択分のTable集合をops Domainに先行導出。obs.helix.lifecycleは`P-dynamodb-helix`、ops.table.*は`ops-<suffix>`。
  2. constraintsのKey集合を厳密に`{"EncryptionContextSubset"}`へ限定。
  3. 中身を`{"aws:dynamodb:tableName":name,"aws:dynamodb:subscriberId":A}`と完全一致させる。
  4. Grantee/Retiringは§4.10の地域Service Principal。Operationsは指定7操作の重複なし完全集合。空文字・未知Grant・別Key・別Accountを拒否。
  5. GrantId一意性に加え、同一実質Permissionの重複を検出。承認済み複数Grant契約がない場合は通さない。
  6. 全選択TableのCoverageを確認。全ページ・来歴・追加Classの証明が未供給なら既存`unavailable`を維持。
- Output：既存Grant比較の合否とCoverage。Grant作成命令を返さない。
- Writer：BearerとなるGrantはAWS Service管理。Sourceは比較のみ。
- 互換性：非DynamoDB GrantをDynamoDB例に変換しない。所有未確定分は拒否。
- Acceptance：E033のHelix TableとE035のOps4 Tableが同じKeyに存在してもRoot差による誤拒否がなく、Constraint Equalsへのすり替え、過剰操作、別Subscriber、未知Principalを拒否。
- 根拠：P01 Appendix B、S03/S09/S14、F10–F13。
S03 — Primary SNS KMS Intentの整合
- Files：infra/services/dev/ca-central-1/kms/main.tf.json、infra/modules/kms_key/main.tf.json、scripts/ci/draft_interface_binding.py。
- Symbols：notification_key_policy_design、local.notification_intent、local.notification_statements.ops、_notification_keys。
- 現状：既存Writerは4 Intentのみ。obs.alarm-topicを表現できない。
- Producer：認証済み`alarm_topic_design`と`observability_signal_design`、選択Inventory。Consumer：既存KMS WriterとE033/E035 Binder。Caller：既存KMS Root→Module。
- Inputの最小拡張：現行の閉じたBindingへPrimary専用の`primary_alarm_name:optional(string)`をRoot・Module双方に同時追加。未選択・非Primaryはnull。既存`principal_arns`は空集合を維持。
- Change：
  1. obs.alarm-topicのDomain=`ops`、Resource Type=`sns-topic`、Owner=`observability`を固定。Topic ARNは同じScopeの承認済み`topic_name`と一致し、障害Topicと異なること。
  2. Primary Alarm名は実Signalの`name`と一致し、承認済みPrefix・文字範囲・長さ制約を使用。そこから`alarm:<name>-composite`を導出。任意のPrincipal/Alarm ARN配列を入力させない。
  3. 既存Helix障害4 Alarmは`ops.notification-topic`の承認条件が成立する場合だけ生成。
  4. 選択されたPrimaryとFaultの和集合を重複なし、安定Sort。空なら当該Sidを生成せず、非空なら既存`B11BNotificationAlarmTopicCrypto`を一件だけ生成。
  5. Binderも同じInventoryから独立導出し、Topic別PublisherとDomain全体の集合を両方比較する。
- Output：既存`aws_kms_key.domain.policy`のPrepared Templateまで。M2a null必須とFixture境界を維持する。
- Error/Fail-closed：Signal不在、異なるScope、Topic衝突、未知Binding、未承認Publisher、Context実効証明欠落は拒否。外部承認なしに実適用可能へ変更しない。
- Writer：KMS Root既存Writerのみ。SNS Resource PolicyはObservability/Eventingの既存Writerを維持。
- Compatibility：既存非Primary Bindingはoptional null。SNS未選択、Helix未選択、双方選択を独立に扱う。既存Primary Alarmを変更しない。
- Acceptance：4組合せでWriterとBinderのAlarm集合が一致し、未選択Alarmを追加せず、二重Sidなし。
- 根拠：P01 D1-01、S03/S05/S08–S10、F06–F07。
S04 — TransportのSource比較
- File/Symbol：scripts/ci/draft_interface_binding.py::_notification_inventory,_notification_keys,_notification_source_input,_source_consistency。
- Producer：E033/E035、E036、E065/E067、E138/E139/E140の既存正規化Docs。Consumer：同一Binder内のHelix比較。Caller：_source_leafと最終Flat Companion比較。
- Inputs：既存`sqs-queue-v1,sns-topic-v1,helix-rule-v1,helix-transport-inventory-v1,helix-mapping-v1`。既存必須Field・Nullable契約を維持。
- Change：
  1. Inventoryの`source_event_rule_arns`は長さ1だけでなく、[D]と完全一致。実Rootでは`helix_route.dispatch_rule_arn`を単一要素配列にProjectionする。source_topic_arns=[]を維持。
  2. 実Rule ARNをF/Dに固定。targetsのKey集合をそれぞれ`{"helix-bus"}`、{"helix-queue"}へ固定し、内部`id`とも一致。
  3. 3 Queue ARNを§4.8の名前から独立導出し、取得したQueue識別子、Key、SSEと照合。実Readbackの`sqs_managed_sse_enabled`は厳密なfalse。欠落をfalseに変換しない。
  4. redrive_policyを`{deadLetterTargetArn:processingArn,maxReceiveCount:5}`、Processing側`redrive_allow_policy`を`{redrivePermission:"byQueue",sourceQueueArns:[eventsArn]}`と完全一致させる。
  5. §4.9の既存Queue Policy全文とSNS Topic Policy全文を、正規化した既存Templateから生成して比較。ARN文字列と配列の違いを無条件で同一視しない。
  6. Transport/Processingへの余分なMapping、Helix IngressへのSNS Subscription、TransportやProcessingをSourceにするPipe、未承認Target、Replay許可を拒否。
  7. E138のResource DocumentとE035、E139のResource DocumentとE033を`kind+実Resource ARN+所有Generation`で相互照合。E138/E139のTransport InventoryとE140/E139のFunction比較を保持。
- Output：矛盾したTransportは既存拒否処理。証明が不足する場合は`COMPARED`による実効権限の昇格不可。
- Writer/Dependencies：Binderだけ。E138単体はE035を前提とし、E139への循環依存を作らない。最終Helix Groupは現行Flat集合を使用。
- Compatibility：Helix以外のQueue設定・Generic SNS経路・E118・E114–E117を変更しない。
- Acceptance：誤ったRule ARN、Map Key、追加Target、誤ったDLQ種別、maxReceiveCount相違、別Generation、SSE不一致を拒否。既存30秒・5秒・185秒を保持。
- 根拠：P01 §7.3/Appendix C、S03/S06–S13、F06–F09。
S05 — SQS Provider ConflictsWith解消
- Files/Symbol：
  - infra/modules/event_integration_adapter/main.tf:16、local.queue_sse。
  - 同型の`infra/modules/instance_schedule_controller/main.tf:41`。別所有・前回許可外の可能性があるため別途C02必須。
- 現状：CMK分岐で`kms_master_key_id`と`sqs_managed_sse_enabled=false`を同時指定。
- 原因：v6.72.0 internal/service/sqs/queue.go:90–94,158–163とSDK v2.40.1のKnown Value評価。
- Producer：既存`var.queue_kms_key_arn:string|null`。Consumer：既存Events/DLQ Queue Resource。Caller：Observability Adapter／Schedule Controllerの既存Root。
- 正確な変更：CMK分岐の`sqs_managed_sse_enabled = false`だけを`sqs_managed_sse_enabled = null`に変更。kms_master_key_id = var.queue_kms_key_arnを維持。CMKなしの分岐は`true`と`null`の既存組合せを保持。
- Output：CMK指定時はProviderへKMS Keyを指定し、競合するSQS-managed属性は未指定。CMK未指定時は既存SSE-SQS要求。
- Reject：HelixでKey不在、誤Domain、実CMK Readback不一致を拒否。競合回避のための暗号化解除・Key削除は禁止。
- Writer Rule：各既存ModuleのQueue Writerのみ。Resource Address、Retention、Visibility、Redrive、Lifecycleを変更しない。
- 同時変更：同じLocalを使う各Queueは同時に反映される。Binderの実測`false`契約とTerraform入力`null`を混同しない。
- Acceptance：Known CMK指定時に相互競合属性を同時指定しない。非CMK動作不変。Provider実行による確認は今回未実施。
- 根拠：S09/S15、F33–F35。
S06 — Pipes純粋比較処理の補強
- File/Symbol：scripts/ci/draft_interface_binding.py::_pipe_key_context。
- 現状：比較Helperあり。呼出・Authority未接続。
- Producer：§4.15の承認済みObservationへ将来接続する既存独立Reader。Consumer：既存Binder内の比較Helper。現在の実Production Callerは未確認。
- Input：既存Events、Scope、Key ARN、Pipe ARN、Role ARN、開始・終了、承認Raw Key。追加入力は既存の承認済みRole ID、実Pipe構成Projection、承認済みObservation参照。
- Change：対象Pipe名を完全固定、実Configuration/Roleと完全一致、Event IDのUUID整合性、2 EventのDistinct、Raw Map単一Key、両操作で同一Context、Role ID、正常終了、同一Window・Generationを比較する。
- Output：条件成立時のみ比較正常終了。Raw Key自体をHelperが選択しない。動的PolicyやApproval Receiptを出力しない。
- Reject：承認対象不一致、追加Key、両候補、観測失敗、未署名、ログ用途、別Source Queue、別Role、Window外を拒否。
- Writer/Dependencies：Binderのみ。実際のReader、Approval、Role Policy、KMS Intent接続はX41/C03/C06の解消後。それまでは既存PipeのInventory Blockを維持する。
- Acceptance：一方の候補を明示して整合する観測を比較できるが、その候補の正当性は独立承認なしに成立しない。実行・起動経路は追加しない。
- 根拠：P01 G2、S03/S06/S07、F14–F17。
S07 — 既存Resource Documentの未使用属性補強
- File/Symbol：scripts/ci/draft_interface_binding.py::_notification_keysと必要な`_source_consistency`。
- Producer：現在の`event-archive-v1,dynamodb-table-v1,sfn-workflow-v1,logs-group-v1`、Root別Configuration Projection、E066関連Docs。Consumer：E033/E035比較。
- Change：
  - Archiveは`retention_days`、event_patternを実operations.events構成から導出して完全比較する。
  - DynamoDBは§4.11のKey Schema、Billing、PITR、TTL、削除保護を比較。OpsのPITR期間は`approved_pitr_days`と一致。Helixの期間は別承認値未供給なら推定しない。
  - SFNは実`role_arn`と承認された外部Role及びE066のWorkflowを結合。Role Key=`ops_readback`、既存ASL Digest、STANDARD、ACTIVE、CMK、300を保持。
  - LogsはBare ARN、STANDARD、deletion_protection_enabled=trueと、既に供給された承認済みRetentionを比較。
- Input/Output：既存Docの閉じたBody。key_schemaに必要な文字列型情報等が供給されない場合は推測で補完せず拒否。単なるResource一致は実効権限の成功と区別する。
- Writer：Binderのみ。外部Role変更、Resource Replacement、TTL/PITR/Retention変更は禁止。
- Acceptance：正しいARNでも異なるRole、Definition、Pattern、Retention、Table Key、PITR、Log Classを受理しない。
- 根拠：P01 Appendix B/C、S03/S06/S09/S11/S14–S16、F01–F05/F10/F21/F23。
6. Existing Implementation Already Satisfied
ID	既存実装	変更不要の範囲
A01	_source_keys、_notification_inventory	6件一意性、基本14件の条件付き導出、既存v1/v2分離
A02	Eventing Module、KMS Writer	Classic属性、Archiveの独立Key、既存3 Sid。v2対応追加不要
A03	Primary SNS、Transport SNS Policy	指定AlarmのResource PolicyとSourceAccount、別Topic設計
A04	Adapter	185/180秒、30秒、Batch Window 5秒、Helix DEV削除保護、Mapping停止
A05	Access Root、_sec_service	実Forward Roleの既存Writer、限定Trust・PutEvents
A06	Eventing Pipe	desired_state=STOPPED、既存Role/Source/Target構成
A07	_o23_domains、_helix_egress	PagerDuty既定SelectorとHelix専用Selector、E118/E140の別比較
前回仕様書U03/U04に記載された削除保護修正前の説明より、固定Commitの`event_integration_adapter/main.tf:148`が優先される。再実装しない。

同じく、Archive Key設定、既存Output、Helix Queue KeyとTable ARNの取得口は固定Commitに存在する。存在することと実環境Authority成立を混同しない。

7. Owner Decisions Required

D01 — O-23 Public Route Table所有方式

判断対象： 共有Public Route Tableを維持して単一方式でRouteを所有するか、AZ別Public Route Tableへ変更するか。

理由： 現行`public[0]`とBinderの異AZ間一意性が矛盾し、Inline/Standalone混在もProvider契約に違反する。単なる比較条件緩和では解消しない。Resource Ownership、既存State、移行影響があるためSource修正の自動承認対象ではない。
選択肢	メリット	デメリット・影響
A：共有Public Table維持、Routeを単一方式に統一	現構成のPublic Subnet関連付けを維持。変更範囲を比較的小さくできる	共有Tableに全保護CIDRの戻り経路が必要。Binderに厳密な共有Tableモデルが必要。既存Route所有方式の移行を要する
B：AZごとにPublic Tableを分離し、単一方式で所有	同一AZでの経路分離が明示的。現BinderのAZ別一意性と合わせやすい	Public Subnet Associations、Route Table、関連Stateへの影響が大きい。差し替え・移行中の経路喪失リスク
C：構成変更なしで該当Laneを閉鎖維持	未承認変更なし。安全境界を維持	Multi-AZのO-23実効受入れが未解消
推奨：A。 既存構成維持の原則に適合する。具体的には同一TableのIGW Routeと全`public_return`を一つの所有方式に統一する。既存Standalone Routeを維持する場合もInline側を残してはならない。どちらの移行が既存Stateと整合するかは、実際の所有・Stateに対する別承認が必要。

Binderでは共有Tableを無条件に許可せず、同一の承認Table ID、全関連Public Subnet、実IGW、Private CIDRごとの厳密な同一AZ Endpoint、異なるAZのNAT Gateway・NAT Subnet・Firewall Tableの分離を確認する。

判断後に解消できるもの：SourceのMulti-AZ設計矛盾と単一Writerの方向。

判断後も残るもの：移行権限・実State・実Route・Endpoint・セキュリティ・経路読戻し。今回の調査では変更しない。

既承認のD1、D4、OD-01、O-22、O-23、6 Domain、M2a、Q3を再承認事項には戻さない。
8. External Contracts Required
ID	不足する正式契約・提供元	公開資料で確定した範囲／未確定範囲	最小提供情報・解消条件・先行変更
X31	AWS Security／IAM／KMS Ownerの独立Reader・Approval契約	Get/ListKeyPolicy、IAM Role/Policy、Grant評価原則は確定。実Baselineと組織Policy・セッション評価経路は未供給	Schema版、Reader実ID、Scope、承認Authority、Role/Key Generation、全PolicyのDigest・Default Version・失効照会・完全性証明。S01/S07先行可能
X32	Root Ownerの全Consumer Inventory契約	固定Rootの候補と14基本集合は確定。非nullの実構成・追加子Resource・不存在証明は未供給	閉じた実Configuration Projection、選択Digest、Root State、全子ARN、各Key ARN、用途、Owner、Source世代、実効取得版。Unsupported Lane処理は現行Profile契約との整合を要する。S01–S04先行可能
X33	KMS/DynamoDB/AWS各Service OwnerのGrant Class Catalog	DDB候補とAPI Field、AMPの3 Grant等は確認。追加Grant数・Principal表現・作成主体の完全契約は未確定	ListGrants全ページの正規化Schema、Class、Multiplicity、GrantId、Grantee/Retiring、Operation、Constraint、CreateGrant来歴、失効条件。S02先行可能
X34	AWS SNS/SQS/EventBridge/KMS Security Owner	Resource Policyと必要KMS操作は確定。実PublisherのSourceArn・Context伝播は確定不能	CloudWatch→SNS、Dispatch→Queue、Forward/Dispatch→Transportの各操作について正式な適用条件、対象Region/Accountの実Principal・実要求Context、既存Policyの効果証明。S03–S05先行可能
X35	外部`ops_readback`、ops_event_pipe、Scheduler、Workspace、Security Lake等のOwner	Service別API要件は§4.12。実Role、版、Grant Class、対象Resourceは未供給	承認Role ARN/ID、Trust、Boundary、Managed/Inline Policy全件、対象Key・Service Metadata、Reader権限、Grant来歴、版。外部Roleを自動修正しない。S07先行可能
X41	CloudTrail証跡Owner／KMS Security approver	Pipes単一Contextの必要性と比較条件は確認。二候補のどちらが適用されるか、認証された実取得経路は未確定	§4.15のObservation/Approval正式版、対象Region・API世代、独立Collector、承認者ID、ログ真正性、失効、同一Generationの既存成功対。S06のみ先行可能
X36	Network、EKS、Delivery、SaaS各Owner	23 Laneの選択・技術的区別は確定。実Placement、Tenant、Credential、全FQDN・全区間は未供給	§4.19の版付きRoute Evidence、実Endpoint/Realm/CA、Namespace、Role、実Runner、経路Owner、DNS・Firewall・全Route読戻し。OTIGは採用Release付属資料、Sumo/SolarWindsは実配置、SplunkはEdition/Connectorが追加必須
API仕様だけで実効権限や実在するAuthorityを認定しない。AWSの`latest`資料とProvider固定版が示す機能を、実Tenantの導入Versionや承認済みSchemaと混同しない。

9. Codex Environment Checks Required
ID	確認環境・対象	確認方法、期待結果、拒否条件	対象Work Unit／残存事項
C01	次回実装用Checkout	実Branch、HEAD、Tree、Parent、Worktree、Remote、適用Instructions、変更ガード、Workflow/PR Trigger影響を既存統制に従い状態照合。今回の固定SHAまたは次回明示された新Baselineと一致が必須。不一致時は書込み停止、修復・Branch切替なし	I03-A/B/C/D。固定Commit内容は調査済み、未来のCheckout鮮度のみ残る
C02	同一Checkoutと新たな許可Path一覧	§13の実Path、Mode、Blob、Owner、Protected Scope、Writer、Callerを次回許可目的と比較。既存Writer以外、Permitなし、変更されたBlobは該当変更を拒否	全I03。特にSchedule Controller、Network/VPC、KMS Root、共有Binderの許可範囲。過去の64/68 Pathを自動復活しない
C03	既存独立Reader・Approval・Runner接続環境	既存の実Callerから認証済みReader、Approval、失効、Cleanupまで、非機密の接続Evidenceを確認。Role ID、Issuer、実Adapter、Projection版、呼出元の一致。単なる引数、Helper、Callback、自己申告は不合格	I03-A/B/C/D、I04/I05/I06連携。_pipe_key_contextの実Caller不足、Helix Authority供給元不足は静的調査で判明済み
C04	実Worker Host	T03ではDecoder Worker対象外。実確認禁止、未実施	SA06側。T03の受入条件へ流用しない
C05	実Artifact資格確認	T03ではDecoder Artifact対象外。実確認禁止、未実施	SA06側。Provider公式Source確認とArtifact資格確認を区別
C06	供給済みの承認済み非機密資料	X31–X36/X41のSchema版、Baseline、Manifest、Authority参照、選択Scope、失効条件、Provider lock、対象Releaseを照合。欠落・異なるGeneration・失効時は当該Lane拒否	全I03。AWS Provider v6.72.0、SDK v2.40.1の公開技術調査は再実施不要。実供給資料との差のみ確認
C03/C06の確認目的で実Credential、Token、Secret、実AWS応答を今回取得してはならない。

10. Runtime Evidence Required

以下は将来の別承認されたEvidence取得設計である。今回取得していない。

10.1 共通要件
- 発行元：実ResourceのControl Planeまたは認証された監査証跡。
- 取得主体：該当Writer、実行Role、申請者と独立する、承認されたRead-only Reader。
- 環境：DEV、aws、A、ca-central-1、承認された選択・実Resource世代。
- 対象識別：ARN、Role ID、Key ID、Resource ID、Configuration Version、選択/Configuration/Stateの各Digest。
- 時点：対象変更の反映後、同一承認Window内。observed_at <= now < valid_until。時刻の自己申告不可。
- 真正性：Raw EvidenceのDigest、Canonical ProjectionのDigest、取得者Identity、発行元、署名または承認済みの等価Integrity証明。
- 有効期限：既存の承認TTLを適用。未定義の有効期間を勝手に設定しない。認可、鍵、Policy、Role、Route、Tenant、Version、Selection、Generation変更時は再評価。
- 失効：承認取消、Key無効、Role再作成、Rotation、Credential Version変更、Route/Firewall変更等を独立確認。失効判定不能は拒否。
- 制限：秘密値、実Event本文、実顧客データを比較用Documentへ保存しない。必要な非機密Metadataと独立参照だけを使用。
10.2 必要なEvidence
ID	発行元・対象API等	比較対象と合格条件
R31	AWS KMS DescribeKey,ListAliases,GetKeyRotationStatus,ListKeyPolicies,GetKeyPolicy,ListGrants、IAM GetRole,ListRolePolicies,GetRolePolicy,ListAttachedRolePolicies,GetPolicy,GetPolicyVersion、組織・境界・Endpoint統制	完全6 Domain、全Consumer、実Policy、Grant、Role/Session/Boundary、全許可・拒否経路が承認集合と一致
R32	CloudWatch DescribeAlarms、SNS GetTopicAttributes,ListSubscriptionsByTopic、KMS実効証明	実Primary/障害Alarm、Action状態、Topic、Publisher、CMK、Subscription、SourceAccount・SourceArnの整合
R33	EventBridge DescribeEventBus,DescribeArchive,ListArchives,ListRules,DescribeRule,ListTargetsByRule、SQS GetQueueAttributes,ListDeadLetterSourceQueues、Lambda GetFunctionConfiguration,ListEventSourceMappings,GetEventSourceMapping等	全Rule/Target/Queue/Redrive/Mapping、正しいRole、鍵履歴と旧鍵の必要性、全Consumer不在証明、処理とTransportの分離
R34	KMS ListGrants全ページ、CloudTrailの既存`CreateGrant`、DynamoDB DescribeTable,DescribeContinuousBackups,DescribeTimeToLive	§4.10–11のTable別Class、全Grantの所属・来歴・完全性、PITR、TTL、実Key
R35	Step Functions、Scheduler、Logs、Synthetics、AMP、Grafana、Security Lake、AOSS、Firehose、SSM各公式Describe/Get/List APIの対象設定	§4.12の選択別Resource、Provisioner、Role、Service-managed Grant、Reader、対象Keyを個別照合
R41	既存CloudTrail KMSイベント、DescribePipe、IAM Role Reader、KMS Key Reader	§4.15の成功2操作、実Role/Key/Pipe、同一単一Raw Key、独立承認、STOPPED。既存証拠がなければ保留
N01–N23	EC2 Subnet/ENI/SG/Route Tables/NAT/Network ACL/Endpoint、Network Firewall DescribeFirewall,DescribeFirewallPolicy,DescribeRuleGroup、EKS/Workload Metadata、各Managed Delivery・Tenant設定の独立Reader	§4.16–19の区間別経路。実選択された全Laneの完全性、同一AZ、対称経路、TLS、Credential参照、重複送信・NAT迂回なし
APIの一部を参照できない場合、空配列・null・デフォルト値による不存在認定は禁止。実観測のためにPipe起動、実Traffic、実メッセージ送受信、Replay、Secret取得を要求しない。既存証拠で不十分なら保留する。

11. Cross-Task Dependencies
Task／Subagent	接続契約	必要な入力・期待出力・不一致時の影響
T02／SA02	X09/X10、OD-02、既存IAM・JFrog Publisher/Pull/CodeBuild、独立Credential・Security Runtime比較	Immutable Repository ID、対象Full Ref、Audience、Subject、Role ID、Runner配置、E056/E135、Credential用途。N21–23の区間別Readbackとの一致が必須。Publisher経路の証拠をPullやCodeBuildへ転用不可
T04／SA04	X02、Helix Runtime Authority、Mutation/Visibility分離、DynamoDB Watermark、E138/E139/E140	同一Tenant・Origin、別Secret Metadata、承認済み実Role、Queue ARN、Primary Composite、Generation、Role Permission、Lifecycle Table Schema。Source比較とRuntime再送防止を統合。実Authority不在のままMappingを有効化しない
T05／SA05	X05/X06/X07、Security Lake、Splunk/Datadog/Sumo	Subscriber、Source Version、通知設定、Service-managed Rule/Target/Connection、Role、Credential Version、実際のS3/SQS/HTTPS経路、Connector Edition。E113を非Elastic経路の万能証拠に使わない
T06／SA06	X08、I07-F19、Elastic Security、実S3 Object・KMS・IRSA・Network	実Bucket/Prefix/Object Version、Key ARN、Bucket Key有無、S3/KMS権限、SQS、専用SA、ECK Endpoint/CA、Package版。N13の経路と同じ実Resource世代へ結合。OFFLINEをLIVEへ昇格しない
メインAstraが照合すべき事項：
1. S01–S07と他担当の共有Binder変更が同一Symbolを上書きしないこと。
2. X31、X41、X36、X02等で同じ証拠を別用途のApprovalへ流用しないこと。
3. I03の停止設定、I04のDeadline/Reconciliation、I05のNative SIEM、I06のCredential、I07の実Object証拠が同一Selection・Scope・Generationを使うこと。
4. E138単体のE035依存と、最終E139/E067のFlat Companion比較を循環させないこと。
5. I08でI03-A/B/C/Dを一括完了にしないこと。実効権限の未解決点を関連Work Unitへ個別伝播すること。
12. Official Reference Register

確認日共通：2026-12-16 UTC。AWSは特記がない限り商用AWSの公式`latest`資料。版は公開資料の確認対象であり、実アカウントの導入版認定ではない。HashiCorpは固定Release Tagの公式Source。Vendor資料は対象Routeの仕様確認に限定する。
Evidence ID	Vendor	Official Document	Version	URL	Section	確認結果
F01	AWS	Encrypting EventBridge event buses with AWS KMS keys	Classic/latest	公式 (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-event-bus-cmkey.html)	Context・Policy・Permissions	ClassicのBus Context、ServiceとCaller分離、AWS起源イベントの扱い
F02	AWS	Encrypting EventBridge archives with AWS KMS keys	Classic/latest	公式 (https://docs.aws.amazon.com/eventbridge/latest/userguide/encryption-archives.html)	Key policy	Source Bus Context、ReEncrypt、別DescribeKey
F03	AWS	Encryption at Rest for Amazon EventBridge Custom Event Bus	v2/latest	公式 (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-custom-bus-encryption.html)	Branch keys・access paths	event-busv2専用契約。現行へ適用不可
F04	HashiCorp	AWS Provider EventBridge Bus／Archive	v6.72.0	bus.go (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/events/bus.go)・archive.go (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/events/archive.go)	Bus L76,135–136,196,225–226／Archive L65,111–112,150,178–179	Classic APIのKmsKeyIdentifier対応
F05	AWS	Archiving and replaying events／DescribeArchive／ListRules	latest	Archive (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-archive.html)・API (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeArchive.html)・Rules (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListRules.html)	Managed Rule、Source、一覧	Archive管理Ruleと実設定の分離
F06	AWS	Managing Amazon SNS encryption keys and costs	latest	公式 (https://docs.aws.amazon.com/sns/latest/dg/sns-key-management.html)	AWS service publishers	Publisher権限、EventBridge固有制限
F07	AWS	Notifying users on alarm changes／Alarm events and EventBridge	latest	SNS (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Notify_Users_Alarm_Changes.html)・EventBridge (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html)	SourceArn・Composite Alarm	Alarm ARNと状態イベント
F08	AWS	Event bus routing／Resource policies／Rule DLQ／Targets	latest	Bus (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-bus-to-bus.html)・Policy (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-use-resource-based.html)・DLQ (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-dlq.html)・Targets (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html)	Sender role・SQS・KMS	Bus転送Role、RuleとBus DLQの差、Queue暗号化要件
F09	AWS	Amazon SQS Key management／Lambda SQS configuration	latest	SQS (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-key-management.html)・Attributes (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_GetQueueAttributes.html)・Lambda (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)・DLQ (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)	Producer・Consumer・旧Key・Visibility	権限分離、旧鍵、Redrive、6倍＋Window
F10	AWS	DynamoDB encryption at rest usage notes	latest	公式 (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html)	Context・CreateGrant例	TableName、SubscriberId、7操作の候補例
F11	AWS	ListGrants／GrantListEntry	latest	ListGrants (https://docs.aws.amazon.com/kms/latest/APIReference/API_ListGrants.html)・GrantListEntry (https://docs.aws.amazon.com/kms/latest/APIReference/API_GrantListEntry.html)	Pagination、Principal fields	全ページ・Principal表現とGrantId
F12	AWS	GrantConstraints／Creating grants	latest	Constraints (https://docs.aws.amazon.com/kms/latest/APIReference/API_GrantConstraints.html)・Grants (https://docs.aws.amazon.com/kms/latest/developerguide/create-grant-overview.html)	Subset/Equals・Operations	Constraintの種類と権限範囲を区別
F13	AWS	CreateGrant CloudTrail records	latest	公式 (https://docs.aws.amazon.com/kms/latest/developerguide/ct-creategrant.html)	Request/Response	作成来歴とGrantId結合
F14	AWS	Encrypting EventBridge Pipes data with AWS KMS keys	latest	公式 (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes-cmkey.html)	Encryption context・Key policy	同一ページでplural/singular不一致
F15	AWS／HashiCorp	DescribePipe／Event source permissions／Pipe implementation	latest／v6.72.0	API (https://docs.aws.amazon.com/eventbridge/latest/pipes-reference/API_DescribePipe.html)・Permissions (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-pipes-permissions.html)・Provider (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/pipes/pipe.go)	CurrentState/DesiredState、L82,147–168,216–225	Pipe鍵・Source権限・実状態の区別
F16	AWS	Decrypt／GenerateDataKey CloudTrail records／CloudTrail integrity	latest	Decrypt (https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html)・GenerateDataKey (https://docs.aws.amazon.com/kms/latest/developerguide/ct-generatedatakey.html)・Integrity (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-custom-validation.html)	KeyId、監査記録、署名検証	Observationの真正性・対象固定
F17	AWS	AWS KMS condition keys／Encryption context	latest	Conditions (https://docs.aws.amazon.com/kms/latest/developerguide/conditions-kms.html)・Context (https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html)	EncryptionContextKeys、ForAllValues	Raw Key・IAM Key・存在条件の区別
F18	AWS	GetKeyPolicy／ListKeyPolicies	latest	Get (https://docs.aws.amazon.com/kms/latest/APIReference/API_GetKeyPolicy.html)・List (https://docs.aws.amazon.com/kms/latest/APIReference/API_ListKeyPolicies.html)	PolicyName	defaultと`AWS_RAM`
F19	AWS	Troubleshooting AWS KMS permissions／IAM policy evaluation	latest	KMS (https://docs.aws.amazon.com/kms/latest/developerguide/policy-evaluation.html)・IAM (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)	Key Policy、IAM、Grant、Deny	実効権限の複数経路
F20	AWS	PutKeyPolicy	latest	公式 (https://docs.aws.amazon.com/kms/latest/APIReference/API_PutKeyPolicy.html)	Policy requirements	32,768 bytes、Key Policy制約
F21	AWS	Data at rest encryption in Step Functions	latest	Encryption (https://docs.aws.amazon.com/step-functions/latest/dg/encryption-at-rest.html)・Describe (https://docs.aws.amazon.com/step-functions/latest/apireference/API_DescribeStateMachine.html)	Execution role・Caller・ViaService	STANDARD実行権限とReaderを分離
F22	AWS	Encryption at rest in EventBridge Scheduler	latest	公式 (https://docs.aws.amazon.com/scheduler/latest/UserGuide/encryption-rest.html)	Caller、Execution、CloudTrail	Schedule Context、Grant非対応
F23	AWS	CloudWatch Logs encryption／Anomaly detector encryption	latest	Logs (https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html)・Detector (https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/LogsAnomalyDetection-KMS.html)	Context、Regional Service	通常LogsとDetector再暗号化条件
F24	AWS／HashiCorp	CreateCanary／Canary artifacts／Synthetics Provider	latest／v6.72.0	API (https://docs.aws.amazon.com/AmazonSynthetics/latest/APIReference/API_CreateCanary.html)・CLI (https://docs.aws.amazon.com/cli/latest/reference/synthetics/create-canary.html)・Artifact (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Synthetics_artifact_encryption.html)・Provider (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/synthetics/canary.go)	Lambda env・S3 encryption、L346,436,491,687–705	2つの鍵指定箇所
F25	AWS	Amazon Managed Service for Prometheus encryption at rest	latest	公式 (https://docs.aws.amazon.com/prometheus/latest/userguide/encryption-at-rest-Amazon-Service-Prometheus.html)	Grants、Context、CloudTrail	3 Grant、本文と例のKey不一致
F26	AWS	Amazon Managed Grafana encryption at rest／OpenSearch Serverless encryption	latest	Grafana (https://docs.aws.amazon.com/grafana/latest/userguide/AMG-encryption-at-rest.html)・AOSS (https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-encryption.html)	Grants、Encryption Policy	Workspace/Collection別のService Grant
F27	AWS	Security Lake data protection／Subscriber access／Lake Formation	latest	Protection (https://docs.aws.amazon.com/security-lake/latest/userguide/data-protection.html)・S3 Subscriber (https://docs.aws.amazon.com/security-lake/latest/userguide/create-subscriber-data-access.html)・Query (https://docs.aws.amazon.com/security-lake/latest/userguide/prereqs-query-subscriber.html)・Lake Formation (https://docs.aws.amazon.com/lake-formation/latest/dg/register-encrypted.html)	CMK、ETL、S3、Query	Single-Region、Grant、Subscriber目的別権限
F28	AWS	Firehose security and destinations／S3 SSE-KMS／Secrets Manager	latest	Permissions (https://docs.aws.amazon.com/firehose/latest/dev/controlling-access.html)・Encryption (https://docs.aws.amazon.com/firehose/latest/dev/encryption.html)・Secrets (https://docs.aws.amazon.com/firehose/latest/dev/secrets-manager-how.html)・S3 (https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)・Secret Context (https://docs.aws.amazon.com/secretsmanager/latest/userguide/security-encryption.html)	Delivery Role、Destination、Key Context	Serviceごとの異なる暗号境界
| F29 | AWS | Avoiding asymmetric routing／IGW and NAT architecture | latest | Symmetry (https://docs.aws.amazon.com/network-firewall/latest/developerguide/asymmetric-routing.html)・Architecture (https://docs.aws.amazon.com/network-firewall/latest/developerguide/arch-igw-ngw.html) | Forward/return | Firewall対称経路 |
| F30 | AWS | Stateful domain list rule groups／VPC route priority | latest | Domain (https://docs.aws.amazon.com/network-firewall/latest/developerguide/stateful-rule-groups-domain-names.html)・Priority (https://docs.aws.amazon.com/vpc/latest/userguide/route-tables-priority.html) | TLS_SNI、HOME_NET、Longest Prefix | SNI制御の範囲とRoute迂回 |
| F31 | HashiCorp | AWS Route Table resource | v6.72.0 | 公式Source L123 (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route_table.html.markdown#L123) | Inline/Standalone Routes | 同一Tableでの混用禁止 |
| F32 | AWS | NAT gateway basics／CodeBuild VPC support | latest | NAT (https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html)・CodeBuild (https://docs.aws.amazon.com/codebuild/latest/userguide/vpc-support.html) | Zonal NAT、VPC connectivity | Build経路は配置・SG・Routeの別証明 |
| F33 | HashiCorp | AWS Provider SQS Queue | v6.72.0 | 公式Source (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sqs/queue.go) | L90–94,158–163 | 相互ConflictsWith。Blob 39b67190dc083f039c8a51b931aa384335c51ae2 |
| F34 | HashiCorp | AWS Provider go.mod／Plugin SDK schema | v6.72.0／v2.40.1 | go.mod L329 (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/go.mod#L329)・schema.go (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/helper/schema/schema.go) | L1903–1965 | 既知値の明示存在が競合判定の対象 |
| F35 | HashiCorp | Plugin SDK HCL2 config conversion | v2.40.1 | values.go (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/internal/configs/hcl2shim/values.go) | L55–62,130–143 | null省略とfalse保持の差 |
| F36 | HashiCorp | CloudWatch Metric Alarm／DynamoDB Table | v6.72.0 | Alarm (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/cloudwatch/metric_alarm.go)・Table (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/dynamodb/table.go) | L60–64／L389–393 | Alarm Action既定true、PITR期間Optional/Computed |
| V01 | Datadog | Network Traffic | Agent/現行 | 公式 (https://docs.datadoghq.com/agent/configuration/network/) | Outbound traffic | AgentのSite別通信、TCP443 |
| V02 | Datadog | Datadog OTLP Traces Intake Endpoint | OTLP HTTP/現行 | 公式 (https://docs.datadoghq.com/opentelemetry/setup/otlp_ingest/traces/) | Direct trace intake | RelayとAgentを分離 |
| V03 | Datadog | Amazon Security Lake | Cloud SIEM/現行 | 公式 (https://docs.datadoghq.com/integrations/amazon-security-lake/) | Subscriber credentials・Endpoint | Site別API DestinationとDD-API-KEY |
| V04 | Dynatrace | Kubernetes platform monitoring | SaaS/現行 | 公式 (https://docs.dynatrace.com/latest/ingest/setup-on-k8s/deployment/platform-observability) | DynaKube apiUrl | Environment固有API |
| V05 | New Relic | New Relic OTLP endpoint | 現行 | 公式 (https://docs.newrelic.com/docs/opentelemetry/best-practices/opentelemetry-otlp/) | Region endpoints | US/EU等の分離 |
| V06 | New Relic | Manual integration from AWS console | 現行 | 公式 (https://docs.newrelic.com/docs/infrastructure/amazon-integrations/aws-integration-for-metrics/manual/) | Firehose HTTP Destination | Metric Stream用URL |
| V07 | Splunk | View your realm, API endpoints, and organization | Observability Cloud | 公式 (https://help.splunk.com/en/splunk-observability-cloud/administer/org-reference-info/view-your-realm-api-endpoints-and-organization) | Realm endpoints | Legacy/New Domain、組織別確認 |
| V08 | Splunk | Create the Amazon Security Lake subscriber for data ingestion | Cloud Platform 10.4.2604 | 公式 (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.4.2604/ingest-and-search-amazon-security-lake-datasets/create-the-amazon-security-lake-subscriber-for-data-ingestion) | S3/SQS | Federated Analyticsの経路例。採用ESの証明不可 |
| V09 | Splunk | OTIS to OTIG migration overview | AppDynamics SaaS、2026-12-09更新 | 公式 (https://help.splunk.com/en/appdynamics-saas/appdynamics-otis-to-otig-migration-guide/migration-overview) | Architecture、EOL | Customer-hosted Gateway、2027-05-31 EOL |
| V10 | Elastic | Amazon Security Lake integration | 公開現行、固定Package判定は別 | 公式 (https://www.elastic.co/docs/reference/integrations/amazon_security_lake) | S3 SQS mode | Agent取得経路。実Package版の認定ではない |
| V11 | Sumo Logic | Amazon Security Lake Source | 現行 | 公式 (https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/) | Subscriber、S3、Endpoint | 専用SourceとPollingを区別 |
| V12 | SolarWinds | Data centers and endpoint URIs | Observability SaaS/現行 | 公式 (https://documentation.solarwinds.com/en/success_center/observability/content/system_requirements/endpoints.htm) | OTLP telemetry | 地域別Endpoint、443 |
| V13 | PagerDuty | Sending an Alert Event | Events API v2 | 公式 (https://docs.pagerduty.com/developer/send-alert-event) | Enqueue URL | events.pagerduty.com/v2/enqueue |
| V14 | BMC Helix | Event management endpoints in the REST API | 26.2候補 | 公式 (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/) | Events endpoint | v2.0イベントPath。実Tenant版未確認 |
| V15 | JFrog | OIDC Token Exchange | Platform/現行 | 公式 (https://docs.jfrog.com/administration/reference/oidctokenexchange) | Token endpoint | /access/api/v1/oidc/token。実Provider設定・Runnerは別 |
13. Source Evidence Register

共通Repository・Commitは§1。以下では`C`を`53b654884e472e1f8029566f771d23cb9a6ff5fb`、R/を`infra/services/dev/ca-central-1/`、M/を`infra/modules/`、Bを`scripts/ci/draft_interface_binding.py`、K/を`kubernetes/gitops/alternatives/`とする。Blobは主対象3件を全文、その他は取得した識別用接頭辞を併記した。行番号は固定Commit基準。
Evidence ID	File Path	Symbol	Line Range	Commit／Blob	確認結果
P01	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0, U02–U04, Appendix B/G2/G3, Part II	9–19,89–101,140–171,278–301,795–810,1076–1079,1204–1218,2031–2134,2475–2494	指示指定版	優先順位、承認設計、実環境証明と権限の分離
P02	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	O-07/O-08/O-22/O-23	全11頁、抽出443–465付近	v19.1	Credential管理、Firewall、FQDN、迂回禁止
S01	infra/catalog/capabilities.json、infra/catalog/profiles/contracts.json	key_consumers,notification_key_plan	456–473／3228–3299	C	OPEN 15件、Registry例外、v2根集合
S02	B	_predicate_status,_notification_inventory,bind_selection_profile,_source_keys	1345–1355,1498–1590,1667–1695,3032–3040	C／`48786dbf77ed726cef88a743c07655ed88720d88`	14条件、未対応追加Consumer、6 Domain
S03	B	_notification_documents,_pipe_key_context,_notification_bus_statements,_notification_keys	3462–3700	C／`48786dbf77`	Documentの閉じた型、Domain比較、Grant不足、Pipes Helper
S04	B	_source_companions,_source_leaf,_source_consistency,_dependent_source_edge	2993–3014,3868–4008,4045–4099,4165–4251	C／`48786dbf77`	Leaf先行、Flat Group、共有証拠・Generation
S05	R/kms/main.tf.json、M/kms_key/main.tf.json	notification_key_policy_design,notification_intent,notification_statements,aws_kms_key.domain	Root 32–38,65–70,96／Module 20–60,77–145	C／Module f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f	M2a・Fixture、既存4 Intent、Primary欠落、6鍵単一Writer
S06	M/eventing/main.tf.json	Bus、Archive、Queue、Topic、Pipe、event_resources_candidate	43–127	C／`fcf4538f75`	Classic実Key設定・Output、Policy、停止Pipe
S07	R/ops-automation/operations-boundary.tf	operations_design,operations_external_roles,operations_event_source_reference,helix	3–19,46–95,104–189,255–341,348–407	C／`77bf68ef08`	External Role、選択、Config、Rule、Target、E138
S08	R/observability/preimpl-observability.tf、M/observability_alarms/main.tf.json	telemetry_sources,primary,observability_signal_design	417–516／39–88	C／Root 7747d8c39b	Primary Signal、SNS、Alarm Policy
S09	M/event_integration_adapter/main.tf	queue_sse,Queues,Policies,dedupe,forwarder,Mapping,Alarms	10–16,30–108,119–148,202–299,305–356	C／`4704e7cec8c9a1617d44fe8fba67f743207c2510`	SSE競合、185秒、保護、Role、障害4 Alarm
S10	M/event_integration_adapter/variables.tf,outputs.tf、R/observability/preimpl-event-integration.tf	helix_route,max_receive_count,queue_key_arn,forwarder_identity	35–93,147–153,190–219／34–49／9–87	C／Root 4a9241e6d8	実Root Projection、5回、同一鍵、E139
S11	M/lambda_workload/logging.tf,variables.tf,policies.tf	aws_cloudwatch_log_group.this,log_deletion_protection_enabled,DecryptAuthorizedSecret	1–17／423–428／37–56	C	Bare ARN、STANDARD、既定削除保護、Secret用途権限
S12	B	_notification_source_input,_source_consistency	3736–3865,4070–4099	C／`48786dbf77`	E138/139比較、Rule Pattern、Role、Mapping、未比較属性
S13	R/access/service-identities.tf,service-permissions.tf、B	ops_helix_bus_forward,_sec_service	11,38,107／331–335／4698–4759	C／`4d97200aa6`,667c872a64	SourceRule限定Trust、対象Bus限定PutEvents、Boundary
S14	M/dynamodb_table/main.tf.json,M/ops_automation/main.tf.json	aws_dynamodb_table.ops,aws_sfn_state_machine.this,AppConfig	39–90／43–86	C／`00b2c56fe3`,baa48f1bb5	Table Schema、PITR、STANDARD、300秒、Hosted Metadata
S15	M/ssm_operations/main.tf.json,M/instance_schedule_controller/main.tf,M/ssm_automation_runbooks/main.tf	aws_scheduler_schedule.dev,queue_sse,watchdog,Runbooks	43–105／41–66,100–146,219–230,302–318,412–466／134,234–253	C／`a77881f6d1`,a37e0092d8	Schedule停止、SQS ViaService、同型SSE競合、追加Publisher
S16	M/amp_workspace/main.tf.json,M/managed_grafana/main.tf,M/log_detection/main.tf.json,M/synthetics_canary/main.tf.json	Workspace、Detector、Canary	19–43／64–78／19–45／19–50	C／`72336d8af0`,3746109ad1,e70acd0574,6660d9f4e3	Fixture、Grafana Key、Detector、Canary鍵未指定
S17	M/security_lake/main.tf.json,M/security_lake_subscriber/main.tf,variables.tf,R/security-baseline/main.tf.json	Data Lake、Subscriber、Notification	16–40,78–98／1–46／35付近／19付近	C／Lake 24cdfa5202	Fixture、S3、SQS、既存Elastic/Splunk選択範囲
S18	R/storage/main.tf,R/database/database-access.tf,R/data-warehouse/preimpl-redshift-warehouse.tf,R/backup/preimpl-backup-protection.tf,R/registry/main.tf,R/platform-addons/preimpl-identities.tf,preimpl-eks-addons.tf	kms_domain_by_purposeほか実Key参照	116–128／178–179／68–69／60–61,174–175／22／36／131,170	C	非通知Domainの関連付けと追加Consumer
S19	B	_o23_domains,_o23_network,_o23_paths,_o23_input,_helix_egress,_helix_route_binding	2566–2696,3703–3733,5393–5514	C／`48786dbf77`	Domain一意性、異AZ条件、E118/E140、実Authority不足
S20	R/network-protection/network-firewall-rule-group.tf,main.tf.json,M/network_firewall/main.tf.json	saas_egress_contract,saas_egress_associations,egress_allowlist_reference_candidate	151–185,198–218,252–341／45–48／19,52,96–106	C／Rule Group 8a81feec58	13 Selector、FW条件、Preparedと実Attachmentの差
S21	M/vpc/main.tf,M/vpc/inspection.tf	aws_route_table.public,public_return,private_firewall,firewall_nat	191–216／118–143	C／`04b173fe80`,a35aee9678	共有Public Table、InlineとStandalone混在
S22	M/vpc/routing.tf	nat_routes,private_by_az,aws_nat_gateway.this,private_nat	1–44	C／`bfa502f54f`	保護対象の直接NAT除外、Zonal NAT
S23	M/technology_selection/main.tf,K/credential-delivery/resolve_delivery.py,K/apm/*.template.yaml,K/pagerduty/alertmanagerconfig.template.yaml,K/siem/sumologic-values.template.yaml	environment_defaults,or_selection,_catalog,_route_blocker,resolve_delivery、各Exporter	9–22,83–120,188–238／98–134,161–224／DD L18,64、Dynatrace L13、NR L61、Splunk L13、OTIS L104、OTIG L83、SW L29、PD L28	C／`d8e7f3008e`,1b448a34e3	Selection、Credential、Namespace、OTIS期限、OTIG停止
S24	M/log_stream_forwarder/main.tf,M/newrelic_metric_stream/main.tf,cicd/security-lake/configure_datadog_subscriber.py,cicd/sumologic/configure_source.py	Delivery、Metric Stream、API Destination、Polling Source	27–29,55–143,185–318／1–83／200,257,391–431／19–22,118–123	C／`2a8f9d4727`,49a16d7064	E114–116、DD HTTPS、Sumo補完経路
S25	K/eck/resolve_elastic.py,K/eck/elastic.template.yaml,security-lake-agent.template.yaml,M/opensearch_serverless_collection/main.tf	ECK capabilities、Fleet Identity、AOSS Policy	49–119／10–61／16–56／55–117	C／`f6554dc78c`,5afc08f1ca	三つのElastic用途、AWSアクセス、AOSS分離
S26	B、cicd/promotion/selection_contract.py,cicd/github-actions/scripts/oidc.sh,kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml,R/registry/delivery.tf,M/delivery_pipeline/main.tf	bind_security_runtime,_sec_inventory,_sec_registry,_sec_credentials,jfrog_login,Pull/CodeBuild	B 4861–4883,4934–4962,5068–5151／693,760–778,815–847／59–93／191–266／89–100／179–240,311–340	C／`48786dbf77`,1a1a8a9204,79997c10c,649a9fafb,4be0e2dbed	既存Authority入口、Credential、JFrog三区間、SG制約
追加確認：R/{observability,ops-automation,network}/.terraform.lock.hcl:4–6は`hashicorp/aws 6.72.0`。Provider SourceのBus Blob b7fc8b00b26b522c373ad58340f3b952aa18460b、Archive Blob 18f90dd89f8432b288409f08e5ce3d376c0fec08、Pipe Blob 5083c7beac1e0852a28b8fc44616d4084ec62c2c、Synthetics Blob 4038cfd830d8dfdf97f2d81c02e38834ed82b2bcを取得した。
14. Unresolved Issues and Blockers
Blocker ID	対象・未解決理由	実施済み調査／不足Evidence	最小解消条件・Owner	独立先行可能
B31	完全CMK Policy・実効IAM	S01–S05、F17–F20。独立Base、全Keysの実Policy、IAM/組織権限がない	Security/KMS OwnerのX31、R31	S01、S07
B32	追加Consumer	S02/S16–18。実Configuration・子Resourceの完全Inventoryなし	各Root OwnerのX32、実際の追加Purpose契約	基本14件の比較補強
B33	全Grant分類	S03、F10–F13。実Grant、作成主体、追加Grant契約なし	KMS/Service OwnerのX33、R34	S02
B34	SNS/SQS KMS条件	S06–S13、F06–F09。Queue/Topic Policyは確認、実KMS要求条件は未確認	Publisher/Security OwnerのX34、R32/R33	S03–S05
B35	追加AWS Consumer実効性	F21–F28。各Role/Grant/Workspace/鍵未取得。AMP本文に矛盾	Service OwnerのX35、R35。AMPは追加の正式根拠・実Grant	S07
B41	Pipes単一Key	F14–F17。公式矛盾、Helper未接続	既存成功観測対、独立承認、対象世代、X41/R41。AWS Security/監査Owner	S06。停止維持
B36	Multi-AZ経路	S19–22、F29–F31。共有Table矛盾・混在方式	D01の所有方式判断、既存State移行の別承認。Network Owner	経路比較契約整理、既存迂回防止保持
B37	全23 Route	S23–26、V01–15。実Tenant/配置/Network・正式Reader欠落	X36、各選択LaneのN01–23、Network/EKS/Vendor Owner	既存Selector・Credential・Route分離
B38	次回実装権限	P01、今回指示B4。前回限定権限CLOSED	新しい明示的なScope、C01/C02、外部入力に応じC03/C06	調査内容の仕様化のみ
Historical Findingへの影響
- B11B-T03：I03-A/B/Cの基本構造は進展済み。B31–35、B41が残り、完全解消不可。
- B11B-T02：I03-CのRoleとTransportは部分充足。S04、B34、SA04のRuntime Authorityが必要。
- B11B-V05：I03-C/DとI04-A/Bの接点。Signal、Queue、実送信経路、独立Readback、再送防止の同時整合が必要。既報I04-Aの実装自体を再判定しない。
- B11B-V06：I03-D/I05-AのSubscriber・Vendor経路がB36/B37および各Native契約に依存。
- 他のHistorical Findingについて、T03独自の完了認定なし。I08で各担当の結果を照合する。
15. Self-Review and Verification Results
確認対象	結果
担当項目	T03-01〜08、6 Domain、14 Purpose、追加AWS Consumer、Pipes、O-23全23経路を調査
公式情報	AWS仕様、API、Provider実装、関連ベンダー公式資料を区別。PipesとAMPの矛盾を未確定として明示
固定ソース	指定SHAで主要3ファイル全文および関連Root・Module・Reader・Writer・Callerを追跡
Version	固定Provider 6.72.0とPlugin SDK 2.40.1を照合。実ベンダーTenant版や実Artifact版は未認定
既存方針	6 Domain単一Writer、OD-01、D1、O-22、O-23、M2a、Q3、Kustomize=falseを保持
セキュリティ	Wildcard/ORによる回避、未承認Grant、任意NAT、Secret保存、Activationを不許可
Producer／Consumer／Caller	E033/035とE138/139/140の処理順、Access Writer、Security Runtime Caller、Pipes Helperの未接続を区別
既存実装との重複	Archive設定、Helix削除保護、Queue Visibility、停止設定、既存Roleの再実装を除外
未確認事項	Authority、Policy実効性、実構成、Tenant、Observation、Role ID、旧Key、全経路を明示
追加公開調査の必要性	本担当の確定可能な技術契約について、現時点の公式公開資料と固定ソースの追加調査だけで解消できる残件は特定していない
禁止事項	Source実行、検査・テスト、実環境操作、変更、承認消費、外部問い合わせを実施していない
本報告のSource整合性確認は静的分析であり、Terraform Validation、実行結果、CI合格、導入済みResourceの確認ではない。

16. Errors and Deviations
- Errors：公開Provider SourceおよびAWS資料の探索過程で一部候補Pathの取得不能、検索語に一致しないページ、参照用の一時的な取得対象不足があった。該当部分は正規の公式Path、固定Tag、対象Blobを再取得して確認した。これらを実装上の不具合とは判定していない。
- Unavailable Sources：実アカウント、実Tenant、実Credential、実観測、独立Authority、実装用Checkoutの現在状態。禁止範囲または未供給。
- Unverified Information：Pipesの単一Raw Key、AMPの単一Raw Key、実Grantの完全Class、実PublisherのKMS条件、実O-23経路、実際の導入版、承認済みReader接続、前回仕様書の配布バイトSHA-256再計算。
- Deviations from Instructions：該当なし。変更・実装・実環境検証は未実施。
- Limitations：公式資料の例から全Service内部動作を保証していない。既存コードの静的な不整合と、実際にAWSで発生した障害を区別した。今回の担当はT03であり、他担当の独立報告を取得して照合したものではない。
17. Final Research Status

§3の独立判定行のみを集計する。§4以下の再掲、Work Unit、Historical Findingは重複計上しない。
Classification	Count
ALREADY_SATISFIED	7
SOURCE_READY	7
OWNER_DECISION_REQUIRED	1
EXTERNAL_CONTRACT_REQUIRED	7
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	29
UNVERIFIED	2
Total	57
追加の公開情報調査・固定ソース調査だけで解消可能と特定した未処理項目：なし。

残る主要条件は、D01のNetwork所有方式、X31–X36/X41の独立契約、正式な非機密入力、次回実装環境の確認、既存実環境の真正な証拠である。PipesとAMPの矛盾は推測で解消しない。

I03-A/B/C/Dは現時点で`PARTIAL_COHERENT`を維持。Batch 11B全体の`SOURCE_INCOMPLETE`および`RUNTIME_NOT_VERIFIED`を変更する根拠なし。実装権限・Activation権限の付与なし。