RC01 / SA01 — Authority and Vendor Source Contract Integration

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-02
Research Round	2
Task ID	RC01
Subagent ID	SA01
Priority	P0
Assigned Scope	X01、X05、X06、X07。I05-A、I05-B、R03のAuthority・Vendor変更契約
Related Round 1 Report	SA01 T01、SA05 T05、SA04 T04のAuthority接点、SA06 T06のHandoff接点
Related CR IDs	CR03、CR12、CR16
Related OD-R IDs	OD-R06、OD-R07、OD-R08。OD-R05はSplunk依存境界のみ
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Branch指定	claude/preimpl-option-c-20261211
Fixed Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
Execution Status	読み取り専用の限定追加調査終了。外部契約・環境・実観測依存あり
調査基準日	2026-12-16
実装・実行	なし
参照資料：
- I：今回のMASTER EXECUTION INSTRUCTION v1.3、全5,297行。
- M：AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf (https://chatgpt.com/library?file_id=libfile_fde3_f-a519df15c9bc8191a0c2a5da23c2b87f_2aa3ae31939481919b89dabd59f0b318&account_id=personal)。特に§01、04、04A、04B、06、06A。
- P：Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md (https://chatgpt.com/library?file_id=libfile_fde3_f-2a8ac8d0f9d48191bf893b0a4858946c_2aa3ae31939481919b89dabd59f0b318&account_id=personal)。Part I §0、§2、U05/U06、U11、§5–6、Appendix B D2、G1–G3、H2–H5、Part II §10.3–10.4、Appendix D §2.3/§3、E2 §2、G。
- R：dots調査結果(1).md (https://chatgpt.com/library?file_id=libfile_fde3_f-24495299e8008191bd787d864b44c4cd_2aa3ae31939481919b89dabd59f0b318&account_id=personal)。SA01 §3–14、SA05 F08/F16/F18–F25/F30–F31・Ownership・Evidence、SA04/SA06関連部分。
- F：固定Repository (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。§16の対象を固定Commit指定で取得。
- §15の公式一次資料。
取得不能・未確認：SonarQube商用配布版と公開Repositoryの完全対応、AppDynamicsのリンク先Swagger原文、実Tenant・実Authority・実Host・実Credential・実効IAM・実Runtime Evidence。後者は調査禁止範囲を含む。

Pの指定SHA-256 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581 は参照識別情報。原本バイト列の独立再計算は行っていない。

2. Executive Summary

Round 1の必須9候補すべてを照合した。各候補のうち、固定Source内で独立して成立する比較・入力検査・拒否・非機密Payload生成契約を確定した。

主な追加判断：
1. AppDynamics Origin：APPD_CONTROLLER_URL を必要とするClientと、これを許さないHost環境の矛盾を確認。認証済みHostの観測値を唯一の取得元とする。
2. SonarQube：公式公開SourceのPaging実装まで確認。100は当該Queryの既定値であり、本案件の固定Page Sizeでもある。APIの公式最大値100という根拠ではない。
3. Datadog文書参照：現在の実装は参照オブジェクト自体のCanonical Digestを証拠本文のDigest集合と比較している。Raw、Canonical、参照先、承認Subjectの検証を統一する。
4. Evidence期限：catalog期限を実効期限へ含めるだけでなく、再観測時に以前の短い期限を不当に延長しないこと、Approval・Credential・Readerの独立期限を区別することが必要。
5. AppDynamics Policy：公式25.11.0の完全更新契約に従い既存空配列を保存する局所処理は具体化可能。ただし、otherEvents=[] と customEvents=[] の全組合せに対する正式なPUT受理保証までは確認できない。
6. Datadog Secret：取得前に承認Versionを固定し、その同一値を取得・応答・送信Subjectで使用する。AWSCURRENT の再参照やMetadataだけでは実使用を証明できない。
7. 新規重要事項：Datadog Stage 2では、現行Hostの明示的なApproval取得がSecret取得より後の`before_send`に位置する。Secret取得前に同一Approvalを非消費で検査し、claimまで同じ原文・anchor・IDを維持する変更候補をRC01-N01として分離した。
8. Role関連：EventBridge API応答のサービス生成ID付きARNと、IAM認可用の名前ベースARNは同一文字列ではない。ReadbackとIAMの比較を区別する。
9. 接続不足：_compare_notification_route は固定Sourceで実作成経路に接続されていない。構造比較が成功しても`NOTIFICATION_CREATED_UNVERIFIED`を保持する。
OD-R06～08の責任分離方針は維持可能。実効Writer、Reader、独立Approval発行基盤の存在・権限をOwnerの設計承認から推定しない。

3. Round 1 Candidate Closure Register

以下のCurrent Statusは各候補の局所Source変更契約についての判定である。外部取得・運用・実観測の判定は別明細とする。
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA01-S01	RC01-S01	SOURCE_READY	SOURCE_READY	REFINED	H2,H3,A1,P1,AD3	E01,E02,E06
SA01-S02	RC01-S02	SOURCE_READY	SOURCE_READY	REFINED	S1,SQ1–SQ6	E05,U01,R03
SA01-S03	RC01-S03	SOURCE_READY	SOURCE_READY	REFINED	H2,H3,B1,C1,P1	E01,E02,E08
SA01-S04	RC01-S04	SOURCE_READY	SOURCE_READY	REFINED	H1,H3,H4,C1,P1	E01–E04
SA01-S05	RC01-S05	SOURCE_READY	SOURCE_READY	REFINED	A2,AD2	E06,U02,R04
SA01-S06	RC01-S06	SOURCE_READY	SOURCE_READY	REFINED	D2,H3,AW1–AW3	N01,E08,R06
SA05-F20	RC01-S07	SOURCE_READY	SOURCE_READY	CONFIRMED	D1,V1,M1,T1,TF1	E08,R06
SA05-F21	RC01-S08	SOURCE_READY	SOURCE_READY	REFINED	D1,D2,T1,IAM1,DD1	RC03,E08,R06
SA05-F22	RC01-S09	SOURCE_READY	SOURCE_READY	REFINED	D2,EB1–EB4,AW2	E08,R06
追加独立候補：
Round 2 ID	Status	Delta Status	内容
RC01-N01	SOURCE_READY	NEW_FINDING	Stage 2 Secret取得前の非消費Approval検査と同一Approvalのclaimへの連続性
4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR03	担当間のローカルID重複	SA01-S01～06、SA05-F20～22を対応付け	全件名前空間付きで保持	RESOLVED	I D2,R	同一候補の二重計上禁止
CR12	Secret Version固定と実使用証明の混同	GetSecretValue、DescribeSecret、VersionStage移動、Connection、通知作成経路を比較	取得時同一性、送信時同一性、Connectionへの移送、実使用を4段階に分離	PARTIALLY_RESOLVED	D2,AW1–AW3,EB3	独立使用Receipt未供給
CR16	Handoff／Binder変更競合	Handoffの2 Host、共通Journal、Vendor Client、Elastic予定入口を比較	RC01はVendor Host内を基本変更境界とし、共通Journalの署名・Marker・Elastic Schemaを維持	REFINED	H1–H4,B1,I D4	RC06の読取専用Sessionと最終統合が必要
CR12について、Secret取得に成功した事実をNotificationの実使用証明へ昇格する解釈は採用しない。

5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R05	Splunk Cloud Platform 10.7／ES 8.5参照候補	Ownership検討の参照条件として維持可能	実版・Edition・Entitlementの推測禁止	E09	No
OD-R06	AWS側とVendor側の単一Writer分離	現行TerraformのS3/SQSと矛盾しない	LAKEFORMATION、Provider、Index、ESを別Objectとして管理	E09,C02	No
OD-R07	Hosted Collector・CSEはTerraform、秘密Endpointを持つSource／通知は限定主体	既存Polling操作と分離可能	NativeをPollingとして作成しない。E112維持	E07,E10,C02	No
OD-R08	DD同一管理主体の独立2 Stage	現行候補の構造と合致	Stage別Approval、Context、Secret、Reader、排他	E01–E04,E08	No
Round 1 SA05-F08、F16、F30について、管理方針の未決定は解消。実際の各Writerの指定、許可、導入、外部機能不足は解消していない。
6. Detailed Technical Findings

6.1 RC01-S01：AppDynamics Origin

関連：SA01-S01、X01、I05-A/B、B11B-A02/V06、CR16。

固定Source：
- A1 L218：origin(os.environ["APPD_CONTROLLER_URL"])。
- A1 L219–220：その後でHostを取得し、Credentialを要求。
- H2 L476–481およびP1 L216–219：当該環境変数は許可リスト外。
- H3 L978、985：Originは小文字HTTPSのみ。Git Identity再評価に最小環境を使用。
- A1 L183–193：Client単独の`origin`はPort、末尾`/`、大文字を含む形式も受理可能。
原因は二重のOrigin取得元である。Clientの緩い構文検査をHostへ適用するのではなく、Hostが認証した唯一のOriginをClientに渡し、両者の制約の共通部分に限定する。

正式APIのOAuth Endpointは`/controller/api/oauth/access_token`。AccountとApplicationの対応を別途証明しなければ、Application ID単独ではTenant Bindingにならない。

判定：SOURCE_READY。実発行者とTenant対応はE01/E06。

6.2 RC01-S02：SonarQube Assignment

関連：SA01-S02、X01、I05-B、B11B-A01。

Round 1の公開Source Commit：

4df9bb35b04e68a6685c56ac6338df90a0dd2776

SearchAction、Parameters、ProjectQgateAssociationQuery、Mapper、GetByProjectAction、ShowActionを独立照合。追加で`ws-qualitygates.proto`とSonar Plugin API 13.4.3.4290の`Paging.java`を確認した。

確定事項：
- page起点1。
- Queryの既定`pageSize`は100。
- SearchActionの定義には、このEndpoint固有の最大100という指定なし。
- 確認したPagingの検査は`pageSize >= 1`、pageIndex >= 1。
- totalはGate関連Projectを取得し、実行主体の可視権限で絞った後の件数。
- 順序はMapper上`proj.name, proj.kee`。
- selectedはbooleanで、該当Gateの明示関連の有無。
- queryを送るとmembershipが`all`になる。
- get_by_projectの`default`は明示割当と継承を区別する。
- showのCondition IDはGate IDと異なる。Gateの応答IDは10.0以降の該当APIで削除済み。
SonarSource公式配布情報で商用`2026.1.0.119033`を確認。一方、同名の公開Git refは404。公開Community系の同時期配布Versionと同じ実装と認定しない。Server公式のWeb APIは対象Server内に掲載される方式である。

したがって100を固定実装上の最大・要求値として採用する。製品全体の公式最大値として100や500を断定しない。

判定：ページ比較はSOURCE_READY。商用版との完全等価性はU01。Visibility・Stable Gate IdentityはE05。

6.3 RC01-S03：Datadog Raw／Canonical Reference

関連：SA01-S03、X01/X07、I05-A/B、R03、B11B-A03/V04/V06、CR12/16、OD-R08。

H2 L894–901は`_sha256`と`_document`を同じDigest集合に対応付ける。前者の値は本文のCanonical Digest、後者の値は文書参照オブジェクトである。

例えば、参照は次の3項目を持つ。

{evidence_ref,raw_sha256,canonical_sha256}

参照全体のCanonical Digestと、参照先Receipt本文のCanonical Digestは別のPreimageである。偶然の一致や参照オブジェクトを別の証拠本文として登録する方法は不適切。

H3 L1014–1025にはOwner・Leaseの参照処理がある。Notificationの4文書も同一の参照解決境界に含める。

判定：SOURCE_READY。文書の発行真正性、IAM意味検証はE02/E08。

6.4 RC01-S04：Evidence実効期限

関連：SA01-S04、X01、I05-A/B、B11B-A01/A02/A03/V06、CR16。

固定実装では以下の期限が異なる場所で確認される。
期限	現在の処理	判定
Context	retrieved_at + 30分	_untilに反映
Observation	valid_until	_untilに反映
Lease	expires_at	_untilに反映
Catalog	evidence_catalog[ref].expires_at	取得時検査のみ
Owner/Lease Receipt	valid_until	該当参照のみ反映
Approval	_approve内で独立検査	_untilと別処理
Credential/Reader	外部Provider等に依存	独立した実供給不足
Postcondition	_untilとLease Identity	遠隔失効・Reader有効性は未証明
H3 L988で毎回`_until`を再設定しているため、短い期限を後の観測で消失させない契約が必要。

H1 L711–712はApproval自身には`now < end`、Host期限には`now <= self._until`。Vendorの実効期限判定は全段階で厳密な`now < deadline`とする。共通Handoffの既存意味は変更しない。

判定：既存入力の期限比較はSOURCE_READY。外部Credential、Reader、Clock、復元耐性はE01–E04。

6.5 RC01-S05：AppDynamics Policy

関連：SA01-S05、X01、I05-B、B11B-A02、AD2。

A2 L331の`DEFAULTS`により、otherEvents=[]、customEvents=[]を追加設定ではない既定値として比較できる。一方、L376–398では`policy()`で作成した新しいPayloadを送るため、他の管理値の変更時にこれらの既存空配列を保存できない。

公式25.11.0：
- Policy PUTは完全なJSON Payloadを要求。
- 詳細GETを起点として必要箇所を変更。
- anomalyEventsのnullと空配列について除去を案内。
- idはreadOnly。
- anomalyEventsについては`minItems: 1`。
- otherEvents、customEventsには同じ空値除去指示を確認できない。
- GET・更新応答には空配列の例があるが、応答例だけではすべての空配列がPUT入力として受理される証明にはならない。
前回の「既存の空配列を維持する」方針を保持する。具体的なPayload生成・拒否条件を確定し、実対象版の受理保証は分離する。

判定：局所生成・保存・拒否契約はSOURCE_READY。正式な全組合せの入力保証はU02。
6.6 RC01-S06：Secret Version固定

関連：SA01-S06、X01/X07、I05-B/R03、B11B-A03/V04/V06、CR12、OD-R08。

D2 L358は`VersionStage="AWSCURRENT"だけを指定する。L360で取得後にcontext.authority.secret_version`と比較し、L424で同じ属性を再参照する。

公式GetSecretValueでは`VersionId`と`VersionStage`を同時指定でき、同じVersionを指すことが必要。VersionIdの長さは32～64。

追加で確認した問題：
- 取得後に参照する`authority.secret_version`が変更された場合、取得に使用したVersionと送信Subjectが別になる可能性を、単純な再参照では排除できない。
- DescribeSecretは値を持たないVersionにもラベルを返し得る。
- Stage移動により`AWSCURRENT`は別Versionへ移る。
- Secrets Managerは結果整合性を持つ。連続するMetadata読取だけでは変更が一切介在していないことを証明できない。
取得Versionを非秘密の不変値として保存し、送信まで別Versionへの解決を禁止する。

判定：SOURCE_READY。Credential実使用の独立証明はE08。

6.7 RC01-S07：Management Source

関連：SA05-F20、X07、R03、B11B-V04、OD-R08。

V1 L153–155は`CLOUD_TRAIL_MGMT`を必須とする。D1 L93–95は非空、許可集合、一意性だけを検査する。

Terraform側は`set(string)`なので入力変換時に重複を失う。PythonのRaw JSON検査で重複を拒否し、Terraformの集合化を重複不存在の証明としない。

判定：SOURCE_READY。

6.8 RC01-S08：Role分離

関連：SA05-F21、X03/X07、I05-B/R03、B11B-V04、OD-R08。

D1 L169はSubscriber RoleをIAM Roleの形式とAccountで検査するが、Invocation Roleとの直接比較がない。

公式Datadog資料ではData Access用Integration Role、Security Lake Subscriber Role、API Destination Roleを別に説明する。

IAM上、同AccountのRole名は大文字小文字で区別して新規作成できない。ARN比較では正式なRole ARNを変更せず使用し、異なる文字列であることだけをRole実体の非同一性の証明としない。

判定：同一ARNの直接拒否と識別比較はSOURCE_READY。RoleId、Trust、実効権限はRC03/E08/R06。

6.9 RC01-S09：Notification Comparator

関連：SA05-F22、X01/X07、I05-B/R03、B11B-A03/V04、CR12、OD-R08。

D2 L368–399：
- Page・Target・Metadataの構造検査不足。
- AWSCURRENT in stagesは`stages`が文字列でも真になり得る。
- NextTokenの空白、重複、欠落を厳密に扱う必要あり。
- ARNの`startswith`だけではResource Name、サービス生成ID、Busとの対応が不足。
- ManagedByの真偽値だけでは正規の管理主体と判定できない。
- patternと取得したJSONの一般的なPython等価比較ではbooleanと数値等の型差が消失し得る。
現行の`create_notification`はこのHelperを呼び出さず、after_readbackにも接続しない。Helperは純粋な非機密比較としてのみ強化し、運用Caller接続はE08に分ける。

判定：SOURCE_READY。

6.10 RC01-N01：Secret取得前のApproval連続性

関連：SA01-S06、SA05-F25、X01/X07、I05-A/B、CR12/16、OD-R08。

Previous Conclusion：旧報告は`require_secret_access`による取得資格、Stage別Approval、送信時の単回消費を要求した。

New Evidence：
- D2 L414–417：通知不在・Role確認後に`read_key`。
- D2 L350–365：Secret取得前に`require_secret_access`があるが、Hostの明示的Approval原文照合はない。
- H3 L1061–1072：HostからのApproval取得は送信直前のclaim。
- D3 L49–55：Secret読取はApproval後に限定する既存記述。
Reason for Change：取得許可とOperation Approvalの同一性を外部属性だけに依存させている。Approval消費をSecret取得前に移す必要はないが、取得前の非消費検査と実際のclaimの連続性が必要。

Updated Conclusion：同一認証済みApproval原文・anchor・IDをSecret取得前からclaim・送信直前まで比較する。

Impacted Source：H3、D2。

Impacted Dependencies：E01、E02、E08。

Owner Approval Impact：既存の単回承認境界を維持。新しいApproval Authority、Writer、Journalは不要。将来の保護Source変更権限は別途C02。

判定：SOURCE_READY / NEW_FINDING。

7. Confirmed Source Implementation Contracts

7.1 全候補共通の契約

固定Commitは§1。Path、Blob、行位置、既存Symbolは§16。各変更対象は既存ファイル内の限定変更。新規ファイル、Resource、State Address、Terraform Writer、追加Credential、外部Authorityを必要条件として導入しない。

維持条件：
- Phase 02、DEV、ca-central-1、aws partition。
- 既存26-root、6 Domain、14基本Purpose、M2a、Q3、Kustomize=false。
- STG／PROD非活性、既存Workflow非活性。
- 各Clientの`ACTIVATION_ALLOWED=False`。
- _VENDOR_ACTIONSの13操作。
- 既存ApprovalのTTL 1～900秒、単回消費、Journal共用。
- Secret、Token、Credential本文およびその値を識別できるDigestをEvidence・State・Logに含めない。
- 独立観測、Approval、Credential、Sessionの真正性を単なるPython型・関数存在・自己申告で代替しない。
共通拒否条件：

必須Field欠落、許可されないnull、型不一致、未知Field、重複Key、形式不正、範囲外値、対象不一致、世代不一致、未認証、期限切れ、失効、取得途中終了、部分結果、可視性不足、競合Writerを肯定判定しない。

送信前は固定の拒否。消費後はMarkerを保持。送信開始後の不明結果は独立再照合まで保留。自動Retry、Rollback、Replay、既存ResourceのAdoptなし。

7.2 13操作の変更影響表

表中の全操作にS04の共通期限・独立Reader・一操作制御を適用する。
#	Purpose	Operation	前提・対象	Postcondition / 変更影響
1	sonar.project.create	POST api/projects/create	全件確認済み未使用key/name、private、main	新規Project UUID・key/name・visibility・main。S02のVisibility境界
2	sonar.gate.create	POST api/qualitygates/create	全件管理Inventoryで未使用のGate名	所有Identity、非Built-in・非Default、自動作成条件を再取得
3	sonar.condition.create	POST api/qualitygates/create_condition	専有Gate、対象metric不在	新規Condition ID、metric/op/error、他条件不変
4	sonar.condition.update	POST api/qualitygates/update_condition	既存Condition ID、metric、旧値	同ID、承認差分だけ変更
5	sonar.gate.select	POST api/qualitygates/select	所有Project、専有Gate、旧Assignment	明示割当、全Assignment差分。S02
6	sonar.new-code.set	POST api/new_code_periods/set	所有Project、旧type/inherited	PREVIOUS_VERSION、inherited=false
7	appd.health-rule.create	POST health-rules	Controller・Application・未使用名	新規ID、詳細、disabled。S01
8	appd.health-rule.update	PUT health-rules/{id}	既所有正整数ID、完全旧状態	同ID、完全Rule、disabled、集約Rate。S01
9	appd.policy.create	POST policies	未使用名、2 Rule、承認済みEMAIL	新規ID、完全詳細、disabled。S01。S05のPUT補完対象外
10	appd.policy.update	PUT policies/{id}	既所有正整数ID、完全詳細	同ID、空配列・非変更設定保持、disabled。S01/S05
11	sumo.cloudtrail-source.create	POST sources	所有Hosted Collector、補完Source、E112	新規IDの独立GET、Polling、paused=true。Nativeは対象外
12	dd.lake.subscriber.create	CreateSubscriber	全件不在、S3、Management必須、Secret Clientなし	Subscriber ID/ARN/Role/Tags/Source一致。S07/S08
13	dd.lake.notification.create	CreateSubscriberNotification	所有READY、独立不在、Role/PassRole、別Approval	Version固定・完全経路証明。S03/S06/S07/S08/S09/N01
ReaderとWriterのCredentialは分離する。SonarのGate編集権限、AppDynamicsのConfigure権限、SumoのmanageCollectors、AWSのCreate権限のいずれも、当該製品上の権限保有だけでは13操作限定の実効性を証明しない。
7.3 Authority比較・Credential取得・Approval消費順序

既存Functionの責務を保持する。
時点	Function / 必須入力・発行元	比較・失効・期限	消費・失敗
1. Operation選択	TrustedVendorOperationHost.__init__。承認済みOperatorからpurpose、operation_id、scope	13操作、正規Client、非空ID、用途限定	なし。不明目的拒否
2. Scope Binding	bind(target)、_request、_observe_vendor。独立Reader、既存Exclusive Writer	対象、Tenant、Commit/Tree、Selection/Profile/Bundle、Lease、Writer、全必須Evidence	なし。対象Lock・Lease取得不能は停止
3. Approval確認	_approve(subject)。独立Approval Authority	正規5項目、raw anchor、同一Subject、現行APPROVED、TTL、失効なし。DD秘密取得前はN01	検査のみ。取得権限とは別
4. Reader確認	_reader、_lease.require_current、verify_inventory	別Principal、完全可視性、取得時刻・有効期限、対象・世代・権限	なし。Writer再読のみは不足
5. Credential取得前	credentials、_endpoint、_fresh、各Clientのgate	目的、Tenant、Origin、Target、Principal、Credential Scope/Version、独立発行・失効	なし。Ambient fallback禁止
6. OAuth取得前	A1 _send→_exchange、before_read	認証済みController、Account、Application、OAuth Path、Client Credential、外部認可	なし。不正OriginではToken要求禁止
7. 認証済みRead前	before_read、DD require_bound_clients	実Client、正式Endpoint、Reader能力、現在Scope、送信前は`_fresh`、送信後はPostcondition用の権限	なし。送信後に旧preimage一致を再要求しない
8. Token更新前	A1 _exchangeのOAuth分岐	同一Origin、同一Tenant、Credential世代、失効、Lease、全期限。更新で承認を延長しない	なし。更新失敗でMutation拒否
9. Mutation直前	before_send→_claim_approved_operation→_fresh→_check	待機・更新・準備完了後、実method/operation、非秘密parameters、Body Digest、直前観測、同一Approval、世代、期限	一回だけ消費。消費後失効もMarker保持
10. Mutation後	各既存Clientの応答検査	HTTP、厳密JSON、ID・Endpoint・対象一致。送信済みフラグ維持	追加消費なし。不明結果は再照合
11. Postcondition	after_readback、_lease.require_postcondition	独立Credentialの実読取、期待変更＋不変部分、Reader/Lease/Receipt期限・失効、完全性	追加消費なし。不足時VERIFIED禁止
12. Session終了	__exit__→close、既存ExitStack	全結果でSession、FD、Lease、Credential参照を解放。未解決Claimは保持	再利用なし。Cleanup失敗は隔離
時点3のApproval非消費事前検査は、既存の通常ReadとNOOPの処理をMutation Approval必須へ一律変更するものではない。特にDDのStage 2 Secret取得には、通常のMetadata読取とは異なる取得条件がある。

_JournalHost._approveの形式：

{approval_id,status,subject,issued_at,expires_at}

独立した原文bytesとSHA-256 anchorを要求し、approval_idは既存`AP-[A-Z0-9-]{3,60}`、status="APPROVED"、TTL 1～900秒。issued_at <= now < expires_at。SubjectのCanonical Digest完全一致。予約済み参照との衝突、失効、変更、再利用を拒否する。

共通Journal：
- journal.lock、LOCK_EX|LOCK_NB、O_NOFOLLOW、Markerの`O_EXCL`。
- ap-<SHA256(approval_id)>、op-<SHA256(operation_id)>。
- HandoffとVendorの単一Namespace。用途別Prefixの追加なし。
- Marker 2個のファイルfsync、Directory fsync、inode・size・全bytes再読。
- 書込み開始後の曖昧状態は`journal_ambiguous`。Marker削除・自動再実行なし。
- CONSUMED_ONCEは承認消費Receiptであり、遠隔実行結果ではない。
7.4 Atomic Change Group AG01：RC01-S01 AppDynamics Origin

変更候補Path：
- scripts/local-workflow/handoff.py
- cicd/appdynamics/configure_controller.py
既存：
- TrustedVendorOperationHost._endpoint(self,vendor,origin,identity)
- TrustedVendorOperationHost.credentials(self,client,vendor,origin,identity)
- Client.__init__(self,config,*,host=None)
- origin(value)
追加候補はVendor専用Accessor appd_origin(self, application_id)。名称はRC01内の提案であり、共通Handoff Signatureを変更しない。

入力：
- application_id：必須、type(value) is int、正整数。bool、null、文字列不可。
- 取得元：認証済みの`self._doc["origin"]`のみ。
比較順序：
1. activation_gate()、validate_config(..., require_external=True)。
2. _operator(host)を先に確定。
3. 正規Host、bind済み、未消費、未送信、AppDの4目的、Application ID一致。
4. _fresh()による独立再観測。
5. vendor="appd"、api_version="25.11.0"、tenant_id、current.account_id、current.application_id、current.application_name、承認対象の整合。
6. doc.origin == current.origin。既存Hostの`https://[a-z0-9.-]+`とClientのDNS名制約の両方に一致。
7. _endpoint("appd", origin, application_id)。
8. Clientの`origin()`による検査後も文字列が不変。
9. credentials(self,"appd",self.origin,self.app_id)。
SchemeはHTTPS、Hostnameは承認済み小文字ASCIIの完全一致。明示Portは443を含め拒否。userinfo、末尾`/`、追加Path、Query、Fragment、任意URL、Proxy、Redirect禁止。

許容Path：
- OAuth：POST /controller/api/oauth/access_token
- Application：GET /controller/rest/applications?output=JSON
- Rule/Policy：/controller/alerting/rest/v1/applications/{applicationId}/{health-rules|policies}
- Detail：上記に`/{positive-id}`。
client@accountのaccount名と承認済みController Account IDの対応はCredential Authorityによる確認が必要。HostnameやClient名から導出しない。

Token更新時にも`before_read`とOrigin・Application確認を再実施。Tokenの`expires_in`は実応答の有限な正値を使用し、現在の早期更新境界を維持。更新によって過去Tokenの失効を認定しない。

出力：検査済みOrigin文字列だけ。既存Credential返却形式不変。

拒否：Client・Hostの固定例外。SecretやOrigin取得失敗の詳細にCredentialを含めない。

変更不要：preflight.py、_offline_environment()、固定Origin Allowlistの緩和、Terraform、Controller設定ファイル、既存CLI。

静的受入：環境変数なしで唯一のOrigin取得経路を形成し、他Tenant・他Application・不正Pathは認証前に拒否する。外部Authorityなしでは引き続き非活性。

7.5 Atomic Change Group AG02：RC01-S02 SonarQube Pagination

変更候補Path：cicd/sonarqube/configure_project.py。

既存：
- _selected_assignments(client,gate,page)
- _compare_assignments(pages,independent_keys,ownership,projects)
外部の汎用APIを追加せず、両Helper間の限定内部形式を統一する。

Request：
パラメータ	型・値
method	GET
path	api/qualitygates/search
gateName	必須。承認済みGate名と完全一致する非空str
selected	固定str selected
page	必須int、1以上、bool不可
pageSize	必須int、100固定
query	Key自体を送らない
p, ps, gateId	このEndpointには使用しない
Client.callには`organization`自動追加処理がある。商用Server向けに正式な許可が確認できない追加Parameterを送る経路を肯定しない。Cloud互換性を仮定しない。

Response：
- 厳密JSON object。
- 必須`paging`：object。pageIndex,pageSize,totalは厳密int。
- 必須`results`：list。
- 各Result：object、keyは必須strかつ既存`valid_key`、selected is True。
- 公開Sourceで確認した補助Fieldは`name:str`、containsAiCode:bool。存在時に型確認。比較用の必須Identityには使用しない。
- 他Versionの補助Fieldを無条件に許可しない。正式Versionとの対応不足はU01。
- Duplicate JSON Key、欠落、null、文字列数値、float、boolean数値代替、Invalid JSON拒否。
内部正規形：

(pageIndex:int, pageSize:int, total:int, rows:list)

rowsの各比較用要素は`{key:str,selected:bool}`。補助データをApproval、所有権、可視性の証明へ転用しない。

検査順：
1. pageIndex == requested_page。起点1、連続。
2. type(pageSize) is int and pageSize == 100。
3. type(total) is int and 0 <= total <= len(ownership["project_keys"])。
4. 全Pageの`total`が初回と一致。
5. 必要Page数は`max(1,(total+99)//100)`。
6. Page iの件数は`min(100,max(0,total-100*(i-1)))`。
7. ゼロ件でもPage 1の明示的な`results=[]`を要求。
8. 終端前の空Page、欠番、重複Page、余剰Page、総数変動、過少／過剰行、重複Project Keyを拒否。
9. independent_keysは具体的なlistまたはtuple、有効なstr、一意。文字列自体・集合・暗黙Generator不可。
10. keys == set(independent_keys)、keys <= set(ownership["project_keys"])。
11. keysは既存`projects`中の`gate_name == ownership["gate_name"] and gate_default is False`の集合と完全一致。
12. 取得前後の独立Inventory・対象世代が不変。
実際のVisibility：
- 全Projectの管理Inventoryは対象Projectだけに絞らない。
- api/projects/searchの通常Pagingは別契約。p/psを使用する場合でも、このGate APIの`page/pageSize`とは混同しない。
- GET api/qualitygates/get_by_project?project=...で各Projectの実効Gateを照合。
- qualityGate.default=trueは継承。明示割当へ数えない。
- GET api/qualitygates/show?name=...の`isBuiltIn is False`、isDefault is Falseを必須。
- 404単独、総数一致だけ、権限不足の0件は不存在の証明にならない。
- Gate作成後の自動Conditionを再観測。古いProposalで後続操作を行わない。
出力：正規化Pageまたは既存比較成功。失敗は`ConfigError`境界。

既存`read_state→plan_calls→reconcile`から両Helperへの実接続は未成立。E05が解消するまでは、Helperを追加したことだけでGate編集許可としない。既存`sonarqube-state/v1`、sonarqube-ownership/v1、Offline計画、先頭一操作を維持。
7.6 Atomic Change Group AG03：RC01-S03 Raw／Canonical参照

変更候補：H2 _vendor_preimage(binder,purpose,doc,proofs)、H3 _observe_vendor(self)。

現行の`_vendor_preimage`における`*_document`の参照全体Hash比較を廃止し、_observe_vendorの既存Receipt検証へ統合する。*_sha256本文照合は維持する。

対象：
- Owner：inventory_document、visibility_document、writer_document、credential_identity_document、owner_review_document。
- Lease：authority_receipt_document。
- DD Notificationのみ：notification_absence_document、target_role_document、passrole_document、secret_metadata_document。
文書参照は次の3 Keyだけ。
Key	型	条件
evidence_ref	str	必須、非空、承認済み`evidence_refs`内で用途別一意
raw_sha256	str	必須、64文字小文字hex、実原文bytes対応
canonical_sha256	str	必須、64文字小文字hex、厳密JSON解析後の本文対応
全てnull不可、Defaultなし。

生成・比較順序：
1. 独立Readerから`raw, anchor, context_raw, context_anchor, documents`を取得する既存形式。
2. Observation原文のbytes・上限4,000,000・Raw SHA-256を確認。
3. binder._anchoredでContext原文・独立Digest・CatalogのRaw/Canonical・Schema・自身のDigestを検査。
4. Observation、Owner、Lease、Action、Currentの閉じたField集合を確認。
5. scope、consumer_commit/tree、selection_payload_sha256、profile_binding_sha256、dependency_bundle_sha256、security_observation_sha256を承認対象と比較。既存実装上の必須Digestを緩めない。
6. evidence_refsは順序固定、一意、1～128件。set(documents) == set(refs)、合計64,000,000 bytes以下、個別4,000,000 bytes以下を維持。
7. Subjectは既存`vendor-operation-runtime-v1`。owner_identity_sha256=digest(owner)、current_readback_sha256=digest(current)、desired_sha256=digest(desired)、action_sha256=digest(action)。
8. 各文書の原文bytesからRaw Digestを検査。JSON再シリアライズ後のbytesをRaw原文にしない。
9. evidence_catalog[ref]のScope、Subject、Status、Expiry、Class、原文Digestを検査。VERIFIED以外拒否。
10. 厳密JSONで取得した本文を`proofs[ref]`とする。
11. 文書参照ごとに`field.raw_sha256 == SHA256(documents[ref]) == catalog.sha256`。
12. field.canonical_sha256 == preflight.canonical(proofs[ref])。
13. Receipt本文の`scope`、issuer、observed_at、valid_untilを照合。発行者の真实性と用途別権限は外部認証を必要とする。
14. 全参照を同一の`receipt_refs`集合で重複拒否。
15. _lease.require_currentに実文書を渡し、用途別所有・権限・不在・Secret Metadataの意味を確認する。
Canonicalの定義は現行`preflight.canonical`：

SHA256(UTF-8(JSON(sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)))

RawとCanonicalが偶然同値でも比較の種類は交換不可。Raw保持のために秘密を含む実API応答をEvidenceへ格納してはならない。非秘密Receiptの原文を使用する。

Owner文書内の`owner_identity_sha256`と、Runtime Subject内でOwner全体から算出する同名FieldはPreimageが異なる。自己参照Digestを要求しない。

既存Catalogの`class`はSOURCE/OFFLINE/EMULATOR/LIVE。実観測を要求する文書をSOURCEやOFFLINEで代替しない。ただし、全用途を根拠なく一律LIVEとする新Schemaは導入しない。用途別の正式な発行・分類はE02。

受入：別文書の参照、同じ参照の使い回し、参照Hashと本文Hashの混同、raw不一致、canonical不一致、旧世代、期限切れをclaim前に拒否。

7.7 Atomic Change Group AG03：RC01-S04 Evidence実効期限

対象：H3 _observe_vendor、_fresh、credentials、before_read、before_send、verify_inventory、H4 after_readback。

時刻：
- 既存`preflight.timestamp`のUTC秒精度`YYYY-MM-DDTHH:MM:SSZ`。
- 外部文字列はASCII数字、厳密な構文・有効な暦を要求。
- Offset、Fraction、暗黙変換、ローカル時刻、naive datetime、時刻不明を許可しない。
- Credential製品固有の期限は認証済みProviderでUTC時刻に対応付ける。製品寿命を一律900秒としない。
必須期限集合：
context.retrieved_at + 30 minutes
observation.valid_until
authority_identity.expires_at
all referenced evidence_catalog[ref].expires_at
all required receipt.valid_until
追加で対象段階に存在する次の独立期限を含める。
approval.expires_at
credential expiry
reader authorization expiry
external operation/session expiry
postcondition authorization expiry
後者は既存の提供元における実期限であり、未確認のJSON Fieldを既存v1 Schemaへ追加する指示ではない。

計算：

effective_until = min(previous_bound_until, all_required_deadlines)

初回は`previous_bound_until`なし。各再観測で期限を短縮できるが、同一Operation中の再観測だけで以前の短い拘束を延長しない。期限変更を新しい操作認可として暗黙採用しない。

開始条件：
- retrieved_at <= context.now <= trusted_now、30分以内。
- observed_at <= trusted_now < valid_until。Operation Observationは30分以内。
- lease.issued_at <= trusted_now < lease.expires_at。
- 各Catalogは`trusted_now < expires_at`。
- 各Receiptは`observed_at <= trusted_now < valid_until`。
- Approvalは個別に1～900秒のTTLおよび現在時刻を検査。
- 発行時刻が定義されていないCatalogに架空の`issued_at`を加えない。該当Receiptの観測時刻・発行証明を使用する。
検査箇所：
- 初回の全Receipt比較終了後。
- _lease.require_currentの前後。
- Credential取得前後。
- Reader呼出前後。
- OAuthの取得・更新前後。
- Rate待機後。
- Approval取得前後。
- claim直前および消費後。
- _check終了後、送信直前。
- Postcondition取得前、取得後、最終比較後。
Vendorの期限境界は常に`trusted_now < effective_until`。等号で期限切れ。

注意：送信後は本来の変更により旧`current`が変わるため、変更前の`_fresh`をそのまま適用しない。旧Subject、承認済み期待差分、同一Identity、同一世代、独立Readerの新観測を比較する。

失効、Clock異常、期限切れ、Lease交代を検出した場合：
- claim前：送信不可。
- claim後・送信前：消費済み維持、送信不可。
- 送信後：結果未確定。VERIFIED不可。独立再照合。
- Fencing・世代・復元条件不明：隔離。自動再試行不可。
_JournalHostの共通Signatureと`TrustedHandoffHost`の期限契約には波及させない。

7.8 Atomic Change Group AG04：RC01-S05 AppDynamics Policy

Path：cicd/appdynamics/configure_controller.py。

対象：policy、equivalent、identity、reconcile、Client.resourceの接続境界。変更はPolicy PUT専用の限定的Payload構築と比較に限定する。

入力：
- 承認済み`config`。
- owned_ids["policy"]の正整数。
- Application内の完全なPolicy Inventory。
- 同IDの詳細GET。
- build_desired(config)["policy"]。
- 承認済み旧状態Digest、変更対象、期待状態、送信Action。
状態別の扱い：
Field	欠落	null	空配列	非空配列	不正型
events.anomalyEvents	追加しない	PUTから除外	PUTから除外	更新拒否	拒否
events.otherEvents	追加しない	拒否	同じ空配列を保持	更新拒否	拒否
events.customEvents	追加しない	拒否	同じ空配列を保持	更新拒否	拒否
追加条件：
- idは正整数、既所有IDと一致。比較後に送信対象から除外。
- nameは承認済みPolicy名に完全一致。
- enabled is Falseを旧詳細と送信Payload双方で要求。
- executeActionsInBatchは既存管理値を使用。
- actionsは既存の単一EMAIL Actionと承認済み名称。追加Action、未知設定、未所有Actionの削除は禁止。
- events.healthRuleEventsは既存の`HEALTH_RULE_OPEN_CRITICAL`、HEALTH_RULE_UPGRADEDと指定2 Ruleの関係を維持。
- selectedEntitiesは承認済み`ANY_ENTITY`。
- id以外の未知のServer-owned Fieldを、根拠なく削除して送信しない。
- notes等の非管理設定を検出した場合は既存限定比較で拒否。汎用merge禁止。
比較順序：
1. 実Application ID/name、全RuleとPolicyの名前・ID一意性。
2. owned_idsと一覧ID完全一致。
3. 詳細GET、identity。
4. 更新前詳細を独立Receiptと比較。
5. 管理Fieldの完全性・型・既定値・追加Fieldを検査。
6. 既存詳細の許容空配列を保持した完全な書込み可能Payloadを形成。
7. 管理対象が等価であればNOOP。不要なPUTをしない。
8. 差分が承認範囲内である場合のみ`verify_inventory`。
9. Client.resource("policies",number,payload)。
10. 既存`json.dumps(desired, allow_nan=False).encode("utf-8")`による実送信bytesに対するSHA-256を`body_sha256`に使用。Canonical JSON Digestと混同しない。
11. before_sendで正確なPathとBody Digestを確認。
12. 受付ID、再取得詳細、独立Readerの正規化結果を確認。
現在の`equivalent`は追加の許容空配列を既定値として無視できる。保持対象が元の詳細に存在した場合、送信後の欠落まで無条件に同値扱いしない。保存対象の存在・空配列型を別途確認する。

POSTは既存`policy()`のDesired Stateから作成。旧詳細の保持処理なし。POST成功201、現在のPUT受付条件200、GET200とID・Body検査を維持。許容Response拡張はしない。

Health RuleにはPolicyの`anomalyEvents`規則を適用しない。

Rateについては既存`_RATE_LOCK`、_NEXT_CALL、1秒間隔、最終認証確認を維持する。公式100 requests/minuteは該当Health Rule PUTの制約。Policy APIへ同一上限を正式仕様として転用しない。他Clientを含む実効集約RateはE06。
7.9 Atomic Change Group AG05：Datadog統合変更契約

対象：
- cicd/security-lake/configure_datadog_subscriber.py
- scripts/local-workflow/handoff.pyの該当Vendor分岐。
AG03のS03/S04を依存条件として一体整合する。Terraformの下記ファイルは参照のみ。
- infra/modules/datadog_integration/variables.tf
- infra/modules/datadog_integration/main.tf
- infra/modules/datadog_integration/outputs.tf
A. RC01-S07 Management Source
validate(cfg) L93–95の既存型・許可集合・重複検査の後に、必須存在条件を追加する。

"CLOUD_TRAIL_MGMT" in cfg["source_names"]

必須入力：
- source_names：非空list、全要素str、null不可。
- 許可値：CLOUD_TRAIL_MGMT、VPC_FLOW、ROUTE53、SH_FINDINGS。
- Case変換、別名、空文字、未知Source、重複を拒否。
- sourceVersionは既存`"2.0"`。
- 順序は既存`sorted(cfg["source_names"])`。
伝播：
Symbol	変更後の必要条件
validate	Management欠落をEXTERNAL_INPUT_REQUIREDでなく不正設定として拒否
preview	同じvalidate。正常時のみ既存表示
subscriber_request	全外部値充足、Management含有、S3固定
compare_subscriber	実際の`source_pairs`と要求完全一致
inspect_subscribers	自分のSource完全一致、他Subscriberとの既存非重複・個別承認
Stage 1	Managementなしでは作成Requestに到達しない
Stage 2	ManagementなしではSecret取得にも到達しない
他Subscriberの観測を解析する`source_pairs(records)`に、Datadog専用の必須条件を一律適用しない。

Terraformの`security_lake=null`、既存Cloud SIEM選択条件、NOT_READY出力、Raw Rule除外、IAM Prefix、KMS条件は変更しない。
B. RC01-S08 Role Separation
既存`compare_subscriber(item,cfg)`の`role_in_account`直後に、Subscriber RoleとInvocation Roleの直接非同一性を要求する。

item["roleArn"] != cfg["notification_role_arn"]

両者は必須の完全IAM Role ARN。Accountは`cfg.scope.account_id`、partitionは`aws`。既存`role_in_account`の制約を維持する。
Role	非機密取得元	必須比較
Integration Role	security_lake_ingestion_candidate.role_arnと独立IAM証拠	承認済みDatadog Principal、External ID、実際のS3 Prefix、KMS
Subscriber Role	GetSubscriber.roleArnと所有Receipt	Subscriber ID/ARN、AWS側所有者、正式RoleId・Trust
Invocation Role	cfg.notification_role_arnと`Target.RoleArn`	EventBridge Trust、正確なAPI Destination、限定PassRole
ARNのPathを削らない。STS assumed-role session ARNをIAM Role ARNの代替にしない。文字列の小文字化による正規化を行わない。相異なる名前表記を同一性否定の証明に使用しない。

同Account内でRole名の大文字小文字のみが異なる場合や、別Pathの同名Roleを別実体と主張する場合は、正式な`GetRole`のARN、RoleId、RoleName、Pathの照合なしに受理しない。RoleIdの変更は再作成・世代変化として拒否する。実Role評価はRC03。

iam:PassRoleは該当Invocation Roleのみ、iam:PassedToService=events.amazonaws.comの既存必要境界。Trustは`events.amazonaws.com`。Role作成や権限拡張を本変更へ含めない。
C. RC01-N01 Approval事前照合
変更候補：
- H3 Vendor Host内に、Stage 2専用の非消費検査を追加。
- D2 read_keyにおいて同じHost・同じClient・同じSession・同じStageからのみ呼び出す。
- 共通`_claim_approved_operation`の公開範囲やSignatureを変えない。
Stage 2の非消費検査に必要な入力はHost自身に保持された`_initial`のRuntime Subject。任意の呼出元からSubjectやApprovalを渡させない。

必要条件：
- 正規Vendor Host、purpose="dd.lake.notification.create"。
- _clientが同じStage Context、_active成立。
- _spent=False、_sent=False、_claimed is None。
- _fresh()成功、同一対象、Lease、Reader、Credential取得能力の確認。
- _approve(initial_subject)で正式原文、anchor、approval_idを取得。
- この検査ではMarkerを作成しない。
- 最初の承認済み三要素を当該Sessionで固定。
- 以後の再取得、claim内部の再取得、消費後の再取得は同じ原文・anchor・IDと完全一致。
- 独立再取得時に別の有効なApprovalへ自動切替しない。
- Secret取得開始時に当該Sessionの取得試行済み状態を保持。直接呼出・二回取得・取得失敗後の自動再取得を拒否。
既存`self._approve`を使用する共有claim処理に対する候補は、Vendor Host側でDD Notificationに限定して事前固定値との照合を行い、基底`_JournalHost._approve`の全検査と戻り値を保持する方式。基底実装や既存Handoff消費経路を置き換えない。

Approvalを確認したことはSecretへのアクセス権限とは異なる。require_secret_accessも必須。
D. RC01-S06 Secret取得Version
現行Signature維持：

read_key(secrets,cfg,*,context)

create_notification(securitylake,secrets,cfg,*,context)

取得前条件：
1. Stage 2の同一`_Stage`、同一`securitylake`、同一`secrets`。
2. STS Account/Arn/UserIdの再照合。
3. cfgが初回と完全一致。
4. owned_subscriber_idが実所有ID、subscriberStatus=="READY"。
5. Endpoint不在および独立した通知不在証明。
6. require_target_role_and_passrole。
7. N01の同一Approval非消費検査。
8. require_secret_accessと非機密Metadataの再確認。
9. approved_arn=cfg["api_key_secret_arn"]。
10. approved_versionは認証済みAuthorityと同じ承認Actionに対応する固定VersionId。
直接`read_key`を呼び出した場合にも、前提を省略できないようにする。Stage 2の既存Contextが保持する最新の対象観測、承認済み同一対象、別取得済みフラグに結合し、不足時には拒否。

approved_arn：
- 現行の完全Secrets Manager ARN形式。
- aws、ca-central-1、承認済みAccount。
- 不完全ARN、名前だけ、別Region、別Account、文字列補完禁止。
approved_version：
- 厳密str、32～64文字、空白のみ不可。
- UUIDだけに制限する根拠はない。
- Approval・Metadata・実応答・Action間で文字列完全一致。
- 自動生成・最新版への置換禁止。
正式Request：
SecretId = approved_arn
VersionId = approved_version
VersionStage = "AWSCURRENT"
Response：
- 既存のHTTP成功判定。HTTPStatusCodeは厳密intの200。
- ARN == approved_arn
- VersionId == approved_version
- VersionStagesはlist、1～20要素。各要素str、1～256文字、空白のみ・重複不可。
- AWSCURRENTが正確に1要素。
- SecretBinaryなし。
- SecretStringはstr。
- 既存上限64 KiB、厳密JSON、重複Keyなし、api_key単一Field、既存`[!-~]{1,1024}`。
- 鍵本文はメモリ内の該当送信にだけ使用。本文・Hash・Authorization Headerの記録禁止。
送信直前のActionは既存Fieldを維持する。
subscriber_id
endpoint
target_role
secret_arn
version_stage
version_id
header_name
http_method
version_idには取得前に固定した`approved_version`を使用する。現在の可変Authority属性を再評価して別値を代入しない。現在のAuthority値・Metadataが当該固定値から変わった場合は拒否する。

取得後Rotation、Stage移動、期限切れ、失効、Endpoint変動、Role変更、取得不完全時は送信しない。Secretの再取得、自動更新、旧版へのFallbackなし。

Secretを取得済みでも、実際に使用されたConnection Credentialを証明したことにはならない。
E. RC01-S09 Notification Comparator
現行Signatureを維持する。
_compare_notification_route(
    cfg, *,
    rule, rule_arn, pattern, target_pages,
    destination, connection, secret_metadata
)
非機密・正規化された比較入力の必須条件：
入力	必須型・比較
cfg	現行閉Schema、外部値完備、所有Subscriber IDあり、Managementあり
rule	dict、Arn、State、ManagedBy、EventPattern
rule_arn	str、対象Scopeの完全Rule ARN。rule.Arnと一致
pattern	空でないdict、独立承認済みEvent Pattern
target_pages	list、1～128 Page
destination	dict、ApiDestinationArn、InvocationEndpoint、HttpMethod、ApiDestinationState、ConnectionArn
connection	dict、ConnectionArn、ConnectionState、AuthorizationType、AuthParameters、SecretArn
secret_metadata	dict、ARN、VersionIdsToStages
比較順序：
1. validate(cfg)、所有ID、Account、Region。
2. 明示的なdict/str型。null、空白のみ、綴り違い拒否。
3. Rule ARNは対象`arn:aws:events:{region}:{account}:rule/`に続く正式なRule名またはBus名＋Rule名。空Suffix、別Service、別Region、別Account、Wildcard拒否。
4. State=="ENABLED"を保持。ManagedByは非空str。実管理サービスとの完全一致には独立した対応証拠が必要。
5. EventPatternは非空JSON文字列、既存の厳密Decoderを通し、重複、未知型、不正定数、非有限数値を拒否。承認Patternと型を保持して比較。trueと`1`を同一と判定しない。
6. Pageはdict、Targetsはlist。各Targetはdict、Id、Arn、RoleArnを必須とする。Idは正式な1～64文字のTarget ID、重複なし。
7. 非最終Pageの`NextToken`は非空・空白のみでないstr、1～2048文字、重複なし。最終PageはKey欠落または明示Noneのみを既存契約として許可。空文字・途中終端・上限到達時の残Tokenを拒否。
8. 全Pageを結合してTargetが正確に1件。Target.Arn == destination.ApiDestinationArn、Target.RoleArn == cfg.notification_role_arn。
9. API Destinationの完全応答ARNは`api-destination/{name}/{service-generated-id}`。Connection完全応答ARNは`connection/{name}/{service-generated-id}`。NameとID両方が非空、対象Scope一致。
10. InvocationEndpoint == "https://" + HOSTS[cfg.site] + "/api/intake/aws/securitylake"。
11. HttpMethod=="POST"、ApiDestinationState=="ACTIVE"。
12. destination.ConnectionArn == connection.ConnectionArn。
13. ConnectionState=="AUTHORIZED"、AuthorizationType=="API_KEY"。
14. AuthParameters.ApiKeyAuthParameters.ApiKeyName=="DD-API-KEY"。親・子はdict。別Auth方式を混在させない。
15. connection.SecretArnは同一Account/Regionの完全Secrets Manager ARN。connection.SecretArn != cfg.api_key_secret_arn。
16. secret_metadata.ARN == connection.SecretArn。
17. VersionIdsToStagesは非空dict。各Keyは32～64文字の非空str、Valueは1～20件のstr list、各ラベル1～256文字、重複なし。
18. AWSCURRENTの完全一致が全Version中にちょうど1件。同一ラベルを異なるVersionの有効ラベルとして重複させない。
19. 明示された削除予定、競合するVersion情報、矛盾した接続情報は肯定しない。
20. 正常時も既存結果だけを返す。
{"status":"NOTIFICATION_CREATED_UNVERIFIED"}
不正構造は`Refused`。KeyError、TypeError等を未処理のまま外部へ返さず、秘密情報を含まない既存拒否境界に収める。

追加Field：
- 実AWS SDKの`ResponseMetadata`と業務向け比較Projectionを区別する。
- Rule、Target、ConnectionのInput、InputPath、InputTransformer、HttpParameters、InvocationHttpParameters、RetryPolicy、DeadLetterConfig等を黙って削除して有効経路と認定しない。
- Parameter値に秘密が含まれる場合、原文の秘密をComparatorやEvidenceへ渡さない。
- 未承認の上書き、未知の認証・経路変更Fieldは肯定判定不可。実Readerによる安全な非機密Projectionと完全な設定比較はE08。
Paginationの実取得契約：
- ListTargetsByRuleの同じRule、同じEventBus、同じLimit・呼出元・Generationで連続取得。
- Limitを指定する場合は1～100。Page数の上限128とAPIの1ページ上限を区別する。
- 次のRequestの`NextToken`が直前ResponseのTokenそのものであること。
- 期限切れToken、HTTPエラー、部分成功、Target競合、取得途中の設定変更は拒否。
- 現行`target_pages`だけでは実RequestのToken連鎖と完全性を証明できない。
F. AWS ARN表現の区別
公式EventBridge IAM資料とService Authorization Referenceによると、API Destination・ConnectionのAPI応答ARNにはサービス生成IDが付加される一方、IAM Resourceでは名前ベースのARNを使用する。

したがって：
- Readbackの`Target.Arn`、ApiDestinationArn、ConnectionArnでは完全応答Identityを維持。
- IAM認可対象の比較では、該当サービスの正式認可ARN表現を使用。
- Security Lake導入資料のWildcard例をそのままPolicyへ採用しない。
- API応答のService-generated IDを無条件に切り捨ててResource再作成を見逃さない。
- 両表現の変換規則・実効IAM判定はRC03から必要な依存入力として扱う。
G. End-to-End Sequence
順序	Stage 1	Stage 2
1 Scope	DEV、Account、Region、Lake、所有境界	同一Scopeと別Operation
2 Origin	Security Lake、STSの固定Regional Endpoint	同左＋Secrets Manager、固定Datadog Site
3 Configuration	完全な非秘密設定、未所有ID	記録済み所有ID、独立取得済みStage 1結果
4 Management	CLOUD_TRAIL_MGMT必須	同一Source集合を再確認
5 Role Separation	Integration Roleと予定Invocation Role、作成後Subscriber Role	3 Roleの実Identity、Trust、PassRole
6 Independent Read	List全Page、不在、Source非重複	List/Get/Tags、READY、独立Notification不在
7 Stage-specific Approval	Subscriber専用Approval	別ID、別Subject、N01非消費検査
8 Credential Acquisition	専用AWS一時Session、Secret Clientなし	別Session、N01後の単回Version固定取得
9 Mutation Dispatch	正確なCreateSubscriber、1回	直前の再観測後CreateSubscriberNotification、1回
10 Independent Postcondition	新規ID/ARN/Role/Tagsを独立確認	Notificationの完全構成を独立確認する必要あり
11 Effective Association	Owner、Source、Bucket、対象Role	Subscriber→Rule→Target→Destination→Connection→Credential使用
12 Result Classification	不明結果／独立確認済み作成／所有一致を区別	Endpoint一致だけならNOTIFICATION_CREATED_UNVERIFIED
13 Journal Disposition	消費Marker維持、未確定時隔離	別Marker維持、不明・未証明時再送禁止
上表のCredential AcquisitionはMutationに必要な専用Credentialの境界を示す。実際の事前Readのためには、先に独立Reader自身の読取能力が必要であり、Writer Credential取得前でもReaderを独立に認証しなければならない。既存`clients`内のWriter側SDK初期化・STS照合を独立Readerの代用としない。

Stage 1の`owned_subscriber_id=None`とH2の`owned_* is None`は作成不在条件。既存の`OWNED_SUBSCRIBER_MATCH`は新規作成用Hostの不在条件と混同せず、正式な既所有確認のRead-only境界が必要。既存Resourceを暗黙採用しない。

Stage 2の`EXISTING_NOTIFICATION_REVIEW_REQUIRED`は非READYまたは既存Endpoint確認時に維持。Endpointなしだけで通知不在を確定しない。

clientsの`total_max_attempts=1`、connect_timeout=10、read_timeout=30、proxies={}、ignore_configured_endpoint_urls=True、固定TLS Endpointを維持。サービス側のEventBridge送達RetryはOperatorによるCreateSubscriberNotificationの再送とは別の契約である。
8. Existing Implementation Already Satisfied

Round 2で変更不要と再確認した独立明細：
ID	判定	内容	根拠
RC01-A01	ALREADY_SATISFIED / CONFIRMED	13操作、Handoffとの共通単回Journal、Marker方式	H1,H2
RC01-A02	ALREADY_SATISFIED / CONFIRMED	Terraform Management必須条件、DD Lake選択時のLegacy除外・NOT_READY	V1,M1,T1
RC01-A03	ALREADY_SATISFIED / CONFIRMED	DD同一Stage Context、Stage 1 Secret Clientなし、SDK一試行、通知未検証結果	D1,D2
補足：
- SonarのProxy/Redirect拒否、先頭一操作は維持。
- AppDynamicsの既存POST/PUT区別、enabled=False、詳細再取得を維持。
- Sumoの新規ID検査、独立GET対象生成、paused=trueは維持。
- Splunk／Elasticの既存Terraform S3/SQS SubscriberのOwnershipをDDに転用しない。
- 通知経路が閉じていること、Helperが存在すること自体は機能完成判定ではない。
9. Shared Source Change Contract

SH01：scripts/local-workflow/handoff.py
項目	内容
Existing Owner / Writer	GUARD-01、main、EXCLUSIVE_MAIN_ONLY、FU=null。Catalogは設計情報のみ
Task	RC01
Target Symbol	_vendor_preimage、TrustedVendorOperationHost内の`_observe_vendor`、_fresh、credentials、before_read、before_send、verify_inventory、after_readback
Existing Signature	§7.3～7.7記載。__init__(*,purpose,operation_id,scope,read_observation,read_approval,credential_provider,exclusive_writer,directory_fd,directory_path)
Existing Input	認証済みObservation、Context、Approval、Reader、Lease、Client、比較対象
Existing Output	Subject、検査済みCredential引渡し、単回claim、Postcondition結果
Proposed Change	S01のAppD専用Origin参照、S03の文書参照統一、S04の期限、N01のDD専用事前Approval比較
Required Shared Dependency	既存`_JournalHost._approve`、_check、_claim_approved_operation、preflight.canonical/timestamp、既存Binder
Existing / Affected Caller	Sonar、AppD、Sumo、DD各Client。新AccessorはAppDのみ。事前ApprovalはDD Notificationのみ
Compatibility Impact	既存Constructor、Handoff目的、消費Signature、Marker形式を維持。Vendor専用検査の追加
Security Impact	期限漏れ、参照混同、Credential取得前の承認不足を防ぐ。Authorityの実供給は別
Other Task Dependency	RC06 Read-only Session、RC04 Helix分離
Conflict if Applied Independently	共通`_active`、_binding、_claimed、_untilの意味変更はElastic/Handoffを破壊し得る
Required Integration Condition	既存Handoff用クラスとVendor用クラスの境界を保持。共通Signature・基底処理変更が不可避ならメインAstra統合判断
既存`TrustedHandoffHost._begin(self,stack,reader,consumer)`、_consume_plan(self,plan,operation_id)、consume_authorization(self,subject)は変更要求なし。

RC06のElastic Read-only処理で`consume_authorization`、Vendor Approval、Mutation claimを使用しない。_beginの正規Bound Method検査を弱めない。

SH02：cicd/security-lake/configure_datadog_subscriber.py
項目	内容
Existing Owner / Writer	固定Ownership Catalog上、対象Pathの個別Writer一致なし。既存専用Scriptを同一管理主体が別Stageで扱う承認方針。実効Writer未付与
Task	RC01
Target Symbol	validate, subscriber_request, compare_subscriber, inspect_subscribers, _Stage, read_key, _compare_notification_route, create_notification
Existing Signature	validate(cfg)、compare_subscriber(item,cfg)、read_key(secrets,cfg,*,context)、create_notification(securitylake,secrets,cfg,*,context)、§7.9EのComparator
Existing Input	v1 cfg、既存Stage Context、AWS非機密Readback、取得権限
Existing Output	Preview、Subscriber Metadata、メモリ内鍵、未検証通知状態
Proposed Change	RC01-S03/S06/S07/S08/S09/N01の単一契約
Required Shared Dependency	SH01のVendor期限・文書・非消費Approval同一性
Existing Caller	main→trusted_context→clients→create_subscriber/create_notification。CLIは閉鎖
Affected Caller	将来の承認済みOperator。実認証供給元は未確認
Compatibility Impact	v1 cfg、2 Stage、Keyword-only Context、既存Statusを維持
Security Impact	Secret取得前の明示承認、Version固定、Role分離、比較構造強化
Other Task Dependency	RC03 IAM/KMS、RC05 Network
Conflict if Applied Independently	Handoffの承認対象とStage内のVersion、Role、Evidenceが異なる危険
Required Integration Condition	Handoffの同一Subject・固定Versionを使用し、他担当が同一Scriptの別変更契約を作成しない
SH03：その他

draft_interface_binding.pyに対するRC01独自の変更要求なし。既存の`_anchored`、_sec_shape、_sec_hashを利用する。_sec_recordsのOFFLINE契約をVendorの実効権限証明へ転用しない。

Datadog Integration Terraform Module、Network、KMS、Helix Lambda、Elastic Schemaの変更はRC01では行わない。

10. Cross-Task Dependencies
Dependency ID	Upstream → Downstream	Source File / Symbol	Required Input → Output	Trust / Failure / Integration
RC01-D01	RC03 → RC01	infra/modules/saas_integration_role/main.tf、DD compare_subscriber	3 Roleの正式ARN、RoleId、Account、Principal、External ID、Trust、S3/KMS Scope → 独立IAM比較	IAM管理者と別Reader。ARNの類似だけで可否判定不可
RC01-D02	RC03 → RC01	DD create_notification、_compare_notification_route	正確なInvocation Role、Destination認可ARN、実効PassRole、Secret取得権限、関連Key → 対象限定の認可Evidence	API応答ARNとIAM Resource ARNの相違を保持。SCP、Boundary、Session等未確認なら停止
RC01-D03	RC01 ↔ RC04	scripts/local-workflow/handoff.py、ops/lambdas/event_forwarder/forwarder.py	認証主体、Reader/Writer分離、失効、期限、Generationの共通原則 → Helix専用Runtime Authority契約	13操作の流用・LambdaへのJournal移植禁止。Runtime供給不足はX02
RC01-D04	RC05 → RC01	O-23 Network比較、各Vendor固定Origin	選択済みVendor、Workload所在、承認FQDN、VPC/AWS Managed/External経路、TLS → 経路別の独立証拠	EventBridge Managed ServiceをVPC Firewall経由と仮定しない。不明経路はActivation不可
RC01-D05	RC01 ↔ RC06	Handoff TrustedHandoffHost / TrustedVendorOperationHost	既存Session、Reader、Clock、Reserved refs、Cleanup → Elastic専用Read-only照合の独立性	共通Journalの意味不変。Mutation消費なし。E113をDD／Sumoに転用しない
RC01-D06	RC01 → メインAstra	SH01/SH02	同じApproval、Operation、Role、Version、Evidence参照、変更目的 → 単一Atomic Change Groupの境界	変更権限・保護目的・従来契約と整合しない場合は該当部分を保留
型について、Role ARN・RoleId・VersionIdは非空str、Evidenceは既存のRaw/Canonical文書参照、Scopeは既存5項目、GenerationはCommit/Treeおよび対象別の独立世代、時刻は既存UTC契約。未確定のAuthorityやIAM判定結果を新しいboolの自己申告に置き換えない。
11. External Contracts Required

以下は独立判定10件。全てEXTERNAL_CONTRACT_REQUIRED。未変更の契約はRound 1 IDを引き継ぐ。
ID	Previous ID / Delta	不足契約・提供者	最小非機密入力・解除条件	影響／先行可能
RC01-E01	SA01-E01 / REFINED	Host/Security Owner。既存Launcher、Approval・Credential発行者	正規実装参照、Principal、Purpose、Scope、対象、Credential Version、有効期間、失効再取得、認証済みチャネル、Clock。N01と同一Approvalの連続性を実装可能にする	全Client。局所検査先行可
RC01-E02	SA01-E02 / REFINED	Independent Reader/Verifier Owner	evidence_ref別Issuer、Class、正式Receipt Schema、Raw anchor、対象Generation、Snapshot、全件取得と失効契約。Writer入力と独立	H3–H4、全Client。S03/S04先行可
RC01-E03	SA01-E03 / UNCHANGED_BLOCKER	Vendor管理者、Exclusive Writer管理者	全変更経路の主体一覧、競合対象、Lease ID/epoch、交代・失効・強制排他・復旧。作成前後のID差も同じ競合境界	H3。ローカルLock保持
RC01-E04	SA01-E04 / UNCHANGED_BLOCKER	Host/Storage Owner	共通Store Identity、復元世代、全Worker共用、旧Host隔離、曖昧Markerの独立照合・Quarantine	H1。Marker再実装不要
RC01-E05	SA01-E05 / REFINED	Sonar管理者。Server 2026.1.0.119033候補	実Edition/build、同版Web API、全Project管理Inventory、Stable Gate Identity、Reader権限、明示割当完全母集団。対象Gateの全利用者と所有範囲が確定	S1。S02先行可
RC01-E06	SA01-E06 / REFINED	Controller管理者。SaaS 25.11.0候補	Account/Application対応、API Client権限、更新対象Schema、実Metric・Action、全Client集約Rateの強制方式。正式PUT入力制約を確認	A1/A2。S01/S05先行可
RC01-E07	SA01-E07 / UNCHANGED_BLOCKER	Sumo/AWS Owner。Hosted Source v1	Organization、Deployment、Collector ID、別Read主体、詳細GETの完全性、非秘密管理設定、Redaction補完、E112非重複、旧所有権処置	U1/H4。既存Polling維持
RC01-E08	SA01-E08、SA05-EC05-07～09 / REFINED	AWS・DD・Credential Custodian	下記Notification正式接続、実Caller、VersionとCredential使用の独立Receipt	D1/D2/H3。局所5候補＋N01先行可
RC01-E09	SA05-EC05-01～03 / UNCHANGED_BLOCKER	Splunk・AWS Owner。Cloud 10.7/ES 8.5候補	二系統Subscriber、FA Provider、Data Lake Index、ES Contentの実Owner、対応Create/Read Schema、Entitlement、競合拒否	既存S3/SQS保持。Native実装不可
RC01-E10	SA05-EC05-04～06 / UNCHANGED_BLOCKER	Sumo・AWS・Custodian	Dedicated Sourceの正式Type、作成・取得JSON、秘密Endpoint非永続化、通知、Mapper、CSEの正式管理・読取契約	Collector/CSE既存Writer維持。Native実装不可
E08の詳細

必要な非機密対応関係：
1. scope、Operation ID、Approval ID、Subscriber ID/ARN、Lake ARN、Bucket、Source pairs、Owner、対象世代。
2. 通知不在を、単なる空Endpointと区別できる独立取得契約。
3. Subscriber ARNから正確なManaged Rule ARNへの独立証拠。Bus、ManagedBy、EventPattern、対象Generationを含む。
4. ListTargetsByRule全Request/Responseの対応、Target ID、Destination ARN、Invocation Role ARN、上書き・転送設定の完全性。
5. DescribeApiDestinationと`DescribeConnection`の対象一致、ConnectionのAuth方式、Header名、秘密参照ARN。
6. Publisher側Secret ARNと承認済みVersionId、取得時Stage、認可された引渡し世代。
7. Connection側の異なるSecret ARN・Version・Rotation状態。Publisher側VersionIdとの同値を要求しない。
8. 既存Credential Custodianまたは正式な管理基盤が供給する、対象Operation・送信世代・Connection・Credential世代と実使用との独立対応証明。
9. 固定Scopeで独立Readerが取得し、別Verifierが完全性・失効・競合・期限・世代を確認する方式。
10. 未確定結果の保持先と独立再照合の責任主体。
公開APIで確認できるのは、各ResourceのMetadataや一部の構成である。Cloud ControlのSubscriberNotification HTTPS関連write-only項目、GetSubscriberのEndpoint、DescribeConnectionのSecretArn、DescribeSecretのVersion labelだけでは、上記3および8を満たせない。

実Credential本文を提供する要求ではない。

Independent Reader未接続一覧
経路	既存Source	不足
Vendor観測	H3 _reader	認証済み取得実体・Issuer・失効
Approval	H1 _authority	実発行者、独立anchor、即時失効
Postcondition	H4 _lease.require_postcondition	製品別の独立GET・Verifier・期限
Sonar	S1 _selected_assignments/_compare_assignments	実Caller、全管理Inventory、所有Identity
AppD	A2 reconcile	Writerと異なるReader、完全なTenant Inventory、Rate
Sumo	U1/H4	作成後IDを使用する独立詳細GET実体
DD Stage 1	D1 inspect_subscribers、D2 after_readback	Writer側Readと区別した実Reader・Subscriber所有確定
DD Stage 2	D2 _compare_notification_route	実Caller、Subscriber→Rule、Credential使用証明、結果Consumer
12. Codex Environment Checks Required
ID	Classification	今回確認した静的事項	実装環境または次回開始時の必要確認
C01	ENVIRONMENT_CHECK_REQUIRED	固定Commit・主要Blob、既存AGENTSの方針参照	新規指定HEAD/Tree/Parent、Local/Remote、Worktree、Index、Untracked、実効AGENTS、Trigger、Open PR、承認有効性
C02	ENVIRONMENT_CHECK_REQUIRED	HandoffはGUARD-01、4 Clientの個別Writer一致なし。固定対象Path・既存Callerを確認	対象BlobとMode、実効Owner、Writer、FU、保護対象、変更目的、新規Decision、Branch適合。旧68 Path権限を再利用しない
C03	ENVIRONMENT_CHECK_REQUIRED	Vendor Hostの受入口、CLI閉鎖、Sonar Helper未接続、Notification Comparator未接続を確認	既存隔離Hostの実Launcher、Reader、Credential Provider、Clock、Lease、Approval、Cleanup、注入・実Caller、SDK Version
C04	OUT_OF_SCOPE	RC06のWorker Host	RC01では対象外
C05	OUT_OF_SCOPE	RC06の実Artifact	RC01では対象外
C06	ENVIRONMENT_CHECK_REQUIRED	必要な非秘密入力・正式原文の種類を確定	対象版Schema、非秘密Manifest、正式Inventory、Authority/Reader参照、Approval Binding、SDK Lock、Generation、製品別Baselineの供給
公開資料で確定済みのGetSecretValueの同時指定、Page起点、Management必須、既存Helper接続状況を実装者の再調査事項として残さない。

C03は既存環境で実体を確認する区分。既存機能がないことが判明した場合、E01/E02/E03/E08の不足を新しい任意Callbackで補完してはならない。

13. Runtime Evidence Required

以下の6件はすべてRUNTIME_EVIDENCE_REQUIRED。今回は実取得していない。
ID	Producer → Independent Reader	証拠・取得時点	Acceptance / Rejection
RC01-R01	認証・Approval・Credential管理者 → 独立Verifier	認証前、更新前、claim前後、送信直前のPurpose、Principal、Scope、Credential Version、期限・失効	同一対象・権限・世代が連続。自己発行、期限切れ、失効不明は拒否
RC01-R02	Store・Writer管理者 → 独立監査主体	Operation開始から終了までのStore Identity、復元世代、Lease ID/epoch、全Worker、Marker、未解決Claim	巻戻し、分岐Store、競合、片側Marker、Lease交代を拒否
RC01-R03	Sonar Server → 管理Inventoryと独立Reader	操作前後のbuild、全Project UUID、Gate Identity、明示Assignment、全Condition、main、new-code	全件性、専有性、同一ID、期待差分。404、部分可視性、意図しない変更を拒否
RC01-R04	Controller → 別API Client	Account/Application、Metric・Action、Rule/Policy一覧・詳細、全Writer Rate、変更前後IDとPayload	同一Origin・ID、disabled、管理項目・空配列保持。競合・設定消失・Rate不明なら拒否
RC01-R05	Sumo → 別Read-only Service Account	Collector/Org、作成前ID集合、作成後新規ID詳細、Role、Prefix、Parser、E112	同じCollector、一意な新ID、Polling、paused=true、非重複。Writer応答のみは不可
RC01-R06	AWS/Datadog/Custodian → 別AWS Reader・Verifier	Stage別STS、IAM、Source、Tags、3 Role、通知不在、送信後の各ResourceとCredential実使用の独立対応	同一世代・完全対応と送達。Endpoint、ラベル、単発HTTP成功だけでは不可
全行について、環境は承認されたDEV Scope、取得時刻・Issuer・Reader Identity・Resource・Target・Version・Generation・有効期限・失効状態・完全性が必須。Raw Evidenceとその原文Digest、Canonical Digest、承認Subjectが相互に対応すること。

実際の処理結果が不明な場合は、失敗を非送信と推定せず、RECONCILIATION_REQUIREDまたは製品固有の未検証状態を保持する。

14. New Owner Decisions Required

NEW_OWNER_DECISION_REQUIRED：NONE

以下は既存承認の再要求ではない。
- 既存Writerによる排他、独立Authority、集約Rate、復元耐性を供給できない場合のみ、現在の閉鎖維持と別Architecture審議の差分が将来発生し得る。
- Native Sumoには、Dedicated Sourceの作成・取得、秘密Endpointの安全な取得・引渡し、AWS Notification作成・取得を担う正式主体が必要。これを既存13操作のPolling Writerへ追加しない。
- SplunkのLAKEFORMATION Subscriber、FA Provider、Index、ES Contentの新しいWriterを本調査で確定しない。
- DDの独立Credential使用証明を新しいAuthorityで補うことは今回の承認範囲外。
既存方式の正式な不成立を証明する資料がない状態で、Owner判断を再度求めない。
15. Official Reference Register

新規確認・再確認のAccess Date：2026-12-16。ROUND1_REUSEDの参照日はRound 1の記録に従う。GitHubのSonarSource資料は公開固定Commitであり、商用Tenantの導入証明ではない。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
SQ1	ROUND1_RECHECKED	SonarSource	SearchAction / QualityGatesWsParameters	4df9bb35…	SearchAction (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/SearchAction.java#L65-L160)・Parameters (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/QualityGatesWsParameters.java#L39-L53)	define/handle	認可後total、queryによるmembership変更、page/pageSize	実版未証明
SQ2	ROUND1_RECHECKED	SonarSource	ProjectQgateAssociationQuery / Mapper	同Commit	Query (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-db-dao/src/main/java/org/sonar/db/qualitygate/ProjectQgateAssociationQuery.java#L32-L162)・Mapper (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-db-dao/src/main/resources/org/sonar/db/qualitygate/ProjectQgateAssociationMapper.xml#L6-L25)	Builder / selectProjects	既定100、起点1、明示関連、名前・key順	最大100の規定なし
SQ3	ROUND1_RECHECKED	SonarSource	GetByProjectAction / ShowAction	同Commit	GetByProject (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/GetByProjectAction.java#L58-L107)・Show (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/ShowAction.java#L68-L147)	Changelog / buildResponse	default、built-in、Gate ID削除、Condition ID	安定Gate ID未供給
SQ4	ROUND2_NEW	SonarSource	ws-qualitygates.proto	同Commit、Blob b816b2e29ff4…	SearchResponse (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/sonar-ws/src/main/protobuf/ws-qualitygates.proto#L143-L155)	SearchResponse.Result	key、selected、name、containsAiCode	公開SourceのSchema
SQ5	ROUND2_NEW	SonarSource	Sonar Plugin API / Paging	13.4.3.4290	Version対応 (https://github.com/SonarSource/sonar-plugin-api)・Paging.java (https://github.com/SonarSource/sonar-plugin-api/blob/13.4.3.4290/plugin-api/src/main/java/org/sonar/api/utils/Paging.java#L33-L108)	Version table / Paging	2026.1.0.119033対応表、正数検査	Controller固有最大値・完全同一性を証明しない
SQ6	ROUND2_NEW	SonarSource	Update Center / Server Web API / Release Notes	2026.1 LTA	配布情報 (https://github.com/SonarSource/sonar-update-center-properties/blob/master/update-center-source.properties#L2507-L2525)・Web API (https://docs.sonarsource.com/sonarqube-server/2026.1/extension-guide/web-api)・Release Notes (https://docs.sonarsource.com/sonarqube-server/2026.1/server-update-and-maintenance/release-notes)	Distribution / Web API	商用配布Version、Server内API文書	公開Commitとの完全対応なし
SQ7	ROUND1_REUSED	SonarSource	Project Search / Gate Create	4df9bb35…	Project Search (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/project/ws/SearchAction.java#L86-L199)・Gate Create (https://github.com/SonarSource/sonarqube/blob/4df9bb35b04e68a6685c56ac6338df90a0dd2776/server/sonar-webserver-webapi/src/main/java/org/sonar/server/qualitygate/ws/CreateAction.java#L77-L124)	Search/Create	母集団、作成時自動条件	実権限未確認
AD1	ROUND1_REUSED	Splunk	Health Rule API	SaaS 25.11.0	Health Rule API (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/health-rule-api)	Update a Health Rule	PUT 100/min、Metric確認の限界	集約制御は別
AD2	ROUND1_RECHECKED	Splunk	Policy API	SaaS 25.11.0	Policy API (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/policy-api)	Update a Policy、Property Details、Events	完全Payload、anomalyEvents、readOnly id	Swagger原文未取得
AD3	ROUND1_RECHECKED	Splunk	API Clients	SaaS 25.11.0	API Clients (https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/25.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/api-clients)	Generate Access Token	固定OAuth Path、client_credentials、client@account	実Account・失効未証明
SU1	ROUND1_REUSED	Sumo Logic	Source API / Dedicated Source	SaaS	Source API (https://www.sumologic.com/help/docs/api/collector-management/source-api/)・Amazon Security Lake Source (https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/)	Detail GET / Configuration	補完Sourceと専用Sourceは別	Dedicated JSON不足
SP1	ROUND1_REUSED	Splunk	About Federated Analytics	Cloud 10.7	Federated Analytics (https://help.splunk.com/en/splunk-cloud-platform/search/federated-search/10.7/ingest-and-search-amazon-security-lake-datasets/about-federated-analytics)	Use cases	IngestionとSearchの別境界	実License・Writer契約不足
DD1	ROUND1_RECHECKED	Datadog	Amazon Security Lake	SaaS	Integration (https://docs.datadoghq.com/integrations/amazon-security-lake/)	Setup	Integration Roleが読取、Subscriber Roleは別、API Destination RoleとHeader	実Credential使用未証明
AW1	ROUND1_RECHECKED	AWS	GetSecretValue	現行API	GetSecretValue (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)	VersionId / VersionStage / Response	同一Versionの二重指定、32–64文字	取得後の変更を排除しない
AW2	ROUND1_RECHECKED	AWS	DescribeSecret	現行API	DescribeSecret (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_DescribeSecret.html)	VersionIdsToStages	値を持たないVersionの可能性、型・件数	実使用未証明
AW3	ROUND2_NEW	AWS	UpdateSecretVersionStage / Troubleshooting	現行API	Stage移動 (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_UpdateSecretVersionStage.html)・Consistency (https://docs.aws.amazon.com/secretsmanager/latest/userguide/troubleshoot.html)	Staging Labels / Eventual consistency	Stage移動と反映遅延	原子的な実使用証明なし
AW4	ROUND1_RECHECKED	AWS	Security Lake Subscriber API	v1	SubscriberResource (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_SubscriberResource.html)・List (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_ListSubscribers.html)・Get (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_GetSubscriber.html)	Request/Response	ID、Role、状態、Endpoint、Pagination	Notification設定全体なし
AW5	ROUND1_RECHECKED	AWS	CreateSubscriberNotification / HTTPS	v1	Create (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_CreateSubscriberNotification.html)・HTTPS (https://docs.aws.amazon.com/security-lake/latest/APIReference/API_HttpsNotificationConfiguration.html)	Request/Response	TargetRole、POST対応、200、Endpoint	使用鍵・送達未証明
IAM1	ROUND2_NEW	AWS	IAM Role / Identifiers / CreateRole	現行API	Role (https://docs.aws.amazon.com/IAM/latest/APIReference/API_Role.html)・Identifiers (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_identifiers.html)・CreateRole (https://docs.aws.amazon.com/IAM/latest/APIReference/API_CreateRole.html)	RoleId、RoleName、ARN	同Accountの名称一意性、RoleとSessionの違い	実Role未取得
IAM2	ROUND1_RECHECKED	AWS	Security Lake prerequisites / Authorization	現行	Prerequisites (https://docs.aws.amazon.com/security-lake/latest/userguide/prereqs-creating-subscriber.html)・Authorization (https://docs.aws.amazon.com/service-authorization/latest/reference/list_securitylake.html)	API Destination Role / PassRole	Invocation Role、events.amazonaws.com、Subscriber ARN	実効Policy未確認
EB1	ROUND1_RECHECKED	AWS	DescribeRule / ListTargetsByRule	現行API	Rule (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeRule.html)・Targets (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_ListTargetsByRule.html)	Pagination / State / ManagedBy	Token、Bus、同一引数、Rule Metadata	Subscriberとの直接関連なし
EB2	ROUND1_RECHECKED	AWS	Target / DescribeApiDestination	現行API	Target (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_Target.html)・Destination (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeApiDestination.html)	Fields / ARN	Target、Role、Endpoint、完全ARN	実送達未確認
EB3	ROUND1_RECHECKED	AWS	DescribeConnection	現行API	Connection (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeConnection.html)	AuthParameters / SecretArn	API_KEY、ApiKeyName、SecretArn、HTTP Parameters	実際のKey・使用Versionなし
EB4	ROUND2_NEW	AWS	Managing access / Service Authorization	現行	Resource ARN (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-manage-iam-access.html)・Authorization (https://docs.aws.amazon.com/service-authorization/latest/reference/list_eventbridge.html)	Resource types / ARN formats	API応答ARNとIAM Resource ARNの区別	実IAM照合はRC03
CF1	ROUND1_REUSED	AWS／HashiCorp	CloudFormation SubscriberNotification Schema	4578184e…	Schema (https://github.com/hashicorp/terraform-provider-awscc/blob/4578184e851a5ef543e22a8f62d67b8bcff92000/internal/service/cloudformation/schemas/AWS_SecurityLake_SubscriberNotification.json#L94-L109)・Provider (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/securitylake/subscriber_notification.go#L424-L472)	writeOnlyProperties / Refresh	HTTPS全設定の独立再取得不可	実使用契約不足
TF1	ROUND2_NEW	HashiCorp	Type Constraints	Terraform言語	Conversion (https://developer.hashicorp.com/terraform/language/expressions/type-constraints)	Conversion of complex types	set変換で重複消失	入力Rawの一意性は別
公式根拠間の差異
Conflict ID	Statement A / Evidence A	Statement B / Evidence B	差異・解決	残存不確定・安全動作
RC01-CF01	Queryの既定100、SQ2	Pagingの正数制約、SQ5	既定値と製品最大値の違い。最大100とは断定しない	本案件は100固定。対象Serverで未対応なら停止
RC01-CF02	Policy Detailに空配列、AD2	更新例では全空配列組合せを提示しない、AD2	応答Schemaと書込みSchemaの証明範囲の違い	保存候補を構築するが正式受理未確認状態で実行しない
RC01-CF03	Security Lake例にサービス生成IDを含むWildcard形式、IAM2	EventBridge認可Resourceは名前形式、EB4	Exampleと正確な認可対象の差。APIの実体IdentityとIAM Resourceを別比較	両候補の包括許可をしない。実効性はRC03
RC01-CF04	DescribeSecretがCurrent labelを返す、AW2	ラベル付きでも値なし、変更反映遅延、AW2/AW3	MetadataとSecret実体の保証範囲の違い	保証範囲を分離。実使用を推定しない
16. Source Evidence Register

全行のRepositoryは`takayuki-ishida-engineer/aws-terraform-portfolio`、Commitは`53b654884e472e1f8029566f771d23cb9a6ff5fb`。

主要変更候補は完全Blob SHA、補助参照のBlobは先頭12桁を記載する。旧実装指示書の旧HEAD・旧Blobを現Sourceとして使用していない。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
H1	FIXED_SOURCE	scripts/local-workflow/handoff.py	_JournalHost, TrustedHandoffHost, _claim_approved_operation	638–842	37a959abf2c87f428c6984d93c39a9c4bb6a0d3a	承認原文、TTL、共通Lock、Marker、再読、曖昧状態
H2	FIXED_SOURCE	同上	_strict, _offline_environment, _request, _VENDOR_ACTIONS, _vendor_preimage	160–175、476–507、846–901	H1	最小環境、13操作、DD文書Hash比較の不整合
H3	FIXED_SOURCE	同上	TrustedVendorOperationHost, bind, _observe_vendor, _fresh, _endpoint, before_read, credentials, before_send, verify_inventory	904–1078	H1	Reader受入口、期限、Lease、Subject、claim順序
H4	FIXED_SOURCE	同上	after_readback, close	925–936、1080–1106	H1	Sumoの新規ID GET対象、独立Postconditionへの委任
A1	FIXED_SOURCE	cicd/appdynamics/configure_controller.py	activation_gate, origin, _operator, Client.__init__, _send, _exchange, resource	173–311	caefd51f082fc8d31aa7bb97ac27fe33d2e926ae	Origin環境変数、OAuth、Rate、直前確認
A2	FIXED_SOURCE	同上	validate_config, policy, build_desired, inventory, equivalent, identity, reconcile	67–105、146–170、314–408	A1	管理項目、disabled、空配列、既存詳細再読
S1	FIXED_SOURCE	cicd/sonarqube/configure_project.py	valid_key, Client.call, validate_state, validate_ownership, _selected_assignments, _compare_assignments, read_state, reconcile	106–107、153–192、195–229、268–347	29ac5f1303ec507f7a49f4ab2d17192f7aaa0b2d	Page Helper、未接続、対象限定検索、404拒否、最初の1操作
U1	FIXED_SOURCE	cicd/sumologic/configure_source.py	build_desired, Client.request, reconcile	108–125、141–205、220–264	81e372c82575dfd2678628b28b0355a9b565dca2	補完Polling、paused、作成済みID、既存Owner比較
D1	FIXED_SOURCE	cicd/security-lake/configure_datadog_subscriber.py	validate, preview, subscriber_request, source_pairs, compare_subscriber, _Stage, clients, inspect_subscribers	11–29、83–170、192–319	678a0c3c9d8436aa7e2fdd6caade688b09ad248a	Management欠落、Role比較不足、SDK・Stage境界
D2	FIXED_SOURCE	同上	create_subscriber, read_key, _compare_notification_route, create_notification, main	322–440、448–483	D1	Secret指定不足、未接続Comparator、受付後未検証、CLI閉鎖
D3	FIXED_SOURCE	cicd/security-lake/README.md	Interface and stages	3–6、25–64	f370b8014c0f	Secret読取はApproval後、Terraform二重管理禁止、未検証維持
V1	FIXED_SOURCE	infra/modules/datadog_integration/variables.tf	"variable ""security_lake"""	138–159	49cb75aa01b3	Cloud SIEM、Management必須、許可4 Source
M1	FIXED_SOURCE	infra/modules/datadog_integration/main.tf	module.role, aws_integration_enabled, siem_rules	25–45、55–79、111–150	0b544e884d54	Integration Role、候補Prefix、Lake有効時のLegacy除外
T1	FIXED_SOURCE	infra/modules/datadog_integration/outputs.tf	security_lake_ingestion_candidate	26–41	91ea88d6cdfc	Role、External ID、Source、NOT_READY
T2	FIXED_SOURCE	infra/modules/saas_integration_role/main.tf	Vendor Trust、S3/KMS Policy	14–38、52–94、117–161	24cad2fad548	Principal、External ID、S3・CMK限定候補
X1	FIXED_SOURCE	infra/services/dev/ca-central-1/external-services/main.tf	Datadog selection / security_lake	70–139	d2898b2d6238	選択、Region、SIEMとLake入力の対応
U2	FIXED_SOURCE	infra/modules/sumologic_config/main.tf	sumologic_collector.this、sumologic_cse_match_rule.this	5–22、77–99	077f239341b6	Terraform CollectorとCSE、enabled=false
L1	FIXED_SOURCE	infra/modules/security_lake_subscriber/main.tf	aws_securitylake_subscriber.this、aws_securitylake_subscriber_notification.this	1–47	368216db890a	既存S3/SQS、prevent_destroy、DD HTTPS対象外
B1	FIXED_SOURCE	scripts/ci/draft_interface_binding.py	SECURITY_EDGES, _anchored, _sec_hash, _sec_shape, _sec_records	94–99、345–389、4662–4672、4965–4998	48786dbf77ed	Catalog Anchor、Scope、Digest、OFFLINE分類、E112/E113分離
C1	FIXED_SOURCE	infra/catalog/interfaces/contracts.json	interface_trusted_context_schema	4794–4956	5f3876099895	Evidence Class、Status、Expiry、Verifier、Scope
P1	FIXED_SOURCE	scripts/local-workflow/preflight.py	canonical, timestamp, _TF_HOST_ENV, git_identity	106–111、216–248、325–333	26575f77b29f	JSON Digest、UTC、許可環境、Commit/Tree
O1	FIXED_SOURCE	infra/catalog/ownership.json	writer_catalog	11–15、4422–4431、対象Path照合	6699e321f6fa	設計上のWriterのみ、GUARD-01、Client個別一致なし
G1	FIXED_SOURCE	AGENTS.md	Authority / stopping rule	3–43	f5fda22fc8c7	現行Owner指定Policy、個別権限、保護維持
R1	ROUND1_REUSED	scripts/local-workflow/run.py	Handoff import / call	63、539	c1a67780ab31	Vendor実Launcherの証明ではない
R2	ROUND1_REUSED	ops/lambdas/event_forwarder/forwarder.py	Helix runtime authority	651–662	74e3a6cd2c65	Lambdaの独立Authority境界
R3	ROUND1_REUSED	infra/services/dev/ca-central-1/external-services/technology-selection-input.tf	selection / blockers	44–76、116–119	e1ec0b85c735	Native経路・非重複保留
R4	ROUND1_REUSED	infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf	audit_service_reference_candidate	295–365	bf19830f64f3	広いTrail Prefixでは非重複を証明できない
Sourceの主なProducer→Consumer：
- H3のAuthenticated Observation→`_observe_vendor`→Subject→H1 Approval/claim。
- S1のServer応答→`read_state`→`plan_calls`→`reconcile`。Assignment Helperは別経路で未接続。
- A2の設定と詳細→`reconcile`→`resource`→`_exchange`→H3→H4。
- U1のCollector/Source→`reconcile`→H4の独立GET対象。
- T1の`NOT_READY`出力→将来の正式なDD設定供給契約。現時点では認証済みStage入力ではない。
- D1の設定→`subscriber_request`→`inspect_subscribers`→D2の個別Stage。
- D2の`create_notification`→Endpoint受付→未検証結果。Comparatorの実接続なし。
17. Unresolved Issues and Blockers
Blocker ID	Related Finding / Classification	確認済み根拠・原因	最小解除条件／責任主体	先行可能・影響
RC01-B01	E01/E02、EXTERNAL_CONTRACT_REQUIRED	H3/H4の受入口のみ。真正な発行・独立読取を証明できない	Host/Security Ownerが正式な発行・認証・失効・Reader実装を供給	S01–S04、N01。全Vendor実行保留
RC01-B02	E03/E04、EXTERNAL_CONTRACT_REQUIRED	H1/H3のLocal Lockは遠隔Writer排他・復元世代を証明しない	Store/Writer管理者の全変更経路排他・復元防止・隔離契約	Journal保持。実Mutation不可
RC01-B03	E05、EXTERNAL_CONTRACT_REQUIRED	S1/SQ1–7。公開Sourceの認可後total、Gate ID不足	Sonar管理者の実版API、Stable Identity、全件の独立管理Inventory	S02のみ先行
RC01-B04	E06、EXTERNAL_CONTRACT_REQUIRED	A1/A2/AD1–3。プロセスRateは全Client保証でない	Controller管理者の完全Inventory、実Client、共通Rate強制、実版Schema	S01/S05先行
RC01-B05	E07/E10、EXTERNAL_CONTRACT_REQUIRED	U1/U2/B1/R4。PollingとNativeは異なる契約	Sumo/AWS管理者の正式Dedicated JSON、秘密Endpoint、CSE、非重複・独立GET	既存補完操作の境界維持
RC01-B06	E08、EXTERNAL_CONTRACT_REQUIRED	D1/D2、AW、EB、CF1。Subscriber関連付けとCredential実使用が取得できない	AWS/DD/Custodianの同一世代の非秘密対応Receipt、Reader・Consumer実装	S03/S06–09/N01先行。通知未検証保持
RC01-B07	E09、EXTERNAL_CONTRACT_REQUIRED	R SA05、SP1、L1。既存SQSをNative全体に拡張できない	Splunk/AWS側の正式な二系統Subscriber・Provider・Index・ESの契約	既存Owner維持
RC01-U01	S02、UNVERIFIED / PARTIALLY_RESOLVED	商用2026.1.0.119033の存在は確認。公開Commit対応と対象API全体の最大Page Sizeを特定できない	対象版の公式対応表または承認済みServer内API原文。Sonar管理者	100固定の限定比較を先行。全版等価性主張禁止
RC01-U02	S05、UNVERIFIED / PARTIALLY_RESOLVED	AD2は完全PUT、異常イベント除去を明記。双方の空配列保持PUTを直接裏付けるSwagger原文未取得	Controller対象版の正式OpenAPIまたは承認済み同等Schema。Controller管理者	保存候補・拒否処理のみ先行。未知設定の削除禁止
ここでB01～B07は§11の外部契約明細を束ねた参照番号であり、§20では独立明細に再加算しない。

再調査が必要になる条件は、正式な商用Version対応資料、対象版Policy Schema、既存Authority/Reader実装参照、独立Credential使用証明の正式提供、新しい製品仕様の明示的改訂が生じた場合に限定する。
18. Self-Review and Verification Results
確認事項	結果
指定Instruction	全5,297行を取得・確認
Round 1候補	SA01-S01～S06、SA05-F20～F22の9件を対応付け
CR	CR03、CR12、CR16を処理
Owner方針	OD-R06/07/08適用。OD-R05は参照境界のみ
固定Commit	全変更候補を指定Commitで取得。主要BlobはRound 1と一致
管理正本・前回FINAL	v19.1、U05/U06、R03、D2、G/H、保持技術契約に照合
公式Version	公開Source、商用版、実Tenantを区別
Producer/Consumer/Caller	各候補で確認。未接続Helperを明記
共通Source	Vendor HostとRead-only Elastic、Helix、AWS Binder境界を分離
13操作	6＋4＋1＋2＝13。追加Mutationなし
Approval	非消費照合と単回消費を分離
Evidence	Raw／Canonical、Catalog期限、Approval期限、実観測を分離
Secret	取得Version、送信Binding、Connection移送、実使用を分離
Ownership	既存Writer・State・Resource・保護対象の変更なし
Activation	全既存Guardおよび非活性状態を維持
External / Environment / Runtime	個別分類
実行テスト	未実施。静的調査のみ
件数	§20の独立明細と一致
19. Errors and Deviations

Errors / Unavailable Sources
1. SonarSource公開Repositoryで`2026.1.0.119033`をrefとして指定した取得は404。
   No commit found for the ref 2026.1.0.119033
   商用配布の不存在ではない。公式Update Centerで配布Versionを確認済み。
2. 公開SonarSourceの変更履歴確認時、候補の`gradle/libs.versions.toml`は該当Commitで404。Version対応には公式Sonar Plugin APIの対応表とVersion固定のPaging Sourceを使用した。
3. Splunkの25.11.0 Policy APIに掲載されたpolicies_openapi.yml (https://docs.appdynamics.com/appd/24.x/files/25.1/en/376898747/376898746/1/1711018342000/policies_openapi.yml)は、参照先が取得不能だった。
   URL ... is not accessible via this tool.
   公式HTMLのUpdate a Policy、Property Details、Events、GET/PUT例は取得済み。リンク先PathのVersion表記だけで対象25.11.0への完全なSchema適合を認定していない。
4. 資料取得処理中の一部表示量上限とエラー応答の処理不整合は、必要箇所を個別取得して解消した。対象プロジェクトのコード・テストは実行していない。
Unverified Information
- 商用SonarQubeと公開Sourceの完全等価性。
- AppDynamicsの対象版における空配列PUTの全受理条件。
- 各実行Authority、Credential Provider、独立Reader、Lease、Journal復元耐性。
- DD Notificationの独立したSubscriber関連付け、実効IAM、実際のCredential使用。
- 実Tenant、SDK導入Version、実効Checkout権限。
Deviations from Instructions

なし。実装、ファイル生成、Repository変更、テスト、実Credential取得、実AWS/EKS/SaaS接続、追加委任、Activation、Governance変更なし。

20. Final Research Status

独立判定明細：
- ALREADY_SATISFIED：RC01-A01～A03。
- SOURCE_READY：RC01-S01～S09、RC01-N01。
- OWNER_DECISION_REQUIRED：なし。
- EXTERNAL_CONTRACT_REQUIRED：RC01-E01～E10。
- ENVIRONMENT_CHECK_REQUIRED：C01、C02、C03、C06。
- RUNTIME_EVIDENCE_REQUIRED：RC01-R01～R06。
- UNVERIFIED：RC01-U01、U02。
Classification	Count
ALREADY_SATISFIED	3
SOURCE_READY	10
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	10
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	2
Total	35
集計確認：3＋10＋0＋10＋4＋6＋2＝35。
項目	結果
Assigned Round 1 Candidates	9
Candidates Confirmed	1
Candidates Refined	8
Candidates Corrected	0
Candidates Still Blocked	局所Source契約0件。製品側の完全成立・外部取得条件は別明細
Newly Identified Source Candidates	1：RC01-N01
Existing Owner Decisions Applied	OD-R06、OD-R07、OD-R08。OD-R05は依存境界
New Owner Decisions Required	0
Remaining Public Research	現在取得可能な公開根拠で優先差分を調査済み。U01/U02は追加の正式資料供給時に限定
Remaining Fixed Source Research	指定9候補の対象範囲でなし
Remaining External Contracts	10
Remaining Environment Checks	4
Remaining Runtime Evidence	6
Remaining Unverified	2
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

指定9候補と関連CRの限定静的調査を終了し、局所実装契約、同時変更境界、既存Authority維持条件を具体化した。独立発行基盤、製品固有の正式Schema、実効Writer、環境固有の接続、Runtime Evidenceは未成立である。これらをSource比較HelperやOwnerの設計承認だけで代替していない。
RC06｜SA06｜Elastic Final Schema / KQL / Evidence v2 Technical Closure

1. Execution Information
- Order ID：B11B-POST3-RESEARCH-02
- Research Round：2
- Task ID：RC06
- Subagent ID：SA06
- Assigned Scope：X08／I07-A／B11B-V02。Elastic 7 Data Streams、Analyst Role、ILM、KQL、Rule Identity、Evidence v2、TrustedHandoffHost、Decoder接続境界。
- Related Round 1 Report：B11B-POST3-RESEARCH-01 T06／SA06 §1–17。SA01のHandoff、SA02のProvenance、SA03のSecurity Lake・KMS・Network依存箇所。
- Related CR IDs：CR13、CR14、CR16
- Related OD-R ID：OD-R09
- Repository：takayuki-ishida-engineer/aws-terraform-portfolio (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- Branch指定：claude/preimpl-option-c-20261211
- Fixed Commit：53b654884e472e1f8029566f771d23cb9a6ff5fb
- 調査日：2026-12-16 UTC
- Execution Status：READ_ONLY_TARGETED_RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES
- Accessed Sources：統合指示文v1.3全5297行、MASTER POLICY v19.1、Batch 11B-3 FINAL v1.0、dots調査結果(1).md、固定Git Tree・対象Source、Elastic、HashiCorp、Python、Apache Arrow、PyPI、PyPA公式資料。
- Unavailable Sources：対象WheelのPyPI Integrity API個別応答。実Stack、実Artifact、実環境Evidence、独立Authority、既存Worker Hostの適格性資料は未取得。実取得は禁止対象。
2. Executive Summary

今回の主要結果は以下のとおり。
1. SA06-B01〜B06の6件について、局所Source契約を具体化した。B06の対象はv2 Dispatch、比較、拒否条件であり、真正なReader供給や全Installed Asset Schemaの成立を含まない。
2. CR13は、既存Inputを使った3 Ruleの単一Canonical KQL生成規則、HCL表現、Python表現、Digest Preimageを確定した。
3. CR14は、OD-R09の方針をI07-F19に適用できる。実Reference環境の観測原文をLIVE、独立評価済みの期待BaselineをOFFLINEとする。ただし固定Catalogの`security-lake-ref`は明示的にOFFLINE限定である。E113へのLIVE混入は禁止する。
4. CR16は、Binderの共通Signatureを変えずElastic専用のKeyword-only引数を追加する方式で分離できる。HandoffではClaimを伴う既存Mutation経路と異なるRead-only Sessionが必要である。
5. Round 1のB06にある`None`既定値案は修正する。既存の`_MISSING`を使用し、引数省略と明示nullを区別する。
6. Row Groupの境界は、既存LakeObjectV2の全体件数だけでなく、F3の`group_rows`をObject単位で独立に結合する。row_indexはGroup内の0起点とする。
7. 新規重要Evidenceとして、Apache Arrow公式GitHub Releaseに、対象Wheelそのものの`.whl.asc`と`.whl.sha512`の公開登録を確認した。PyPI Trusted Publishingなしと矛盾しない。署名の検証結果、署名者の真正性、対象WheelのSBOM、Native Library実体は引き続き未確認。
8. Evidence v2のC.3に列挙済みのField集合は確定できる。一方、C.3に存在しないRaw AssetのVersion別Schema、Population Authority、物理Schema Fingerprint、元Row Digest、Reader認証Receiptは公開情報だけでは確定しない。推測によるField追加やPositive Proofは認めない。
3. Round 1 Candidate Closure Register
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA06-B01	RC06-S01	SOURCE_READY	SOURCE_READY	REFINED	F01,S01–S05,T01	C01,C02,R01
SA06-B02	RC06-S02	SOURCE_READY	SOURCE_READY	REFINED	F01,S03–S05,P02	R02,R03
SA06-B03	RC06-S03	SOURCE_READY	SOURCE_READY	REFINED	F01,S03,P01,P04	X02,X05,R03
SA06-B04	RC06-S04	SOURCE_READY	SOURCE_READY	REFINED	F01,S05,S06,E04,E11,T01,T02	X03,X04,R02
SA06-B05	RC06-S05	SOURCE_READY	SOURCE_READY	REFINED	S04,P02,P03,P05	X02,R03
SA06-B06	RC06-S06	SOURCE_READY	SOURCE_READY	CORRECTED	F01,S06–S09	X01–X06,C03–C06,R01–R05
SOURCE_READYは上記各行の局所変更範囲に限定する。外部供給契約を含むI07-A全体の判定ではない。

4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR13	KQL生成規則と最終文字列の不足	C.1・既存Root・Binder・Kibana KQL・Terraform UTF-8	§7.4の固定部品と連結順を共通仕様化	RESOLVED	F01,S05,S06,E11,T01,T02	実Mapping・Recipient意味は別証明
CR14	Reference Baseline Class不明	§0.1/C.5、OD-R09、MASTER POLICY、Catalog実体	Reference原文LIVE、期待評価OFFLINE、Package SOURCE、Target LIVE。E113 OFFLINE維持	RESOLVED	M01,F01,O01,S09	独立した取得・承認・有効性が必要
CR16	Binder／Handoff共有変更競合	現行Signature、Caller、Session、Reserved References	Elastic専用Entry・引数・比較Helperのみ。共通処理変更は要求しない	PARTIALLY_RESOLVED	S06,S07,S09	認証済みRead-only Provider接続はX01
5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R09	公式Package SOURCE、Reference観測LIVE、独立期待Baseline OFFLINE、Target観測LIVE	I07-F19と整合。E113とは別Subject	環境、Principal、取得、評価、承認を分離。合成データ不可	X01,X02,X04,C06,R01,R05	NONE
MASTER POLICY v19.1ではSource完成、Offline検証、実環境実証、Production Qualificationを区別している。実Reference環境の真正な観測を「Target以外なので合成」とする規定、またはLIVEをTarget Deploymentだけに限定する規定は確認されなかった。

一方、固定Sourceには個別の制約がある。
- interface_trusted_context_schema.evidence_catalogはSOURCE、OFFLINE、EMULATOR、LIVEの4 Classを列挙する。
- requirements.security-lake-ref.allowed_evidence_classesは`["OFFLINE"]`。
- 同`live_class_rule`はLIVE不受理を明記する。
- _security_edgeもE113 Envelopeの`evidence_class == "OFFLINE"`を要求する。
従って、OD-R09を適用する場所は新しいElastic Detection専用v2比較であり、既存E113のClass変更ではない。独立Subjectでの分類と実データ取得許可も別である。
6. Detailed Technical Findings

全Finding共通：Related X Contract=X08、Related Work Unit=I07-A、Related Historical Finding=B11B-V02、Fixed Commitは§1記載。

RC06-S01｜SA06-B01｜有限MapとScope

現行Fleetは単一Input amazon_security_lake.eventのみを構成する。これは保持対象である。公式Package 2.10.1のRouting先6件は追加Inputではない。

現行Root・Stack・Binderでは、入口の単一Stream名がStorage、Role、Rule、Mappingすべての意味を兼ねている。原因は単数Outputの用途混在である。

さらに、ScopeのProject Validationに差がある。
- FleetおよびBinder：1〜10文字の既存Catalog制約、aws|amazon|cognito禁止。
- RootおよびStack：既存正規表現上2〜16文字。
- Handoff：別途Placeholder拒否。
外部Security選択時の実際の許容範囲はこれらの積集合である。既存Validationを緩和せず、Binderでも実際のRootとFleetの両方で成立する値だけを受け入れる。旧単数Outputと新Mapを同時に検証する。

判定：SOURCE_READY。Evidence：S01,S02,S03,S05,S06,S07,T01。

RC06-S02｜SA06-B02｜RoleとRule Index

現行`security_analyst[0]`と`this[each.key]`はともに`[local.security_target_stream_name]`を使用する。Roleの7件とRule別3/2/2を別々の期待集合にする必要がある。

既存`read`、view_index_metadata以外のPrivilegeは不要。Logs Analystの`monitor`をSecurity Analystへコピーしてはならない。

判定：SOURCE_READY。Evidence：S03,S04,S05,P02,F01。

RC06-S03｜SA06-B03｜ILMの管理範囲

Provider v0.17.0の`getComponentTemplateName/GetResourceID`は`index_template + "@custom"を生成する。mergeILMSetting`はNested Mapの`index.lifecycle.name`のみを設定する意図だが、indexまたは`lifecycle`がMapでない場合は新Mapで置換する。

またProviderのWriteはComponent Templateを読み、設定をMerge後、Component Template自体をPUTする。既存ILMは警告付きで上書きされ得る。ComponentTemplateモデルの保持対象は任意のUnknown Field全体ではない。

従って、「ProviderがMergeする」だけでは他設定保持を保証できない。対象Versionの原文、Provider往復で保持可能な構造、他Writer不在、設定の既存所有権を事前条件とする。Flat/Nested混在や未知の保持不能項目は拒否する。

判定：ILM宣言SOURCE_READY。実Component管理可否はX02/X05/R03。Evidence：P01,P04,S03,F01。

RC06-S04｜SA06-B04｜KQLとRecipient

現行Rootの共通部は`data_stream.dataset:"amazon_security_lake.event"`に固定され、Primaryが一致する場合にFallbackの競合を除外できない。

C.1の3段Recipient条件へ変更し、ClassとDatasetの直積による誤許容を防止する。Kibana v8.19.0参考Sourceでは、KQLの単独Wildcardを存在判定として扱い、引用値はField情報によりtermまたはmatch_phrase等へ変換する。Elasticsearch v8.19.0のKeyedFlattenedFieldTypeは個別KeyのexistsQueryを実装する。

ただしKQLの成立は、対象Valueの単一性、元CloudTrail Recipientの意味、実IndexでのCase/Analyzer/Mappingの成立を証明しない。

判定：文字列契約SOURCE_READY。意味と実証はX03/X04/R02。Evidence：E02–E04,E11,A01,A02,S05,S06。

RC06-S05｜SA06-B05｜Resource Identity

現行`security_rule_candidates.rule_id = r.id`はTerraform Composite IDをRule IDという名前で公開している。

Provider v0.17.0の`readDetectionRule`はResource UUIDを解析してKibana APIを呼び、Terraform IDをSpaceとResource IDで再構成する。updateCommonRuleFieldsFromAPIは`RuleID`を別Fieldに設定する。

rule_idの明示設定変更やSpace変更にはReplacement条件がある。既存Ruleの再作成を前提とする識別子統一は不可。

判定：SOURCE_READY。Evidence：S04,P02,P03,P05。

RC06-S06｜SA06-B06｜v2 Dispatchと拒否

前回B06の`None`既定値では、明示nullと引数省略を区別できない。固定Binderには既に`_MISSING = object()`が存在する。これを使用する。

既存`_elastic_sample_join`は定義のみであり、bind_elastic_detectionから到達しない。現行は`_elastic_mapping`と`_elastic_rules`のv1専用経路である。

現行Helperには以下の不足がある。
- row_indexをObject全体の`row_count`と比較しており、Group内範囲を保証しない。
- Category UIDのClass別固定値を強制しない。
- Position IdentityにVersionまたは承認済みMutable Acquisition Identityがない。
- 256件以下のHit Inventoryを全Object Coverageとして扱えない。
- Primary/Fallbackの欠落と明示null、原文配列の情報が正規化後に失われ得る。
- 項目別の型・時刻・Authority検査が別途必要。
- v1の重複Digest一律拒否をv2にも適用すると、真正なReferenceとTargetで同一内容のAssetを比較できない。
既存の`_anchored`はCatalogとContextの内容整合を確認する。自己Digestだけでは認証済み発行元、失効状態、Rollback防止、Reader独立性を証明しない。

判定：局所Dispatch・拒否・Join補強SOURCE_READY。接続と完全なPositive ProofはEXTERNAL_CONTRACT_REQUIRED。Evidence：S06,S07,S09,F01。

RC06-A01｜SA06-D01｜Class分類

前回OWNER_DECISION_REQUIREDだった判断はOD-R09により解消した。既存4 ClassとEvidence Contextの列挙は変更不要。E113個別制約との両立方法は§5のとおり。

判定：ALREADY_SATISFIED。Delta：RESOLVED。対象は既存Class定義・承認方針の整合性のみ。比較処理の追加はS06。

RC06-U01｜SA06-U01｜対象Wheel個別署名

Previous Conclusion：対象Wheel固有の公開署名・SBOMを確認できなかった。

New Evidence：Apache Arrow公式GitHub Release apache-arrow-26.0.1、Release ID 432454852の公開Asset一覧238件に以下の3件を確認した。
Asset	ID	公開Length	公開状態
pyarrow-26.0.1-cp312-cp312-manylinux_2_28_x86_64.whl	704940409	55,043,763	uploaded
同`.whl.asc`	704940421	833	uploaded
同`.whl.sha512`	704940419	183	uploaded
Wheel公開SHA-256：

c718bf97a92a6dea97fd1062c3b9f9e2e83cb9cc926e752289fa4ffff41738f9

PyPI公開SHA-256と一致する。

Releaseの公式Source dev/release/05-binary-upload.sh L78–114は、対象のPython Wheel群についてGPG detached signatureとSHA-512を生成しGitHub Releaseへ登録する。post-09-python.sh L39–51はReleaseからWheel本体を選択しTwineでPyPIへ送る。

Updated Conclusion：
- 個別署名Assetの公開登録：確認済み。
- PyPI Trusted Publishing：対象ファイルの公開表示はNo。
- 公開署名とPyPI Trusted Publishingは別制度であり、この2事実は矛盾しない。
- 実署名の暗号学的検証、鍵の信頼根、失効、対象Wheel実測、Build Provenanceは未確認。
- Releaseの公開Asset一覧には対象Wheel固有のSBOM/SPDX/CycloneDX名の独立Assetを確認できなかった。
- PyPAの`.dist-info/sboms/`は任意の格納場所であり、対象Wheel内の存在・完全性は実Artifactなしでは判定不能。
- 対象WheelのSBOM公開状態はUNVERIFIEDを維持する。署名Assetを確認したことだけでNOT_QUALIFIEDを解除しない。
Impacted Source：既存BinderのQualification受入境界、既存HostのDecoder供給境界。Impacted Dependencies：X06,C04,C05,RC02。Owner Approval Impact：なし。Evidence：D01,D06,D07,D08。
7. Confirmed Source Implementation Contracts

7.1 Atomic Change Group AC-06-TF

対象Pathを以下で表す。完全なBlobは§16。
- P1：infra/modules/elastic_security_lake_fleet/outputs.tf
- P2：infra/modules/elastic_stack_config/variables.tf
- P3：infra/modules/elastic_stack_config/main.tf
- P4：infra/modules/elastic_stack_config/outputs.tf
- P5：infra/services/dev/ca-central-1/external-services/main.tf
- P6：scripts/ci/draft_interface_binding.py
- P7：scripts/local-workflow/handoff.py
P1–P6をProducer、Consumer、比較の整合単位とする。P7はAC-06-HOSTに属する。既存Fleet main.tfと`variables.tf`、Root選択契約、ECK Resolver、Catalogは参照のみ。

7.2 RC06-S01｜有限MapとPropagation

記号：
- B = "${var.project}-${local.environment}"（Root）
- N = replace(B, "-", "_")
- D(k) = "amazon_security_lake." + k
- T(k) = "logs-" + D(k)
- L(k) = T(k) + "-" + N
+は仕様上の文字列結合を指す。TerraformではInterpolation/joinを使う。
Key	Dataset	Routing	Rule
event	amazon_security_lake.event	入口・非Reroute	全3件
application_activity	amazon_security_lake.application_activity	category_uid=6	全3件
iam	amazon_security_lake.iam	category_uid=3	root_usage
system_activity	amazon_security_lake.system_activity	category_uid=1	なし
findings	amazon_security_lake.findings	category_uid=2	なし
network_activity	amazon_security_lake.network_activity	category_uid=4	なし
discovery	amazon_security_lake.discovery	category_uid=5	なし
P1追加Output：security_streams
tomap({
  for k in [
    "event", "application_activity", "iam", "system_activity",
    "findings", "network_activity", "discovery"
  ] : k => {
    data_stream_name    = "logs-amazon_security_lake.${k}-${local.namespace}"
    index_template_name = "logs-amazon_security_lake.${k}"
  }
})
depends_onは既存単数Outputと同じ`elasticstack_fleet_integration.security_lake`、elasticstack_fleet_integration_policy.security_lake。Keyは既知の定数7件であり、作成後のIDをKeyにしない。

P2追加Input：security_external_streams。
type = map(object({
  data_stream_name    = string
  index_template_name = string
}))
default  = null
nullable = true
P5 module.elasticで、既存単数引数を保持したうえで追加：
security_external_streams = local.selection_functions.siem_elastic ? module.elastic_security_lake_fleet[each.key].security_streams : null
前提は既存`for_each`、Scope、Selectionの一致と`var.elastic.security_lake != null`。M2aの`var.elastic == null`制約は変更しない。

P3入力逐次確認：
1. 非選択時は旧単数と新Mapの双方null。片側のみ非nullは禁止。
2. 両方非nullなら`var.security_detections`はtrue、対象環境dev、承認された外部Security選択、既存Scope一致。
3. Key集合は7件完全一致。欠落、余分、未知、空Map、null要素は禁止。
4. 各値の正確な型と`T(k)`、L(k)との完全一致、名前長、Namespace、重複なし。
5. security_external_stream == security_external_streams["event"]。
6. local.log_stream_names、var.ilm_attachment_template_names、Managed Logs Template、local.ai_index_nameとの衝突なし。
7. 明示的なデータセット外、Wildcard、default、別Namespace、別環境は禁止。
8. 無効な選択をnullへ救済してInternal Managed Modeに降格させない。
Terraformの`map(object(...))`変換では余分な属性が破棄され得る。従って、新Mapは固定ProducerのObject Literalだけから構成し、外部自由入力を追加しない。生のEvidenceを受けるBinderでは型変換前にObject Field集合を検証する。Terraformの型制約だけで未知Field拒否を証明しない。
段階	Existing Symbol	変更契約
Fleet	local.namespace,data_stream_name,index_template_name	旧値を維持し`security_streams`追加
Root	module.elastic_security_lake_fleet[each.key]	既存candidate単位で一度だけ取得
Root→Stack	security_external_stream	旧単数維持、新`security_external_streams`を同時伝達
Stack	local.security_target_stream_name	旧単数はeventまたはInternalの意味を維持
Stack→Root	security_data_stream_name,security_rule_candidates	旧Output維持、新`security_streams`,security_rule_indices,security_rule_candidates_v2追加
Root Output	external_services_candidate.elastic	旧値維持、新3項目を子Moduleから取得
Binder	_elastic_input, _lake_comparison	E113 v1は不変。別v2比較で7件再生成
ECK	resolve_elastic.security_data_stream相当の既存入口	単一Ingestion用途を変更しない
新Outputの非選択時はMapなしを`null`（security_streams）、Rule集合なしを空Map（security_rule_indices,security_rule_candidates_v2）として区別する。RootでElastic自体未選択の場合、既存どおり`elastic`要素を新設しない。

受入条件：1 Input、7 Stream、旧単数event維持、M2a不変、追加権限なし、Root/Module/Binderの同一集合。AWSの実Root値は作成しない。

7.3 RC06-S02／S03｜Role・Rule・ILM
対象	正確な対象Key	型・順序	維持事項
elasticstack_elasticsearch_security_role.security_analyst[0]	全7件	完全名昇順、集合一致	read,view_index_metadata
"this[""root_usage""]"	event,iam,application_activity	list(string)、記載順	high、73
"this[""trail_tamper""]"	event,application_activity	list(string)、記載順	critical、99
"this[""kms_deletion""]"	event,application_activity	list(string)、記載順	high、73
全要素を`L(k)`に置換する。検出RuleではIndex順序も比較する。Roleでは重複を拒否して集合一致を確認する。

P3の`local.detections`と`for_each`のKeyは維持。外部Security選択時だけRule Keyが表の3件に完全一致すること。内部Managed Securityは既存単一IndexとCaller定義を維持する。検出非選択では既存のRole/Rule不生成。

enabled = var.security_external_stream == nullを保持する。外部選択時のfalseは明示的な比較対象。内部の従来値を無断変更しない。

ILM：
- 既存`elasticstack_elasticsearch_index_template_ilm_attachment.security_external[0]`を残す。
- 新規候補`elasticstack_elasticsearch_index_template_ilm_attachment.security_external_routed`の`for_each`は外部Security選択時のみ、以下の定数Key集合。
toset([
  "application_activity", "discovery", "findings",
  "iam", "network_activity", "system_activity"
])
- 非選択時は`toset([])`。eventを含めない。
- index_template = var.security_external_streams[each.key].index_template_name
- lifecycle_name = elasticstack_elasticsearch_index_lifecycle.security[0].name
- index_templateにNamespaceや`@custom`を重ねて渡さない。
- 新Attachmentの依存は既存Fleet OutputのIntegration/Policy依存と既存Security Lifecycleへの参照で成立させる。for_eachの集合を実Resource生成後にしか得られない値から作らない。
- RoleとRuleの既存Managed Stream依存を維持し、外部選択時の参照は生成された7 Streamの宣言値と対応させる。Attachment完了をIngestion成功としない。
- Security LifecycleのNameは`${local.base}-security`。security_retention_daysは既存Root Input、正の整数。既存Default 365を実観測値としない。
- 各対象`T(k)`が正しい`T(k)@custom`をComposeし、他環境・他Namespace・Logs・AI・外部Writer・他Policyと競合しないこと。対象テンプレート名自体にはNamespaceがないため、Clusterの環境分離を必須とする。
- 同一名への2つのAttachment、既存Componentの無断Adopt、競合Lifecycleの上書き、削除・Replacement、無断Importは禁止。
- 前後の完全なComponentを比較し、許容差分はNested template.settings.index.lifecycle.nameのみ。既存Alias、Mappings、Metadata、Version、Lifecycle等の変化は拒否する。
- Providerで往復保持不能なField、既存`index`/`lifecycle`の非Object、Flat/Nested衝突、所有不明、ReferenceのShadowingがある場合は宣言を根拠に実適用しない。
- Backing Indexの`_ilm/explain`、実Settings、Managed状態、Policy、Retention、Error状態はR03。Template更新だけで既存Backing Indexへの適用を認定しない。
既存State Addressは不変。新規6件のAddress追加候補のみ。実Plan/State/Replacementは未確認であり、既存Address移行を前提としない。
7.4 RC06-S04｜3 RuleのCanonical KQL
A. 入力の定義
変数	Terraform取得元	Python取得元	型・制約
N	local.security_lake_namespace	"(expected_scope[""project""] + ""-dev"").replace(""-"", ""_"")"	ASCII、既存Project Validation合格
R	local.region	"expected_scope[""region""]"	string、ca-central-1
A	var.aws_account_id	"expected_scope[""account_id""]"	string、ASCII数字12桁、Placeholder不可
B	"""${var.project}-${local.environment}"""	"expected_scope[""project""] + ""-dev"""	既存Name/Description専用
local.environmentは`dev`、Partitionは`aws`。Accountは数値化しない。var.aws_account_idの既存Defaultは実Accountではない。実値なしで証明済みDigestを作らない。
B. 正確な生成規則
次のC、I、P、U、T、Kはそれぞれ1行。C中の`{N}`、{A}、{R}だけを上記検証済みの値に展開する。中括弧自体は最終文字列に残さない。

C：
data_stream.namespace:"{N}" and ocsf.metadata.product.name:"CloudTrail" and ocsf.metadata.product.vendor_name:"AWS" and ocsf.metadata.product.feature.name:"Management" and not event.kind:"pipeline_error" and cloud.region:"{R}" and (cloud.account.id:"{A}" or ocsf.unmapped.recipientAccountId:"{A}") and (not cloud.account.id:* or cloud.account.id:"{A}") and (not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:"{A}")
I：
(ocsf.class_uid:("3001" or "3002") and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.iam"))
P：
(ocsf.class_uid:"6003" and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.application_activity"))
U：
ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"
T：
ocsf.api.service.name:"cloudtrail.amazonaws.com" and ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")
K：
ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"
連結規則：
root_usage   = C + " and (" + I + " or " + P + ") and " + U
trail_tamper = C + " and " + P + " and " + T
kms_deletion = C + " and " + P + " and " + K
+は上記仕様の文字列連結。I、P自身の外側括弧を残す。RootだけはさらにI/PのOR全体を括弧で囲む。共通Cに単一Dataset条件を残さない。
C. Terraform HCL表現
以下はP5の既存KQL生成部分に対応する式の契約であり、独立ファイルや実装済みPatchではない。
security_lake_kql = join(" and ", [
  "data_stream.namespace:\"${local.security_lake_namespace}\"",
  "ocsf.metadata.product.name:\"CloudTrail\"",
  "ocsf.metadata.product.vendor_name:\"AWS\"",
  "ocsf.metadata.product.feature.name:\"Management\"",
  "not event.kind:\"pipeline_error\"",
  "cloud.region:\"${local.region}\"",
  "(cloud.account.id:\"${var.aws_account_id}\" or ocsf.unmapped.recipientAccountId:\"${var.aws_account_id}\")",
  "(not cloud.account.id:* or cloud.account.id:\"${var.aws_account_id}\")",
  "(not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:\"${var.aws_account_id}\")",
])

security_lake_iam_clause = "(ocsf.class_uid:(\"3001\" or \"3002\") and data_stream.dataset:(\"amazon_security_lake.event\" or \"amazon_security_lake.iam\"))"

security_lake_api_clause = "(ocsf.class_uid:\"6003\" and data_stream.dataset:(\"amazon_security_lake.event\" or \"amazon_security_lake.application_activity\"))"
各既存Ruleの`query`：
root_usage = "${local.security_lake_kql} and (${local.security_lake_iam_clause} or ${local.security_lake_api_clause}) and ocsf.actor.user.type:\"Root\" and ocsf.api.operation:* and not ocsf.api.operation:\"ConsoleLogin\""

trail_tamper = "${local.security_lake_kql} and ${local.security_lake_api_clause} and ocsf.api.service.name:\"cloudtrail.amazonaws.com\" and ocsf.api.operation:(\"StopLogging\" or \"DeleteTrail\" or \"UpdateTrail\")"

kms_deletion = "${local.security_lake_kql} and ${local.security_lake_api_clause} and ocsf.api.service.name:\"kms.amazonaws.com\" and ocsf.api.operation:\"ScheduleKeyDeletion\""
上の3キーは既存`security_rules`各Objectの`query`式との対応表示であり、新しい外部Query入力Mapではない。
D. Python Binder表現
P6のv2専用比較式。既存v1 _elastic_rulesは歴史的Callerのため維持する。
N = (expected_scope["project"] + "-dev").replace("-", "_")
A = expected_scope["account_id"]
R = expected_scope["region"]

C = " and ".join([
    f'data_stream.namespace:"{N}"',
    'ocsf.metadata.product.name:"CloudTrail"',
    'ocsf.metadata.product.vendor_name:"AWS"',
    'ocsf.metadata.product.feature.name:"Management"',
    'not event.kind:"pipeline_error"',
    f'cloud.region:"{R}"',
    f'(cloud.account.id:"{A}" or ocsf.unmapped.recipientAccountId:"{A}")',
    f'(not cloud.account.id:* or cloud.account.id:"{A}")',
    f'(not ocsf.unmapped.recipientAccountId:* or ocsf.unmapped.recipientAccountId:"{A}")',
])
I = '(ocsf.class_uid:("3001" or "3002") and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.iam"))'
P = '(ocsf.class_uid:"6003" and data_stream.dataset:("amazon_security_lake.event" or "amazon_security_lake.application_activity"))'
U = 'ocsf.actor.user.type:"Root" and ocsf.api.operation:* and not ocsf.api.operation:"ConsoleLogin"'
T = 'ocsf.api.service.name:"cloudtrail.amazonaws.com" and ocsf.api.operation:("StopLogging" or "DeleteTrail" or "UpdateTrail")'
K = 'ocsf.api.service.name:"kms.amazonaws.com" and ocsf.api.operation:"ScheduleKeyDeletion"'

queries = {
    "root_usage": C + " and (" + I + " or " + P + ") and " + U,
    "trail_tamper": C + " and " + P + " and " + T,
    "kms_deletion": C + " and " + P + " and " + K,
}
E. Canonical UTF-8・Digest Preimage
- Rule名と順序の対応はB〜Dを固定する。
- Boolean Operatorは小文字。値のLetter Caseは上記Literalどおり。
- 区切り空白はASCII U+0020のみ。and、orの前後は1個、notの後は1個。
- :の前後に空白なし。QuoteはASCII U+0022。
- HCLの`"は生成後の"`。Pythonの単一引用符はSource上の区切りだけで、生成後に含めない。
- 最終KQLにBackslash、BOM、Leading/Trailing Space、TAB、CR、LF、NULを含めない。
- Heredoc、trimspaceによる補修、JSON文字列化したQueryのHash、空白正規化後Hash、小文字変換は禁止。
- Terraform：sha256(r.query)。
- Python：hashlib.sha256(queries[key].encode("utf-8")).hexdigest()。
- Preimageは最終Query文字列そのもののUTF-8バイト列。Quoteを含むが、JSON外側Quote、Escaping、終端改行を含まない。
- AC-06-TFでは入力値がASCII限定であるため、HCLとPythonのUnicode表現差を介さず同じUTF-8列になる。静的導出であり、実行比較はしていない。
- 期待KQL、Terraform宣言、Kibana原文Queryを独立比較し、その後にDigestを照合する。Terraform自己生成Hashだけを実Rule Evidenceにしない。
F. Recipient Acceptance Matrix
Aは承認済みRecipient Account。P/FはPrimary/Fallback。
状態	KQL期待	Evidence判定
P=A、Fなし	一致	元Recipient、Scalar、Primary意味が独立証明済みの場合のみ
Pなし、F=A	一致	Fallback保持・検索可能性・元Recipientを独立証明した場合のみ
P=A、F=A	一致	両方が独立に同じScalarであること
P=A、F≠A	不一致	拒否
P≠A、F=A	不一致	拒否
P/FともA以外	不一致	拒否
P/Fとも欠落	不一致	拒否
配列、同値の重複配列	一致し得る	常に拒否
明示nullによる代替	索引では欠落と同等になり得る	常に拒否
不正なAccount、型違い	保証不可	拒否
Actor Account≠Recipient	Recipient一致なら対象になり得る	原Actorと原Recipientを別々に照合
Mapping不明	判定不能	拒否
Recipient意味未証明	一致し得る	拒否
Fallback未観測の場合、既存の全PopulationにおけるPrimary完全性の独立証明が必要。Fallbackが利用可能との実証にはしない。CloudTrail sharedEventID、Actor ARN、Bucket Owner、Subscriber AccountをRecipientの代替にしない。
G. 既存Metadata
- Rule Name：AWS root user activity (B)、CloudTrail logging stopped or deleted (B)、KMS key scheduled for deletion (B)。
- Description：Security Lake OCSF CloudTrail detection for B (Terraform managed).
- Author：["<project> platform team"]
- Tags：sorted(set([project,"dev","cloudtrail","security-lake","ocsf"]))
- type=query、language=kuery、from=now-15m、to=now、interval=5m、max_signals=100。
- Severity/Riskは§7.3。
- 外部Securityは`enabled=false`。実Alert上限、License、実行権限は別途確認。
7.5 RC06-S05｜Identityとv2 Output

P4/P5で新`security_rule_candidates_v2`を追加する。Map Keyは既存3 Ruleの`for_each` Key。各値の正確なFieldは以下。
Field	Type	取得元
terraform_resource_id	string	r.id
rule_id	string	r.rule_id
space_id	string	r.space_id
enabled	bool	r.enabled
query_sha256	string	sha256(r.query)
index	list(string)	r.index
revision	number、非負整数	r.revision
選択済みの場合、上記各FieldはEvidence成立時に非null・既知でなければならない。生成前のTerraform Unknownを架空の文字列で埋めない。
Identity	比較規則
Terraform for_each Key	root_usage,trail_tamper,kms_deletion
Terraform Address	"既存`elasticstack_kibana_security_detection_rule.this[""<key>""]`"
Terraform Resource ID	Provider v0.17.0のComposite ID
Kibana Object ID	GET読取の`id`。UUID。kibana_resource_idに対応
Kibana rule_id	APIの`rule_id`、Providerの`r.rule_id`と一致
Space	既存省略時のDefault Spaceを保持し、実Spaceと照合
Rule Name	§7.4G。Identityの代用禁止
Index Template	T(k)
Installed Asset	実Package Asset Inventoryのtype/id
Package Version	2.10.1。Installed Asset IDとは別
独立Readbackに対し`terraform_resource_id == space_id + "/" + kibana_resource_id`を比較する。Provider一般のComposite Parserは旧形式の空Space等を扱うが、本件のDefault Spaceを空文字に勝手に正規化しない。対象Provider実値と承認されたSpaceの不一致は保留する。

GET /api/detection_engine/rules?id=<object_uuid>の原文、対象Space、Rule Owner、Revision、rule_id、Query、Index、全有効設定を照合する。別識別子照会を使う場合も同一Objectを要求する。404や不完全Visibilityから再作成許可を導出しない。

既存`security_rule_ids`、security_rule_candidatesは歴史的互換性のため値の意味を変更しない。旧`rule_id`を正式なKibana Rule ID証明に使わない。新`rule_id`や`space_id`をResource定義へ強制追加しない。

7.6 RC06-S06｜Evidence v2共通型と上限

以下はC.3、C.4、C.5、F1–F5および固定Sourceから確定した比較契約である。C.3に名前だけあり型・供給経路の未確定な部分は明示する。

型記法：
- S：厳密なString。識別子は非空、目的別形式・既存Scope制約に適合。
- A：ASCII [0-9]{12}のString。
- H：小文字`[0-9a-f]{64}`、既存`_sec_hash`相当のPlaceholder拒否。
- G：小文字`[0-9a-f]{40}`。
- T：UTC秒精度`YYYY-MM-DDTHH:MM:SSZ`。形式だけでなく実暦と時系列を確認。
- I：厳密な整数。Boolean、Floatは不可。
- B：厳密なBoolean。
- J：Versionと対象APIを固定した完全なJSON Document。未確定の任意Objectを受理する型ではない。
- Bytes：原文bytes。UTF-8 JSONは厳格Decode。
- []：順序付き配列。順序比較が必要な場合は再整列しない。
- ?：Field自体は必須だが、契約上nullが可能。
- Scope={project:S,environment:"dev",partition:"aws",account_id:A,region:"ca-central-1"}。
- 全Recordは指定Field集合完全一致。明記されたOptional以外の欠落・未知Field・重複Key、null、型違い、Version混在、非有限数、不正UTF-8、矛盾を拒否。
既存`digest(value)`は`json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False)`のUTF-8に対するSHA-256。通常のC.3型付きRecordにはこのCanonical Digestを使用する。
- Raw Digest：受領した原文bytesのSHA-256。
- Canonical Digest：型とFieldを検査したDocumentのCanonical UTF-8のSHA-256。
- record_id：自身の`record_id`だけを除いた該当RecordのCanonical Digest。
- sample_id：自身の`sample_id`だけを除いたMappingSampleのCanonical Digest。
- object_sha256：実S3 Object全体のbytes。ETagやRecord Digestと異なる。
- original_event_sha256：独立Readerが特定した原CloudTrail Eventの正確な原文Preimage。任意の再整形を原文と呼ばない。
- source_record_sha256：Lake、Indexed各原Recordの独立した正式Preimage。ProjectionのDigestを代入しない。
- parquet_schema_sha256：承認済みPhysical Schema EncodingのDigest。str(schema)等の未承認表現を採用しない。
上限：
対象	条件
Evidence Document	1〜4,000,000 bytes
Bundle全体	64,000,000 bytes以下。v2追加入力を含む
Evidence Reference	1〜128。Approval Reference別
MappingSample	1〜256
対象Hit Inventory各種	1〜256、既存Helperの範囲
Asset専用Parser候補	深度64以下、250,000 nodes以下、各Container 16,384以下、各String UTF-8 262,144 bytes以下、数値Token 128文字以下
Context	4,000,000 bytes以下
S3 Object	1〜67,108,864 bytes。Evidenceの4 MBとは別
Decoder Output	1〜4,000,000 bytes、深度8以下
_bundle_limitはBytes/String/Containerに固有制限を持つ。_sec_limitsはURLを含む一般のElastic Asset向けではない。いずれも共通上限を拡張・緩和しない。原文AssetはBytesとして別管理し、その内部だけ専用Parserで厳格比較する。上限を超えた場合は結果全体を拒否し、切り詰めない。

7.7 Evidence v2 Document Schema Register
7.7.1 共通ManifestとDocument
C.3の確定Field集合：
ElasticEvidenceBatchManifestV2 {
  schema_version:2
  kind:S
  lane:S
  scope:Scope
  acquisition_id:S
  acquisition_environment_id:S
  reader_principal_id:S
  observed_at:T
  records:ElasticEvidenceRecordV2[]
}

ElasticEvidenceRecordV2 {
  record_id:H
  record_kind:S
  asset_id:S
  raw_sha256:H
  canonical_sha256:H
  raw_byte_length:I
}
9 Laneの正確な名称：
expected_asset
observed_asset
cloudtrail
lake_object
lake_record
indexed_record
reader_authority
coverage_review
detection_rule
正の比較では全9 Lane必須。1 Laneごとに独立Manifestを1件要求し、Subjectの対応する`*_manifest_sha256`に結合する。空Manifest・未知Lane・重複Lane・未使用Record・欠落Documentは禁止。

evidence_manifestsはLaneをKeyとして各Manifest原文を保持し、evidence_documentsは対応するLaneとRecordの参照によって原文を一意に引ける厳密な集合とする。Digestだけの提出は不可。256の共通Container上限を超える形式を暗黙に許容しない。外部Producerとの実転送形式・Kind Literal・取得別分割はX01/X02/X04で正式固定するまでPositive Binding対象外。

C.3はManifestの`kind`、各`record_kind`の全列挙、asset_idの非Asset Recordにおける正式Identity表現、原文が複数の取得主体を持つ場合の分割形式を規定していない。これらを製品APIの既存Fieldとして創作しない。asset_idを任意文字列で満たさない。

Manifest DescriptorのIDとDocument本体のRecord IDは、それぞれ別のCanonical Contentを持ち得る。C.3の「自身のID除外」を適用し、異なるPreimageに同じIDを要求しない。Manifest→Document対応の正式な`asset_id`・Record ID規則を明記した独立Producer契約を必要とする。
7.7.2 Correlation Records
全Fieldは固定Binderの`_elastic_sample_join` L5160–5163とC.3を照合した。
CloudTrailRecordV2 {
  record_id:H
  acquisition_id:S
  observed_at:T
  original_event_sha256:H
  lookup_event_id:S
  event_version:S
  event_id:S
  event_time:T
  recipient_account_id:A?
  actor_account_id:A?
  actor_type:S
  event_category:S?
  event_name:S
  event_source:S
  aws_region:S
}

LakeObjectV2 {
  record_id:H
  acquisition_id:S
  observed_at:T
  bucket_arn:S
  bucket_owner_account_id:A
  object_key:S
  version_id:S?
  etag:S
  content_length:I
  last_modified:T
  object_sha256:H
  source_name:S
  source_version:S
  catalog_id:A
  database_name:S
  table_name:S
  table_location:S
  encryption_algorithm:S
  kms_key_arn:S?
  bucket_key_enabled:B?
  parquet_schema_sha256:H
  row_group_count:I
  row_count:I
}

LakeRecordV2 {
  record_id:H
  object_record_id:H
  row_group_index:I
  row_index:I
  source_record_sha256:H
  event_id:S
  schema_version:S
  product_name:S
  product_vendor:S
  product_feature:S?
  class_uid:S
  category_uid:S
  cloud_account_id:A?
  unmapped_recipient_account_id:A?
  actor_account_id:A?
  actor_type:S?
  operation:S?
  service_name:S?
  region:S
}

IndexedRecordV2 {
  record_id:H
  acquisition_id:S
  observed_at:T
  cluster_uuid:S
  data_stream_name:S
  backing_index_name:S
  backing_index_uuid:S
  document_id:S
  source_record_sha256:H
  event_id:S
  event_kind:S?
  dataset:S
  namespace:S
  source_schema_version:S
  product_name:S
  product_vendor:S
  product_feature:S?
  class_uid:S
  category_uid:S
  cloud_account_id:A?
  unmapped_recipient_account_id:A?
  actor_account_id:A?
  actor_type:S?
  operation:S?
  service_name:S?
  region:S
}

MappingSampleV2 {
  sample_id:H
  cloudtrail_record_id:H
  lake_object_record_id:H
  lake_record_id:H
  indexed_record_id:H
}
LakeRecordV2.schema_versionはOCSFを示す文字列`"1.1.0"。Manifestの整数2とは別。LakeRecordV2`に`acquisition_id`や`observed_at`を推測追加せず、Lane Manifestと対応する`LakeObjectV2`で取得Identityを結合する。

Nullable Fieldのnullは契約上許された欠落のProjectionであって、原データの明示nullや配列をScalarの欠落として受理する許可ではない。正の判定で必要なRecipient、Management、Operation、Service、Region、KMS Identity、Bucket Key Modeは条件を満たさなければ拒否する。Negative Coverageの原文欠落を架空の値で補填しない。
7.7.3 AssetとTemplate
IndexTemplateRecordV2 {
  template_name:S
  index_patterns:S[]
  priority:I
  version:I?
  composed_of:S[]
  ignore_missing_component_templates:S[]
  data_stream_document:J
  settings_sha256:H
  mappings_sha256:H
  aliases_sha256:H
  metadata_sha256:H
}

ComponentTemplateRecordV2 {
  component_name:S
  version:I?
  settings_sha256:H
  mappings_sha256:H
  aliases_sha256:H
  lifecycle_sha256:H
  metadata_sha256:H
}

ExpectedAssetBaselineV2 {
  schema_version:2
  kind:S
  stack_identity:J
  package_identity:J
  generator_configuration:J
  reference_environment_identity:J
  source_commit:G
  source_tree:G
  generated_at:T
  pipeline_records:[]
  index_template_records:[]
  component_template_records:[]
  shared_asset_records:[]
  baseline_manifest_sha256:H
}

ExpectedAssetRecordV2 {
  asset_type:S
  asset_id:S
  ownership:J
  document_sha256:H
  document:J
}
C.3にあるAsset RecordのField名を保持する。C.4のConfiguration Batch共通`record_id,acquisition_id,observed_at`をIndex/Componentの原文Fieldに勝手に追加しない。Manifestおよび認証済み取得記録で管理する。

version省略、null、明示値の各状態や、ignore_missing_component_templates省略と空配列の取扱いは実StackのPinned API固有。上記`?は原文観測上の可能性を示し、実際の省略を自動でnullへ変換しない。Digest対象の元Documentと対応する存在状態が必要。ownership`、stack_identity等のNested SchemaはX02。

baseline_manifest_sha256はBaseline自身を含む外側ManifestのDigestを指すと循環する。独立に確定済みのReference原文Inventoryに結合し、当該Baseline本体や自分を内包するManifestをPreimageにしない。正式な原文Inventoryの境界はX02。
7.7.4 DetectionRuleRecordV2
DetectionRuleRecordV2 {
  record_id:H
  acquisition_id:S
  observed_at:T
  terraform_resource_id:S
  kibana_resource_id:S
  rule_id:S
  space_id:S
  rule_owner_sha256:H
  revision:I
  name:S
  description:S
  type:"query"
  language:"kuery"
  enabled:false
  index:S[]
  query_sha256:H
  interval:"5m"
  from:"now-15m"
  to:"now"
  max_signals:100
  severity:"high"|"critical"
  risk_score:73|99
  version:I
  author:S[]
  tags:S[]
  filters:[]
  exceptions_list:[]
  actions:[]
  response_actions:[]
  risk_score_mapping:[]
  severity_mapping:[]
  data_view_id:S?
  saved_id:S?
  alert_suppression:J?
  timestamp_override:S?
  timestamp_override_fallback_disabled:B?
  rule_name_override:S?
  building_block_type:S?
  output_index:S?
  immutable:B
  rule_source:J
}
各RuleのSeverity/Riskは任意の組合せではなく§7.3表の対応に固定する。

追加Filter、Exception、Action、Response Action、Risk/Severity Mapping、Data View、Saved Query、Suppression、Timestamp Override、Name Override、Building Block等は禁止。原文でOptionalなFieldの不在・空・nullを一律変換しない。Alert Override Fallbackの意味も独立確認する。

immutable=false、rule_source内部Rule、output_index無指定、version=1はC.4のVersion別候補として保持する。対象Kibana Buildでの正式な省略表現・更新後のRevision/Versionと一致しない場合は拒否する。各Rule原文の`query`自体を取得し、RecordのDigestだけで判定しない。
7.7.5 Mapping、Detection、Subject
既存MappingのTop-level Field名を再利用する。ただしv2では`mapping_samples`をC.3の参照型に置き換え、対応する原文をManifestから独立取得する。
MappingObservationV2 {
  schema_version:2
  kind:"elastic-cloudtrail-mapping-observation-v2"
  scope:Scope
  lake_binding_sha256:H
  package_version:"2.10.1"
  source_schema_version:"1.1.0"
  source_population_document:J
  field_caps_document:J
  pipeline_document:J
  mapping_samples:MappingSampleV2[]
  coverage_review_document:J
  management_feature_field:"ocsf.metadata.product.feature.name"
  management_feature_value:"Management"
  recipient_field:"cloud.account.id"
  recipient_fallback_field:"ocsf.unmapped.recipientAccountId"
}
source_population_documentの既存最低限は`scope,source_names,native_sources,source_schema_version`。E113から再生成し、Source Version、Account、Region、全選択Sourceを照合する。CLOUD_TRAIL_MGMT単独であると仮定しない。

field_caps_documentは3 Rule対象Streamの全実Backing Index、event.id、event.kind、Class、Dataset、Namespace、Product/Vendor/Feature、Region、Actor、Operation、Service、Primary/Fallbackに関する実Mappingと検索能力に結合する。ocsf.unmappedの親flattenedと実Subkeyの観測は別に必要。単一の`searchable=true`では不十分。

pipeline_documentは実入口PipelineとRouting後の到達可能なPipeline/Custom参照の原文Inventoryへ結合する。単一PipelineのHashを全対象の証明にしない。

coverage_review_documentの既存Fieldは`population_sha256,samples_sha256,coverage_basis,recipient_branches`、Fallback未観測時の`complete_primary_mapping_sha256`。全ObjectのGroup別Coverage、Snapshot、遅延到着、開始前承認を表す既存Fieldは不足する。X04で独立した正式Schemaが必要。

Detection原文について、現行v1にある以下を再利用する。
scope
consumer_commit
consumer_tree
selection_payload_sha256
profile_binding_sha256
lake_binding_sha256
tenant
package
transport
stream
mapping
rule_set
v2では`bundle_sha256`への直接結合が必要。tenantの現行Fieldは`deployment_id,origin,space_id`、packageは`name,version,installed_package_sha256,default_pipeline_sha256,template_sha256`。

transportの既存Fieldは以下。
subscriber_id subscriber_arn sqs_arn sqs_url role_arn
external_id_sha256 source_names agent_policy_id
integration_policy_id fleet_server_host_id data_output_id
namespace parquet_decode preserve_duplicate_custom_fields parser_sha256
既存`stream`の単数`name,index_template_name,default_pipeline,field_caps_sha256`は入口の意味を保持する。新しい7件Inventory、全Installed Asset、Rule別Indexとの関係は対応するManifestで検証する。

C.3はDetection原文本体の正確なv2 Kind/Version Fieldを別Schemaとして列挙していない。現在のv1 Detectionには`schema_version`も`kind`もない。v2要求の判別を旧形状から推測せず、Hostの固定Purpose、MappingのVersion/Kind、双方の追加引数、独立Approval SubjectのKind、全9 ManifestのVersionを必須とする。独立Detection原文にも新しいKindやSchema識別子を導入する場合は、ProducerとConsumerで正式に同時固定する必要がある。

確定済みSubject：
ElasticDetectionSubjectV2 {
  kind:"elastic-security-detection-offline-v2"
  scope:Scope
  consumer_commit:G
  consumer_tree:G
  bundle_sha256:H
  selection_payload_sha256:H
  profile_binding_sha256:H
  lake_binding_sha256:H
  expected_asset_manifest_sha256:H
  observed_asset_manifest_sha256:H
  cloudtrail_manifest_sha256:H
  lake_object_manifest_sha256:H
  lake_record_manifest_sha256:H
  indexed_record_manifest_sha256:H
  reader_authority_manifest_sha256:H
  coverage_review_manifest_sha256:H
  detection_rule_manifest_sha256:H
  mapping_raw_sha256:H
  mapping_sha256:H
  detection_raw_sha256:H
  detection_sha256:H
}
bundle_sha256は`bind_handoff_bundle`の戻り値の既存Digest。lake_binding_sha256 = digest(bundle["edges"]["E113"])。Envelopeだけ、Lake Payloadだけ、再構成した部分集合のDigestではない。

ManifestのCanonical DigestをSubjectへ結合し、各Manifest原文のRaw Digestも別の認証済みEvidenceで照合する。Approval自身、Approvalの署名、自己のSubjectをManifest原文へ再帰的に埋め込まない。
7.7.6 Host、Session、Approval、Generation
ElasticObservationRequestV2 {
  purpose:"elastic-security-detection-offline-v2"
  scope:Scope
  root_phases:map(list(string))
  consumer_commit:G
  consumer_tree:G
}

ElasticHostObservationV2 {
  bundle_observation:existing bundle observation
  now:timezone-aware UTC datetime
  detection_bytes:Bytes
  mapping_bytes:Bytes
  evidence_manifests:manifest collection
  evidence_documents:document collection
  approval_ref:S
  evidence_refs:S[]
}
root_phasesは`_dependent_request`と同じCatalog Root、Phase名、順序、非重複、最大26 Root、合計135 Phase。external-services:lake-boundを必須とし、E113のProducer/Consumer Profile、E097、Selectionを既存Binderから再確認する。

bundle_observationの既存Top-level：
context_bytes
context_digest
consumer_commit
consumer_tree
roots
各Rootは`profile_observation,envelopes,producer_snapshots,security_observations,delivery_observations,egress_vault_observations,dependency_observations`の完全一致。既存Profile v2に伴う`notification_inventory_bytes`と`notification_inventory_raw_sha256`を勝手に除去しない。

既存Approval Record：
status:"APPROVED"|"REVOKED"|"PENDING"
scope:Scope
subject:ElasticDetectionSubjectV2
expires_at:T
既存Evidence Record：
subject:ElasticDetectionSubjectV2
scope:Scope
class:"SOURCE"|"OFFLINE"|"EMULATOR"|"LIVE"
status:"VERIFIED"|"REVOKED"|"PENDING"
expires_at:T
sha256:H
verifier:S (既存共通SchemaではOptional)
v2の真正性判定には独立Verifier Identityの確証が必要。共通Catalogで`verifier`がOptionalだからといって、独立性の根拠を省略できない。承認者のIdentity、Rollback防止、失効再照会、実際の一意な取得世代は共通Recordだけでは表現されない。reader_authority Laneの外部契約が必要。既存Catalogへ勝手に新Fieldを追加しない。

Referenceは`_storage_refs`の既存長さ・件数・印字可能・非重複制約を満たし、bundle["reserved_refs"]と完全非重複。各Referenceを正確なSubject、Manifest、取得主体、取得環境、Class、対象Digestに対応付ける。異なる名称のReferenceを同じ取得記録に付け替えない。
7.7.7 Lane別Producer／Consumer／Class
Lane・Document	Producer	Class	Consumer・結合先
公式Package原文	Elastic公式配布・独立Verifier	SOURCE	Reference生成の入力
Reference実観測	隔離Reference環境の独立Reader	LIVE	期待Baselineの原文根拠
expected_asset	Referenceとは別の独立Evaluator/Approver	OFFLINE	Asset比較
observed_asset	Target専用Elastic Reader	LIVE	実Package/Fleet/Template/Pipeline比較
cloudtrail	独立AWS Reader	LIVE	MappingSample
lake_object	独立AWS Reader	LIVE	LakeRecord、Coverage
lake_record	認証済みReader、Qualified Decoder	LIVEの実取得来歴	MappingSample、原Row照合
indexed_record	Target専用Elastic Reader	LIVE	MappingSample
reader_authority	認証済みAuthority・Verifier	実観測と独立評価を区別	全Laneの資格・有効性
coverage_review	Independent Coverage Reviewer	OFFLINE	Population、Scalar、一意性
detection_rule	Target専用Elastic Reader	LIVE	Rule比較
合成・Emulator	承認された隔離Emulatorのみ	EMULATOR	歴史的・将来の許可済み検証専用
Detection Subject・判断	Binder、独立Approver	OFFLINE比較	非活性の結果
Decoder出力単体を独立LIVE Authorityとはしない。Readerが実ObjectとDecoder Qualificationを検証し、独立した対象記録として結合する。派生評価は原文LIVEとは別のOFFLINE Documentである。

Reference環境とTarget環境のIdentity、Reader Principal、Acquisition ID、Approval Identityを相互流用しない。Evaluatorは観測Producerと分離する。Reference/TargetのScope一致は同じ実環境を意味しない。Targetの実観測から期待値を生成しない。

Expected/ObservedでRaw Digestが同じこと自体は適合の可能性がある。異なる認証済み取得、Reference、Principal、Environmentが立証された場合のみ許容する。同一取得の使い回し、自己承認、同一の原文を2系統の取得として扱う行為は拒否する。
7.8 Installed Asset比較契約

C.4で必要な取得内容を以下の区分で保持する。
対象	必須比較
tenant	Deployment ID、Cluster UUID、Origin、TLS、Kibana Space、Stack Build、Reader実効Scope
package	name/version、source、status、verification/key、Manifest/Install Digest、全ES/Kibana Asset type/id
agent_policy	ID、Name、Namespace、Revision、Dedicated Fleet Server Host、Output、Monitoring、Package Policy全件
integration_policy	ID、Name、Namespace、Revision、Enabled、Package、policy_ids全件、Input、Stream、SQS、Role、Region、Parser、Tags、Overrides
pipeline	原文、ID、Processor順序、参照先、Routing、Custom、実効Metadata、循環・未解決参照
index_template	7件、Pattern、Priority、Components順序、Shadowing、Mappings、Settings、Alias
component_template	全参照先、Ownership、Version、Mappings、Lifecycle、許容ILM差分
stream_lifecycle	7 Stream、全Backing Index UUID、Effective ILM、Retention、Managed/Error
detection_rule	3 RuleのC.3全Field、Query原文と§7.4、Owner、Revision
既存Integration Policyの期待値：
input=amazon_security_lake-aws-s3
stream=amazon_security_lake.event
collect_s3_logs=false
visibility_timeout=300s
api_timeout=120s
number_of_workers=2
decoding_batch_size=1
decoding_process_parallel=false
preserve_original_event=false
preserve_duplicate_custom_fields=true
tags=["forwarded","amazon_security_lake-event"]
Region/Default Region、Parser SHA-256、Dedicated Host/Output、Queue/Roleは選択済みE113と結合する。SecretやRaw External IDはEvidenceへ追加しない。適用済みAgent RevisionとCompiled Policyの省略・Defaultを確認する。

Round 1 E05のKibana v8.19.0参考契約：
- 入口の22 Pipelineと6 Routed Default Pipelineの計28件は対象Versionでの候補。全Installed Inventoryの固定総数ではない。
- global@custom、logs@custom、logs-amazon_security_lake.integration@custom、各Datasetの`@custom`を確認する。
- Reroute後の後続処理を実行済みと仮定しない。
- 通常Priority 200、T(k)-*はReference候補。既存の全Shadowing Templateを独立列挙する。
- 実Targetから期待Assetを逆生成しない。Qualifiedな同一Stack・Package・Installer・ConfigurationのReference原文を必要とする。
Asset専用CanonicalizationはObject Keyだけを安定順にし、配列、Processor、Scriptの順序・内容を維持する。Integer/DecimalのLexeme、Boolean、null、欠落を区別する。既存共通`digest`のFloat拒否や型チェックを緩和しない。Assetの型タグ表現と独立ProducerのCanonical Encodingが一致するまで、Asset Canonical Digestの最終採用はX02。

Provider StateとAPI Readbackの等価性を自動認定しない。例として`policy_ids`は単数`agent_policy_id`のStateだけで全件性を証明できない。

7.9 TrustedHandoffHost／Binder接続
現行Signature
bind_elastic_detection(
  *, expected_scope, root_phases, observation, now,
  detection_bytes, mapping_bytes, approval_ref, evidence_refs
)
変更後のElastic専用Signature契約
bind_elastic_detection(
  *, expected_scope, root_phases, observation, now,
  detection_bytes, mapping_bytes, approval_ref, evidence_refs,
  evidence_manifests=_MISSING, evidence_documents=_MISSING
)
条件	判定
両引数省略＋厳密な旧v1 Mapping/Subject	歴史的v1比較のみ
両引数有効＋v2 Mapping＋v2 Subject＋全Manifest	v2比較へ
一方だけ省略	拒否
明示null	拒否
v2 Mappingで両引数省略	拒否
v1 Mappingにv2引数	拒否
v2要求にv1 Subject/旧Detectionのみ	拒否
Version混在、未知Kind、未使用Document	拒否
失敗後v1再試行	禁止
P7の専用Entry：
TrustedHandoffHost.compare_elastic_detection(*, root_phases, expected_scope)
呼出順：
1. 既存TrustedHandoffHostの実Identity、非Busy、Private Directory、既存Environment制御、認証済みRead-only Providerを確認する。
2. _dependent_request相当の既存Scope/Root/Phase/Placeholder制約を適用する。
3. preflight.git_identity(REPO, _offline_environment())でConsumer Commit/Treeを固定する。
4. Host自身がC.3の5項目Requestを生成。Callerの自己申告Purpose、Git Identity、Reader Identityを受理しない。
5. 既存の認証済みReaderが8項目のHostObservationを返す。部分結果を保存しない。
6. bundle_observationをBinderの`observation`へ、残る7項目を名前付きで渡す。expected_scopeと`root_phases`は固定Sessionから渡す。
7. Binderは`bind_handoff_bundle`を既存Signatureで呼び、同じObservationを再Bindingする。
8. BUNDLE_BOUND_OFFLINE、activation_permitted=false、E113 READY_OFFLINE、E113選択、Scope、Commit/Tree、Profile、Selection、Producer Generationを確認。
9. E113の`security-lake-ref` v1、S3、SQS、Source Version 2.0、Management、Subscriber ACTIVE、既存Ready条件、独立Readbackを保持する。
10. v2 Subjectの全Digestを再構成し、Reserved References、独立Approval、9 Lane、原Document、Class、Expiry、Revocation、Acquisitionを検証する。
11. Asset、Mapping、全件Coverage、Group別座標、Sample Join、3 Ruleを照合する。
12. Session終端直前にHost Identity、Git、Scope、Context、Authority、失効、全Evidence期限とGenerationを再確認する。
13. 成否を問わずSessionを必ず閉じる。Cleanup失敗も結果不成立。
14. 全条件成立時のみ`SECURITY_BOUND_OFFLINE`、activation_permitted=false、既存`bundle["blockers"]`保持。
_JournalHost._check()はClaim済みの場合に限って`_approve()`を再実行する。従ってRead-only比較で _check()を呼ぶだけでは失効の再確認にならない。

既存`_begin`は`read_observation`と`consume_authorization`の両Methodを要求する。Mutation許可の消費経路をRead-onlyの証明に転用しない。Elastic専用SessionはClaim不能とし、既存のBusy/Directory/Reader確認を同等以上に維持し、独立したAuthority再確認はX01の正式Providerで行う。

禁止：
- _claim_approved_operation
- _consume_plan
- consume_authorization
- _dependent_prepare
- Materialization、Receipt自己発行、Terraform Input生成
- _VENDOR_ACTIONSの追加
- 認証失敗時のFallback、暗黙の再取得、Mutation Retry
- 共通Journal、Lock、TTL、Marker、fsyncの変更
既存`_finish`は`_active,_binding,_claimed`を解除する。Elastic専用に保持する一時データ、参照、期限、原文、Reader Sessionは既存共通Stateと混在させず終了時に破棄する。未接続のProviderをCallableだけで代替しない。
7.10 相関関係・Row Group・Population
A. 固定相関
CloudTrail.eventID
= LookupEvents.EventId
= LakeRecord.metadata.uid
= IndexedRecord.event.id
MappingSampleからCloudTrail、Lake Object、Lake Record、Indexed Recordを参照する。sharedEventIDは代替不可。
B. CloudTrail
- Account、Region、対象期間、対象Event ID、Generation、確定Cutoffを取得前に承認する。
- LookupEventsのEventId、MaxResults 50、全NextToken、Management用にInsight指定なし。
- 90日とAccount/Region単位の制約を保持する。
- 元EventのID、Recipient、Actor、Operation、Service、Category、Region、時刻を照合する。
- 0件、不完全、複数、他Scope、Raw原文不明を拒否する。
C. Lake Object
- E113によるBucket、Owner Account、Source、RegionとGlue GetTableの実Catalog、Database、cloud_trail_mgmt_2_0、Location、Partitionを一致させる。
- ListObjectsV2の承認済み全Prefix・全Page。重複Key、継続Token再利用、Truncation未解消、Scope外Keyは禁止。
- HeadObjectのExpectedBucketOwner、IfMatch、ETag、Length、LastModifiedを照合する。
- 不変Versionありなら`GetObject`へVersionIdを明示し、失敗をCurrent取得に切り替えない。実Versionがない場合と文字列`"null"`は区別し、Mutable Inputが明示承認された場合にのみ条件付きCurrent取得。
- HTTP 200、全EOF、正確なContent Length、KMS Key ARN、暗号方式、Bucket Key有無、実bytes SHA-256を確認する。
- Bucket Key有効時はBucket ARN、無効時は対象Object ARNをS3 Encryption Contextの比較候補とする。実効判定はRC03依存。
- ETagはIdentity比較補助でありContent Digestではない。
- 事前・事後の列挙とObject Identityを再照合し、変化があれば全結果を破棄する。2回の一致だけでAtomic SnapshotやLate Arrival不存在を認定しない。
D. F3 Decoder Result
{
  v:2,
  object_sha256:H,
  parquet_schema_sha256:H,
  group_rows:I[],
  matches:Projection[]
}
Projectionは§7.7.2 LakeRecordV2から`record_id,object_record_id,source_record_sha256`の3項目を除いた正確な16 Field。Reader自身がObject紐付け、原Row契約、Record IDを検証・付与する。

group_rowsを既存LakeObjectV2へ黙って追加しない。F3 Decoder Resultと、独立したCoverage側のObject対応から取得する。型付き比較に必要な最小内部対応は以下。
object_record_id:H
  -> verified Decoder Result
  -> group_rows:list(integer)
この対応は認証済みReaderが生成・検証した一時Indexである。object_sha256単独をObject Identityにしない。同じ内容の別Objectを混同しない。
E. Row Group境界
type(row_group_count) is int
1 <= row_group_count <= 256

type(row_count) is int
1 <= row_count <= 1000000

len(group_rows) == row_group_count
all(type(n) is int and n >= 0 for n in group_rows)
sum(group_rows) == row_count

type(row_group_index) is int
0 <= row_group_index < row_group_count

type(row_index) is int
0 <= row_index < group_rows[row_group_index]
row_indexはObject通算ではなくGroup内の0起点。0件Groupには有効なRow位置が存在しない。

Group昇順、各Group先頭でOffsetを0へ戻す。Batch内位置を実際の`batch.num_rows`で進め、Nonmatchも含めてGroup全件数を照合する。1024固定加算は禁止。

Physical Coordinate：
(bucket_arn, object_key, immutable_version_or_approved_acquisition,
 row_group_index, row_index)
Mutable形式のAcquisitionは承認済み同一SnapshotとObject Identityへ結合する。同一Keyの変更をAcquisition IDの付け替えだけで許容しない。
- 同一Objectの異なるRow：許容。
- 同じ物理座標：拒否。
- 同じEvent IDの別Row、別Group、別Object：拒否。
- 同一`(cluster_uuid,backing_index_uuid,document_id)`：再利用拒否。
- CloudTrail/LakeRecord/IndexedRecordの参照再利用：拒否。
- LakeObjectだけは複数Sampleからの参照可。
- 許容されたHit Inventoryの未使用Record：拒否。
- 0 HitのObject：全Populationの走査証跡に必須。Hit Inventoryからは除外し、未使用禁止と両立させる。
Class/Category：
3001 -> 3 -> event or iam
3002 -> 3 -> event or iam
6003 -> 6 -> event or application_activity
Class/Categoryは正規化されたStringで比較し、原Physical Typeの正当性を別途証明する。
F. Elastic Indexed Record
対象は`L(event),L(iam),L(application_activity)`の正確な3件。
- allow_partial_search_results=false
- allow_no_indices=false
- ignore_unavailable=false
- term event.id
- size=2
- track_total_hits=true
- timeout=15s
- hits.total.relation=eq、value=1、実Hit数1、Timeoutなし、Shard Failureなし。
- Cluster UUID、Backing Index名/UUID、Document ID、Stream、Namespace、原Mappingを確認する。
- 0件は未観測、複数件は曖昧、打切り・不完全Visibilityは拒否。
- 3 Stream外への誤Routing不存在を3 Stream検索だけで認定しない。
全件性の確認には独立承認された時間窓、対象Source、対象Object・Record全件、遅延到着境界が必要。既存Ruleの15分LookbackをPopulationの確定Cutoffとして流用しない。

Positive SampleとNegative Coverageを分離する。少なくとも3 Class、使用Recipient Branch、Cross-account Actor、他Account、他Region、非Management、Pipeline Error、Operation欠落、Root ConsoleLogin、Nonrootの既存要件を維持する。Source隔離上存在しないNegativeを合成しLIVEにできない。

現行`_elastic_sample_join`はManagement向け単一Lake Sourceと完全一致するProjectionを要求する。非Managementや欠落Operation等のNegativeを同じPositive Join経路で全件成功させる設計は矛盾する。Positive Joinの受入条件を弱めず、独立Coverage Reviewと対象外・除外の原文根拠を別に検査する。Coverage母集団とNegative取得契約不足時は不成立を保持する。

7.11 _elastic_sample_join接続と失敗処理

現行Signature：
_elastic_sample_join(samples, trails, objects, rows, indexed, namespace)
新Aliasは作成しない。既存HelperのCaller未接続を解消する対象はv2固定経路のみ。
- v2前段で各Recordの型、原文Digest、Manifest、Acquisition、Authority、Group Rows、Scope、Populationを検査する。
- Group Rowsは検証済みObject別Indexを使用する。追加の引数を避ける場合はv2専用の前段で全座標を検査し、同一不変Inventoryを既存Helperへ渡す。
- 旧`row_index < row_count`だけを正式なGroup内境界として残さない。
- Class→Category、Object Identity、原文Scalar性、一意性をv2専用前段で追加し、Helperの既存一致条件を維持する。
- Binderの失敗は既存`BindingError`または安全な`BLOCKED`へ伝播する。_boundaryの例外を成功に変換しない。
- HostはFailure理由を非機密の固定Reasonとして扱い、原文・Credential・Endpoint Secretをログに含めない。
- Missing、null、unknown、duplicate、invalid type、drift、revoked、expired、incomplete、unverified、cleanup failureのいずれでもPositive Resultなし。自動再試行なし。
7.12 Decoder非依存とQualification依存の分離

DecoderなしでSource契約を確定できるもの：
- P1–P5の7 Stream、Role、Rule Index、ILM、KQL、Identity。
- P6のv1/v2 Dispatch、厳格型、Digest、Reserved Reference、Subject、Class、Expiry、Generation、座標式、一意性、禁止条件。
- P7のRead-only専用入口と拒否・Cleanup境界。
- F3の既存IPC結果の検査条件。
Decoder Qualificationなしで成立しないもの：
- 実Parquetの正確なProjection。
- 実ObjectのSchema Fingerprint。
- 実Row位置・件数・全件一致・未一致証明。
- 原Record Digestの真正な供給。
- Qualified Single Decoderによる意味の信頼。
- 実Reference/TargetのPositive Proof。
F2/F3/F4の候補を維持する。
- PyArrow 26.0.1、CPython 3.12、Linux x86-64、glibc 2.28以上。
- 既存固定Supervisor、cgroup v2、専用非特権Identity、Immutable Root、Network/Credential/永続書込不可。
- 1 GiB、Swap 0、Tasks 16、60秒、プロセス群全終了とReap確認。
- IPCは4-byte unsigned big-endian Length Prefix。入力2 Frame、出力1 Frame、EOF、正常終了必須。
- ParquetFileの既存F4設定、iter_batches(batch_size=1024,row_groups=[g],columns=approved_paths,use_threads=False,use_pandas_metadata=False)、batch.validate(full=True)。
- 暗号化Parquet、外部Column Chunk、未承認Projection、曖昧なPath、未知Schema、拡張型を拒否する。S3 SSE-KMSとParquet暗号化を混同しない。
- Decoderの自己申告や同一Binaryの再実行で敵対的Decoderに対する意味の独立性を主張しない。これを主張する場合だけ、同一Object・全座標・Projection・全一致集合を証明する既存認証済みWitnessが必要。
8. Existing Implementation Already Satisfied

Round 1から追加確認された変更不要事項：
- RC06-A01：共通Evidence Classは既に4分類。OD-R09のための共通Catalog列挙変更は不要。
- _MISSINGは既存Binderに存在する。新しいSentinelや共通Version Dispatch機構は不要。
- bind_handoff_bundleは既に`bundle_sha256`と`reserved_refs`を返す。別Bundle Generatorは不要。
- TrustedHandoffHostは既存の`_directory`、Context鮮度、Git Identity等の保護を持つ。別Journal、汎用Launcher、別Binderは不要。
- Provider v0.17.0は`r.rule_id`、r.space_id、r.revisionを分離して扱う。新しいRule Resourceを作る必要はない。
上記は§20では重複計上せず、Class整合性のみ独立した追加判定として扱う。

9. Shared Source Change Contract
Shared File	Existing Owner／Writer	Target Symbol	Existing Input／Output	Proposed Change	Caller・互換性・統合条件
P6	CI-INT、main/EXCLUSIVE	bind_elastic_detection	§7.9の8引数、v1 Subject結果	追加Keyword-only 2引数、両方`_MISSING`	旧v1署名の呼出互換維持。P7とv2専用接続
P6	同上	_elastic_sample_join	6引数、検査のみ	v2前段のGroup/Authority/一意性強化後に接続	既存Caller未接続。v1比較へ追加しない
P6	同上	_elastic_mapping,_elastic_rules	単数Stream v1	歴史的処理維持。専用v2比較を分離	Profile、共通Digest、Scope、Other Vendor不変
P6	同上	bind_handoff_bundle, _anchored, _storage_refs	既存共通契約	変更要求なし。既存戻り値を再利用	RC03/04/05と共通Signature変更なし
P7	GUARD-01、main/EXCLUSIVE_MAIN_ONLY	TrustedHandoffHost	現行Read/Consume Session	Elastic専用`compare_elastic_detection`	RC01のVendor Mutation境界と分離。Approval非消費
P7	同上	_JournalHost._check, _begin, _finish	Claim前後のSession	共通緩和なし。Elastic専用検査・Cleanup	Claimなしでは独立Authority再確認が必要
P5	既存Catalogに当該Pathの明示Writer一致なし	module.elastic, KQL locals, Output	M2a、旧単数	Elastic部分限定のP1–P4接続	他Vendor Root変更との行単位統合。未許可編集不可
P1–P4	当該Pathの明示Writer一致なし	§7.2–7.5	旧入口・単一Role/Rule	7/3/2/2、ILM1+6、v2 Output	一括変更。既存Ownership・State維持
P6共通Entry、Digest、Generation、Scope、P7共通Journal、Lock、Approval消費、_VENDOR_ACTIONSへの変更要求はない。共通Sessionの実供給契約が新たな変更を必要とする場合はRC01とメインAstraの統合対象。無断変更しない。

10. Cross-Task Dependencies
Dependency ID	Upstream→Downstream	Source／Symbol	Required Input→Output／Type	Trust Boundary・Failure・統合条件
RC06-D01	RC01→RC06	P7 _JournalHost,TrustedHandoffHost	認証済みReader、Authority、Session、Expiry、Revocation、Generation→独立Read-only比較	実主体とWriter分離。Callablesだけ、失効不明、Claim消費なら不成立。既存13操作と共通Journal不変
RC06-D02	RC02→RC06	F2–F6、既存Supply Chain比較境界	Artifact ID、Length、Digest、Signer、Provenance、SBOM、Policy Receipt→Qualification	Registry Metadataだけでは不可。Application OCI AttestationをPython Wheel証明に流用しない
RC06-D03	RC03→RC06	infra/modules/security_lake/main.tf.json、P6 _lake_identity	Scope、S3/KMS Role、Bucket、Version、Key ARN、Bucket Key、Context、Grant→読取可否の独立証明	実効権限不足はLake取得拒否。Subscriber Role流用、GenerateDataKey無断追加禁止
RC06-D04	RC05→RC06	P6 Network比較、ECK Agent経路	N13 Elastic Security、SQS/S3/STS、IRSA、ECK TLS、Route Generation→O-23成立Evidence	ネットワークをE113成功から推定不可。未証明の場合は非活性維持
RC06-D05	RC03/04/05→RC06	P6 bind_handoff_bundle, _bind_bundle	既存Profile v2、Scope、Consumer Git、Reserved refs、対象Edge→単一再Binding	新共通Signatureなし。共通Digest・Reference予約意味の競合はI08で解決
RC04のHelix Timestamp例外・Runtime AuthorityをElasticのUTC/Authorityへ拡張しない。RC06はAWS KMS Policy、Route、他Vendor Scriptの変更契約を重複定義しない。

11. External Contracts Required

RC06-X01｜SA06-X01｜Authenticated Reader／Read-only Authority
- Product：既存TrustedHandoffHostとAWS・Elastic独立Reader。
- 公開されているAPIの存在は確認できるが、固定Sourceの`read_observation`はInjected Callableである。
- 必要提供者：Security/Host Owner、独立Approval Authority。
- 最小入力：実Provider Identity、既存Launcher、Reader Principal、Verifier/Approver Identity、Origin/TLS、Session/Acquisition Generation、承認済みScope、発行・失効・有効期限、Rollback防止、終了保証の非機密契約。
- 必須条件：全9 Laneと独立Reference原文に対し、対象Digest・Subject・Principalを取得前後に再確認できること。WriterとReaderを分離し、Mutation Approvalを消費しないこと。
- Source Impact：P6/P7のPositive接続。Dispatch、局所比較、拒否条件は独立可能。
- Closure：既存Hostで真正な供給経路と独立再確認・Cleanupの正式契約が確定。
RC06-X02｜SA06-X02｜Installed Asset Baseline／Version別Schema
- Product：Elastic Integration 2.10.1、elasticstack v0.17.0、実Stack Build未確定。
- 必要提供者：Elastic/ECK Owner、独立Reference Operator/Evaluator。
- 最小入力：実ES/Kibana/Fleet/Agent Build、Space/Global設定、Cluster UUID、Package Digest、署名・Verification Key、Installer設定、全Asset原文、各Read APIのVersion別Schema、Field省略/null/空配列の正式意味、所有権。
- 特にC.3未確定項目：Baseline/ManifestのKind、Nested Identity、Asset Record種類、asset_id、Reference取得と派生評価の原文結合、Canonical Encoding、Detection原文v2識別。
- Closure：Targetから独立した同一構成Reference原文と承認済みExpected Baselineを別Documentとして全Inventory比較可能。失われるFieldや参照解決不能がない。
- 独立可能：P1–P5のSource宣言、P6の固定型比較。
RC06-X03｜SA06-X03｜Physical Schema・Source Record Digest
- 必要提供者：AWS Data Owner、独立Reader、Decoder Owner。
- 最小入力：Glue Catalog ID/Database/Table/Version/Location、全対象Partition、Physical/Logical Type、Nullability、Nested Path・Field順・unmapped実表現、Schema Fingerprint正式Encoding、原RowおよびIndexed原Record DigestのPreimage。
- 制約：Columnar Parquetから選択Projectionだけで原Row全体のDigestは得られない。
- Closure：独立ProducerとReaderが同じ入力を同一契約で識別し、Projection Digestと原Record Digestを混同せず検証可能。
- 独立可能：Group境界、重複、Class/Category比較。
RC06-X04｜SA06-X04｜Population・Coverage Authority
- 必要提供者：AWS/Elastic Data Owner、独立Coverage Reviewer。
- 最小入力：対象Account/Region/Source、イベント集合、期間、Snapshot/Cutoff、全Prefix・Page・Object・Group Rows、無Hit Object、遅延到着と無効化条件、Cross-accountおよびNegativeの独立原文。
- 追加の正式Schema要件：C.3 LakeObjectV2.record_idとF3 group_rowsを結ぶObject別Coverage、実走査件数、Snapshot Generation、取得完了・Target外除外の証明。
- Closure：全対象Eventごとの3段階一意性、全Objectの走査完了、原Scalar性と正式Mappingを独立に承認可能。
- 独立可能：Hit Inventoryの比較、座標式、受入拒否契約。
RC06-X05｜SA06-X05｜Template Read Authority
- 必要提供者：Elastic Security Administrator、既存の認可済み独立Inventory発行者。
- 問題：Index/Component Template GETの公開権限条件は`manage_index_templates`を含む。単純なRead-only権限だけで完全Inventory取得を保証しない。
- 必要入力：既存認可経路による全Template/Component原文、対象Version・Cluster、取得主体、取得日時、Scope、Generation、完全性・所有権の証明。
- Closure：Readerへの管理権限無断追加、Writer自己確認、管理Simulationなしで真正なInventoryを得られること。
- 独立可能：ILM宣言と許容差分契約。
RC06-X06｜SA06-X06｜Decoder供給・Provenance
- 必要提供者：既存Worker Host Owner、Supply Chain Verifier。
- Round 2差分：対象Wheelの個別GPG署名Assetが公式Releaseで特定できた。
- 必要入力：署名者と信頼根、署名対象実bytes、Origin、Build Provenance、実測SHA-256/Length、SBOM/NOTICE、全Native依存、Host ABI、既存Launcherと実効制御の独立Receipt。
- Closure：C04/C05を別途承認された適格性確認で満たし、既存HostからQualified Single Decoderが安全に供給されること。
- 独立可能：正式F3/F4の型・IPC・座標比較。実導入は不可。
12. Codex Environment Checks Required
ID	Round 1／Round 2の静的確認	今回の状態	実装開始時・指定環境のみの残項目
C01	固定Tree取得、対象Commit一致	現在の実CheckoutはOUT_OF_SCOPE	実Branch/HEAD/Tree/Parent、Remote、Clean、AGENTS、PR、Workflow Trigger
C02	対象7 Path、Blob、100644、共通Writer、呼出経路確認済み	固定SourceはVERIFIED、変更権限なし	実Checkout一致、Exact Purpose、Owner/Writer、保護変更の有効許可
C03	_reader,_authority,_begin,_check,_dependent_prepareを追跡	正式接続UNAVAILABLE	実Launcher、認証Provider、Reader、Verifier、独立失効・Cleanup
C04	F2要求を保持	OUT_OF_SCOPE	実Worker Host、Identity、Root Image、CPU/libc/ABI、FD、cgroup、隔離、終了
C05	公開Wheel名、Hash、Length、個別署名Asset、Release Source確認	実ArtifactはOUT_OF_SCOPE	実測、署名・鍵・Provenance、SBOM、Native Library、License、Advisory/KEV
C06	既存承認方針・C.3・F3の型を確認	外部資料UNAVAILABLE	実Stack版、Baseline、Raw Asset Schema、物理Schema、Population、Authority契約
C02/C03の固定ソース上の差分は今回特定済み。実装者に同じ公開情報調査や固定Sourceの再調査を独立した未処理タスクとして転送しない。

13. Runtime Evidence Required

全件の共通条件は、DEV、ca-central-1、承認済みScope、同じConsumer Gitと対象Generation、独立Reader、完全なVisibility、非失効、有効期限内である。
ID	Producer／Independent Reader	Required Observation	Acceptance／Rejection
RC06-R01／SA06-R01	ECK/Fleet管理対象、独立Elastic Reader	実Build、Package、Verification、Installed Assets、Agent/Integration Policy、Compiled Policy、Applied Revision	実Versionと独立Baseline一致。未知追加Policy・未適用・他版は拒否
RC06-R02／SA06-R02	CloudTrail・Security Lake・Elasticの独立Reader	原Recipient、Actor、Event ID、Scalar性、Management、Field Caps、実Mapping、3 Class、Negative	原文と全変換の一致。配列、Actor代替、誤Routing、意味不明は拒否
RC06-R03／SA06-R03	Elastic独立Inventory	全7 Stream、Backing UUID、Template、ILM、Role実効権限、3 Rule設定	1+6、7、3/2/2、既存Retention・Rule ID・false。競合、過剰権限、Enabled、不完全原文は拒否
RC06-R04／SA06-R04	AWS/Elastic独立Coverage Reviewer	Snapshot、全Page/Object/Group/Record、無Hit、遅延、Version、KMS、完全相関	各承認Eventが3段階各1件。0/複数/途中打切り/世代差は拒否
RC06-R05／SA06-R05	Security Authority、独立Verifier	Reader/Approver、Session、Acquisition、失効、現在Generation、Approval/Evidence有効性	全比較時点で真正・独立・有効。失効、期限切れ、自己承認、Rollback、Cleanup失敗は拒否
時間条件：
retrieved_at <= context.now <= reader_observation.now <= host_now
host_now - retrieved_at <= 30 minutes
observed_at <= host_now
host_now < expires_at
全必要EvidenceとApprovalの最短有効期限を超えないこと。長期保持Baselineは、原観測日時が古いことと現在の資格・承認が有効であることを区別する。Mutation用1〜900秒の単回Approvalを比較Evidence期限として転用しない。

14. New Owner Decisions Required

NEW_OWNER_DECISION_REQUIRED：NONE

OD-R09、既存Analyst例外、I07-F19の4分類、Qualified Single Decoder基本方式について再承認は不要。

正式な実装許可、Protected Source変更許可、実環境取得許可、Dependency導入許可は今回の研究承認に含まれない。実Readerのための新Authority、別Writer、新規Worker File、既存State Address移行等を必要とすることが後日確定した場合は、その新事実だけが別判断対象となる。

15. Official Reference Register

参照日：2026-12-16 UTC。ROUND1_REUSEDは既存調査の根拠を再利用し、今回独立再調査済みとは扱わない。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
E01	ROUND1_REUSED	Elastic	Amazon Security Lake	2.10.1	Manifest (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/manifest.yml)	conditions	Kibana互換・Integration条件	実導入版ではない
E02	ROUND1_REUSED	Elastic	Routing	2.10.1	routing_rules.yml (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/routing_rules.yml)	L1–32	6 Routed Dataset	実Routing結果は別
E03	ROUND1_REUSED	Elastic	Ingest Pipeline	2.10.1	default.yml (https://github.com/elastic/integrations/blob/b2bb9e0617a52d0ec2e171d6d375fd2c9bed1018/packages/amazon_security_lake/data_stream/event/elasticsearch/ingest_pipeline/default.yml)	Account/ID Mapping	OCSF→ECS	Recipient意味は別途
E04	ROUND1_RECHECKED	Elastic	KQL／Flattened	現行	KQL (https://www.elastic.co/docs/reference/query-languages/kql)、Flattened (https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)	Parentheses, matching	括弧とField条件	Scalar証明不可
E05	ROUND1_REUSED	Elastic	Fleet EPM	v8.19.0参考	Pipeline (https://github.com/elastic/kibana/blob/v8.19.0/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/ingest_pipeline/install.ts)、Template (https://github.com/elastic/kibana/blob/v8.19.0/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/template/template.ts)	Generation	Installed候補	Target版未確定
E06	ROUND1_REUSED	Elastic	Fleet APIs	v9参考	Package (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-epm-packages-pkgname-pkgversion)、Policy (https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-package-policies-packagepolicyid)	GET	実Policy比較対象	実権限なし
E07	ROUND1_REUSED	Elastic	Templates／ILM	v8/v9参考	Template (https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template)、Component (https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template)、ILM Explain (https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)	Privileges	Template権限・Backing区別	実Read権限不明
E08	ROUND1_REUSED	Elastic	Search／PIT	v9参考	Search (https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search)、PIT (https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time)	Partial/Snapshot	完全検索条件	母集団の証明ではない
E09	ROUND1_REUSED	Elastic	Detection Rule	v9参考	Read Rule (https://www.elastic.co/docs/api/kibana/operation/operation-readrule)	id/rule_id	識別子分離	実Kibana版不明
E11	ROUND2_NEW	Elastic	KQL compiler／Keyed Flattened	v8.19.0参考	is.ts (https://github.com/elastic/kibana/blob/v8.19.0/src/platform/packages/shared/kbn-es-query/src/kuery/functions/is.ts)、FlattenedFieldMapper.java (https://github.com/elastic/elasticsearch/blob/v8.19.0/server/src/main/java/org/elasticsearch/index/mapper/flattened/FlattenedFieldMapper.java)	is.ts L63–218、Java L255–315,414–421	existsと引用値・Key別処理	実Index動作未検証
P01	ROUND1_RECHECKED	Elastic	ILM Attachment	v0.17.0	write.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/elasticsearch/index/templateilmattachment/write.go)	L33–98	Component読取、Merge、PUT	排他性は保証しない
P02	ROUND1_RECHECKED	Elastic	Detection Rule Schema	v0.17.0	schema.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/schema.go)	L52–82,125–176,350–360,687	Rule ID、Index、Default	実State不明
P03	ROUND1_RECHECKED	Elastic	Rule Model	v0.17.0	models_common_rule_fields.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/models_common_rule_fields.go)	L105–134	RuleIDとResourceID別	API観測は別
P04	ROUND2_NEW	Elastic	ILM Model／Component Model	v0.17.0	models.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/elasticsearch/index/templateilmattachment/models.go)、index.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/models/index.go)	L53–99,123–140／55–70	@custom、Nested Merge、保持モデル	未知項目の保存保証なし
P05	ROUND2_NEW	Elastic	Composite ID／Read	v0.17.0	composite_id.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/clients/composite_id.go)、read.go (https://github.com/elastic/terraform-provider-elasticstack/blob/v0.17.0/internal/kibana/security_detection_rule/read.go)	CompositeID.String、Read L33–94	Space/Object UUID複合	Rule ID代替不可
T01	ROUND2_NEW	HashiCorp	Terraform Language	Root ~>1.17.0	Type Constraints (https://developer.hashicorp.com/terraform/language/expressions/type-constraints)、for_each (https://developer.hashicorp.com/terraform/language/meta-arguments/for_each)	Conversion/Limitations	余分属性損失、既知Key	実Plan未確認
T02	ROUND2_NEW	HashiCorp/Python	String／Digest	Terraform、CPython 3.12	Strings (https://developer.hashicorp.com/terraform/language/expressions/strings)、sha256 (https://developer.hashicorp.com/terraform/language/functions/sha256)、hashlib (https://docs.python.org/3.12/library/hashlib.html)	Escape/UTF-8/Hex	同一Preimage条件	実行比較なし
| A01 | ROUND1_REUSED | AWS/OCSF | Security Lake OCSF | 2.0/1.1.0 | AWS (https://docs.aws.amazon.com/security-lake/latest/userguide/open-cybersecurity-schema-framework.html)、OCSF (https://github.com/ocsf/ocsf-schema/tree/v1.1.0) | Source Version 2 | Management 3 Class | 実Physical Schema別 |
| A02 | ROUND1_REUSED | AWS | CloudTrail | 現行 | LookupEvents (https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_LookupEvents.html)、Record Contents (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-event-reference-record-contents.html) | EventId/Recipient | ActorとRecipient分離 | 実取得なし |
| A03 | ROUND1_REUSED | AWS | S3／Glue | 現行 | GetTable (https://docs.aws.amazon.com/glue/latest/webapi/API_GetTable.html)、ListObjectsV2 (https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectsV2.html)、HeadObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html)、GetObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html) | Version/Owner/Conditional | Object完全性 | Snapshot別証明 |
| A04 | ROUND1_REUSED | AWS | SSE-KMS | 現行 | KMS (https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)、Permissions (https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html) | Download | 操作別権限 | RC03の実効確認 |
| D01 | ROUND1_RECHECKED | PyPI | pyarrow release files | 26.0.1 | Files (https://pypi.org/project/pyarrow/26.0.1/#files) | cp312 manylinux x86_64、L706–717 | 公開Hash、Trusted Publishing No | 実測なし |
| D02 | ROUND1_REUSED | Apache | PyArrow Parquet | 26.0.1 | core.py (https://github.com/apache/arrow/blob/apache-arrow-26.0.1/python/pyarrow/parquet/core.py) | ParquetFile/iter_batches | Decoder API | 実Decoderなし |
| D03 | ROUND1_REUSED | Apache/CISA | Arrow Release／KEV | 26.0.1 | Release (https://arrow.apache.org/blog/2026/11/03/26.0.1-release/)、KEV (https://github.com/cisagov/kev-data/blob/1f882a9b12d36d6d3d0d29e6b0a02ddba7b501cb/known_exploited_vulnerabilities.json) | Brotli | 上流修正 | 実Wheel適格性別 |
| D06 | ROUND2_NEW | Apache | GitHub Release Assets | apache-arrow-26.0.1 | Release (https://github.com/apache/arrow/releases/tag/apache-arrow-26.0.1)、Release API (https://api.github.com/repos/apache/arrow/releases/tags/apache-arrow-26.0.1) | Asset 704940409,704940421,704940419 | Wheel、個別.asc、.sha512登録 | 署名検証なし |
| D07 | ROUND2_NEW | Apache | Distribution Source | 9e5d6978e9acf372cc989aaaf94e863fe8582c90 | 05-binary-upload.sh (https://github.com/apache/arrow/blob/9e5d6978e9acf372cc989aaaf94e863fe8582c90/dev/release/05-binary-upload.sh)、post-09-python.sh (https://github.com/apache/arrow/blob/9e5d6978e9acf372cc989aaaf94e863fe8582c90/dev/release/post-09-python.sh) | L78–114／39–51 | detached-signとPyPI経路 | 個別Buildの真正性は別 |
| D08 | ROUND2_NEW | PyPA/PyPI | SBOM／Integrity | PEP 770 | Specification (https://packaging.python.org/en/latest/specifications/recording-installed-packages/#the-sboms-subdirectory)、PEP 770 (https://peps.python.org/pep-0770/)、Integrity API (https://docs.pypi.org/api/integrity/) | .dist-info/sboms、File provenance | 任意SBOMと署名制度の区別 | 対象Wheel内部未確認 |

Provider v0.17.0 TagのCommitは`ea6b9df0d6380ab2d66ce36946f7c67e4e48cbb5`。Kibana/Elasticsearch v8.19.0は参考Sourceであって導入済みVersionの認定ではない。

16. Source Evidence Register

全プロジェクトSourceは§1固定Commit。Git Tree recursive listing truncated=false。対象変更候補7 PathのModeは100644。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
M01	APPROVED_SPECIFICATION	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	O-07/O-08/O-23、Governance	pp.1–11	v19.1	環境分離、権限、実行制限
F01	APPROVED_SPECIFICATION	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0.1,U10,C,F,G3,H7,Part II	11–19,125–128,311–687,701–775,799–826,902–910,2264–2288,2496–2511	FINAL v1.0	技術契約優先順位、既存承認範囲
O01	OWNER_APPROVED_DECISION	B11B-POST3-RESEARCH-02	C10,RC06	OD-R09	v1.3	Reference分類・独立性
S01	FIXED_SOURCE	infra/modules/elastic_security_lake_fleet/main.tf	local.namespace,security_lake	1–68	8ef80cb1805117dd061fe36b813c426b99c163c7	単一入口、Package、Policy
S01a	FIXED_SOURCE	infra/modules/elastic_security_lake_fleet/variables.tf	scope,configuration	1–73	fc3e405bc224c07863155b3513783b347c43ff96	Scope、Queue、Role、Management
S02	FIXED_SOURCE	P1	単数Outputs、ingestion candidate	1–43	9978494925c9f7e729a84c08b52fdadac51644ce	有限Mapなし
S03	FIXED_SOURCE	P3	namespace、Lifecycle、security_external、security_analyst、this	3–18,105–183	0823a75211aa2a6c294c8cd6cdd9b647fca77da4	RoleとRuleが単一Index
S03a	FIXED_SOURCE	P2	project,security_rules,security_external_stream	1–17,105–126,144–161	e17ab3c6309db354ae6ecce9891fca0d97857387	既存単数型、検査
S04	FIXED_SOURCE	P4	security_data_stream_name、security_rule_ids、security_rule_candidates	20–35,57–64	5e9bb6582f1aac9e5f4a8a0491c87bc92c275d2a	r.idとrule_idの意味混同
S05	FIXED_SOURCE	P5	environment、project、aws_account_id、elastic、security_lake_kql、module.elastic、Output	11–33,300–351,714–788,830–862	d2898b2d6238d7371c1f3e0fe81ceff8ec75ce0d	M2a、既存KQL、Metadata
S05a	FIXED_SOURCE	infra/services/dev/ca-central-1/external-services/technology-selection-input.tf	expected_scope,selection_bound,vendor_status	12–18,43–76,134–139	e1ec0b85c735cafabbfd4cc802953d059400890e	選択と非活性維持
S05b	FIXED_SOURCE	infra/services/dev/ca-central-1/external-services/versions.tf	required_version,elasticstack	2,36–39	df55de8d13fe03d9d6e07d27637d220f8b9ba831	Terraform ~>1.17.0、Provider ~>0.17.0
S06	FIXED_SOURCE	P6	digest、_MISSING、_boundary、_strict、_anchored	37–43,287,303–331,345–386	48786dbf77ed726cef88a743c07655ed88720d88	既存Canonical・例外・Context
S06a	FIXED_SOURCE	P6	bind_root、_security_profile、_lake_identity、_elastic_input、_lake_comparison、_security_edge	671–771,1964–1991,2041–2217	同S06	E097、E113 v1、READY条件
S06b	FIXED_SOURCE	P6	_profile_inputs_for_version,_storage_refs,_bundle_limit,_bind_bundle,bind_handoff_bundle	1486–1496,1799–1823,4407–4638	同S06	Profile、予約、Digest、再Binding
S06c	FIXED_SOURCE	P6	_sec_hash,_sec_shape,_sec_limits,_elastic_sample_join	4662–4691,5154–5214	同S06	Group境界不足、既存一意性
S06d	FIXED_SOURCE	P6	_elastic_mapping,_elastic_rules	5217–5323	同S06	v1単数、旧KQL、Coverage
S06e	FIXED_SOURCE	P6	bind_elastic_detection	5326–5390	同S06	OFFLINE限定、Join未接続
S07	FIXED_SOURCE	P7	_binder,_offline_environment,_request,_JournalHost,TrustedHandoffHost	446–507,638–780	37a959abf2c87f428c6984d93c39a9c4bb6a0d3a	Reader/Authority注入、Claim限定再確認
S07a	FIXED_SOURCE	P7	_dependent_request,_dependent_prepare	1186–1197,1379–1504	同S07	Scope Gate、Materialization分離
S07b	FIXED_SOURCE	scripts/local-workflow/preflight.py	PLACEHOLDER、git_identity	74–76,325–335	26575f77b29fb49f62b9d285d7ca3931fad9eba6	既存Placeholder・Git確認
S08	ROUND1_REUSED	infra/services/dev/ca-central-1/security-baseline/audit-threat-boundary.tf	security_lake_reference_candidate	297–302,325–370	bf19830f64f31e4717c46fb58a5c2a37688ff5b1	E113 Producer、BLOCKED
S09	FIXED_SOURCE	infra/catalog/interfaces/contracts.json	security-lake-ref、trusted_context、requirements	2390–2640,4794–4957,5515–5528,6820–6825	5f38760998952b373f42203e9913be0371cf1a4e	4 ClassとOFFLINE限定の両立
S09a	FIXED_SOURCE	infra/catalog/ownership.json	writer_catalog CI-INT、GUARD-01	11–35,4402–4431	6699e321f6fa61de519726fad7dc782f547cbba2	単一Writer、変更許可ではない
S09b	FIXED_SOURCE	AGENTS.md	Controlling Policy、Secrets/Live	21–37,121–145	f5fda22fc8c78bddb453b86b1359dde360608e56	最新明示Policy優先、操作禁止
S10	ROUND1_REUSED	kubernetes/gitops/alternatives/eck/resolve_elastic.py	resolve_elastic	49–86	f6554dc78cb0（先頭12桁）	単一入口の意味
前回FINALの旧Binder/Host Blobは現在のBlobとして使用していない。前回FINAL本文は指定Library IDから取得したが、ファイル自体のSHA-256独立再計算は未実施。
17. Unresolved Issues and Blockers
Blocker ID	Related Finding	Classification	Reason／Evidence	Minimum Required Input・Owner・Closure	Impacted Source／Independent Work
RC06-BL01	S06,X01	EXTERNAL_CONTRACT_REQUIRED	S07、Claimなしの失効確認未成立	Security/Host Ownerの実Provider・認証・失効・終了契約	P6/P7。拒否処理は独立可能
RC06-BL02	S01–S06,X02	EXTERNAL_CONTRACT_REQUIRED	F01,E05,E06、実Stack別Asset Schemaなし	Elastic Ownerの独立Reference、正確なAPI/Raw/Canonical/Identity契約	P6。Terraform宣言可
RC06-BL03	S04,S06,X03	EXTERNAL_CONTRACT_REQUIRED	F01,D02、Physical Schemaと原Row Preimage不足	AWS Data/Reader Ownerによる正式Encoding、Mapping	P6。Group/Scalar拒否可
RC06-BL04	S04,S06,X04	EXTERNAL_CONTRACT_REQUIRED	A02,A03,E08、全件境界・Negative不足	Independent ReviewerのSnapshot、全対象、遅延、Group対応	P6。局所Join可
RC06-BL05	S03,X05	EXTERNAL_CONTRACT_REQUIRED	E07、管理権限と独立Readerの衝突	Elastic Security Ownerの既存認可Inventory	P3/P6。ILM宣言可
RC06-BL06	S06,X06	EXTERNAL_CONTRACT_REQUIRED	D06,D07、公開署名は存在するが実資格なし	Host/Supply Chain Ownerの実Launcher、署名検証、資格Receipt	P6/P7。IPC検査契約可
RC06-BL07	U01	UNVERIFIED	D01,D06,D08、個別SBOM未確認	対象Wheelの独立した完全SBOMと実Artifact照合	C05。署名有無との混同不可
C01–C06およびR01–R05は上記と別の独立判定。外部契約が確定しても実環境の合格にはならない。

公式情報の差異：
- CF06-01：PyPIとApache署名。 PyPIのTrusted Publishing No、前回Registryの`has_sig=false`とApache Releaseの`.whl.asc`登録は、配布経路・署名制度が異なる。公開署名Assetの存在について解消。実検証は未成立。
- CF06-02：共通LIVE列挙とE113 LIVE禁止。 共通Schemaの構文上の列挙と個別Interfaceの許容Classは異なる。E113 OFFLINEを維持し、個別v2 SubjectでのみOD-R09を適用することで解消。
- CF06-03：S3 SSE-KMS読取権限。 Round 1 A03/A04でGetObject API Referenceと一般Download権限説明の記載差がある。Operation、Checksum Mode、Key Policy、Bucket Key、実効権限を区別する。RC06単独で追加Grantを要求・許可しない。
- CF06-04：C.3のHit InventoryとF1の全件走査。 Hit対象のRecord Inventoryと無Hit Objectを含む全走査Coverageを分離する。Group Rowsの正式な独立結合はX04。
- CF06-05：C.3の固定FieldとC.4のVersion別Raw Asset。 原文とProjectionを分離する。省略、明示null、空配列、Defaultの相互置換を禁止し、実Version固有Schemaがない状態で万能なSchemaを認定しない。
18. Self-Review and Verification Results
- Round 1 Mandatory Coverage：SA06-B01〜B06の6件をすべて処理。
- Assigned Audit：CR13、CR14、CR16の3件を処理。
- Owner Approval：OD-R09および既存7 Stream、Analyst例外、I07-F19、Qualified Single Decoder方針を適用。
- MASTER POLICY v19.1、FINAL §0.1/U10/C/F/G3/H7、保持されたPart II制約との対応を確認。
- 固定Commit、対象Blob、Mode、Producer/Consumer/Callerを照合。
- 旧単数入口、Role 7、Rule Index 3/2/2、Attachment 1+6の集合を再照合。
- 3 RuleのHCL/Python各固定Literal、展開条件、空白、Quote、括弧、Digest対象を静的照合。
- v1歴史的互換性とv2正の証明を分離。E113をTransport以外の証明に使用していない。
- Raw/Canonical、Reference/Target、Evaluator/Reader、Approval/Mutation、Hit/Populationの分離を確認。
- Group内座標、Group別合計、無Hit、重複、Class/Category条件を再確認。
- 公開個別署名Assetの存在と署名検証結果を分離。
- 共通Journal、他Vendor、KMS、Network、IAM、Writer、State、Activationに無断変更なし。
- Collection/Authority不足をHelperで代替していない。
- 実装、テスト、構文検査、Terraform、実Artifact取得、Decoder実行、実Tenant/AWS接続は未実施。
- 集計は§3の6件、A01の1件、X01–X06の6件、C01–C06の6件、R01–R05の5件、U01の1件の合計25件。
19. Errors and Deviations
- PyPI Integrity APIの対象Wheel個別Provenance URLは利用した公開参照経路で取得できなかった。HTTP 404または公開非対応と断定していない。制限回避なし。
- Provider内部の候補Path internal/clients/id.goは404。正式な`internal/clients/composite_id.go`、Detection Rule実Sourceで該当処理を確認した。
- 実Stack Version、正式なRaw Asset Schema、Reader供給、独立Baseline、Physical Schema、Population、Artifact Qualificationは未確認。
- 既存の前回FINALに明記されていないField名、Literal、物理Encoding、Authority発行Schemaを正式採用値として補完していない。このためEvidence v2の全Producer/Consumer契約の完全確定には§11の不足が残る。
- 旧指定仕様書の本文と固定Sourceを参照したが、仕様書ファイルの独立Hash再計算、実Checkout照合は未実施。
- 調査範囲逸脱、Repository変更、ファイル作成、実装、テスト実行、外部Vendorへの直接連絡、実環境操作：なし。
20. Final Research Status

集計対象は本Roundの独立判定25件。Round 1の30件の再集計ではない。
Classification	Count
ALREADY_SATISFIED	1
SOURCE_READY	6
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	6
ENVIRONMENT_CHECK_REQUIRED	6
RUNTIME_EVIDENCE_REQUIRED	5
UNVERIFIED	1
Total	25
- Assigned Round 1 Candidates：6
- Candidates Confirmed：0（Delta StatusがCONFIRMEDのみの候補）
- Candidates Refined：5
- Candidates Corrected：1
- Candidates Still Blocked：0（元の6件の局所Source契約に限定）
- Newly Identified Source Candidates：0（既存6件の精緻化に包含）
- Existing Owner Decisions Applied：OD-R09。既存Analyst例外・I07-F19・Qualified Single Decoder承認を保持
- New Owner Decisions Required：0
- Remaining Public Research：今回許可された対象のうち、追加公開調査だけで確定できる重要事項なし。対象Wheelの個別SBOMは公開確認不能であり、C05へ分離
- Remaining Fixed Source Research：今回の固定Commitで解消可能な担当範囲の重要事項なし
- Remaining External Contracts：6
- Remaining Environment Checks：6
- Remaining Runtime Evidence：5
- Remaining Unverified：1
- I07-A：PARTIAL_COHERENT
- X08：PARTIALLY_RESOLVED
- Decoder：NOT_QUALIFIED
- Runtime：RUNTIME_NOT_VERIFIED
- Activation：NOT_PERMITTED
- Implementation Authority：CLOSED
- Governance Modification Authority：CLOSED
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

担当6件の局所実装契約、CR13のKQL、CR14のClass境界、CR16の共有変更要求、Row Group単位の検証条件を具体化した。正式なReaderと独立Authority、実Stack別Installed Asset Schema、全件Population、物理Schemaと原Record Digest、Worker・Artifact適格性は、今回の静的調査だけでは成立しない。これらを未成立のまま維持し、v2のPositive Proof、実行許可またはActivationを認定しない。
RC04／SA04｜Helix Native Timestamp・Runtime Budget・Source Contract Closure

1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-02
Research Round	2
Task ID／Subagent ID	RC04／SA04
Assigned Scope	X02、I04-A／I04-B、I03-C／Dとの接点
Related Round 1 Report	B11B-POST3-RESEARCH-01、SA04-T04 §3〜14、SA01 Authority、SA03 Transport
Historical Findings	B11B-V05、V06のRoute／Credential接点
Related CR IDs	CR08、CR16、CR18
Related OD-R ID	OD-R04
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Branch	claude/preimpl-option-c-20261211
Fixed Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
調査日	2026-12-16
Execution Status	READ_ONLY_RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES
取得資料：
- 今回のMASTER EXECUTION INSTRUCTION v1.3、全5,297行。
- MASTER POLICY v19.1の関連統制。
- Batch 11B-3 FINAL v1.0、Part I §0、§2、§4〜6、Appendix B、G1〜G3、H6、Part II R6、Delta 03／05、Helix State／Time契約。
- 指定Round 1報告の担当範囲および依存箇所。
- 指定CommitのForwarder、Adapter、Binder、選択Root、Alarm、Rule、Ownership。
- BMC Helix Operations Management 26.2、Portal 26.4、AWS、Python 3.13、RFC公式資料。
取得不能・対象外：実Tenant、実際のAuthority供給契約、実Deployment、Credential、実行時SDK設定、実測Latency、実Checkout。今回は実環境取得を実施していない。

2. Executive Summary
1. Round 1の6件は、防御的なSource比較部分について全件SOURCE_READYを維持する。実効Authority、実Tenant互換性、Runtime合格は含まない。
2. SA04-C10のOwner判断はOD-R04により解消。認証済みNative Eventの2 Fieldだけに末尾`+0000`の正規化を認め、Envelopeの原文精度を保持して比較する。
3. 現行Handlerは時刻NormalizerをINGRESS認可より先に呼んでいる。例外を現行位置へ単純追加してはならない。認証境界と解析順序の協調変更が必要。
4. AWSの現行Composite Alarm公式例には`detail.alarmTags`および`detail.alarmTagsStatus`が存在する。現行Normalizerは両方を拒否する。時刻問題の解消だけで、その公式例全体の受入を保証できない。Tag propagationと通常のResource tagsは別設定である。
5. CLOSE成功経路はHelix HTTP 7回、GetSecretValue 4回、DynamoDB GetItem 6回、PutItem 3回、合計20回の明示的な外部操作を含む。Authority内部の通信、SDK再試行を含めた最大実通信回数は未確定。
6. 既存30秒内の完了保証は成立していない。残時間確認の局所補強は可能だが、Mutation開始の十分条件には外部Latency・Rate・SDK契約が必要。
7. 185秒、Batch Size 10、Window 5秒、Concurrency 2、既存3状態、6 Disposition、非TTL Watermark、単一PATCH応答、既存Guardを維持する。
3. Round 1 Candidate Closure Register
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA04-A04	RC04-S01	SOURCE_READY	SOURCE_READY	CONFIRMED	B01,F1,F3	EC04-01
SA04-A05	RC04-S02	SOURCE_READY	SOURCE_READY	REFINED	B01,F3,P01	EC04-01/02
SA04-A06	RC04-S03	SOURCE_READY	SOURCE_READY	REFINED	B01,B03,W07,F3,D2	EC04-01/02/03
SA04-C05	RC04-S04	SOURCE_READY	SOURCE_READY	REFINED	F4,F5,W04,W05	EC04-03/05
SA04-C07	RC04-S05	SOURCE_READY	SOURCE_READY	REFINED	D2,D3,D4,F2	EC04-02/03/04
SA04-C11	RC04-S06	SOURCE_READY	SOURCE_READY	REFINED	F2,P02,T01	RC04-N01
別管理：
- RC04-N01：SA04-C10から派生したOD-R04限定例外・認可順序。SOURCE_READY、RESOLVEDは静的契約のみ。
- RC04-N02：SA04-D04から派生した残時間不足時の未着手Record制御。SOURCE_READY、NEW_FINDING。
- 実効Authority供給、端から端までの数値予算は独立した外部契約不足のまま。
4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR08	Native形式と厳密UTC検査の衝突	公式Composite例、Python、R6、実Handler順序	専用2 Field、原文精度、同一UTC秒、認可先行	PARTIALLY_RESOLVED	W08,W15,P02,F2,F6	Native真正性、Tag propagation、実イベント形状
CR16	Binder／Adapter共有変更競合	E139、E140、H Closure、実Caller	Helix MetadataとBaselineのみRC04。共通Signature変更なし	REFINED	D1–D4,M1	RC03のPolicy／Transport、RC05のNetwork
CR18	Lambda 30秒に対する処理量未確定	全成功経路、SDK、残時間、Partial Failure	明示的呼出数・必要予算式・未着手処理を確定	PARTIALLY_RESOLVED	F3–F6,M1,M2,W01–03,W14,P03	EC04-06、実測、実SDK設定
5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R04	認証済みCloudWatch Native限定のUTC表現・Envelope精度対応	既存Generation・PK/SKを変更せず実現可能	専用2 Fieldのみ、同一UTC秒のみ、別秒逆転拒否	認証済みIngress、実際のEvent契約、実観測	No
SA04-C10の旧OWNER_DECISION_REQUIREDは維持しない。OD-R04は任意のAWS Field追加、未認証時の例外、Permission変更、Activationを承認したものではない。
6. Detailed Technical Findings

RC04-S01｜POST応答

対応：SA04-A04、X02、I04-A/B、B11B-V05。SOURCE_READY。

現状F1は`str(doc.get("statusCode")) == "200"およびposition == 1`を使用する。整数200、boolean True、Decimal相当の数値が意図せず通る余地がある。

B01の26.2 ingestion成功例は位置番号を1から付与し、応答全体と個別結果を区別する。207は部分結果である。1件のみ送信する現行Clientには§7の限定成功Schemaを適用できる。

既存Single PATCHの4 Field契約とは別物。CREATEの`results`をPATCHへ流用しない。

RC04-S02｜msearch応答

対応：SA04-A05、X02、I04-B、B11B-V05。SOURCE_READY。

F3はnested status、timed_out、Shard数、総数、5つの実イベント属性を比較するが、root status、各Container型、矛盾するerror情報、skippedの整合性を十分比較していない。

B01のraw document成功例ではroot statusとnested statusはいずれも整数200。_shards.total=10, successful=10, skipped=7, failed=0の例がある。skippedを一律0とする設計、またはsuccessfulからskippedを再減算する設計は採用しない。

Restricted userの先頭50グループ制約は維持。検索結果単独では完全なVisibilityを証明しない。

RC04-S03｜Credential Metadata

対応：SA04-A06、X02、I04-A/B、B11B-V05、V06接点。SOURCE_READY。

F3の`"AWSCURRENT" in doc["VersionStages"]`は文字列等を排除しない。Mutation Keyの3要素性だけではTenant不一致を排除しない。

W07のVersionId長32〜64、VersionStages配列1〜20、各Stage長1〜256を追加の正式根拠として採用できる。B01のAPI Key組成とB03のLOGIN Identityを別々に比較する。Version固定取得と実際の使用・失効の証明は別である。

RC04-S04｜Revision／Proof

対応：SA04-C05、X02、I04-B、B11B-V05。SOURCE_READY。

F4は1書込みごとの上限を確認する。F5のMutationはClaim、ACCEPTED、Terminalの3更新を必要とする。残容量1または2でClaimを許すと、途中で更新不能な非TTL行を残す。

既存`reconciliation_sha256`は書式確認だけでは不足する。既存Generation、accepted ID、Tenant、期待状態から再計算する。CLOSE途中のProofは、最終CLOSEDを確認するまではOPENのProofである。

RC04-S05｜Baseline

対応：SA04-C07、X02、I04-B、I03-C/D、B11B-V05/V06接点、CR16。SOURCE_READY。

D3はBaselineの11 Field、Ownershipの11 Field、H Closure、Tenant digest等を検査するが、baseline_transition_utcの実在日時と観測時刻の関係、Reader ID型、Writer非空性が不足。

D2のCredential Stage比較を同一条件にする。owner_review_ref in evidence_refsは独立したReviewの内容を証明せず、visibility_receiptのtruthy判定も完全性を証明しない。既存文書消費集合を破る独自Schema追加は行わない。

RC04-S06／N01｜時刻と認証順序

対応：SA04-C11／C10、X02、I04-A/B、B11B-V05、CR08、OD-R04。SOURCE_READYは解析・呼出順序の範囲。

旧結論：C11は厳密化可能、C10はOwner判断待ち。

新根拠：OD-R04、W08、P02、T01およびF6。F6では`_normalize_helix_record`が653行、Authority取得が656行、INGRESS確認が658行である。

更新結論：既存UTC Parserの厳密化とNative専用例外を分け、INGRESS認可を例外適用前へ移す。既存`require_current(route,"INGRESS")`がRoute認可しか確認しない場合、それだけで個別Eventの真正性を認定してはならない。

追加差分W15：Tag propagation有効時、現行の`detail`閉集合は公式イベントを拒否し得る。固定Alarm宣言の`tags`が存在することだけでPropagation有効とは判定できない。OD-R04に含まれないため、この調査でField受入を拡張しない。

RC04-N02／EC04-06｜処理予算

対応：SA04-D04／D05、X02、I04-A/B、I03-C/D、B11B-V05、CR18。

既存`_budget`は残時間から4秒を引き、1秒以上を要求する。呼出箇所はClaim直前とHTTP直前であり、各DynamoDB操作、Credential取得、残Record開始、Cleanup全体の期限制御ではない。

残時間不足による新規Record処理停止はSOURCE_READY。最大Latency、許容Rate、SDK実設定、実効的なMutation開始最低時間はEXTERNAL_CONTRACT_REQUIRED。30秒完了実証はRUNTIME_EVIDENCE_REQUIRED。

7. Confirmed Source Implementation Contracts

7.0 共通拘束
- C＝`53b654884e472e1f8029566f771d23cb9a6ff5fb`。
- F＝`ops/lambdas/event_forwarder/forwarder.py`。PR-O／O4、EXCLUSIVE候補。変更目的はHelix専用防御的比較と期限拒否。
- D＝`scripts/ci/draft_interface_binding.py`。CI-INT、EXCLUSIVE候補。変更目的はHelix専用Offline比較。
- M＝`infra/modules/event_integration_adapter/main.tf`。RC04は数値と既存制約の参照のみ。変更要求なし。
- Source上の変更候補は次回の対象別変更権限が必要。前回権限の流用不可。
- すべて必須Fieldは明記した例外を除き非null、欠落時Defaultなし。Strict JSON、UTF-8、重複Key・非有限数・過大・不正形状の拒否を維持する。
- Forwarder既存`_need`／`Permanent`／`RetryLater`、Binder既存`require`および拒否境界を使用する。例外本文、Secret、Token、Response本文のログ出力禁止。
- Authority失効、Generation不一致、期限切れ、競合、Visibility不完全の場合、肯定的な処理へ進めない。HTTP送信後の不明結果は未送信ではない。
- 非Helix、PagerDuty、Generic、既存Resource Address、既存実行Role、Journal、Approval、Disabled状態は変更対象外。
7.1 RC04-S01｜Atomic Group H-API

対象：F1 _check_bmc_response(response)、Caller F3 _helix_request(...,"CREATE",...)、Consumer F5。

Interface変更なし。HTTP 200かつ65,536 bytes以下の単一JSON objectのみ。
Field	必須型・値
responseTimeStamp	type(x) is int、x > 0
statusCode	"str、""200"""
statusMsg	"str、""OK"""
results	list、長さ1
results[0]	dict、正確にposition/id/status
position	type(x) is int、1
id	str、既存`_event_id`合格
status	"str、""SUCCESS"""
rootは上記4 Fieldのみ。idは`[A-Za-z0-9_.:@-]{1,256}`、.／`..`拒否。空白除去で救済しない。

処理順序：HTTP status→サイズ→Strict JSON→root型・集合→個別結果→ID→既存のClaim再読→OPEN_ACCEPTED CAS。

HTTP 207、複数結果、位置不一致、SUCCESS/FAILURE混在、数値statusCode、boolean・浮動小数position、余分なField、空ID、重複Keyは拒否。成功出力は検証済み`str`のaccepted IDだけ。応答のみでOPEN確定不可。

PATCHはF5:590–594の既存`responseTimeStamp,statusCode,statusMsg,successfullEventIds`完全一致を維持する。
7.2 RC04-S02｜Atomic Group H-API

対象：F3 _helix_readback(transport, context, generation, ident, closed)。既存Caller _helix_transition／`_reconcile`。Signature変更なし。

入力：
- generation＝内部導出済み`[0-9a-f]{64}`。
- ident＝既知の検証済みaccepted ID。
- closed＝厳密なbool。
- 既存LOGIN→SEARCH、同一Origin、独立Reader。statusや時刻で結果を隠すFilterを追加しない。
- size=2、source_identifier.keyword:とGenerationの結合、既存sort・script_fieldsを維持。
応答比較順序：
1. HTTP 200、262,144 bytes以下、Strict JSON。
2. root dict、status厳密な整数200、responses list長1。
3. row dict、status厳密な整数200、timed_out is False。
4. root／rowに`error`があれば拒否。errorsが存在する場合は`is False`のみ。部分取得、打切り、未消化の継続結果を示す情報があれば拒否。
5. _shards dict。total、successful、failedは厳密な整数。total == successful > 0、failed == 0。skippedは存在時のみ厳密な整数、0 <= skipped <= successful。失敗情報との矛盾を拒否。
6. hits、hits.totalはdict。relationは`"eq"、valueは厳密な非負整数。hits.hits`はlist。肯定成功はvalueと配列長がともに1の場合のみ。
7. hit、_sourceはdict。単一の`source_identifier`、_tenant_id、_identifier、class、statusをそれぞれGeneration、Reader Tenant、ident、EVENT、期待する`OPEN`／`CLOSED`と完全一致比較。
8. _id、表示名、message、類似検索等による代用不可。仕様上の記述的な追加FieldはIdentityへ使用しない。新しい結果意味を持つ未対応形式は版別契約まで肯定不可。
結果	判定
0件＋完全Visibility	当該観測時の一致なし。既知IDの調停成功でなく、再送根拠でもない
0件＋Visibility不足	不明。不存在認定不可
1件＋全Identity一致＋Coverage成立	期待状態のProof候補
1件＋Identity不一致	競合・対象外
複数件	一意性不成立
Partial／Timeout／切捨て／不完全ページ	照合不能
401／403／取得不能／Error	認証・取得不成立。Mutation再送禁止
既存の単一検索で一意性を確定できなければ拒否する。無制限Pagination、最初の1件採用、新規Pollingを追加しない。

成功出力は既存`_hash([generation,ident,tenant_id,status])`。未対応のTenant表現はEC04-01、VisibilityはEC04-02。Source側には実権限の成立を擬制しない。

7.3 RC04-S03｜Atomic Group H-CREDENTIAL

対象：F3 _get_vendor_secret(client,purpose,arn,version)、_helix_request(transport,action,data,context,ident=None,bearer=None)、D2のE139内2 Secret Metadata比較。Signature変更なし。
1. Authorityの`reader_version`／`writer_version`を各Purposeに固定する。期待VersionIdは非空str・32〜64文字。ARNはF2のScope別完全一致、Mutation／Readback別ARN。
2. GetSecretValueは既存の正確なSecretIdと`VersionStage="AWSCURRENT"を維持し、同一承認VersionIdをVersionId`にも指定する。AWSは両指定時に同一Versionを要求する。Stage変更時の別Version取得を許さない。
3. 返却ARN・VersionId完全一致、VersionStagesはlist長1〜20、全要素str長1〜256、重複なし、AWSCURRENTが正確に1回。SecretBinary存在拒否、SecretStringはstr。
4. readは既存`access_key,access_secret_key`だけのStrict JSON、各`[!-~]{1,4096}`。mutateは既存の印字可能ASCII 1〜4096、::区切り非空3要素。先頭要素は`route["readback"]["tenant_id"]`と完全一致。
5. Tenant、Version、固定Origin、Purposeの確認後にだけAuthorizationを生成。LOGINの`tenant_id,user_id,principal_id`は承認済みReaderと一致。json_web_tokenのみを同一OriginのSEARCHでBearer利用。refresh token、Credential cacheの使い回し、別Originへの転送は禁止。
6. 取得前とHTTP直前に`require_current(route,action)`を維持。Versionの再照合、失効・Rotation判定に必要な実AuthorityはEC04-03。API取得直後にStageが移った可能性をMetadataだけで否定しない。
D2側は`current_version_id`と`version_stages`に上記と同じ型・範囲・重複条件を適用する。secret_arn,key_arn,owner_identity_sha256,current_version_id,version_stages,credential_purpose,tenant_identity_sha256,permission_receipt_sha256の既存集合を維持。両Purposeは非空の異なるstr。正式なProducer列挙値が未供給の場合、勝手に文字列を発明せず、独立した用途対応証明を受入条件とする。

現行Metadataの`key_arn`はField自体を省略せず、許可されたAWS-managed暗号化の独立証明がある場合のみnullを扱う。新規IAM・Secret取得経路を追加しない。

静的受入：Stageが文字列、空配列、重複、AWSCURRENTなし、別Version、別Tenant、用途・ARN不一致ならHeader構築／送信前に拒否。秘密値はEvidence・出力へ保存しない。

7.4 RC04-S04｜Atomic Group H-STATE

対象：F4 _get_lifecycle(table,key)、_put_lifecycle(table,old,new)、F5 _helix_transition(event,route,table,transport,context)、_reconcile(table,row,transport,context)。

既存PK=`dedupe_key`、SK=`status`、固定SK値`lifecycle-v1`を維持。14 Field：

dedupe_key,status,revision,generation,generation_sha256,last_event_id,last_transition_state,last_transition_utc,open_transition_utc,disposition,claim_id,accepted_event_id,reconciled_event_id,reconciliation_sha256

nullable値は明示的NULL。expires_at禁止。MAX=`2**63-1`。既存正整数／厳密な整数Decimal変換、Strong Readを維持。
遷移	必要残Revision	判定時点
行なし初回OPEN	3、旧値0	Claim前
CLOSED→再OPEN	3、generationもMAX未満	Claim前
OPEN_RECONCILED→CLOSE	3	事前Readback・Claim前
Watermarkのみ	1	CAS前
ACCEPTED→Terminal	1	再調停Readback前
Terminal同一Transition	0	検証済みの場合のみACK
CLAIMED不明	自動前進なし	独立調停待ち
新規Mutationは`old_revision <= MAX-3`。Claim確定後、送信直前にも当該Claim revisionが`<= MAX-2`であることを保証。ACCEPTED CAS後は`<= MAX-1`。容量不足を送信後まで先送りしない。

Proof再比較：
- 旧Generation digestをIncident・open_transition_utcから再計算した直後、重複ACKや分岐より前に適用。
- OPEN_CLAIMED／OPEN_ACCEPTED：reconciled_event_idと`reconciliation_sha256`はNULL。OPEN_CLAIMEDのaccepted IDもNULL。
- OPEN_RECONCILED／CLOSE_CLAIMED／CLOSE_ACCEPTED：既存Proofの期待状態はOPEN。
- CLOSED：既存Proofの期待状態はCLOSED。
- Proofありの場合は`reconciled_event_id == accepted_event_id`および`_hash([generation_sha256,accepted_event_id,tenant_id,expected_status])`の完全一致を要求。
- 新しいTerminal Proofは別Readerによる今回の一意な実効状態照合で生成する。既存Proofの再計算だけで実効状態を認定しない。
Claim・ACCEPTED・Terminalの各Putは既存のFull Item Conditional Putと直後の全行Strong Read一致を維持。既存条件はrevision、generation、generation_sha256、disposition、claim_id、last_transition_state、last_transition_utc。新規行はPK/SK不存在。

既存3状態連続性：
- 初回ALARMは独立したincident-free predecessor必須。行なしOK／INSUFFICIENT_DATAは保留。
- OPEN_RECONCILED→INSUFFICIENT_DATA→ALARMは同一GenerationでWatermarkのみ。
- OPEN_RECONCILED→OKは既知ID確認後にCLOSE。
- CLOSED→INSUFFICIENT_DATA→OKはWatermarkのみ。
- CLOSED→ALARMは再Baseline確認後に新Generation。
- CLAIMEDは引継ぎ・再送禁止。ACCEPTEDは同一Transition・IDの読取専用調停のみ。
- CAS不明、再読不一致、Proof競合、Overflowは肯定更新・無断修復・Claim奪取を禁止する。
7.5 RC04-S05｜Atomic Group H-BASELINE

対象：D3 _helix_route_binding、D2 _notification_source_inputのE139 Metadata。既存Interfaceは§9。変更範囲はHelix専用比較のみ。

Baselineの既存必須11 Field：

scope,route_id,tenant_identity_sha256,alarm_arn,baseline_state,baseline_transition_utc,legacy_inventory_document,owned_incident_inventory_document,observed_at,valid_until,owner_review_ref

Ownershipの既存必須11 Field：

tenant_id,route_id,writer_principal_id,reader_principal_id,reader_user_id,writer_permission_document,reader_permission_document,visibility_document,exclusive_writer_document,observed_at,valid_until

比較契約：
1. 既存の`helix-route-security-offline-v1`、schema_version厳密整数1、署名・取得経路とは独立したraw digest、Canonical digest、既存Context、Approval、Evidence参照を維持。
2. expected_scope、DEV、ca-central-1、consumer_commit/tree、selection_payload_sha256、profile_binding_sha256、bundle_sha256、notification_inventory_sha256を同一世代に拘束。HのE033/034/035/036/065/066/067/138/139/140＋選択済みE136/137の非空集合を維持。
3. 各Edgeのsource_commit、source_tree、state_identity、payload_sha256、input_sha256、prerequisite_bindings_sha256を既存比較結果と照合。自己申告READY禁止。
4. baseline_transition_utcはASCII固定`YYYY-MM-DDTHH:MM:SS.ffffffZ`のstr。実在日時を検証し同一6桁UTC表現へ戻して一致。秒精度の観測時刻を切捨てて救済せず、baseline_transition_utc <= observed_at <= now < valid_until。既存共通`instant()`の意味は変更しない。
5. Baseline／Ownershipの`observed_at,valid_until`は既存UTC秒精度を維持。Helix局所でASCII固定幅と再表現一致を確認。Approval・Evidence・各Permission Receiptの有効期限を個別に満たすこと。失効情報の真正な供給はEC04-03/04。
6. route_idは`helix`。baseline_stateはOK／INSUFFICIENT_DATA。alarm_arnはE067 singletonの唯一の実Alarm。初回・再OPENの実predecessorとは状態とUTC時刻の両方で一致が必要。
7. tenant_id,reader_user_id,reader_principal_idは`[A-Za-z0-9_.:@-]{1,128}`。writer_principal_idは空白のみでないstr、Readerと異なること。正式なWriter固有文法は捏造しない。
8. digest(owner["tenant_id"])はBaselineおよびE139両Secretのtenant_identity_sha256と完全一致。E140の単一承認Hostと同一HTTPS Origin、Route config digest、Permission／Visibility／Baseline raw参照を維持。
9. 既存の`{evidence_ref,raw_sha256,canonical_sha256}`を正確に比較。Rawは元bytes、Canonicalは既存`digest()`の非ASCII保持・キー昇順・空白なしJSON UTF-8。参照重複、未消費、別Bundle予約済み参照の再利用禁止。
10. 旧・現行InventoryともにAlarm／Tenant一致、incidents空配列、Visibility証明を要求する。ただし空配列とtruthyなReceiptだけでは独立した不存在証明にならない。
出力：既存のOffline subject、SECURITY_BOUND_OFFLINE、activation_permitted=Falseのみ。owner_review_refの実Review内容・失効・完全性およびReader／Writerの実効分離は正式契約なしに追加Fieldを作って埋めない。

7.6 RC04-S06／N01｜Atomic Group H-TIME

対象：F2 _utc(value)、_normalize_helix_record(record,route)、F6 handler。R6の既存UTC出力とLifecycle再読互換性を維持。

一般入力契約
- strのみ。ASCII [0-9]、全文一致。前後strip禁止。
- 年4桁、月日2桁、T、時分秒各2桁。時00〜23、分秒00〜59。
- 小数なし、または`.`と1〜6桁。7桁以上、コンマ、空小数部を拒否。
- Zまたは既存R6の`±HH:MM`。Offset時00〜23、分00〜59。既存の正式なOffsetをUTCへ変換する。新たな非UTC形式は追加しない。
- UTC換算前後ともPython 3.13の実在日時範囲内。Timezoneなし、うるう秒60、無効日付、UTC換算Overflowを拒否。
- 出力はUTCの6桁小数秒＋`Z`。小数の右側をゼロ補完し、丸め・切捨て禁止。年も必ず4桁。datetime.isoformat(timespec="microseconds")相当の固定幅表現を使い、UTC suffixだけを`Z`へ置換する。
- Lifecycle／Baseline保存値はCanonical再表現に完全一致すること。一般Parserへ`+0000`を追加しない。
Native専用適用順序
1. delivery_mode == "bmc_helix_v2"、_helix_routeによる固定Scope・Queue・Alarm・Origin・Readerの確認。
2. 既存SQS recordの`eventSource="aws:sqs"`、Queue ARN、Region、messageId、body上限、Strict JSONを検査。
3. Envelopeの既存閉集合、version=`"0"、UUID、source="aws.cloudwatch"、detail-type="CloudWatch Alarm State Change"、Account／Region、resources singleton、alarmName完全一致。replay-name`、SNS wrapper、任意正規化入力、別Alarmを拒否。
4. state／previousStateの既存Field集合と3状態を検査。ここまでの構造検査は認証ではない。
5. 認証済みの既存Runtime AuthorityによるINGRESS確認を、時刻例外の適用より前に置く。正確なRule・Queue・実行主体・Generation・発行元の証明を欠く場合は拒否。任意のイベント内フラグ、環境変数、Callerのboolで許可しない。
6. detail.state.timestamp、detail.previousState.timestampだけに、一般文法のUTC suffixを`+0000`とした全文一致を追加する。一致時だけ末尾5文字を`+00:00`へ置換し、一般Parserへ渡す。body.time、Baseline、保存行、reasonData、muteDetail、他Vendorには適用しない。
7. Envelope原文に小数部が存在したかを正規化前に保持する。.000は小数部あり。UTC化後の値から原文精度を逆推定しない。
8. UTC換算後のprevious=P、current=C、Envelope=E、信頼時刻=Nとする。P < C必須。通常は`C <= E`。例外は、認証済みNativeかつEnvelope原文に小数部がなく、CとEが同じUTC年月日時分秒の場合だけ。E < Cが別秒なら拒否。
9. C <= N+60秒および`E <= N+60秒`を両方要求する。例外によって未来時刻上限を小数秒分拡張しない。
10. 返却型は既存`{arn,title,state,prior,stamp,previous,event_id}`。stamp／previousは精度保存済みCanonical UTCであり、秒比較用の値を返さない。
Caller変更要求：現行F6のAuthority取得をNormalizerより前へ移す。専用Normalizerへ必要なAuthority参照を必須keyword-only引数として渡し、構造確認後、例外処理前に既存INGRESS確認を行う。既存の未認証2引数経路を例外許可経路として残さない。_utc(value)、共有Binder Signatureは変更不要。実際の認証供給はEC04-03。
Timestamp Acceptance Matrix

以下は設計上の期待結果。実行テストではない。時刻以外の必須条件は成立しているものとする。
入力・条件	期待判定
正しい`...45Z`	許容、.000000Z
正しい`...45.394+00:00`	許容、.394000Z
認証済みstateの`...45.394+0000`	許容、.394000Z
認証済みpreviousStateの`...14.552+0000`	許容、.552000Z
Envelopeの`+0000`	拒否
未認証・非AWSの`+0000`	拒否
+0900、-0000、+0030	Native例外対象外、拒否
既存の有効な`±HH:MM`	R6どおりUTC換算。例外追加ではない
E=`...45Z`、C=`...45.394Z`	認証済みNativeだけ許容
E=`...45.000Z`、C=`...45.394Z`	拒否
E=`...45.394Z`、C=`...45.394Z`	許容
E=`...45.395Z`、C=`...45.394Z`	許容
E=`...45.999Z`、C=`...46.000Z`	拒否
CがPより古い／同時刻	拒否
CまたはEが信頼時刻＋60秒超	拒否
正常な小数1桁／6桁	ゼロ補完／そのまま
7桁以上の小数	拒否
月00／13、日00、4月31日、平年2月29日	拒否
時24、分60、秒60	拒否
Offset +24:00、+01:60、Timezone欠落	拒否
Timestamp欠落、null、boolean、数値	拒否
非ASCII数字、余分な文字、末尾Whitespace	拒否
同一Generationの同一最新Transition	Terminalは検証後ACK、ACCEPTEDは限定調停、CLAIMEDは拒否
同時刻異状態、古いTransition、前状態不一致	拒否
別SQS ID／Event IDで同一Transition	新規Mutationの根拠にしない
alarmTags／`alarmTagsStatus`が存在	現行閉集合では拒否。今回の時刻例外を流用しない
Generation不変条件：

incident = SHA256(canonical UTF-8 JSON ["helix-incident-v1",project,environment,partition,account_id,region,alarm_arn,tenant_id])

generation_sha256 = SHA256(canonical UTF-8 JSON ["helix-generation-v1",incident,open_transition_utc])

open_transition_utcは実際のALARMのCanonical時刻。Envelope、OK、MessageId、受信時刻、丸めた秒を用いない。同じ絶対時刻の`Z`、+00:00、認証済み`+0000`は同一Generation。同一秒内の異なる実Transitionは区別する。

7.7 RC04-N02｜Atomic Group H-DEADLINE

対象：F3 _budget(context)、F5 _helix_transition／`_reconcile`、F6 handlerのHelix専用分岐。

確定可能な変更：
- 現行4秒Reserve＋1秒最低条件を維持し、新規Record開始前にも適用する。
- get_remaining_time_in_millis()が取得不能、不正値、残り5,000ms未満なら、新しいHelix処理を開始しない。
- 当該Recordと全未着手Recordの有効なmessageIdを、それまでの失敗集合へ追加し、同一IDを重複させず`batchItemFailures`を返す。処理済み成功Recordを未着手として返さない。
- 有効なmessageIdを構築できない場合、架空IDや成功応答を作らない。部分失敗を正しく表現できなければInvocation失敗として扱う。
- 新規Claim／事前Lookup／Mutation用Credential取得／送信前に残時間を再確認する。既存HTTP直前確認を後退させない。
- 送信済みまたは送信有無不明の場合、時間不足を理由にClaimを消去しない。ACCEPTED永続化に必要な予算と、次の新規Operationの開始予算を同一視しない。
- Generic／PagerDutyの既存挙動、外部API、Mapping、Timeoutは変更しない。
これは明らかな残時間不足を拒否する必要条件であり、5秒でMutationが安全に完了するという十分条件ではない。数値化された追加予算をEC04-06なしにSourceへ埋め込まない。

7.8 CR18｜Lambda Runtime Budget構造分析

M1/M2/O2：Timeout 30秒、Visibility 185秒、Batch Size 10、Window 5秒、Maximum Concurrency 2、HTTP Timeout module既定5秒・許可範囲1〜10秒。対象Rootの現行呼出はHTTP Timeoutを上書きしない。

F6は単一Invocation内でRecordを直列処理する。Concurrency 2は別Invocationを含むMapping上限であり、1 Invocation内の並列化ではない。
処理	実Caller・順序
1 Event受領	handler、config取得、DynamoDB resource/Table作成、Records反復
2 Document Validation	_helix_route、_normalize_helix_record
3 Authority	現行はNormalizer後にINGRESS、Strong Read後にTRANSITION。N01で例外前へ変更要求
4 Credential	初回Secret Client準備。実Secret取得は各LOGIN／CREATE／CLOSE直前
5 DynamoDB Read	_get_lifecycle Strong Read
6 Claim	条件付きPut＋Strong Read
7 Baseline	初回／再OPENの`require_incident_free`は実際にはClaim前。Provider内部未接続
8 JWT LOGIN	各ReadbackでGetSecretValue後にLOGIN
9 msearch	各LOGIN直後に1回
10 Mutation	OPENはCREATE 1回。CLOSEはClaim前後のOPEN再照合後にPATCH 1回
11 Accepted ID	Claim再読、ACCEPTED Put＋Strong Read
12 Independent Readback	_reconcileからLOGIN＋SEARCH
13 State確定	Terminal Put＋Strong Read
14 Journal／Watermark	既存Lifecycle行で管理。Workstation Journal呼出なし
15 Partial Failure	例外時にmessageIdをfailure集合へ追加
16 終了	EMFと`batchItemFailures`返却。明示的な全体Cleanup Deadlineなし
明示的な成功経路の論理呼出数：
経路	Helix HTTP	GetSecretValue	GetItem	PutItem	合計
初回／再OPEN	3	2	5	3	13
CLOSE	7	4	6	3	20
既存ACCEPTED再調停	2	1	2	1	6
Watermarkのみ	0	0	2	1	3
Terminal重複ACK	0	0	1	0	1
10件の保守的上界	70	40	60	30	200
OPENのHTTP内訳はCREATE＋LOGIN＋SEARCH。CLOSEは事前LOGIN/SEARCH、Claim後LOGIN/SEARCH、PATCH、事後LOGIN/SEARCH。OPENはINGRESS＋TRANSITION＋各HTTP前後の認可6回＋incident-free 1回、CLOSEはINGRESS＋TRANSITION＋各HTTP関連認可14回。これらはAuthorityメソッドの呼出数であり、実ネットワーク回数ではない。

10件×20回は1Record最大を積算した保守的上界。単一Incidentの連続した正常遷移として10連続CLOSEが成立するとの主張ではない。例えばOPEN/CLOSEを5組連続して完了する場合でも論理呼出数は165回である。実際のSDK再試行、Credential Provider、DNS/TLS、Authority内部通信、競合は別で、実通信の確定上限はない。
予算式

以下は必要な外部契約から供給する上限。実測した値ではない。
- G＝Strong Read 1回、P＝Conditional Put 1回、S＝GetSecretValue 1回。
- L＝LOGIN、Q＝SEARCH、C＝CREATE、U＝PATCHの各全処理上限。
- A_o,A_c＝各経路のAuthority・Baseline・排他確認の総上限。
- V_o,V_c＝検査、構築、比較、記録等の処理上限。
- R＝終了、失敗応答構築、Cleanupの確保時間。
T_open = 5G + 3P + 2S + L + Q + C + A_o + V_o

T_close = 6G + 3P + 4S + 3L + 3Q + U + A_c + V_c

T_batch = T_init + ΣT_record + R

30秒内の全件完了には、実際に開始可能なすべての対象経路で`T_batch <= 30秒`が必要。平均値のみでの合格不可。現在のHTTP 5秒を単純加算するとCLOSEだけで35秒相当となる。これは実測35秒ではなく、5秒設定から30秒保証を導出できないことを示す。

Mutation直前の必要残時間は少なくとも、

送信・応答検査 + Claim再読G + ACCEPTED保存P + 確認G + 必要な認可再確認 + Cleanup Reserve

を上回ること。すなわち応答処理後の安全な記録には最低でも`2G+P`に必要な認可・検査・終了余裕を加える。同一InvocationでTerminalまで保証するなら、さらに`S+L+Q+P+G`と認可・検査余裕が必要。CLOSEではClaim後の追加LOGIN/SEARCHとClaim再読もClaim開始時の予算へ含める。

SDKについて、固定Sourceの`boto3.resource("dynamodb")`、boto3.client("secretsmanager")には明示的Configなし。W14のBotocore公開既定値はconnect_timeout、read_timeout各60秒。実環境でその値が採用されているとの証明ではない。total_max_attempts=1は初回を含み自動再試行を抑制する正式な設定候補。適用対象、実SDK版、数値はEC04-06で確定する。

Python urllibのtimeoutは接続等のblocking operationに適用され、Response全体・DNS・検査・DynamoDB・Cleanupを含む絶対Deadlineの保証ではない。4秒Reserveも実効CAS完了の証明ではない。

設定変更の条件
- 現行30秒維持：上記の上限、短いSDK設定、Rate契約、認可再確認、実測が整合する場合。
- Batch Size再検討：1件は成立するが、許可されたBatch全件の合計または未処理再配信負荷が成立しない場合。
- Timeout再検討：最小Batchでも1件の安全な必要予算を30秒に収められない場合。
- Visibility再計算：TimeoutまたはBatch Windowを変更する場合。AWS推奨`6×Timeout＋Window`を再評価する。現行185秒は変更しない。
- Tenant Rate：LOGIN、msearch、CREATE、PATCH別上限、共有Quota、同時実行、429時の扱いが必要。今回確認した26.2／26.4公開Endpoint資料から対象Tenantの数値は確定できない。
- ハードTimeout時はPartial Failure応答自体を返せない。Batch全体の再配信を想定し、既存Claim／ACCEPTED／Watermarkによる重複抑止を維持する。再配信はVendor Mutation再送許可ではない。
8. Existing Implementation Already Satisfied

RC04-A01｜ALREADY_SATISFIED／CONFIRMED。

今回の差分確認では、既存`_put_lifecycle`が各Put直後にStrong Readを行うこと、CLOSEがClaim後に再検索しさらにClaimを再読すること、既存`deliver()`がHelix直接配信を拒否することを確認した。これらは再実装不要。S04は容量・Proof比較のみ追加する。

185秒、DEV削除保護、PATCHのField綴り、Disabled Rule／Mappingは既存承認・実装を維持し、再承認対象としない。

9. Shared Source Change Contract

SC04-01｜Binder
- Shared File：D、Existing Owner／Writer：CI-INT、EXCLUSIVE。Task：RC04。
- Target Symbol：
_notification_source_input(eid,data,details,fields,inventory,scope,selection,context,review,now,docs)

_helix_route_binding(*,expected_scope,root_phases,observation,now,security_observation,route_bytes,route_sha256,approval_ref,evidence_refs,documents)
- Existing Input／Output：前者はE139の認証済みDocument群→既存payload。後者はRoute subject、Bundle、Security、Baseline→Offline比較結果。
- Proposed Change：S03のE139 Metadata比較、S05のBaseline時刻・Identity比較。
- Existing Caller：bind_edge／`bind_root`→`_dependent_source_edge`→`_source_leaf`→`_notification_source_input`。_helix_route_bindingは同一Binder内で定義のみ。実際の外部起動Callerは今回の固定経路から証明できない。
- Affected Caller：E139を含む既存比較経路。共有Signature、instant()、digest()、_sec_exact()、_storage_refs()は変更しない。
- Security Impact：不一致の拒否強化。共通Authority発行、Activation、Approval消費なし。
- Other Task Dependency：RC03のE139 Transport、RC05のE140 Network、RC01の独立認可原則。
- Conflict：E139全体の別々の書換え、別世代Documentの採用、同じEvidenceの二重消費。
- Integration Condition：同一CI-INT Writerが同じFunctionの変更を統合。RC04はCredential・Baselineだけを担当し、KMS／Policy比較を上書きしない。
SC04-02｜Terraform Adapter

Shared File：M。既存対象`aws_sqs_queue.events`、aws_dynamodb_table.dedupe、module.forwarder、aws_lambda_event_source_mapping.events。

RC04からの変更要求なし。Ownerは既存Module管理主体を維持し、今回の確認だけで未確定のWriterを新規指定しない。RC03のSQS暗号化変更と30/185/5/10/2の既存値、削除保護、既存State Addressを同時に維持する。数値変更時はRoot、Adapter、E139 Comparatorの整合を別途一体評価する。

Handoff／Datadog Subscriber Script／Network Writerへの直接変更要求なし。
10. Cross-Task Dependencies
Dependency ID	Upstream→Downstream	Source File／Symbol	Required Input→Output／Type	Existing→Proposed Contract	Failure／Impact／Integration
DP04-01	RC01→RC04	scripts/local-workflow/handoff.py _VENDOR_ACTIONS、F6 Authority入口	独立Reader、Verifier、Approval、Writer、失効の非機密契約→実行認可の分離条件	13操作を維持。Q3 Runtimeは別認可	実供給なしならIngress拒否。Journal移植・14番目の操作追加禁止
DP04-02	RC03→RC04	D _notification_keys,_notification_source_input,_source_consistency、M	E033〜036、E065〜067、E138〜140の型付き実Identity・Policy・Grant・Topology→同一世代の信頼済みRoute	Forward／Dispatch、Queue、DLQ、Role、Table、Keyを正確に結合	未確認Grant、追加Publisher、変換、Replay、余分なConsumerは拒否。E118代用不可
DP04-03	RC05→RC04	D _helix_egress,_o23_network,_o23_paths	単一Host、実ENI／Subnet／SG／AZ、Firewall往復経路→E140同一Route証明	既存O-23、無制御NAT禁止	経路不成立時はActivation拒否。Role／Key変更で補完しない
DP04-04	RC04→RC03	F2、F5、M、D2	3状態、正確なAlarm、原文非変換、30/185/5/10/2、非TTL Lifecycle→Transport比較の不変条件	Rule両方で同じ状態集合、BMC送信とAWS再配信を分離	Input Transformer、Payload差替え、Table Lease化、無断Timing変更は不適合
DP04-02では、E138単体からE139への循環依存を追加しない。既存Flat Hで相互照合する。D1の`notification-effective-key-authority-required`はRC04独自例外で解除しない。

11. External Contracts Required

Round 1のEC04-01〜06を継承する。全件EXTERNAL_CONTRACT_REQUIRED。
ID／差分	対象・供給主体	最小非機密入力、解除条件	影響／独立先行
EC04-01／UNCHANGED_BLOCKER	BHOM 26.2候補、Portal 26.4候補。BMC API Owner／Tenant Owner	同一Tenant、Origin、Edition、Build、Entitlement、4 Endpointの版別成功・部分・失敗Schema、EVENT表現、ID、適用Policy。承認済みVersion資料と独立Schema比較一致	F1/F3/F5。S01〜03先行可能
EC04-02／UNCHANGED_BLOCKER	Tenant Security Owner／Independent Reader	ReaderとWriterのPrincipal、Role、Group、Authorization Profile、未所属を含む全Visibility、Retention、索引遅延、抑止・統合条件、期限・失効付きReceipt。先頭50制限等を含め対象全体を独立証明	F3/D3。S02/03/05先行可能
EC04-03／REFINED	Q3／Runtime Security Owner、既存Issuer／Verifier	発行元、Trust Anchor、実注入経路、Lambda/Role/Artifact、Route・Queue・Rule・Alarm・Generation、Credential Version、Action、失効、真正なNative発行元の対応。INGRESS時点で構造検査と認可を結合し、送信・更新直前の再確認とCleanupを証明	F2/F3/F5/F6。S01〜06とN01の比較設計先行可能
EC04-04／UNCHANGED_BLOCKER	Observability Owner、独立CloudWatch／Tenant Reader、Review Authority	Alarm世代、実predecessor、完全な履歴、旧・現行Inventory、Review／Visibility／Permission／Exclusive Writer文書の正式Schemaと発行者。初回・再OPEN時に同一対象の不存在を独立証明	D3/F5。S05先行可能
EC04-05／UNCHANGED_BLOCKER	Tenant Owner、Execution Owner、Independent Auditor	既存専用Writerの排他、他者・Policy競合排除、元実行主体の停止・送信不能、Claim／Generation／Dispatch／accepted IDの真正な対応、既存調停主体。自動再送なしで不明Claimを調停可能	F4/F5。S04先行可能
EC04-06／REFINED	Runtime Owner、AWS Client Owner、BMC Service Owner	SDK Version、connect/read timeout、総試行、各操作最大Latency、Tenant別Rate／Burst／共有Quota、A/G/P/S/L/Q/C/U/V/R上限、残時間計算単位、失敗分類、Cleanup条件。§7.8式への代入と期限拒否・結果保存の保証	F3–F6/M。N02の局所停止は先行可能
EC04-03補足：AWS Python Lambda標準Contextには`helix_route_authority`の供給仕様がない。既存Handlerの属性参照やOffline比較だけでは供給元にならない。自作Issuer、Fixture、Ambient Credential、環境変数の許可信号を追加しない。

EC04-06補足：公開SDKの設定可能性と、対象Artifactで設定・強制できることは別。実SDKのPin、Timeout全体への実効性、Rateの適用単位、Authority内部通信の試行上限を非機密の正式契約で確定する。現時点では新規サービスやDependencyを選定しない。

12. Codex Environment Checks Required
ID	判定・残確認
C01	ENVIRONMENT_CHECK_REQUIRED。次回実装時のHEAD、Tree、Parent、Remote、Worktree、Index、Untracked、AGENTS、Workflow、PR、正式権限を照合。今回実施せず
C02	ENVIRONMENT_CHECK_REQUIRED。固定F/D/MのBlob、対象Symbol、既存Owner候補、Callerは今回確認済み。次回の実Mode、対象別Protected Purpose、最新Writer許可、共有差分の一致のみ再確認
C03	ENVIRONMENT_CHECK_REQUIRED。F6の非標準Context依存、既存Dの呼出境界、SDK Config未指定は静的に確定。実Launcher、承認済みAuthority Provider、Artifact、Reader、Cleanup、実用可能なSDK設定は指定環境で確認
C04	RC04対象外。実Decoder Worker Hostの確認は実施禁止
C05	RC04対象外。実Artifact／Wheel Qualificationは実施禁止。Helix Deployment識別との対応はC03とRuntimeへ分離
C06	ENVIRONMENT_CHECK_REQUIRED。EC04-01〜06に対応する既承認の非機密Schema、Version、Manifest、Rate・Timeout契約、独立Baseline、Owner、期限、Scopeを照合
13. Runtime Evidence Required

全件RUNTIME_EVIDENCE_REQUIRED。実取得なし。

共通条件：DEV／ca-central-1の同一承認Scope、Resource ARN、Tenant、Product／Artifact Version、Source／Deployment／Authority Generation、取得主体・独立Reader、観測時間、期限、失効、完全性、認証済み原文参照を拘束。Writerの自己申告、別世代、秘密値を含むEvidenceは拒否する。
ID	Producer／Independent Reader	観測対象・時点	合格／拒否
RE04-01	Tenant管理情報／独立API Reader	導入時・版変更時の実Releaseと4 API	EC04-01と一致。別版・不明Schema拒否
RE04-02	BMC権限・Policy／独立Security Reader	Credential変更前後、Group、Visibility、Retention、Policy	読取専用・完全Coverage・排他。取得結果だけの証明拒否
RE04-03	AWS Resource／独立AWS Reader	Lambda、Rule、Mapping、Queue、DLQ、Role、Table、Key、Secret Metadata、Network、Alarm設定	同一H世代、原文非変換、適切な暗号化・経路。Tag propagationおよび実Event対応も確認
RE04-04	既存Issuer／Verifier	INGRESS、各Credential取得・送信・状態更新直前	現行Action、Claim、Principal、Version、期限・失効・Native発行元一致。欠落時停止
RE04-05	CloudWatch／独立Alarm・Tenant Reader	初回／再OPEN直前	Alarm再作成なし、正確なpredecessor、完全なInventory・Review。不明履歴を補完しない
RE04-06	既存Client／別Reader	Mutation受理後、限定再調停	accepted ID、Generation、Tenant、EVENT、OPEN/CLOSEDの一意な実効一致。不成立時Claim／ACCEPTED保持
RE04-07	Execution／独立Auditor	曖昧Claim発生時	元送信主体の停止、送信不能、実Dispatch、競合なし。未証明時自動復旧禁止
RE04-08	実Lambda・SQS／独立Observability Reader	別途許可された検証時の実時刻表現、最大Batch、遅延、Throttle、Timeout、失敗・再配信	§7.8上限、残時間、Cleanup、Partial FailureとWatermark保持。未観測ではRuntime合格不可
RE04-03／08では`DescribeAlarms`の実`ActionConfiguration.AlarmTagsPropagation`と、Native Eventの`alarmTags`,alarmTagsStatus有無を区別する。現行の閉集合と一致しない場合、時刻例外だけで受入しない。

14. New Owner Decisions Required

NEW_OWNER_DECISION_REQUIRED：NONE

現時点では30秒・Batch Size・Queue Visibilityの変更が不可避との実証がない。現行値を維持する。

Tag propagationの実選択が確認され、既存閉集合を超える対応が必要になった場合、該当差分を別途評価する。現段階で未確認の環境設定を新規Owner判断に置き換えない。

15. Official Reference Register

Access Date：2026-12-16。再利用資料の初回取得日はRound 1記載の2026-12-15 Toronto／12-16 UTC。AWSのlatest資料は公開仕様であり、実Deployment Versionの証明ではない。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
B01	ROUND1_RECHECKED	BMC	Event management endpoints in the REST API	BHOM 26.2	公式 (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Policy-event-data-and-metric-data-management-endpoints-in-the-REST-API/Event-management-endpoints-in-the-REST-API/)	Ingest events v2、msearch raw query・response	POST位置・成功／207、Tenant Key、root/nested status、skipped、50 groups	実Edition・全Field・Rate保証なし
B03	ROUND1_RECHECKED	BMC	Access and authentication for the REST API	Portal 26.4	公式 (https://docs.helixops.ai/bin/Helix-Common-Services/BMC-Helix-Portal/BMC-Helix-Portal/helixportal264/Role-based-access-control-management-with-the-REST-API/Access-and-authentication-for-the-REST-API/)	Access keys login	User、Principal、JWTとrefreshの区別、文書上JWT 15分	実Route認可期限ではない
B04	ROUND1_REUSED	BMC	Roles and permissions	BHOM 26.2	公式 (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Setting-up-and-going-live/Roles-and-permissions/)	Event permissions	view／ingest等の分離	実効権限別証明
B05	ROUND1_REUSED	BMC	Configuring authorization profiles	BHOM 26.2	公式 (https://docs.helixops.ai/bin/IT-Operations-Management/Operations-Management/BMC-Helix-Operations-Management/bhom262/Setting-up-and-going-live/Setting-up-access-control/Configuring-authorization-profiles/)	Restricted visibility	権限による可視範囲制限	実Coverage未証明
W01	ROUND1_RECHECKED	AWS	Using the Lambda context object	Python Lambda	公式 (https://docs.aws.amazon.com/lambda/latest/dg/python-context.html)	Methods・properties	残時間取得、Helix独自属性は標準外	外部注入を証明しない
W02	ROUND1_RECHECKED	AWS	Configuring an Amazon SQS queue to trigger Lambda functions	Lambda/SQS	公式 (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)	Batch window	Visibility推奨6倍＋Window	Lambda内完了保証なし
W03	ROUND1_RECHECKED	AWS	Handling errors for an SQS event source	Lambda/SQS	公式 (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)	Partial batch responses	失敗ID応答、例外時Batch失敗	Timeout時の応答保証なし
W04	ROUND1_REUSED	AWS	GetItem	DynamoDB	公式 (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_GetItem.html)	ConsistentRead	Strong Read	外部排他ではない
W05	ROUND1_REUSED	AWS	PutItem	DynamoDB	公式 (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PutItem.html)	ConditionExpression	条件付き全行置換	Vendor操作との原子性なし
W07	ROUND1_RECHECKED	AWS	GetSecretValue	Secrets Manager	公式 (https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)	VersionId、VersionStage、VersionStages	同一Version指定条件・型・長さ	取得後のRotation別証明
W08	ROUND1_RECHECKED	AWS	Alarm events and EventBridge	CloudWatch	公式 (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html)	State change／Composite Alarm	両timestampの+0000、Envelope秒精度、追加Tag Field例	発行元認証・全イベント保証なし
W14	ROUND1_RECHECKED	AWS	Botocore Config reference	latest	公式 (https://docs.aws.amazon.com/botocore/latest/reference/config.html)	connect_timeout/read_timeout/retries	公開既定各60秒、total_max_attempts	実導入版未証明
W15	ROUND2_NEW	AWS	Alarm tags in action payloads	CloudWatch	公式 (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarm-tags-in-notifications.html)	EventBridge、Enable using API	Tag propagation設定、status種別	実設定未取得
W16	ROUND2_NEW	AWS	Configure Lambda function timeout	Lambda	公式 (https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html)	Timeout considerations	実行上限と外部Latencyの区別	対象30秒の完了証明なし
W17	ROUND2_NEW	AWS	Using Lambda with Amazon SQS	Lambda	公式 (https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)	Polling and batching	At-least-once、重複可能	Exactly-onceなし
P01	ROUND1_REUSED	Python	Built-in Types／json	3.13	Types (https://docs.python.org/3.13/library/stdtypes.html)、JSON (https://docs.python.org/3.13/library/json.html)	Numeric types／decoder	booleanと整数、型判定	業務Schemaは別
P02	ROUND1_RECHECKED	Python	datetime／re	3.13	datetime (https://docs.python.org/3.13/library/datetime.html)、re (https://docs.python.org/3.13/library/re.html)	fromisoformat、timespec、fullmatch、Unicode digits	ISO Parserの許容範囲、ASCII限定、μ秒精度	R6より広い入力を自動採用しない
P03	ROUND1_RECHECKED	Python	urllib.request	3.13	公式 (https://docs.python.org/3.13/library/urllib.request.html)	urlopen／OpenerDirector.open	Blocking operation timeout	全体絶対Deadlineではない
T01	ROUND2_NEW	RFC Editor	RFC 3339／RFC 9557	§5.6／§2	3339 (https://www.rfc-editor.org/rfc/rfc3339.html)、9557 (https://www.rfc-editor.org/rfc/rfc9557.html)	Internet Date/Time Format、UTC offset	Offset文法、UTC既知とLocal Offsetの意味	既存R6の限定精度を上書きしない
公式情報の相違：
- CF04-01：W08の`+0000`表現とT01の標準`±HH:MM`文法は対象Contextが異なる。OD-R04によりNative専用正規化で解消。一般許容拡大なし。
- CF04-02：W08のTag付き例とF2の閉集合は、W15の任意Propagation設定で説明可能。現行実設定は未確認。Field追加の自動許可なし。
- CF04-03：B01のskipped非ゼロ成功例と「完全検索」の要件は、successful内のskippedとして整合する。Visibility、Query対象、Pagination完全性の独立証明は引き続き必要。
16. Source Evidence Register

Repositoryは§1、全固定SourceのCommitはC。以下のBlobは取得値。ROUND1_REUSED行は今回の独立再取得を意味しない。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
F1	FIXED_SOURCE	ops/lambdas/event_forwarder/forwarder.py	load_config, _NoRedirect, _check_bmc_response, deliver, _strict_json, _hash	56–91,193–201,237–262,287–316,333–363	C／`74e3a6cd2c6553764a482395d69ca99fb379dfcd`	POST比較、既存直接経路拒否、JSON・Digest
F2	FIXED_SOURCE	同上	_utc, _helix_route, _normalize_helix_record	366–422	同Blob	Scope、時刻、Native閉集合、3状態
F3	FIXED_SOURCE	同上	_budget, _event_id, _get_vendor_secret, _helix_request, _helix_readback	425–494	同Blob	通信、認可、Metadata、Query、Proof
F4	FIXED_SOURCE	同上	_get_lifecycle, _put_lifecycle	497–541	同Blob	14 Field、上限、Strong Read、CAS
F5	FIXED_SOURCE	同上	_helix_transition, _reconcile	544–606	同Blob	6 Disposition、Claim、ACCEPTED、呼出数
F6	FIXED_SOURCE	同上	handler	642–698	同Blob	Normalizer先行、非標準Authority、直列Batch
M1	FIXED_SOURCE	infra/modules/event_integration_adapter/main.tf	aws_sqs_queue.events, aws_dynamodb_table.dedupe, module.forwarder, aws_lambda_event_source_mapping.events	30–91,119–149,174–221,226–300	C／`4704e7cec8c9a1617d44fe8fba67f743207c2510`	185、30、5、10、2、Role、非活性
M2	FIXED_SOURCE	infra/modules/event_integration_adapter/variables.tf	destination, http_timeout_seconds, helix_route	35–94,147–165,190–223	C／`8b510ba669f45f7f576eabf70622d8789b4aac03`	HTTP既定5・1〜10、Tenant、ARN等
O1	FIXED_SOURCE	infra/services/dev/ca-central-1/ops-automation/operations-boundary.tf	helix_dispatch, aws_cloudwatch_event_rule.helix, target	348–406	C／`77bf68ef084fea52bc4e811545128af2f8110164`	2 Rule、3状態、Target分離
O2	FIXED_SOURCE	infra/services/dev/ca-central-1/observability/preimpl-event-integration.tf	event_integration_adapter, helix_queue_reference_candidate	8–87	C／`4a9241e6d8e2c590a5acc846951e0eea8f6d46aa`	Root既存入力、HTTP上書きなし、M2a
O3	FIXED_SOURCE	infra/services/dev/ca-central-1/observability/preimpl-observability.tf	observability_signal_design, signal_ref	417–516	C／`7747d8c39bd5c93e2ec007188f67b6962ce54983`	Primary Composite選択・実ARN参照
O4	FIXED_SOURCE	infra/modules/observability_alarms/main.tf.json	aws_cloudwatch_composite_alarm.this	59–88	C／`ef5fb20f5cace8746215d86f5200eaeaa897232f`	Resource tags、actions_enabled=false、Propagation明示なし
D1	FIXED_SOURCE	scripts/ci/draft_interface_binding.py	_notification_keys, _helix_egress	3552–3733	C／`48786dbf77ed726cef88a743c07655ed88720d88`	KMS明示Block、E140 Origin・Network
D2	FIXED_SOURCE	同上	_notification_documents, _notification_source_input, _source_leaf, _source_consistency	3477–3513,3736–3865,3978–3994,4070–4099	同Blob	Metadata、Generation、E139、Transport
D3	FIXED_SOURCE	同上	digest, instant, _storage_refs, _helix_route_binding	37–43,1799–1803,5393–5514	同Blob	Baseline、Ownership、参照消費、Offline結果
D4	FIXED_SOURCE	同上	bind_edge, bind_root, _dependent_source_edge, bind_handoff_bundle, _sec_records, bind_security_runtime	510–521,671–727,4165–4244,4621–4638,4965–5011,5102–5151	同Blob	実比較Caller、Subject、Activation禁止
G1	FIXED_SOURCE	infra/catalog/ownership.json	CI-INT, PR-O/O4	14–35,3909–3921	C／`6699e321f6fa61de519726fad7dc782f547cbba2`	Candidate EXCLUSIVE、権限付与ではない
L1	ROUND1_REUSED	infra/modules/lambda_workload/main.tf	Lambda resource	1–51	C／`fd2b891335dba3cf43935046056c4efc6c5da9c6`	既存ZIP・Handler。Authority供給未確認
L2	ROUND1_REUSED	infra/modules/lambda_workload/policies.tf	Secret read／Decrypt	28–58	C／`8ab1df5ee0858f49fcf34a83cad4df8c7d8b91e7`	同一Roleと独立Readerの区別
Q1	ROUND1_REUSED	scripts/local-workflow/handoff.py	_VENDOR_ACTIONS	846–859,904–914	C／`37a959abf2c87f428c6984d93c39a9c4bb6a0d3a`	Helix Runtimeは13操作外
APPROVED_SPECIFICATION：Batch 11B-3 FINAL指定SHA-256 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。重点行9–19、54–57、95–101、151–167、303–307、787–791、805–810、819、896–900、1080–1081、1233–1235、1327–1343、2121–2127、2146–2189、2297–2321。SHA値は今回提示資料とRound 1の既存照合結果を再利用。

OWNER_APPROVED_DECISION：今回C5 OD-R04。GovernanceはMASTER POLICY v19.1、O-02、O-13／21、O-23、非検証フェーズ実行禁止を適用。

17. Unresolved Issues and Blockers
Blocker ID	Related Finding／Classification	確認済み根拠・未解決理由	最小解除条件／Responsible Owner	Impact／独立作業
BL04-01	S01〜03／EC04-01	B01/B03/F1/F3。実製品Version・Schema未供給	同一Tenant版別の4 APIと認証Schema、BMC API Owner	API受入。局所Parser先行
BL04-02	N01／EC04-03	F2/F6/W01。標準Contextに実Authorityなし	認証済みIngressとAction別Verifierの実供給、Q3 Owner	Runtime全体。解析契約先行
BL04-03	S02/S03／EC04-02	B01/B04/B05。Visibility・独立権限不足	全範囲の独立証明、Tenant Security Owner	Readback。構造比較先行
BL04-04	S05／EC04-04	D3。時刻比較と真正なBaseline取得は別	必要なInventory、履歴、Reviewの同一Subject証明、Observability／Tenant Owner	初回・再OPEN。静的比較先行
BL04-05	S04／EC04-05	F4/F5。DynamoDB Claimは外部排他でない	QuiescenceとDispatchの独立証明、Execution／Tenant Owner	不明Claim。容量・Proof先行
BL04-06	N01／RE04-03・08	W08/W15/F2/O4。時刻不整合は静的解消、追加Tag形式未観測	実Alarm設定・発行形式・連続性の独立観測、AWS Reader	Native受入。未対応Fieldは拒否
BL04-07	S05／DP04-02・03	D1/D2。実効Key・Transport・O-23証明不足	RC03/05の同一世代Policy・経路・権限証明	Offline肯定判定・Runtime。局所比較先行
BL04-08	N02／EC04-06・RE04-08	F3–F6/M1/W14/P03。上限・実時間不足	§7.8の数値契約と実測、Runtime Owner	liveness。残時間拒否先行
BL04-09	C01/02/03/06	G1・固定Blob。実Checkoutと対象別変更権限なし	次回承認済み環境とWriter権限の照合	実装のみ。今回の調査判断は維持
Blocker表は§11〜13の独立判定を依存関係別に再掲したもの。重複計上しない。

18. Self-Review and Verification Results
- Round 1の必須候補6件、CR08/16/18、OD-R04を全件照合した。
- 公式Native例、Python対象版、既存Normalizer・Handler順序、Generation、Baseline、POST／msearch、Revision／Proofを相互照合した。
- F5のOPEN、CLOSE、ACCEPTED、Watermark経路を個別に静的追跡し、GetItem／PutItem／Secret／HTTP回数を再確認した。
- 従来の37件集計訂正を再調査せず、今回の判定母集団を別定義した。
- 共有Binder内のCaller、Helperのみの境界、Credential比較、RC03／RC05依存を区別した。
- 既存Guard、M2a、Q3、DEV限定、既存Ownership・Writer、Approval、非活性状態、非TTL Watermarkを維持した。
- 公式資料の例示と実Tenant、Source比較と実認可、論理呼出数と実通信回数、必要時間と実測を分離した。
- コード実行、テスト、Lint、Terraform、AWS／SaaS実操作、Credential取得、ファイル変更、実装は実施していない。
19. Errors and Deviations

Errors：担当固定Source・必須参照文書について、調査を妨げる取得エラーなし。

Unavailable Sources：実Tenant版別契約、実Authority発行・注入、独立Baseline、排他・停止証明、実SDK・Latency・Rate、実環境Evidence。

Unverified Information：CloudWatch Tag propagationの実有効性、対象TenantのQuota、標準Context外の実際の認可供給、実Deploymentの時間保証。

Partial Coverage：外部契約・環境・Runtimeに依存する肯定的な成立判定のみ保留。APIの公開例から全Tenant互換性、検索結果から完全なVisibility、公開SDK既定値から実設定を推測していない。

Deviations from Instructions：なし。

Limitations：静的確認のみ。実際の30秒完了、Mutation実施、実Authority、実Endpoint、Production Qualificationを認定していない。

20. Final Research Status

独立判定母集団：RC04-A01、RC04-S01〜06、RC04-N01〜02、EC04-01〜06、C01/02/03/06、RE04-01〜08。C04/C05は対象外、CR表・依存表・Blocker表は重複計上しない。
Classification	Count
ALREADY_SATISFIED	1
SOURCE_READY	8
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	6
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	8
UNVERIFIED	0
Total	27
集計確認：1＋8＋0＋6＋4＋8＋0＝27。
- Assigned Round 1 Candidates：6
- Candidates Confirmed：1
- Candidates Refined：5
- Candidates Corrected：0
- Candidates Still Blocked：0（局所Source比較に限定）
- Newly Identified Source Candidates：2（OD-R04による旧C10の具体化1、旧D04から独立した局所期限制御1）
- Existing Owner Decisions Applied：OD-R04。OD-01、D1-03、D2-03等を維持
- New Owner Decisions Required：0
- Remaining Public Research：今回の限定範囲で単独解決可能な重要事項なし
- Remaining Fixed Source Research：今回の限定範囲で単独解決可能な重要事項なし
- Remaining External Contracts：6
- Remaining Environment Checks：4
- Remaining Runtime Evidence：8
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

必須6候補と3件の監査課題について、防御的Source比較・認可順序・処理予算の構造を確定した。実行可能性の肯定判定には、認証済みRuntime Authority、実Tenant契約、独立Baseline・Reader・排他、数値化された時間予算、指定環境と実観測が引き続き必要である。
RC03／SA03 — SQS・SNS・AWS KMS・AMP・EventBridge Pipes 第2回限定調査報告

1. Execution Information
- Order ID：B11B-POST3-RESEARCH-02
- Research Round：2
- Task ID：RC03
- Subagent ID：SA03
- Assigned Scope：X03、X04、I03-A／I03-B／I03-C、B11B-T02／T03／V05
- Related Round 1 Report：B11B-POST3-RESEARCH-01、SA03 §3〜§14、SA04 Helix Transport、SA05 AWS Resource Role、SA06 Security Lake Key関連部分
- Related CR IDs：CR04、CR05、CR15、CR16、CR17
- Related OD-R IDs：直接の新規設計担当なし。OD-R03／04／05〜09との接続境界を維持
- Repository：takayuki-ishida-engineer/aws-terraform-portfolio (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- Branch：claude/preimpl-option-c-20261211
- Fixed Commit：53b654884e472e1f8029566f771d23cb9a6ff5fb
- Tree：ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
- Execution Status：指定7候補・5監査項目の静的調査完了。外部契約・指定環境・実観測依存あり
- Accessed Sources：第2回指示書、MASTER POLICY v19.1、Batch 11B-3 FINAL v1.0、指定Round 1報告、固定CommitのTerraform・Python・Catalog・Lock、HashiCorp Provider／SDK正式Source、AWS公式Documentation・API Reference・SDK Source
- Unavailable Sources：実AWS観測、実Authority・Credential供給経路、実Checkout、独立承認済みの外部Baseline・Grant Catalog。取得禁止または未供給。AMP／Pipesの矛盾を解消する独立した公開一次根拠は確認できなかった
以下、固定CommitをC、infra/services/dev/ca-central-1/をR/、infra/modules/をM/と略記する。P=`<project>-dev`、A=承認済み12桁Account、Rgn=`ca-central-1`、K[d]=対象Domainの実Key ARN。Evidence IDは§15・16を参照する。

2. Executive Summary
1. SQSの明示falseは、固定Provider 6.72.0とSDK 2.40.1では既知CMK設定との競合対象になる。 nullまたは省略は別扱い。2 ModuleのCMK分岐を`null`へ変更する候補を確認した。Terraform入力の`null`をAWS観測上の`false`として扱わない。
2. Primary SNSの欠落はKMS Writer側にある。BinderにはPrimaryとHelix障害Alarmの集合導出が既に一部存在する。primary_alarm_nameをPrimaryのBindingに限り追加し、両Writer型定義とBinderを整合させる。4障害Alarmとは用途を分離する。
3. notification_key_policy_designのM2a解除だけでは実利用できない。KMS Moduleの既存`configuration`はFixture Account限定である一方、Notification Intentは非Fixtureを要求する。これは現行非活性境界であり、今回緩和しない。
4. Domain比較では、一部のDomain横断Statement生成が既に存在する。しかしBase自己申告、GrantのRoot局所集合、Owner・世代比較、実効権限の独立証明が不足する。
5. DynamoDBの7操作は候補Classとして確定。全Grantの唯一の合法形式ではない。現行v1に投影できないService Principal表現・Constraintを無損失に処理する契約が必要。
6. TransportのRule・Target・Queue Policy・Redrive・各Keyの厳密比較を具体化した。既存185秒、30秒、5秒、DEV削除保護、DISABLED、E118分離を維持する。
7. PipesとAMPはAPI・公式SDK・文書履歴を追加確認したが、Raw Encryption Contextの二候補を単一に絞れない。両方ともUNVERIFIEDを維持する。
8. Archive、Table、Step Functions、Logsの未使用属性の比較条件を確定した。実Role・実取得権限・未定義Projectionは別途保留する。
Source比較7件を実装権限・実効Authority・Runtime合格と区別する。O-23 Networkの変更契約はRC05へ委ねる。

3. Round 1 Candidate Closure Register
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA03-S01	RC03-S01	SOURCE_READY	SOURCE_READY	REFINED	B1–B5、K1–K2、F01–05、F17–20	X31、X32、R31
SA03-S02	RC03-S02	SOURCE_READY	SOURCE_READY	REFINED	B3、D1、Q1、F10–13、N06	X33、R34
SA03-S03	RC03-S03	SOURCE_READY	SOURCE_READY	REFINED	K1–K2、O1–O3、E1、B1–B4、F06–07	X31、X32、X34、R32
SA03-S04	RC03-S04	SOURCE_READY	SOURCE_READY	REFINED	Q1、E1–E3、B1–B5、F08–09、N05	X31、X34、R33、RC04
SA03-S05	RC03-S05	SOURCE_READY	SOURCE_READY	CONFIRMED	Q1–Q4、V1、F33–35、N01–04	C02、C06、R33
SA03-S06	RC03-S06	SOURCE_READY	SOURCE_READY	REFINED	B2、E1–E2、F14–17、N07	U41、X41、C03、R41
SA03-S07	RC03-S07	SOURCE_READY	SOURCE_READY	REFINED	B3–B5、D1、W1–W2、L1、E1–E2、N09	X31、X32、X35、R34–35
主判定は比較処理または設定修正の限定範囲。既存の外部Blockerが解消されたことを意味しない。

4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR04	設定省略と実測falseの混同	Provider Schema、SDK、Create／Update／Read、AWS API	CMK時は入力null、観測は明示falseと実鍵の同時証明	SOURCE_READY	V1、N01–05	実StateとReadbackはR33
CR05	Primary SNSのDomain・Writer・Publisher	Alarm→SNS→Inventory→KMS→E033/E035の供給経路	ops／observability、Compositeのみ、障害4件と別集合	SOURCE_READY	K1–2、O1–3、E1、B1–4	X32、X34
CR15	AMP Raw Contextの矛盾	本文・Policy・CloudTrail例、API、SDK、履歴	aws:amp:arnと`aws:aps:arn`の単一確定不可	UNVERIFIED	F25、N08	U31、X33、X35、R35
CR16	共有Binder／Handoff競合	Caller、Companion、Digest、Authority境界	AWS比較を既存CI-INT内に限定。共通Signature変更不要	SOURCE_READY	B1–5、G1	I08で他担当の変更と整合
CR17	Schedule Controller変更権限	当該Module、Caller、Catalog、前回対象	設定修正の技術内容は確定。前回許可の転用不可	ENVIRONMENT_CHECK_REQUIRED	Q2、G1	次回C02で許可Path・Owner・Writerを確定
5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R03	共有Public Route Table維持・管理方式統一優先	AWS Resource比較と独立	同一Scope・Generation、O-23維持	RC05のRoute Evidence	No
OD-R04	認証済みAWS Native Timestampに限定した互換対応	AWS制御面Evidenceの時刻と分離可能	共通`instant`やKMS監査時刻へ拡張しない	RC04の専用比較	No
OD-R05〜08	Splunk構成・各Vendorの既存Ownership維持	CMK／IAM／通知識別情報の受渡しに限定	Mutation、Subscriber変更、Credential取得を追加しない	RC01の製品別契約	No
OD-R09	Elastic承認Baseline	S3／KMS／通知の同一Resource世代比較と整合	OFFLINEをLIVEとしない	RC06の独立Proof	No
OD-R01〜02	Attestation保存・Argo CD Destination	RC03変更対象外	既存Approval・Publisher境界維持	RC02担当	No
既存D1-F01〜06、D1-01、D1-02、D1-03、OD-01を適用する。SA03-D01のNetwork判断はOD-R03承認済みであり、RC03で再判断しない。
6. Detailed Technical Findings

6.1 RC03-S05／SA03-S05 — X03・I03-C・B11B-T02/T03/V05・CR04/17

判定：SOURCE_READY。
対象Versionと競合の原因
V1の4 Rootの`.terraform.lock.hcl`はAWS Provider 6.72.0。Observability、Ops、KMSのRoot制約とDeveloper Accessの互換範囲を区別する。Moduleの許容範囲だけで固定版を推定していない。

正式Provider tag v6.72.0、Commit c23a48ea3fa342114a023f36518bc7ae1a5498ffの`go.mod`は`terraform-plugin-sdk/v2 v2.40.1`を使用。SDK tagのCommitは`e6c7dc42a51abcaf5b709a98720ba13ba0082021`。
- kms_master_key_id：TypeString、Optional=true、Computed指定なし、Schema Defaultなし、Managed SSEと相互`ConflictsWith`。
- sqs_managed_sse_enabled：TypeBool、Optional=true、Computed=true、Schema Defaultなし、KMS Keyと相互`ConflictsWith`。
- SDKのHCL2変換ではnull属性を省略し、既知falseは値として保持する。
- helper/schema/schema.goの競合処理は、既知属性の他方がConfigurationに存在するかを調べる。falseは「存在しない」ではない。Unknownは同じタイミングで確定判定できない。
- ProviderのCreate属性変換は、指定済みBooleanのfalseを送る経路を持つ。未指定nullとは異なる。Updateは差分属性を扱い、Createと同一の挙動を仮定できない。
- ReadはGetQueueAttributesの結果を変換してStateへ設定する。欠落時のnil処理やComputed属性のState表現は、AWS原文での明示falseを証明しない。
根拠：F33〜35、N01〜04。
SQS Provider Compatibility Matrix
#	Source Configuration：KMS／Managed	静的Validation	Create／Update・Stateの意味	AWS Readback／Binder
1	既知CMK／false	相互競合	falseは明示設定。正常作成を前提にしない	設計不適合
2	既知CMK／null	当該競合なし	Managedは未指定。Computedの値は別途決まる	実CMK ARN＋明示falseを要求
3	既知CMK／省略	当該競合なし	nullと同じ未指定経路	#2と同じ
4	なし／true	当該競合なし	SSE-SQSを明示要求	既存の非CMK許容経路のみ。Helix CMK要件には不可
5	なし／false	当該競合なし	SSE-SQS無効化を要求し得る	暗号化維持要件のため採用不可
6	なし／null	当該競合なし	暗号化方式を明示しない。新規HTTPS Queueの既定挙動は既存Queue・全経路の証明ではない	CMK要件不充足。非CMK側も現行trueを維持
7	計画時Unknown／条件分岐	既知判定に必要な情報が不足	未確定時点の競合未検出を合格としない。確定後の条件に従う	実鍵・方式確定まで保留
8	既存State／Readback false	Stateのfalseは設定のfalseではない	Computed false、明示設定false、API原文falseを区別	APIの明示falseと対象CMKが一致した場合のみ方式比較合格
9	Readback項目欠落	Configurationとは独立	Stateがfalseに見えても欠落を補えない	BLOCKED。falseへの既定変換禁止
GetQueueAttributesの`Attributes`は文字列Map。SqsManagedSseEnabledの原文`"false"を厳密なBoolean falseへ正規化し、KmsMasterKeyId`を対象Key ARNへ独立同定する。空文字、欠落、別Key、未解決alias、型違いでは不合格。

既存Stateに対する置換・実際の差分・API受理・無停止切替は静的Sourceから保証できない。State操作や暗号化解除は修正手段ではない。
対象Module
Module	現在の設定	必要な変更
infra/modules/event_integration_adapter/main.tf:16	CMK分岐がfalse	当該falseのみnull
infra/modules/instance_schedule_controller/main.tf:41	同型	当該falseのみnull。前回Allowlist外として別途C02
infra/modules/eventing/main.tf.json:64–69	CMKのみ	変更不要
infra/modules/karpenter_controller/main.tf:192–201	CMK有無でtrue／nullを分離	変更不要
infra/modules/karpenter_prereqs/main.tf.json:25–30	Key指定	変更不要
指定された関連経路の調査で、追加の同型競合は確認していない。Repository全選択肢の実際の利用状態を証明したものではない。

6.2 RC03-S03／SA03-S03 — X03・I03-A/B/C・B11B-T02/T03・CR05/16

判定：SOURCE_READY。実供給権限はX32。
供給経路
O1の`observability_signal_design`と`telemetry_sources.alarm_topic_design`、notification_routesがProducer。local.prepared_signalからO2のRoot・Stackを経てO3のMetric／Compositeへ到達する。
- Metric名=`signal.name`。Metric自身をSNS Publisherにしない。
- Composite名=`signal.name + "-composite"`。
- alarm_actionsと`ok_actions`はSNS選択時だけPrimary Topicの単一ARN。insufficient_data_actions=[]。MetricとCompositeの`actions_enabled=false`を維持。
- Primary TopicはObservability Rootの`aws_sns_topic.primary["candidate"]`。Keyは`alarm_topic_design.ops_key_arn`。
- E065はTopicとKey、E067はPrimary Signal、E033はObservabilityのKey Consumer、E035はOps側の同一Domainを扱う。
- E1の`aws_sns_topic.this["candidate"]`は別の障害通知Topic。Q1の4 Alarmが使用する。該当Alarmの`actions_enabled`省略はProviderの既定trueであり、Primaryのfalseと同一視できない。現行M2aでResource生成自体が遮断されていることとは別問題。
- B1・B3にはPrimary＋障害Publisherの集合生成があるが、K2の`local.notification_intent`にはPrimary Bindingがない。
Publisher／Topic／Domain対応表
S=`"sns" in notification_routes`、E=`operations_design.events != null`、H=Helix選択・専用Adapter・既存依存条件成立。
Purpose	選択	Owner／Domain	Topic ARN	許容Publisher
obs.alarm-topic	S	observability／ops	arn:aws:sns:Rgn:A:<topic_name>	arn:aws:cloudwatch:Rgn:A:alarm:<signal.name>-compositeのみ
ops.notification-topic	EかつH	ops-automation／ops	arn:aws:sns:Rgn:A:P-eventbus-ops	P-alarm-helix-{dlq,backlog,errors,permanent}の4 ARN
ops.notification-topic	Eかつ非H	同上	同上	空集合。既存Topic PolicyはDenyのみ
非選択Topic	非Sまたは非E	追加なし	なし	追加なし
重要な精密化：Eだけで`ops.notification-topic`はResource Purposeに存在するが、Hなしで障害Publisher用KMS Intentを生成してはならない。Resource Inventoryと追加Statement用Bindingは同一集合ではない。
S	H	K[ops]のAlarm Publisher集合	B11BNotificationAlarmTopicCrypto
false	false	空	なし
true	false	Primary 1	1件
false	true	障害4	1件
true	true	Primary 1＋障害4	1件
Hは既存のEventBridge、Events、Tables、Workflow、Policy Store、Signalその他の依存成立を必要とする。SをHの代替条件にしない。
SNSとKMSの条件の違い
SNS Resource Policyは`cloudwatch.amazonaws.com`による`sns:Publish`、対象Topic、ArnEquals aws:SourceArnと`StringEquals aws:SourceAccount`の比較。PrimaryではComposite ARNの単値、障害側では4件の既存配列を用いる。

KMS PolicyはD1-01の対象Key上の暗号操作であり、SNS Policyの成立からKMS要求への同じCondition伝播を推定できない。公式SNS資料にあるEventBridge Publisher固有の制限をCloudWatch Alarmへ一律適用することもできない。

X34／R32が解消されるまで実効性の合格判定は禁止する。
6.3 RC03-S01／SA03-S01 — X03・I03-A/B・B11B-T03・CR16

判定：SOURCE_READY。

固定Sourceは`_notification_keys`で全Rootの`selected`を一部利用している。Bus追加Statementの別Root補完も存在する。一方、base_policyを受領値から再利用し、actualの先頭と比較するだけでは、承認済みBaseから不正な追加Allowを除外できない。
6 Domainと14基本Purpose
Domain	既存Base・追加対象
logs	独立承認Base＋既存B08B2 Storage Delivery＋`obs.helix.function-logs`
data	独立承認Base＋既存B08F3 Service S3
ops	独立承認Base＋下記13基本Purposeに必要な確定済みStatement
security	独立承認Base。Security Lake等の対象別追加契約は別途必要
backup	独立承認Base。通知用Statementの自動追加なし
eks-secrets	独立承認Base。通知用Statementの自動追加なし
全Keyは`alias/P-kms-<domain>`、実Key ARN一意。6件のKey参照があることと、6 DomainのPolicy・全Consumerが独立確認されたことを区別する。
Owner	Purpose	選択・期待Resource
observability	obs.alarm-topic	S、専用Primary Topic
同上	obs.helix.events	H、P-sqs-helix
同上	obs.helix.processing-dlq	H、P-sqs-helix-dlq
同上	obs.helix.lifecycle	H、P-dynamodb-helix
同上	obs.helix.function-logs	H、/aws/lambda/P-lambda-helix、logs Domain
ops-automation	ops.event-bus	E、P-eventbus-ops
同上	ops.event-archive	E、同名Archive・別ARN
同上	ops.transport-dlq	E、P-eventbus-ops-dlq
同上	ops.notification-topic	E、P-eventbus-ops
同上	ops.table.findings	tables非null、ops-findings
同上	ops.table.operations	同、ops-operations
同上	ops.table.analysis	同、ops-analysis
同上	ops.table.idempotency	同、ops-idempotency
同上	ops.readback-workflow	readback_workflow非null、P-sfn-approval-readback
追加選択対象はRound 1 SA03 §4.12およびFINAL D1-F05を維持。AMP、Managed Grafana、Detector、Canary環境／Artifact、CloudWatch Add-onの生成物、Forwarder／Firehose、OpenSearch Serverless、各Adapter、Pipes、Scheduler、SSM／Maintenance、Security Lakeの関連付けを省略しない。既存の非対応選択を14件の証明で代替しない。
Statement構成
K2とB3の固定Templateを使用する。以下は`Effect=Allow`、Resource="*"を対象Key自身のPolicy内に限定したもの。
Sid	Principal.Service	Action	Condition
B11BNotificationBusCrypto	events.amazonaws.com	GenerateDataKey、Decrypt	StringEqualsの`kms:EncryptionContext:aws:events:event-bus:arn`と`aws:SourceArn`が実Bus ARN
B11BNotificationArchiveCrypto	同上	GenerateDataKey、Decrypt、ReEncrypt*	StringEqualsの同じSource Bus Context
B11BNotificationBusDescribe	同上	DescribeKey	暗号Contextから分離
B11BNotificationAlarmTopicCrypto	cloudwatch.amazonaws.com	Decrypt、GenerateDataKey*	SourceAccount=A、ArnEquals SourceArn=§6.2の昇順一意集合
B11BNotificationFunctionLogs	logs.ca-central-1.amazonaws.com	Encrypt、Decrypt、ReEncrypt*、GenerateDataKey*、Describe*	ArnEquals kms:EncryptionContext:aws:logs:arn=実Bare Log Group ARN
Actionsはすべて`kms:`付き。Classic EventBridgeとevent-busv2を混同しない。

ArchiveのStatementはBusと同じService・Key・Contextで一部の操作が重複する。Bus単独StatementのSourceArn制約だけを見てDomain全体が同じ制約を持つと判断してはならない。Statementを分割しても実効Allowの和集合は分割されない。

6.4 RC03-S02／SA03-S02 — X03・I03-A/B・B11B-T03・CR16

判定：SOURCE_READY。追加ClassはX33。

現行B3はローカルBindingのTableだけを`tables`へ登録し、constraints.values()でConstraint種別を失う。PrincipalとOperationsも非空検査だけである。

K[ops]について、E033とE035の全選択Tableを先に合成する。Helix最大1件、Ops最大4件。Rootごとに同じKeyの別Table Grantを余剰として誤拒否しない。

承認済み候補Class：
Field	必須条件
key_arn	K[ops]の実ARN
grant_id	非空、同一Key内で一意
grantee_principal	dynamodb.ca-central-1.amazonaws.com
retiring_principal	同上。候補Classでは非null
constraints	"Key集合=`{""EncryptionContextSubset""}`"
Subset	aws:dynamodb:tableName=選択実Table名、aws:dynamodb:subscriberId=A、他Keyなし
operations	Decrypt、DescribeKey、Encrypt、GenerateDataKey、ReEncryptFrom、ReEncryptTo、RetireGrantの重複なし完全集合
Provenance	対象Key、GrantId、承認Provisioner、CreateGrant、対象時点、Regionの一致
GrantのOperationsはAPIの列挙値であり、IAM Actionの`kms:`を付けない。

ListGrantsの全ページをPrincipal／GrantIdの絞り込みなしで対象にする。Truncatedと`NextMarker`を追跡し、欠落・繰返し・異なるKey・不整合を拒否。最終整合性に対し同一承認Windowで完全再読戻しまたは同等の独立Snapshot整合性証明を必要とする。

GrantIdを除く実質Permissionの重複も拒否する。Retiring Principalだけが違っても同一暗号権限が重複し得るため、別途検出する。承認されたMultiplicity契約がなければ複数件を自動許可しない。

AWS正式API／SDKには`GranteeServicePrincipal`、RetiringServicePrincipal、Constraints.SourceArn等があり、既存正規化v1の5項目だけで無損失表現できるとは限らない。独立Readerの原文対応証明なしに字段を捨てたり、Principal文字列を推測変換してはならない。

未知Grant、既知例と異なるConstraint、追加Service Class、不明な来歴はBLOCKED。TerraformによるGrantの二重管理、削除、Revokeは対象外。
6.5 RC03-S04／SA03-S04 — X03・I03-C・B11B-T02/T03/V05・CR16

判定：SOURCE_READY。

F=`arn:aws:events:Rgn:A:rule/P-rule-helix-forward`

D=`arn:aws:events:Rgn:A:rule/P-eventbus-ops/P-rule-helix-dispatch`

B=`arn:aws:events:Rgn:A:event-bus/P-eventbus-ops`

Q=`arn:aws:sqs:Rgn:A:P-sqs-helix`

PD=`arn:aws:sqs:Rgn:A:P-sqs-helix-dlq`

TD=`arn:aws:sqs:Rgn:A:P-eventbus-ops-dlq`
項目	Forward	Dispatch
Rule ARN	F	D
EventBus	default	B
State	DISABLED	DISABLED
Target Map Key／id	helix-bus	helix-queue
Target ARN	B	Q
Role	E036の`ops_helix_bus_forward`	null
Rule Target DLQ	TD	TD
Retry	maximum_event_age_in_seconds=86400、maximum_retry_attempts=185	同左
Input系	input、input_path、input_transformer全null	同左
Event Patternは`aws.cloudwatch`、CloudWatch Alarm State Change、A、Rgn、E067の単一Primary Composite ARN、detail.state.value=["ALARM","OK","INSUFFICIENT_DATA"]。障害AlarmをPrimaryとして経路へ戻さない。

Forward Roleは`arn:aws:iam::A:role/P-role-ops-helix-bus-forward`。既存TrustのSourceAccountとF、events:PutEventsの対象Bを比較する。別Role、追加Target、別Bus、Rule自身への送信は禁止。
Queue	CMK	Policy／Redrive	設定
Q	K[ops]	DispatchのみSendMessage、deadLetterTargetArn=PD、maxReceiveCount=5	Visibility 185、Retention 345600、WaitTime 20
PD	K[ops]	EventBridge Allowなし、redrivePermission=byQueue、sourceQueueArns=[Q]	Retention 1209600
TD	K[ops]	ForwardとDispatchだけSendMessage。PD代替不可	独立承認BaselineのRetention等を比較
各QueueのARN・URLを独立同定。Q、PD、TDは相互に異なる。source_event_rule_arns=[D]、source_topic_arns=[]。実Rootの`helix_route.dispatch_rule_arn`から単一要素配列へ投影する。

Resource Policy全文：
- Q：Q1の`HelixDispatchOnly`、events.amazonaws.com、sqs:SendMessage、Resource=Q、ArnEquals SourceArn=D。DenyInsecureTransportは`aws:SecureTransport="false"`。
- PD：Q1の`DenyInsecureTransport`のみ。QのSNS用`SnsSourceTopicsOnly`を追加しない。
- TD：E1の`HelixDispatchOnly`、SourceArn=[F,D]。DenyInsecureTransportは`aws:SecureTransport="false"とaws:PrincipalIsAWSService="false"`の両方。
- 障害SNS：E1の既存Sid、4件のSourceArn、SourceAccount=A、TopicのDeny。非H時はDenyのみ。
- Primary SNS：O1の既存Sidなし2 Statement。対象Composite単値、SourceAccount、既存Deny。
Transport QueueのRedriveAllowPolicy省略はアクセス不可の証明ではない。AWSの既定allowAllと実設定／関連付けを区別する。ListDeadLetterSourceQueuesはページング用`MaxResults`指定を含む完全取得が必要。実際にSourceが存在しないことと、将来の許可範囲も別に扱う。

LambdaはPython 3.13、arm64、Timeout 30。Mappingは`Disabled`、batch_size=10、maximum_batching_window_in_seconds=5、["ReportBatchItemFailures"]、maximum_concurrency=2。QのConsumerは承認Mapping UUIDのみ、PD／TDの未承認Consumer・Pipes・Replayを拒否する。

Q1の`TableKey`にK[ops]のDecrypt／GenerateDataKeyが存在する。QueueとTableのKeyが同じ場合、Queue用Statementだけを照合しても最小権限は証明できない。MutationとReadback Credentialも同じ実行Role上の別Statementであり、実際の分離はRC04のAuthority契約が必要。

6.6 RC03-S06／SA03-S06 — X04・I03-B・B11B-T03・CR16

判定：比較補強SOURCE_READY。単一Raw KeyはU41＝UNVERIFIED。

Conflict ID：RC03-CF41
- Statement A：AWS Pipes暗号化説明の`kms:EncryptionContext:aws:pipes:arn`。
- Statement B：同じ公式資料のKey Policyの`kms:EncryptionContext:aws:pipe:arn`および`kms:EncryptionContextKeys`の`aws:pipe:arn`。
- 正式API、CloudFormation、公式SDK、EventBridge文書履歴を追加確認。CreatePipe／UpdatePipe／DescribePipeはKey設定・Role・状態を扱うが、内部KMS要求のRaw Context Keyを規定していない。
- AWS SDK for Go v2 service/pipes/v1.32.6、API Version 2015-10-07の`CreatePipeInput.KmsKeyIdentifier`からも単一Keyは導出できない。
- Resource差、GenerateDataKeyとDecryptの操作差、API Version差で食い違いが説明できる正式記述は確認できなかった。公開された訂正・Support Statementによる解決も確認できない。正式非対応と断定するものではない。
- Raw CloudTrailは`requestParameters.encryptionContext`内のKey。IAMの`kms:EncryptionContext:`接頭辞を含めない。Vended LogsのSourceArnは代用不可。
既存B2の`_pipe_key_context`は2件の成功イベントと単一Mapを比較するが、実PipeとRoleはPrefix中心、approved_keyは引数、実Callerは未確認。B1はPipe非nullを先に拒否し、K2にはPipes専用Templateがない。Helperの存在を接続・承認済みと認定しない。

6.7 RC03-U31／SA03-U31 — AMP・X03・I03-A/B・CR15

判定：UNVERIFIED。

Conflict ID：RC03-CF31
公式資料の箇所	表記・内容
AMP Encryption Context説明本文	aws:amp:arn
Raw Context例	aws:aps:arn
Policy Example	kms:EncryptionContext:aws:aps:arn
GenerateDataKey／Decrypt監査例	aws:aps:arnとWorkspace ARN
Workspace API	kmsKeyArn等。内部Raw Keyの指定なし
同じAmazon Managed Service for Prometheus、Workspace暗号化の記述であり、AMPとAPSの名称の違いだけで正式Keyを決定できない。

service/amp/v1.54.7、API Version 2020-08-01、CreateWorkspace、WorkspaceDescription、公式履歴を照合したが、内部KMS Contextの改訂版や操作別使い分けを示す独立根拠は確認できなかった。例が複数一致していても、本文の矛盾を無視して確定しない。

確認済み契約：
- Workspace ARN=`arn:aws:aps:Rgn:A:workspace/<実Workspace ID>`。
- Workspace作成側の`kms:CreateGrant`、kms:DescribeKeyと、Service側のDescribeKey／GenerateDataKey／Decryptを区別。
- 公式説明は3 Grant。Regional Principal候補`aps.ca-central-1.amazonaws.com`、監査上の`invokedBy`等の表現差を区別する。
- Policy例の`kms:ViaService`と`kms:CallerAccount`は、それ自体でRaw Contextの確証にならない。
- GrantのConstraint説明と監査例の表示内容に差があり、3件の完全なClass・Multiplicity・Constraintを例だけで推定しない。
- 実Workspace、KMS Key、GrantId、Principal、CreateGrant来歴、同一世代のGenerateDataKey／Decrypt、Raw Context、独立承認を必要とする。
- DescribeKeyは暗号Context付き操作として比較しない。
M/amp_workspaceはFixture設定。Ingestion／Query IdentityはKey Policy Writerではない。未知Keyの許可、候補OR、Wildcard、Fixture境界解除は行わない。

6.8 RC03-S07／SA03-S07 — X03・I03-A/B・B11B-T03・CR16

判定：SOURCE_READY。未供給入力を利用する部分はX32／X35。
Document	現行の不足	確定する比較
event-archive-v1	State・Bus・Key中心	retention_days、event_pattern、実Archive ARN、全Archive集合、管理Rule識別
dynamodb-table-v1	Key Schema・Billing・PITR不足	実KeySchemaとAttributeDefinitions、PAY_PER_REQUEST、PITR、TTL、削除保護
sfn-workflow-v1	実Roleと外部Roleの結合不足	E066、承認Role、実Definition、CMK・300秒、STANDARD、ACTIVE
logs-group-v1	Bare ARNとCMK中心	STANDARD、削除保護、承認Retention、実Groupとの一致
E066は`state_machine_arns`の`approval_readback`単一Mapから単一配列へ変換する既存挙動を維持し、4 Table、Bus、Policy Storeを併せて確認する。単に最小要素数を満たすだけでは不十分。
7. Confirmed Source Implementation Contracts

7.0 共通の実装・受入契約

対象は§16記載のC上のPath、Symbol、既存Caller。以下は次回の許可取得後に実装できる契約であり、今回の変更ではない。

型・Canonicalization
- 既存v1/v2、_NOTIFICATION_DOCUMENTS、Root別閉じたShape、_strict、_sec_shape、requireを維持。
- Requiredは欠落不可。既存で明示的にnullableなField以外は非null。BooleanをInteger扱いしない。文字列は指定Format・非空条件を適用。Mapの未知Key、JSON重複Key、配列の意味上の重複を拒否。
- digestは既存の`json.dumps(ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)`のUTF-8 SHA-256。Hashは小文字16進64桁。Raw Digestは対象バイト列そのもの。両者を代用しない。
- Action・Resource・Principal等の順序非依存性が明確な箇所だけ正規化する。Condition演算子、NotAction、NotResource、明示Deny、単値／配列の承認表現を保持。新規Templateに未知構造、IfExists、拡張Wildcardを認めない。
- _sec_exactのDigest比較に先立ち型と完全構造を検証する。Digestのみで同一権限を認定しない。
Authority・Generation
- scope={project,environment,partition,account_id,region}はDEV、aws、A、Rgnの実承認Scope。Fixture・既存拒否Account・未承認Projectを除外。
- producer_generation_sha256=digest({source_commit,source_tree,state_identity,payload_sha256})を認証済みEnvelope由来で計算。
- consumer_state_identityは当該Rootの`producer_state_identity`と一致。source_inventory_sha256=digest(inventory.roots[root])。Configurationは`configuration_projection_sha256=digest(configuration_projection)`。
- selection_payload_sha256、profile_binding_sha256、consumer_commit、consumer_tree、Source Commit／Tree、Owner State Registryを個別照合。
- E033／E035は`key_consumer_readback_bytes`と`key_consumer_readback_raw_sha256`を使用。_lake_documentの131072 bytes、128 Documents、既存Envelope・Inventory・Bundle上限を引き上げない。
- 各Recordは`kind,raw_sha256,evidence_ref,document`。Documentは`schema_version=1,scope,owner_root,source_commit,source_tree,state_identity,observed_at,valid_until,kind,body`。raw_sha256=digest(document)は正規化ArtifactのHashであってAWS wire responseのHashではない。
- 独立Context上のOFFLINE／VERIFIED、承認Subject、取得者、利用目的、期限、失効、Raw Evidenceとの対応を要求。observed_at <= now < valid_until。ApprovalとObservationを区別。共通時間Parserを変更しない。
- 同一Edge内の同一Document参照以外のEvidence使い回しを禁止。E033／E035間では別Approval Ref、同じ実Key世代・同じ認証済み内容を要求する。
- 余剰Document、未参照Document、部分取得、Visibility不足、古い世代、承認取消、期限切れ、矛盾、Unknown Outcomeを拒否。
失敗・互換性

現行`_boundary`、_profile_blocked、unavailable、TYPED_KEY_CONSUMER_UNSUPPORTEDを保持。比較失敗は既存失敗経路へ伝播し、採用可能な証明の欠落を成功に変換しない。自動再実行、再送、実AWS取得、Approval消費、Grant作成、Policy変更を比較関数に追加しない。

Resource Identity、State Address、Root構成、Provider Lock、既存Version、Selection、13件の無関係なOPEN、M2a、Q3、Kustomize=false、STG／PROD非活性、Writerを変更しない。成功出力は既存の比較内部正常終了、既存Booleanまたは`COMPARED`相当まで。READY_OFFLINEを適用権限・Runtime合格へ昇格しない。

7.1 RC03-S05：Queue Configuration
- Exact Change Path：Q1 L16、Q2 L41。
- Symbol：local.queue_sse。
- Input：var.queue_kms_key_arn、既存string、nullable、default null。既存Scope／Key形式の条件を維持。
- 現行Output：CMK分岐の`kms_master_key_id=var.queue_kms_key_arn`と`sqs_managed_sse_enabled=false`。
- Required Output：CMK分岐の`kms_master_key_id`は変更せず、sqs_managed_sse_enabled=null。非CMK分岐は`kms_master_key_id=null`、sqs_managed_sse_enabled=trueを保持。
- Caller：Q1のObservability Adapter、Q2のDeveloper Access Schedule Controller。ResourceはQ1の`aws_sqs_queue.events`／`.dlq`、Q2の`.commands`／`.dlq`。
- Producer変更：Localのみ。各Queueの既存参照、outputs、Root入力、Alarm、Redrive、Retention、Timeout、Visibility、Lifecycle変更なし。
- Atomic Change Group：AC-Q1、AC-Q2を別許可単位とする。同一Localを使用するQueue側はそのまま一貫して反映する。Q2の許可不足をQ1の技術結論へ波及させない。
- Ownership：各既存Queue Writer。Catalogに当該Moduleの確定Owner行がない点はC02で解消。Root所有者をModule所有者として推定しない。
- Acceptance：既知CMKを設定したSourceで相互競合属性を同時指定しない。非CMK既存動作維持。HelixのCMK欠落・不一致・実Managed値欠落を拒否。既存暗号化の無効化不可。
- 非該当：このLocalにはObservation／Digest／Approvalの生成機能がない。実観測はB側・R33。
7.2 RC03-S03：Primary SNS InputとPolicy生成

Atomic Change Group：AC-KMS-PRIMARY。K1 L32–38、65–70、K2 L51–61、95–125、130–145、B1・B3・B4の対応箇所。

既存Inputと最小拡張

notification_key_policy_designはRootとModuleの双方で同一型とする。
- schema_version:number、値1
- scope:object、§7.0の5 string
- selection_payload_sha256:string
- profile_binding_sha256:string
- inventory_sha256:string
- bindings:map(object)、PurposeをKeyとし、各値は以下。
Field	Type	Required／Default
domain	string	必須、非null
resource_type	string	必須、非null
resource_arn	string	必須、非null
principal_arns	set(string)	必須、空集合
source_owner	string	必須、非null
configuration_sha256	string	必須、承認済みHash
primary_alarm_name	optional(string)	新規。既定null。Primaryの場合のみ非null必須
Top-levelは既存default null、M2aのnull必須を保持。Terraformのobject変換前に未知Field・重複・不正入力を拒否できる独立Projectionが必要。型変換後の消失を厳密検査とみなさない。

SelectionとBinding
1. Sなら`obs.alarm-topic`を1件、非Sなら禁止。
2. Eなら`ops.event-bus`と`ops.event-archive`を同時に含める。
3. Hなら`obs.helix.function-logs`を含め、EとHの両方で`ops.notification-topic`を含める。
4. 前項以外のWriter未対応Purposeを自動的に追加しない。Intentが空ならnull。全Consumer Inventory自体は別に保持する。
5. Primaryは`domain=ops`、resource_type=sns-topic、source_owner=observability、principal_arns=[]。resource_arnは独立承認`alarm_topic_design.topic_name`から再導出する。
6. primary_alarm_nameは`observability_signal_design.name`と完全一致。Topic名・Signal名とも承認Prefixに続く`[A-Za-z0-9_-]{1,220}`。専用Topicと障害Topicの同名禁止。Signalの`signal_id=cloudwatch.composite.primary`、Metric・Composite・Suppressor・障害Alarmの衝突を拒否。
7. 他Bindingに`primary_alarm_name`の非null値がある場合は拒否する。
8. Primary configuration_sha256は承認済みTopic構成に結合し、Signal構成Hashは認証済みInventoryとの参照一致を要求する。inventory_sha256は閉じたInventory全体のCanonical Digestとし、Root単位の`source_inventory_sha256`と区別する。
9. KMS Moduleに自由入力のAlarm ARN一覧や任意Principal一覧を渡さない。独立した構成確認がない状態で、入力`resource_arn`自体を期待値として再使用しない。
Output

K2の`local.notification_intent`、local.notification_statements.opsから§6.2・6.3の固定集合を生成。重複を先に拒否し、昇順配列へ変換。非空時のみ`B11BNotificationAlarmTopicCrypto`を1件生成し、Bus関連3件の後に配置する。

aws_kms_key.domain.policyの既存合成、Base Deny、Rotation、prevent_destroy、Sid衝突拒否を維持。OBS／EventingのSNS Policy Writerは変更しない。

Caller／Consumerと制限

KMS Root→既存KMS Module→Prepared Policy。BinderはInventoryから独立再導出する。現行BのInventoryにはKMS Rootへの実入力そのものを認証する新規Fieldが存在せず、入力供給・真正性の接続はX32/C03。未供給の経路を追加済みと扱わない。

Acceptance

4選択組合せでBinderとWriterのPublisher集合が一致し、空集合ならSidなし、非空なら1件。誤Owner・余剰Alarm・同名衝突・非選択Binding・不正Prefixを拒否。M2aとFixtureの排他的条件を維持する。
7.3 RC03-S01：Domain Policy比較

Atomic Change Group：AC-BINDER-AWS。B1–B5の既存関数内のAWS比較処理。
- _notification_inventory(profile, selection, inventory, context, evidence, commit, tree) → bool
- _notification_documents(eid, info, data, bound, scope, now, context, inventory) → (documents, sorted(refs))
- _notification_keys(info, docs, data, inventory, scope) → bool
- _notification_bus_statements(bus) → list[statement]
- _source_consistency(leaves, scope)：正常終了または拒否
既存Signature・出力を維持。既存`_source_leaf`、_dependent_source_edge、Bundle呼出経路を変更しない。

処理順
1. Selectionと認証済みRoot別Projectionから§6.3のResource集合を導出。resource_purposes:list[str]を昇順一意・完全一致で検証。
2. 6 Domainに対して期待Purpose集合と実Key参照を構築。Bindingを別Purposeへ重複使用しない。
3. E033／E035各Edgeの`bindings`は当該RootのPurpose集合と完全一致させる。各Bindingの`resource_arn,key_domain,key_arn,resource_document,policy_document,key_metadata_document,permission_document,grants_document`を検証。既存のGrant Document要求を弱めない。
4. 全Rootの選択からDomain単位の追加Statementを一度だけ導出。Bus・Archiveの両方が同一Templateを必要とする場合、完全一致する定義だけを共通の1件へ集約する。
5. 独立承認済みBase、既存Storage／Service S3、今回追加分の順序をK2と一致させる。Baseの再作成Writerを追加しない。
6. BaseとのSid衝突、追加Sid欠落、重複Sid、重複Permission、未承認Statement、過剰Allow、条件緩和、非選択Consumerを拒否する。
7. kms-policy-v1の`key_arn,base_policy,expected_policy,actual_policy,statement_digests`を型・構造・内容とも完全比較。statement_digestsは追加Statementごとの既存Digestの昇順一意配列。Key Policy上限32768 bytesを維持。default以外の関連Policyが未分類なら保留。
8. kms-key-v1を実Key、alias、CUSTOMER、Enabled、SYMMETRIC_DEFAULT、ENCRYPT_DECRYPT、enabled=true、rotation_enabled=trueと比較。
9. 各PurposeごとにPrincipal、Action、Resource、Condition、実Association、Grant、明示Denyと、Role ID・Trust・Boundary・Managed／Inline Policy・Session・組織統制・Endpoint統制の承認Receiptを比較。汎用IAM評価器を新設しない。
10. E033／E035双方にある同一`(kind,key_arn)`のKMS DocumentはBodyだけでなく、Owner、Scope、Commit、Tree、State、観測世代を一致させる。既存Helix側の同一Document比較と矛盾する再構成をしない。
11. 全参照Documentの使用済み集合と入力MapのKey集合を一致させる。別EdgeのApproval Ref使い回しは禁止。
12. 未分類Grant、実効権限、Base真正性、追加Consumer、独立Visibility不足は`unavailable`または既存拒否として保持する。
_source_leaf L3983–3984は現状、Key Authority不足で後段Consistencyより前に停止する。後段比較を追加しても上流のTrust不足を解消したことにはならない。到達させるためのGuard迂回は禁止。

Acceptance：E033単独、E035単独、両方の比較時に選択全体の期待Policyが同一。別Key、別世代、同一Hashだけの自己申告、追加権限、未知Consumer、Policyの一部一致を拒否。

7.4 RC03-S02：Grant分類

AC-BINDER-AWS内のB3 L3560–63、3605–15、3686–3700。

Inputは既存`kms-grants-v1={key_arn:string,grants:list[object]}`。各Grantは`grant_id:string,grantee_principal:string,retiring_principal:string|null,operations:list[string],constraints:object`。DynamoDB候補は§6.4を適用する。
1. inventory.roots全体からTable集合を導出してからGrant比較を開始。
2. GrantのKey ARN、ID、Principal、Constraint種別、完全なContext、操作集合の順に検証。
3. constraints.values()による分類をやめ、Key集合と`EncryptionContextSubset`を明示的に検査。
4. GrantId一意性、同一実質Permission、Table別Coverage、別Key・Account・未知Table、過剰操作を検査。
5. 非DynamoDB Grantは別Class契約なしに同じ形式へ写像しない。追加Classまたは実Multiplicityが未承認なら`unavailable`。
6. 原文との無損失対応、全ページ、来歴、失効はX33の独立契約。不足時は比較が内部的に一致しても成功を返さない。
Outputは既存Booleanと失敗経路のみ。Grant生成・削除命令なし。E033のHelix TableとE035の4 Tableが同じKeyに存在しても、Root差だけで誤拒否しないことを受入条件とする。

7.5 RC03-S04：Transport比較

AC-BINDER-AWSのB1、B3、B4。

_notification_source_input(eid,data,details,fields,inventory,scope,selection,context,review,now,docs)の既存OutputであるPayloadまたはE140のRoute比較結果を維持する。
- _notification_inventory：len(source_event_rule_arns)==1から`source_event_rule_arns==[D]`へ強化。source_topic_arns=[]を保持。
- _notification_keys：Q、PD、TD、Primary／障害Topicについて§6.2・6.5の期待ARN、実Key、厳密Boolean、Policy全文を比較する。
- _notification_source_input：Rule ARNをF／D、Target Mapを既存単一IDの完全Mapに固定し、内部idとの一致、各Role、DLQ、Retry、Payload nullを検証する。
- redrive_policyはQで`{deadLetterTargetArn:PD,maxReceiveCount:5}`、PDの`redrive_allow_policy`は`{redrivePermission:"byQueue",sourceQueueArns:[Q]}`。それ以外の属性は独立した実設定・承認Baselineに従い、欠落を承認済みnullと推定しない。
- sqs-queue-v1のQueue URL、ARN、CMK、Managed、Visibility、Retention、WaitTime、Redrive、Policyを全比較。取得できない既定値を仮定しない。
- sns-topic-v1はArn・CMK・Policy・完全なSubscription／Publisher集合。障害TopicへのSubscription、Helix QueueへのSNS Ingress、障害通知の再流入禁止。
- helix-transport-inventory-v1は`bus_rule_arns,rule_targets_by_arn,queue_consumers_by_arn,sns_subscriptions_by_topic_arn,redrive_sources_by_queue_arn,pipe_sources_by_arn,archive_replay_authorized`の全既存Fieldを使用。管理RuleとアプリケーションRuleを識別し、未知経路は拒否。
- _source_consistency：既存E138／E139のInventory、E139／E140のFunction一致を保持。E033／E035の同じResource DocumentとのARN・Key・Owner・Generation一致を追加。独立Approval Refは共有しない。
- E138単独のCompanionは既存E035。Helix全体ではE033〜036、E065〜067、E138〜140と選択されたE136／137を現在のFlat Companion契約で照合する。E118はPagerDutyであり追加しない。
受入条件は§6.5の全項目、実Queue Consumer・Redrive Sourceの完全性、追加Target・誤Rule ARN・別Role・別Key・別世代・余剰Policy拒否。RC04のState処理やTimestamp処理は変更しない。
7.6 RC03-S06：Pipes純粋比較

B2 L3516–3538。AC-PIPE-COMPARE。既存関数：

_pipe_key_context(events, *, scope, key_arn, pipe_arn, role_arn, start, end, approved_key)

既存呼出元が確認できないため、共通Signatureの拡張とは分離する。Role IDおよび承認対象との照合はPipes専用の純粋比較層に限定する。既存Helperの成功時Outputは`None`、失敗時は既存拒否。Policy・Approval・Raw Key選択の出力を作らない。

比較入力

Round 1 SA03 §4.15の`pipe-kms-observation-v1`と`pipe-kms-approval-v1`の閉じた候補Shapeを保持する。実Authority採用済みSchemaではない。
- Observation：schema_version=1、kind、scope、selection_payload_sha256、profile_binding_sha256、source_generation_sha256、pipe、window、reader、events、describe_key、coverage、manifest_sha256。
- pipe：arn、name、source_arn、target_arn、role_arn、role_id、kms_key_arn、desired_state、current_state、configuration_sha256。
- window：start、end、observed_at、valid_until。
- reader：authority_ref、principal_arn、principal_id、source_id、source_generation、integrity_evidence_ref、revocation_ref。
- events：厳密な2件。各event_id、event_time、event_source、event_name、aws_region、recipient_account_id、identity_type、identity_account_id、session_issuer_arn、session_issuer_id、key_arn、encryption_context、raw_event_sha256、evidence_ref。
- describe_key：key_arn、caller_arn、caller_id、metadata_sha256、authorization_evidence_ref、observed_at。
- coverage：source_scope_sha256、window_sha256、complete、conflicting_event_ids。
- Approval：schema_version=1、kind、scope、Selection／Profile／Source世代、observation_raw_sha256、observation_sha256、manifest_sha256、pipe_arn、role_arn、role_id、key_arn、event_ids、event_hashes、window_start、window_end、raw_context_key、context_value、operations、describe_key_evidence_ref、approver_authority_ref、approver_principal_id、approval_id、issued_at、valid_until、revocation_ref、signature_ref。
Hash、String、Boolean、UTC時刻、UUIDは§7.0と既存の専用型を適用。必須Fieldに既定値なし。Manifestは自己Hashを除く閉じたCanonical Projection。EventのID・Hashは同じ承認順序で対応付け、操作ごとの対応を失わない。

比較順
1. 実Pipe ARNは`arn:aws:pipes:Rgn:A:pipe/P-eventbus-ops-pipe`。Sourceは承認済みOperations Intake Queue、Targetは実B、Roleは`ops_event_pipe`の承認ARN／Role ID、鍵はK[ops]。Helix QueueやSource暗号用鍵を流用しない。
2. DesiredState、CurrentStateは両方STOPPED。
3. kms.amazonaws.comの成功したGenerateDataKeyとDecryptを各1件。異なる正規化UUID、同一A・Rgn、AssumedRoleのSessionIssuer ARN／ID、対象鍵、同一承認Window、対象世代を要求。
4. 原文`errorCode`／`errorMessage`なし、明示的な鍵同定、start <= eventTime <= end。DecryptのAPIでKeyId省略が可能な場合があっても、本比較の明示同定条件は緩めない。
5. 両操作の`requestParameters.encryptionContext`が厳密に`{approved_key:実Pipe ARN}`。Raw Keyは独立承認された候補1個のみ。追加Key、両候補、ログ用Context、別用途を拒否。
6. DescribeKeyは別Receipt。暗号Context条件の代用にしない。
7. Raw Event、正規化記録、全Windowの矛盾不在・完全性、承認者の独立性、発行順、失効、対象世代を照合する。単なる`complete=true`や引数`approved_key`は証明ではない。
承認後のPolicy要件はD1-02どおり、実Execution Role、対象Key、GenerateDataKey／Decrypt、StringEquals kms:EncryptionContext:<単一承認Key>=実Pipe ARNと`ForAllValues:StringEquals kms:EncryptionContextKeys=[単一承認Key]`。存在条件を省かない。DescribeKeyは別Statement。現在の承認・実観測不足のままPolicyを生成する変更はSOURCE_READYに含めない。

X41、C03、C06、R41未解消時はInventoryの現行Pipe拒否を維持。

7.7 RC03-S07：追加Resource Document

AC-BINDER-AWS内B3・B4。既存Body Fieldを追加せず、以下の期待値を使用。

Archive

operations_design.events.name=P-eventbus-ops、retention_daysは1〜365の整数、sourcesはOPの承認集合から非空、一意。

event_pattern={account:[A],region:[Rgn],source:sorted(sources)}。

実`archive_arn`、source_bus_arn=B、K[ops]、state=ENABLED、Retention、Pattern完全一致。Bus側の`archive_arns`にも含める。Archiveの管理Ruleは独立確認し、Replay Authorityを付与しない。

DynamoDB
Table	HASH	RANGE	PITR	TTL
ops-findings、ops-operations、ops-analysis	PK:S	SK:S	enabled、approved_pitr_days=1〜35	false／null
ops-idempotency	PK:S	なし	同上	false／null
P-dynamodb-helix	dedupe_key:S	status:S	enabled、具体日数は独立承認値が必要	true／expires_at
全件PAY_PER_REQUEST、SSE KMS、ENABLED、K[ops]、deletion_protection_enabled=true。key_schemaはAPIのKeySchemaとAttributeDefinitionsを名前で結合し、HASH、RANGE順に型まで比較。Readerの承認済み内部表現に型情報がなければX32で保留し、文字列型を自動補完しない。WatermarkのTTL非設定はRC04のItem契約。

Step Functions

arn:aws:states:Rgn:A:stateMachine:P-sfn-approval-readback、STANDARD、ACTIVE、CUSTOMER_MANAGED_KMS_KEY、K[ops]、300秒。E066の単一Workflowと一致。役割は`operations_design.readback_workflow.role_key=ops_readback`、外部Roleの実ARN／ID・Boundary・承認Receipt、iam-effective-v1.role_arnと一致。

definition_sha256はW2の固定ASLファイル原文に対するSHA-256。W1のSource出力は設定値由来であり、実Definitionの観測ではない。独立Readerは`DescribeStateMachine`のALL_DATAで対象Definitionを取得したことを証明し、承認された同一バイト表現で比較する。METADATA_ONLY、欠落、別Definitionは不合格。

既存D1-F04の`AllowOpsReadbackWorkflowCrypto`、Decrypt／GenerateDataKey、対象K[ops]、StringEquals kms:EncryptionContext:aws:states:stateMachineArn=実Workflow ARN。Execution RoleへViaServiceを類推追加しない。Provisioner、Execution、Readerは別主体。外部Role変更禁止。

CloudWatch Logs

arn:aws:logs:Rgn:A:log-group:/aws/lambda/P-lambda-helix、K[logs]、STANDARD、deletion_protection_enabled=true、実`retention_in_days`を承認済み有効構成と一致させる。Stream wildcardや末尾`:*`を許容しない。DEV既定値またはModule既定値から実観測値を推定しない。

上記の各Documentは実OwnerのState・Source・API観測の三者一致が受入条件。Bindingが正しいだけでは実効Authorityの代替にならない。
8. Existing Implementation Already Satisfied

今回新たに切り分けた変更不要項目のみ。
- RC03-A01／ALREADY_SATISFIED：Q3のKarpenter ControllerではCMK時にManaged属性null、PrereqsとE1のTransport QueueはKeyのみ。Q1／Q2と同じ修正を横展開する必要はない。
- RC03-A02／ALREADY_SATISFIED：W1の`aws_sfn_state_machine.this`は実Resourceの`encryption_configuration`を候補出力に使用し、参照先W2のDefinition一致もSourceで検査している。Resourceの再設計や同じ定義の二重生成は不要。実Roleと独立Definition観測の不足だけをS07で扱う。
これらは対応するSource条件の充足であり、実環境合格ではない。

9. Shared Source Change Contract
Shared File／Owner・Writer	Existing Signature／Input／Output	RC03変更要求	Caller・互換性・依存
scripts/ci/draft_interface_binding.py／CI-INT・main exclusive	_notification_inventory(profile,selection,inventory,context,evidence,commit,tree)、既存ProfileとInventory→bool	Selection完全比較、[D]、Name・Owner・Purpose検証	Profile Binding。既存Unsupported拒否を維持
同上	_notification_documents(eid,info,data,bound,scope,now,context,inventory)→documents,refs	既存Shape・世代・Owner・参照の厳密化	_source_leaf。共通Digest・Scope変更なし
同上	_notification_keys(info,docs,data,inventory,scope)→bool	AC-BINDER-AWSのDomain、Grant、SNS／SQS、追加Document	E033／E035。アップストリームのAuthority不足を無効化しない
同上	_notification_source_input(eid,data,details,fields,inventory,scope,selection,context,review,now,docs)→payload／route	E065／067／138／139のAWS部分	E140のNetworkとHelix AuthorityはRC04／05の領域
同上	_source_consistency(leaves,scope)→正常終了／拒否	同一Key・Resource・世代・Target比較	既存Flat Companion。RC04／05／06と変更行を統合
同上	_pipe_key_context(events,*,scope,key_arn,pipe_arn,role_arn,start,end,approved_key)→None／拒否	Pipe専用の厳密対象・Role ID・UUID・単一Context比較	実Caller未確認。専用層のみ、共通Signature変更なし
infra/modules/event_integration_adapter/main.tf／既存Queue Writer	local.queue_sse→events／dlq	L16のCMK分岐null化	RC04の同File時間・State契約とは別変更。185／30／5を保持
infra/modules/instance_schedule_controller/main.tf／既存Queue Writer	local.queue_sse→commands／dlq	L41のCMK分岐null化	別C02。Developer AccessのRoot許可を継承しない
K1・K2／PR-S・S1 integration exclusive	notification_key_policy_design→`aws_kms_key.domain.policy`	Primary optional string、選択集合、単一Sid	Root・Module・BinderをAC-KMS-PRIMARYで整合
Bの`_bind_bundle`は当該Edgeに応じて証明項目を扱う。E033／E035の`document_evidence_refs`はLeafのSubjectとEnvelopeで検証し、今回のAWS比較を理由にBundle共通Schemaへ無断追加しない。

scripts/local-workflow/handoff.py、cicd/security-lake/configure_datadog_subscriber.py、Network ResourceへのRC03独自変更なし。Approval、Journal、Vendor Mutation 13操作、Session、Cleanupの変更要求なし。

単独適用の競合：RC04のHelix証明、RC05のRoute証明、RC06のElastic証明が同じ共通関数・世代定義を独自変更すると、既存のApproval参照や同一Subject判定が破綻する。I08で既存CI-INT Writerによる単一統合を必要とする。

10. Cross-Task Dependencies
Dependency ID	Upstream→Downstream／Source・Symbol	Required Input→Output・Type／Evidence	Existing→Proposed Contract／Trust・Failure・Integration
RC03-D01	RC03→RC04、Q1、B _notification_source_input	F/D/B/Q/PD/TD、Mapping UUID、Role ID、Table・Key・Log ARN、Configuration Generation→同一実Resourceの認証済み閉じたDocument	E138–140の既存比較に厳密Policy・Redriveを追加。別世代・別Consumer・不明AuthorityはHelix dependent lane拒否。再送可否へ転用しない
RC03-D02	RC04→RC03、B _source_consistency／Helix専用比較	認証済みNative Event、Transition Generation、Mutation／Visibilityの別Subject、Credential Metadata、Watermark→独立Authority Receipt	OD-R04はNative専用。KMS／Approval時刻緩和禁止。未証明時はMapping非活性維持
RC03-D03	RC05→RC03／RC04、B E140・`_helix_egress`	実VPC、Subnet、SG、AZ、Route Generation、同一Function→認証済みRoute Evidence	AWS Resource Identityを共用。Network構造やBinderの経路合格条件をRC03で決定しない。Route不明時は外部アクセス不可
RC03-D04	RC01↔RC03、Security Lake、Subscriber関連Writer	実Lake、S3 Bucket／Prefix、通知Queue、Role・Key ARN、Source Version、Subscriber Owner、設定世代→Purpose別IAM・KMS・Policy Receipt	管理Role・Subscriber Role・Invocation Role・ETLを分離。別契約のGrant転用禁止。不明な権限・追加経路は当該Vendor拒否
RC03-D05	RC06↔RC03、B E113／Elastic証明	実Object Version、Bucket Key有無、実Key、SQS、専用Role、承認Reader→同一対象のKMS関連付け・権限証明	OFFLINE／LIVE分離。S3 GetObject資料差は下記。実権限不足を推測追加しない
RC03-D06	RC02→RC03、cicd/promotion/selection_contract.py::bind_handoff_bundle	既存承認済みSelection・Commit・Tree・Artifact参照・Runner Identity→真正なInput	PublisherやArtifact承認でAWS Observation Approvalを代用しない。世代不一致なら比較拒否
RC03-D05の補足：S3 GetObject API ReferenceはSSE-KMSの場合にGenerateDataKeyとDecryptを記載する一方、S3 User Guideのダウンロード説明およびRequired permissionsの記載はDecrypt中心である。HeadObjectのChecksum Modeは別条件。対象API、Bucket Key、実Reader・権限の独立確認なくGenerateDataKeyを追加せず、RC06の取得契約との整合事項とする。N10参照。
11. External Contracts Required

X31：AWS Security／IAM／KMS独立Reader・Approval

ROUND1から継続。AWS KMS、IAMの公式Get／List APIと評価原則は確認済み。欠落しているのは実Baselineと独立Actorの契約。

最小入力：Schema Version、Reader ARN／ID、承認Actor ID、Scope、Key・Role世代、各PolicyのRaw／Canonical Digest、Managed Policy Default Version、Boundary、組織・Session・Endpoint制約、失効照会、完全性証明。

解除条件：対象6 Domainの承認Baseと全実効経路を、Policy Writer以外のReaderによって同一世代へ結合できること。S01、S07の比較は先行可能。

X32：全Consumer Inventory・Notification Intent供給

ROUND1から精密化。提供者は各Root Owner、KMS Owner、既存承認基盤Owner。

必要な正式入力：
- 既存Inventory v1に対応する認証済み実構成、Root State、Selection、各Purpose、Resource ARN、Key ARN、Configuration Hash。
- Primaryの`topic_name`、signal_id、signal.name、各構成Hash、Topic実出力、対象RootへのIntentの対応。
- Additional Consumerの全子Resource、存在／不存在、Key、承認Owner、適用Version。
- 既存`key_schema`の内部型・AttributeDefinitions対応、承認Retention、Helix PITR期間等のProjection。
- Terraform変換前の閉じたRaw入力と、独立生成された期待Bindingの対応。
固定SourceはM2aおよびFixture境界により非Fixtureの実投入経路を成立させていない。解除条件は承認済みの独立供給・検証契約が存在し、実Scope・世代・Purposeの余剰／欠落を排除できること。比較のために実活性化は不要。

X33：Service-managed Grant Class Catalog

ROUND1から精密化。提供者はKMS、DynamoDB、AMP、その他選択ServiceのOwner。

対象：AWS KMS ListGrants／`CreateGrant`、GrantListEntry、GrantConstraints。最小非機密入力はAPI版、全ページReceipt、KeyId、GrantId、GranteePrincipal／GranteeServicePrincipal、RetiringPrincipal／RetiringServicePrincipal、Operations、Constraint種別と全内容、Class、Multiplicity、作成者・作成時刻・失効状態。

正式v1への無損失Projectionまたは別途承認された表現が必要。既存Fieldに収まらないSourceArn等を切り捨てない。解除条件は全Grantが独立承認Classへ一意に分類でき、同一Keyの未知Grant・余剰権限・重複・欠落がないこと。

X34：SNS／SQS／EventBridgeの実KMS条件

ROUND1から継続。CloudWatch→Primary／障害SNS、Dispatch→Q、Forward／Dispatch→TD、Lambda→Qを別Purposeとし、実Principal、対象Key、SourceArn／SourceAccount、Context、Action、適用Policy Version、同一Region／Accountの承認Receiptを必要とする。

Resource PolicyからKMS要求条件を推定しない。実際の伝播・実効Policyと最小権限が証明された場合だけ解除する。

X35：外部Role・Service別Resource Authority

ROUND1から継続。ops_readback、ops_event_pipe、Scheduler、AMP、Security Lake等のOwnerが、Role ARN／ID、Trust、Boundary、Managed／Inline Policy、Key、Resource ID、Version、Reader権限、実効Permission、Service Grantを提供する。

SchedulerのSchedule復号、Target SQS送信、Watchdog Publishは別契約。Security LakeのETL、S3 Access、SQS通知、Lake Formation Queryも別契約。外部Roleを自動変更しない。

X41：Pipes Observation・Approval Authority

ROUND1から精密化。CloudTrail監査Owner、KMS Security Approverが§7.6の閉じたObservation／Approvalと実主体・署名・失効・全Window完全性を供給する。

必要API：DescribePipe、実Role／実Key Reader、既存CloudTrail記録。対象API世代と実Pipe構成を固定し、異なるイベントIDの成功2操作、同一単一Raw Key、全対象世代の矛盾不在、独立承認、STOPPEDを満たした場合だけ解除する。

X31〜35、X41について、実CredentialやSecret本文は入力として要求しない。

12. Codex Environment Checks Required
ID	Round 1確認済み・Round 2解消	実装時または指定環境で残る確認
C01	固定C、Tree、調査対象Sourceの確認	実Checkout、HEAD、Parent、Tree、Branch、Origin、Local／Remote、Worktree、Index、Untracked、AGENTS.md、Catalog、Workflow Trigger、Open PR。差分があれば書込み停止
C02	§16の固定Path、Blob、Mode、既存Caller、KMS／CI-INT Writer、Q2の前回許可外を特定	次回Permit、変更目的、Protected Scope、Owner、FU、Writer、共有File、実Blob一致。Q1／Q2のModule所有をRootから推定しない
C03	_pipe_key_context実Caller不足、Authority不足、M2a・Fixture、既存Leaf停止位置を静的特定	実装環境で既存Reader、Launcher、Runner、承認主体、実Injection、対象Caller、失効、Cleanupを非機密証明で照合。新規Authority創作不可
C04	RC03対象外	RC06のWorker Host。今回未実施
C05	RC03対象外	RC06のArtifact資格確認。Provider公式Sourceの確認とは別
C06	Provider 6.72.0／SDK 2.40.1のコード上の挙動、固定Lockを確認	供給された非機密Schema、Manifest、独立Baseline、承認Version・Scope・Generationと固定情報の一致を確認
C02の既存Path・Writerの静的調査やProvider内部動作を再度研究する必要はない。今回確認できない将来の許可・実Checkoutの鮮度だけを残す。

13. Runtime Evidence Required

以下は将来の別承認による観測条件であり、今回取得していない。

共通条件：DEV／aws／A／Rgn、実Resource ID、ARN、Role ID、Key ID、構成版、選択・State・Source・Policy世代、独立ReaderのIdentity、実発行元、観測時刻、RawとCanonicalの両Digest、完全性、承認TTL、失効確認。対象変更反映後、同一承認Window、observed_at <= now < valid_until。承認取消・Role再作成・鍵変更・構成変更・失効不明時は再利用不可。
ID	Producer／Independent Reader対象	比較・合格条件
R31	AWS KMS DescribeKey、ListAliases、GetKeyRotationStatus、ListKeyPolicies、GetKeyPolicy、ListGrants、IAM GetRole、Policy全件、組織・Session・Endpoint統制	6 Domain、実効Principal、全許可・拒否経路、実Key世代一致
R32	CloudWatch DescribeAlarms、SNS GetTopicAttributes、ListSubscriptionsByTopic、KMS監査	Primary／障害Alarm、Actions、Topic、Publisher、Subscription、実Key要求の完全一致
R33	EventBridge DescribeEventBus、DescribeArchive、ListArchives、ListRules、DescribeRule、ListTargetsByRule、SQS GetQueueUrl、GetQueueAttributes、ListDeadLetterSourceQueues、Lambda GetFunctionConfiguration、ListEventSourceMappings、GetEventSourceMapping	全Rule／Target、3 Queue、SSE、Redrive、Role、実Keyと旧鍵履歴、全Consumer、Mappingの無効状態、Replay不許可
R34	KMS ListGrants全ページ、既存CloudTrail CreateGrant、DynamoDB DescribeTable、DescribeContinuousBackups、DescribeTimeToLive	全選択Table、Class・来歴・Coverage、Key・PITR・TTL・削除保護
R35	Step Functions、Logs、Scheduler、AMP、Security Lake等の選択別Describe／Get／Listと独立IAM Reader	実Role、Definition、Retention、Workspace ID、各Service Grant、CMK・Raw Context、ProvisionerとReaderの分離
R41	既存CloudTrail KMS実記録、DescribePipe、承認Role／Key Reader	§7.6の成功2件、同一単一Raw Key、全Window、承認、STOPPED
全イベント・全対象の取得不能を空集合とみなさない。Message滞留中に旧Keyが必要な可能性を無視しない。鍵削除、Grant取消、Pipe起動、Replay、実Traffic、メッセージ送信、Secret取得を証拠不足の解決方法としない。

14. New Owner Decisions Required

NEW_OWNER_DECISION_REQUIRED：NONE

既存OD-R01〜09を再承認対象としない。

Schedule Controllerの既存変更許可は今回存在しない。次回C02で当該Path・目的・Writerを明示的に許可する必要がある。これは技術方式の新規Owner判断とは別の実装許可条件である。Writer変更、置換、State移行、暗号権限追加を今回の解決策として前提にしていない。
15. Official Reference Register

参照日：2026-12-16。AWS latestは公開仕様の参照であり実Tenantの導入状態ではない。R1=ROUND1_REUSED、再=ROUND1_RECHECKED、新=ROUND2_NEW。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
F01–05	R1	AWS／HashiCorp	EventBridge Bus／Archive	Classic／6.72.0	Bus (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-event-bus-cmkey.html)・Archive (https://docs.aws.amazon.com/eventbridge/latest/userguide/encryption-archives.html)・Provider (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/events/archive.go)	Context、Key、Archive	Classicの暗号契約	実効性は別
F06–07	再	AWS	SNS encryption keys／Alarm changes	latest	SNS (https://docs.aws.amazon.com/sns/latest/dg/sns-key-management.html)・CloudWatch (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Notify_Users_Alarm_Changes.html)	Service publishers／SourceArn	PublisherとResource条件	KMS伝播の証明ではない
F08–09	再	AWS	EventBridge targets／SQS key management	latest	Targets (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-targets.html)・SQS (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-key-management.html)・Lambda (https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)	Producer、Consumer、Visibility	Key履歴・Queue権限・Visibility	実Policyは別
F10–13	再	AWS	DynamoDB encryption／KMS Grants	latest	DynamoDB (https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/encryption.usagenotes.html)・ListGrants (https://docs.aws.amazon.com/kms/latest/APIReference/API_ListGrants.html)・CreateGrant (https://docs.aws.amazon.com/kms/latest/developerguide/ct-creategrant.html)	Grant例・Pagination・来歴	Table／Accountと7操作候補	全Grant合法形式ではない
F14	再	AWS	Encrypting EventBridge Pipes data with AWS KMS keys	latest	Pipes (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-encryption-pipes-cmkey.html)	Encryption Context、Key policy	plural／singular矛盾	単一Raw Key未確定
F15–16	R1	AWS／HashiCorp	DescribePipe／CloudTrail evidence	latest／6.72.0	DescribePipe (https://docs.aws.amazon.com/eventbridge/latest/pipes-reference/API_DescribePipe.html)・Integrity (https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-custom-validation.html)・Decrypt (https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html)	State、Identity、監査	実状態・真正性を分離	既存成功記録が必要
F17–20	再／R1	AWS	KMS conditions／Policy evaluation	latest	Conditions (https://docs.aws.amazon.com/kms/latest/developerguide/conditions-kms.html)・ListKeyPolicies (https://docs.aws.amazon.com/kms/latest/APIReference/API_ListKeyPolicies.html)・Evaluation (https://docs.aws.amazon.com/kms/latest/developerguide/policy-evaluation.html)・PutKeyPolicy (https://docs.aws.amazon.com/kms/latest/APIReference/API_PutKeyPolicy.html)	EncryptionContextKeys、PolicyName、Deny、サイズ	Raw Context、複数権限経路、32768 bytes	実効Authorityは別
F21–23	R1	AWS	Step Functions／Scheduler／Logs	latest	SFN (https://docs.aws.amazon.com/step-functions/latest/dg/encryption-at-rest.html)・Scheduler (https://docs.aws.amazon.com/scheduler/latest/UserGuide/encryption-rest.html)・Logs (https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html)	Caller、Execution、Context	役割と暗号化条件の分離	実Role未供給
F25	再	AWS	AMP Encryption at rest	latest	AMP (https://docs.aws.amazon.com/prometheus/latest/userguide/encryption-at-rest-Amazon-Service-Prometheus.html)	Grants／Context／CloudTrail	3 Grant、本文と例の矛盾	Raw Key未確定
F27–28	R1	AWS	Security Lake／S3／Delivery	latest	Lake (https://docs.aws.amazon.com/security-lake/latest/userguide/data-protection.html)・Subscriber (https://docs.aws.amazon.com/security-lake/latest/userguide/create-subscriber-data-access.html)・Firehose (https://docs.aws.amazon.com/firehose/latest/dev/controlling-access.html)	ETL、Data Access、Delivery	目的別Authority	他担当の製品契約を代替しない
F33–35	再	HashiCorp	AWS Provider／SDK	6.72.0／2.40.1	queue.go (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sqs/queue.go)・go.mod (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/go.mod#L329)・schema.go (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/helper/schema/schema.go)・values.go (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/internal/configs/hcl2shim/values.go)	Queue L90–94、158–163、SDK L1871–1965、55–62、130–143	既知falseの競合、null省略	静的判定
F36	R1	HashiCorp	CloudWatch Alarm／DynamoDB	6.72.0	Alarm (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/cloudwatch/metric_alarm.go#L60)・Table (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/dynamodb/table.go#L389)	属性Default／Computed	Alarm既定true、PITR期間	実状態ではない
N01	新	HashiCorp	SQS Queue CRUD	6.72.0	Source (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sqs/queue.go#L178)	L178–195、225–264、285–321、335–358、388–421、456–463	属性送信、Read、差分処理	実行なし
N02	新	HashiCorp	AttributeMap	6.72.0	attrmap.go (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/attrmap/attrmap.go)	L54–95、103–146、151–194	設定済みBoolean、欠落、Update差分	API原文の代替不可
N03	新	HashiCorp	Plugin SDK configuration validation	2.40.1	gRPC (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/helper/schema/grpc_provider.go#L397)・ResourceConfig (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/terraform/resource.go#L86)・Provider (https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.40.1/helper/schema/provider.go#L334)	Validation呼出経路	Configuration存在とUnknownの区別	実Plan未確認
N04	新	HashiCorp	Types、Queue acceptance test source	Terraform言語／6.72.0	Types (https://developer.hashicorp.com/terraform/language/expressions/types)・Queue tests (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/sqs/queue_test.go#L703)	null、KMS Queue例	未指定とState falseの区別	テスト実行なし
N05	新	AWS	SQS API Reference	latest	CreateQueue (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_CreateQueue.html)・GetQueueAttributes (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_GetQueueAttributes.html)・SetQueueAttributes (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_SetQueueAttributes.html)・DeadLetterSourceQueues (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ListDeadLetterSourceQueues.html)	SSE、Attributes、Redrive、Pagination	暗号化方式、属性、全取得	実Queue未取得
N06	新	AWS	GrantListEntry／GrantConstraints／SDK	KMS SDK 1.61.6	Entry (https://docs.aws.amazon.com/kms/latest/APIReference/API_GrantListEntry.html)・Constraints (https://docs.aws.amazon.com/kms/latest/APIReference/API_GrantConstraints.html)・SDK (https://github.com/aws/aws-sdk-go-v2/blob/4aaad745c73dd432ea4d2188a350401437dd42ae/service/kms/types/types.go#L375)	Principal、Constraints	複数Principal表現、SourceArn	正規化契約が別途必要
N07	新	AWS	Pipes API／SDK／History	2015-10-07、SDK 1.32.6	CreatePipe (https://docs.aws.amazon.com/eventbridge/latest/pipes-reference/API_CreatePipe.html)・UpdatePipe (https://docs.aws.amazon.com/eventbridge/latest/pipes-reference/API_UpdatePipe.html)・CloudFormation (https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-pipes-pipe.html)・SDK (https://github.com/aws/aws-sdk-go-v2/blob/4aaad745c73dd432ea4d2188a350401437dd42ae/service/pipes/api_op_CreatePipe.go#L75)・History (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-document-history.html)	KmsKeyIdentifier	APIは鍵指定を公開	内部Raw Context未規定
N08	新	AWS	AMP API／SDK／History	2020-08-01、SDK 1.54.7	CreateWorkspace (https://docs.aws.amazon.com/prometheus/latest/APIReference/API_CreateWorkspace.html)・WorkspaceDescription (https://docs.aws.amazon.com/prometheus/latest/APIReference/API_WorkspaceDescription.html)・SDK (https://github.com/aws/aws-sdk-go-v2/blob/4aaad745c73dd432ea4d2188a350401437dd42ae/service/amp/api_op_CreateWorkspace.go#L51)・History (https://docs.aws.amazon.com/prometheus/latest/userguide/doc-history.html)	kmsKeyArn	Workspaceの鍵指定	Context矛盾未解消
N09	新	AWS	Resource Readback APIs	latest	Archive (https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_DescribeArchive.html)・Table (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TableDescription.html)・PITR (https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PointInTimeRecoveryDescription.html)・Logs (https://docs.aws.amazon.com/AmazonCloudWatchLogs/latest/APIReference/API_LogGroup.html)・SFN (https://docs.aws.amazon.com/step-functions/latest/apireference/API_DescribeStateMachine.html)	Response fields	追加の比較属性、Definition取得区別	実Authority未確認
N10	新	AWS	S3 encrypted object permissions	latest	GetObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html)・SSE-KMS (https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)・Permissions (https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html)・HeadObject (https://docs.aws.amazon.com/AmazonS3/latest/API/API_HeadObject.html)	Permissions、Checksum	操作別記述の相違	RC06の実取得契約が必要
16. Source Evidence Register

全Repository SourceはFIXED_SOURCE、Commit C。変更候補5 PathはMode 100644。補助SourceのBlobは先頭12桁を記載する。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
P1	APPROVED_SPECIFICATION	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0、U02–04、§5、Appendix B／C／G2／H6、Part II	15、89–97、284–301、795、898、1076–78、2052–2134等	指定SHA-256 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581	承認済み技術境界。旧実行許可を不適用
P2	APPROVED_SPECIFICATION	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	O-02、O-13、O-21、O-23	pp.4–5、8–9ほか	v19.1	Protected Source、Writer、非活性
P3	ROUND1_REUSED	dots調査結果(1).md	SA03、SA04、SA05、SA06関連部分	SA03 3468–4272ほか	RESEARCH-01	前回7件、外部依存、既存Evidence
P4	OWNER_APPROVED_DECISION	Round 2 instruction	AP-01〜03、OD-R01〜09、D4、RC03	886–1120、1278–1457、2239–2701	RESEARCH-02	限定範囲と承認済み判断
B1	FIXED_SOURCE	scripts/ci/draft_interface_binding.py	digest、instant、_strict、_notification_inventory、bind_selection_profile	37–43、304–331、1498–1590、1691付近	48786dbf77ed726cef88a743c07655ed88720d88	閉じたInventory、追加Consumer拒否
B2	FIXED_SOURCE	同B1	_NOTIFICATION_DOCUMENTS、_notification_documents、_pipe_key_context	3462–3538	同B1	証拠参照とPipes Helper
B3	FIXED_SOURCE	同B1	_notification_bus_statements、_notification_keys	3541–3700	同B1	Domain、Principal、Grant、未確認Trust
B4	FIXED_SOURCE	同B1	_notification_source_input、_source_leaf、_source_consistency	3736–3865、3961–3999、4045–4099	同B1	E065／067／138–140、Authority停止、関連付け
B5	FIXED_SOURCE	同B1	_source_companions、_source_keys、_source_snapshot、_dependent_source_edge、_bind_bundle、_sec_exact、_helix_route_binding	2993–3014、3032–40、3264–68、4165–4251、4477–4636、4667付近、5466–75	同B1	既存呼出・Flat Companion・Digest境界
K1	FIXED_SOURCE	infra/services/dev/ca-central-1/kms/main.tf.json	configuration、notification_key_policy_design、Module・Output	11–14、32–38、65–70、94–97	cb6e17de619abe03761e944402b2dc8cd97122ff	型、M2a、KMS Root供給
K2	FIXED_SOURCE	infra/modules/kms_key/main.tf.json	configuration、notification_intent、notification_statements、aws_kms_key.domain	20、51–61、77–145、152–168	f8ce1d8074d9b01b55ba2c9ef54ea0e6283fd50f	Fixture、4 Intent、Base・追加Policy
Q1	FIXED_SOURCE	infra/modules/event_integration_adapter/main.tf	queue_sse、queues、policies、dedupe、forwarder、alarms	16、30–115、119–148、186–221、226–296、305–356	4704e7cec8c9a1617d44fe8fba67f743207c2510	CMK false競合、Transport、権限、障害通知
Q2	FIXED_SOURCE	infra/modules/instance_schedule_controller/main.tf	queue_sse、commands、dlq	41、48–80	a37e0092d8b9ece21893a1a50d61b33b467254a4	同型競合
Q3	FIXED_SOURCE	M/karpenter_controller/main.tf、M/karpenter_prereqs/main.tf.json	Queue暗号化	192–201、25–30	09561f30ad16、02d0b0507d61	同型修正不要
Q4	FIXED_SOURCE	R/observability/preimpl-event-integration.tf、M/event_integration_adapter/variables.tf、outputs.tf	Adapter Caller、Key入力・出力	8–87、34–38、125–153、190–219、34–49	4a9241e6d8e2、8b510ba669f4、f4a8f080b8c3	Helix KeyとE139
Q5	FIXED_SOURCE	R/developer-access/instance-schedule.tf、M/instance_schedule_controller/variables.tf	instance_schedule、queue_kms_key_arn	20、34–74、87–93	448ecacde62d、cd08bbb60fde	別Root、M2a、nullable
V1	FIXED_SOURCE	R/{observability,ops-automation,kms,developer-access}/.terraform.lock.hcl、各`versions.tf`	AWS Provider	Lock 4–6、各Root required_providers	8ec623b3780c4dda5764511fa1d06aea96eba3c2、8ea86fcc1d16、b7966db81ffb	6.72.0固定
O1	FIXED_SOURCE	R/observability/preimpl-observability.tf	observability_signal_design、telemetry_sources、prepared_signal、Primary Topic／Policy	417–516	7747d8c39bd5	専用TopicとComposite
O2	FIXED_SOURCE	R/observability/main.tf.json、infra/stacks/observability/main.tf.json	Composition→Alarm Module	40–44、44–48	5878446e2cec、8a2f39cc0cc6	Caller・供給経路
O3	FIXED_SOURCE	M/observability_alarms/main.tf.json	Metric／Composite	39–89	ef5fb20f5cac	名前、Actions、false
E1	FIXED_SOURCE	M/eventing/main.tf.json	Bus、Archive、Queue、Topic、Pipe、Resource Policies	43–128	fcf4538f758d	Classic、CMK、STOPPED、障害用Policy
E2	FIXED_SOURCE	R/ops-automation/operations-boundary.tf	operations_external_roles、operations_design、helix_dispatch、Rule／Target	41–68、103–189、255–341、348–407	77bf68ef084f	外部Role、Ports、選択、F／D
E3	FIXED_SOURCE	R/access/service-identities.tf、service-permissions.tf	ops_helix_bus_forward	11、38、107、331–335	4d97200aa600、667c872a64d3	Trust、PutEvents
D1	FIXED_SOURCE	M/dynamodb_table/main.tf.json	aws_dynamodb_table.ops	39–90	00b2c56fe36e	4 Table、Schema、PITR
W1	FIXED_SOURCE	M/ops_automation/main.tf.json	aws_sfn_state_machine.this、readback_workflow	32–36、53–68、92–97	baa48f1bb532	Definition、Role、CMK
W2	FIXED_SOURCE	ops/state-machines/o4-approval-readback.asl.json	固定Definition	全体	b2bedeba78bd5497ce36202fc141fcbcb6016724	承認Definition参照。Blob SHAとSHA-256を区別
L1	FIXED_SOURCE	M/lambda_workload/logging.tf、variables.tf、policies.tf	Log Group、Retention、Secret権限	1–17、413–427、関連Policy	5861c27aa989、8b3ad32020ab、8ab1df5ee085	Bare ARN、STANDARD、別Secret用途
A1	FIXED_SOURCE	M/amp_workspace/main.tf.json	aws_prometheus_workspace.this	16–43	72336d8af0c7	Fixture・鍵設定
A2	FIXED_SOURCE	M/security_lake/main.tf.json、M/security_lake_subscriber/main.tf、M/ssm_operations/main.tf.json	Lake鍵・Subscriber・Schedule参照	Lake 16–65、Subscriber関連Resource、SSM 43–105	24cdfa520215、368216db890a、a77881f6d175	Fixture、別Owner、非活性参照
G1	FIXED_SOURCE	infra/catalog/ownership.json、infra/catalog/interfaces/contracts.json、cicd/promotion/selection_contract.py	CI-INT、PR-S、PR-O、E066、bind_handoff_bundle	11–34、409–415、520–526、948–953、1408–1440、842付近	6699e321f6fa、5f3876099895、1a1a8a9204a1	Writer、Root境界、既存Caller
17. Unresolved Issues and Blockers
Blocker ID／Related Finding	Classification	調査結果・不足する最小Evidence	Responsible Owner／解除条件／Impact
X31／S01・07	EXTERNAL_CONTRACT_REQUIRED	KMS・IAM公式仕様とB3を照合。独立Base、Policy世代、全権限経路が不足	Security・IAM・KMS Owner。§11の証明成立まで実効判定不可。比較は先行可
X32／S01・03・04・07	EXTERNAL_CONTRACT_REQUIRED	M2a／Fixture、追加Consumer、Projection不足	Root・KMS Owner。認証済み全構成・Intent対応・欠落属性の供給で解除
X33／S02・U31	EXTERNAL_CONTRACT_REQUIRED	N06のAPI表現と現行v1に差。全Class・Multiplicity・来歴不足	KMS・Service Owner。全Grant無損失分類で解除
X34／S03・04・05	EXTERNAL_CONTRACT_REQUIRED	Resource PolicyとKMS Contextの非同一性	AWS Security Owner。各経路の実要求条件・有効性証明で解除
X35／S07・U31	EXTERNAL_CONTRACT_REQUIRED	外部Role、Workspace、Service別権限情報不足	各Resource Owner。Role ID・Boundary・実Key・版・権限の一致で解除
X41／S06	EXTERNAL_CONTRACT_REQUIRED	Pipes Helperは実Observer・Approverに未接続	CloudTrail／KMS Security Owner。独立Authorityと正式Observation／Approval契約で解除
C01・02・03・06／S01〜07	ENVIRONMENT_CHECK_REQUIRED	固定Sourceは確認済み。将来のCheckout、Permit、実Injection、承認Inputのみ不足	次回実装環境・既存Writer。§12の一致が必要
R31〜35・41／S01〜07	RUNTIME_EVIDENCE_REQUIRED	静的契約と公開APIは確認。実Resource世代と全観測が不足	独立Reader。§13の対象別完全証明で解除
U31／AMP	UNVERIFIED	F25・N08。aws:amp:arn対`aws:aps:arn`	AMP・KMS Owner。独立正式訂正または同一対象の実KMS記録・承認。AMP用Policy確定のみ保留
U41／Pipes	UNVERIFIED	F14・N07。aws:pipes:arn対`aws:pipe:arn`	Pipes・KMS Security Owner。正式根拠およびD1-02の監査・承認要件成立までPolicy選択不可
U31・U41について、今回確認した公開APIは内部Raw Keyを指定しない。追加の一般的な製品紹介ページや同じ公式例の再読だけで決着する問題ではない。両候補許可によりBlockerを解消した扱いにしてはならない。

18. Self-Review and Verification Results
確認事項	結果
Round 1指定候補	7／7対応
監査項目	CR04、05、15、16、17の5／5対応
Owner承認・前回FINAL	D1、OD-01、OD-Rの担当境界を照合
MASTER POLICY v19.1	DEV、26 Root、6 Domain、14 Purpose、既存Guard維持
Provider・SDK	固定Lock、正式Tag、SDK依存とValidation経路を照合
固定Commit	C、Tree、変更候補5 PathのBlobを確認
公式根拠・Source Evidence	§15、§16で対応付け
Producer／Caller／Consumer	設定供給、Inventory、Leaf、Companion、Helperの未接続を区別
Shared Source	CI-INT、KMS、Adapter、Schedule各境界を分離
既存非活性・Ownership	M2a、Fixture、DISABLED、STOPPED、既存Writer維持
外部・環境・Runtime依存	X、C、R、Uを独立分類
不明事項	AMP／Pipes、Grant追加Class、実効Condition、Authority不足を明示
研究範囲	O-23・他担当の設計を重複確定していない
禁止事項	Source変更、Terraform操作、実AWS操作、認証情報取得、実行テスト、追加Agent起動なし
件数	§20の独立明細27件、合計一致
実施内容は静的Source・文書の確認。Terraform Validate／Plan／Apply、Python実行、Provider実行、実AWS Readback、Runtimeテストの合格報告ではない。

19. Errors and Deviations
- Errors：Provider内部の属性変換Sourceの探索で初期参照Pathの不一致があったが、正式`internal/attrmap/attrmap.go`を特定して確認済み。調査用参照表示の一時的な識別子不一致も該当Sourceを再参照して解消。最終技術判定への残存影響なし。
- Unavailable Sources：§1、§11〜13の未供給・取得禁止Evidence。AMP／Pipesの公開訂正による単一Key確定根拠。
- Unverified Information：U31、U41。実State、実権限、未供給のGrant分類・Projection、実施時Checkout。
- Partial Coverage：指定7候補の静的調査に未着手項目なし。実環境・Authorityは対象外。追加Consumerの個別製品実装は今回の限定範囲外。
- Deviations from Instructions：なし。
- Limitations：指定FINALのReference SHA-256は指示書記載値として参照し、原本バイト列の独立再計算を行っていない。固定Git Blob IDと文書SHA-256を同一視していない。
20. Final Research Status

集計母集団はRC03-A01〜02、RC03-S01〜07、X31〜35・X41、C01・02・03・06、R31〜35・R41、U31・U41。CR表・依存関係表は重複計上しない。
Classification	Count
ALREADY_SATISFIED	2
SOURCE_READY	7
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	6
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	2
Total	27
合計確認：2＋7＋0＋6＋4＋6＋2＝27。
- Assigned Round 1 Candidates：7
- Candidates Confirmed：1（S05）
- Candidates Refined：6（S01〜04、S06〜07）
- Candidates Corrected：0
- Candidates Still Blocked：0（限定したSource変更契約として。実接続・権限・RuntimeのBlockerは別集計）
- Newly Identified Source Candidates：0（新規発見内容は既存7候補の精密化に含めた）
- Existing Owner Decisions Applied：D1-F01〜06、D1-01〜03、OD-01。OD-R03／04／05〜09の承認済み依存境界を維持
- New Owner Decisions Required：0
- Remaining Public Research：今回指定された公開一次資料の追加調査は完了。単一Raw Keyを裏付ける新たな正式訂正が発行された場合は再評価対象
- Remaining Fixed Source Research：指定7候補についてなし
- Remaining External Contracts：6
- Remaining Environment Checks：4
- Remaining Runtime Evidence：6
- Remaining Unverified Technical Facts：2
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

RC03の限定静的調査は完了した。比較処理・設定修正の7契約は具体化できたが、独立Authority、外部Owner、実装許可、実環境Evidence、AMP／PipesのRaw Key確定が残る。実装権限・Activation権限・Runtime合格は付与されない。Batch 11B全体の完了判定およびI08の統合評価は本報告の対象外とする。
RC05／SA05 — O-23 Network Architecture and Route Ownership Closure

1. Execution Information
- Order ID：B11B-POST3-RESEARCH-02
- Research Round：2
- Task ID：RC05
- Subagent ID：SA05
- Priority：P0
- Assigned Scope：O-23、Multi-AZ Route、共有Public Route Table、Terraform Route Ownership、Network Evidence、Network関連Binder契約
- Related Round 1 Report：SA03／T03 §3、§4.16–4.19、§7 D01、§8 X36、§10 N01–N23、§11–14。SA01・SA02・SA04・SA05・SA06のNetwork依存部分
- Related CR IDs：CR06、CR07、CR16
- Related OD-R IDs：OD-R03。OD-R05／OD-R06はNetwork依存境界のみ
- Related Contracts：X03
- Related Work Units：I03-C、I03-D
- Related Historical Findings：B11B-T03、B11B-V05、B11B-V06
- Repository：takayuki-ishida-engineer/aws-terraform-portfolio
- Branch：claude/preimpl-option-c-20261211
- Fixed Commit：53b654884e472e1f8029566f771d23cb9a6ff5fb
- Fixed Source (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)
- Execution Status：RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES
- 調査日：2026-12-16
- 固定Source取得：指定Commitの再帰Tree、1,674 Blob。関連するModule、Root、Binder、Catalog、Caller、既存比較規約をCommit指定で静的参照。
- Accessed Sources：
  - Pasted text(2).txt、Version 1.3、全5,297行
  - AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf、特に設計・Security契約及びO-23、O-02、O-13／O-21
  - Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md、Part I §0、§2、§4 U03/U04、§5、§6、保持されたPart IIのNetwork・Helix技術契約
  - dots調査結果(1).md、上記該当範囲
  - Terraform AWS Provider v6.72.0、公式Documentation及びGo Source
  - AWS VPC、EC2 API、Network Firewall、HashiCorp Terraform公式資料
- Unavailable Sources：今回の技術判定に必要な指定固定Sourceに取得不能なし。実State、実導入構成、実Reader、実環境Evidenceは供給されておらず、取得禁止。
2. Executive Summary

共有Public Route Tableを維持しつつ、同一AZのFirewall Endpointを往復で通過する構成は、AWSのRouting仕様上成立する。既存DEV Rootで複数AZの保護経路が成立する、という意味ではない。

追加調査で以下を確認した。
1. CR06の根本原因は、Binderが共有可能なPublic Route Table IDと、AZ間で分離すべきNAT Gateway、NAT Subnet、Firewall Route Tableを同じ一意性検査に含めていることである。一方、現行Binderには、同一AZでのPrivate Route Table一致、全AZを通じたIGW一致、異なる用途のTable IDのAZ横断衝突についても不足がある。
2. CR07はProvider v6.72.0の仕様及び実装双方で確認した。同じTableをInlineとStandaloneで管理することは不可。route省略と`route=[]`は異なる。既存IGW Routeを新しいStandalone Resourceに変更するだけでは既存Routeを自動取得できない。
3. 新規重大事項：Network Rootの`variables.tf:130–151`はDEVのNAT Gatewayを明示的に1件へ限定している。 一方、VPC Moduleは全保護AZに同一AZのNATを要求する。したがって現行DEV Rootで保護可能なAZは最大1つ。共有Tableの比較だけを修正しても、DEVの2-AZ保護構成は成立しない。
4. 現行のCommitted DEV値は2 Private／2 Public Subnets、NATはaのみ、inspection=null、Network Firewallの実構成はM2aで閉鎖、対象23 LaneはCommitted DEV選択上すべて非選択。これを実環境の状態とは認定しない。
5. 既存Standalone public_returnの実Stateが存在しないことを正式確認できる場合、A2：既存Inline IGW Routeを維持し、全Return Routeを同じInline管理へ集約する案が最小変更。A1は既存のStandalone Return管理を維持できるが、IGW Routeに新規Terraform Addressが必須。既存Stateの実在状況に関係なく一律A1またはA2を適用することはできない。
6. network／`network_v2`及び`compose_network_v1_binding`、verify_network_versionsは単一の`public_route_table_id`を前提とする。Option Bは単なるVPC Module変更では済まない。
7. 既存E004、E005、E008のReadbackは再利用する。ただし個別Route、Association、Endpoint実体、全Protected CIDR、全経路の完全性を証明するSchemaではない。E118／E140の従来Schemaを無条件に緩和せず、先行するNetwork Observationと後段のLane別Observationを分離する必要がある。
8. 既存EKS Node及びCodeBuildのHTTPS SG契約だけでは、公開SaaS／JFrogへの一般的な接続は成立しない。SG拡張、直接NAT復元、Firewall無効化を解決策にしてはならない。
局所的に確定できたSOURCE_READYは2件。既存32件とは別管理である。

3. Round 1 Candidate Closure Register

以下は独立判定明細。SA03-N01–N23のみ23件をまとめて表示し、各Laneは§6.7で個別に展開する。その他は各1件。
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA03-D01：共有Table表現	RC05-A01	OWNER_DECISION_REQUIRED	ALREADY_SATISFIED	PARTIALLY_RESOLVED	P01–03,S01–04,S09,S15	OD-R03承認済み。Route所有移行と実効性はN03以降
SA03-D01：保護AZのDirect NAT除外	RC05-A02	既存挙動確認	ALREADY_SATISFIED	CONFIRMED	S02–04	既存動作維持
SA03-A07	RC05-A03	ALREADY_SATISFIED	ALREADY_SATISFIED	CONFIRMED	S08–12	E118／E140の実証明は別
SA03-D01／S19	RC05-N01	未分離	SOURCE_READY	REFINED	S09,S10,F01–04	拒否条件強化のみ。共有Tableの新しい受入れはN04
SA03-D01／S19–20	RC05-N02	未分離	SOURCE_READY	NEW_FINDING	S06,S08–10	Domain Review・存在証明はX36-C
SA03-D01／B36	RC05-N03	OWNER_DECISION_REQUIRED	OWNER_DECISION_REQUIRED	PARTIALLY_RESOLVED	S02–05,S16,F06–12	旧Standalone宣言廃止又は新規Addressに関する限定差分
SA03-X36／§4.19	RC05-N04	EXTERNAL_CONTRACT_REQUIRED	EXTERNAL_CONTRACT_REQUIRED	REFINED	S08–12,F01–05,F13–18	X36-A：独立Network Inventory
SA03-X36／§4.19	RC05-N05	EXTERNAL_CONTRACT_REQUIRED	EXTERNAL_CONTRACT_REQUIRED	REFINED	S09–13,S17	X36-B：Laneごとの版付きEvidence供給
SA03-D01	RC05-N06	未分離	OWNER_DECISION_REQUIRED	NEW_FINDING	S01–04,F01,F05	DEVの2-AZ保護を必須とする場合のArchitecture／NAT数差分
SA03-X36	RC05-X36-C	EXTERNAL_CONTRACT_REQUIRED	EXTERNAL_CONTRACT_REQUIRED	UNCHANGED_BLOCKER	R1-V01–15,S13–14	Placement・Tenant・Approved Destination実契約
SA03-C01	RC05-C01	ENVIRONMENT_CHECK_REQUIRED	ENVIRONMENT_CHECK_REQUIRED	UNCHANGED_BLOCKER	P01,S15	実装開始時Checkout
SA03-C02	RC05-C02	ENVIRONMENT_CHECK_REQUIRED	ENVIRONMENT_CHECK_REQUIRED	REFINED	S15–16	将来の許可目的と実効Path統制
SA03-C03	RC05-C03	ENVIRONMENT_CHECK_REQUIRED	ENVIRONMENT_CHECK_REQUIRED	REFINED	S09–13	実Host／Reader接続
SA03-C06	RC05-C06	ENVIRONMENT_CHECK_REQUIRED	ENVIRONMENT_CHECK_REQUIRED	REFINED	S01–08,S13	承認済み非機密Inventory・入力版
SA03-B36	RC05-R00	未分離	RUNTIME_EVIDENCE_REQUIRED	NEW_DEPENDENCY	S01–12,F01–18	実Topology・State所有・双方向経路
SA03-N01–N23	RC05-R01–R23	RUNTIME_EVIDENCE_REQUIRED	RUNTIME_EVIDENCE_REQUIRED	REFINED	R1-V01–15,S06–14	実選択時に各Lane独立証明。非選択時は経路なし
SA03-D01の承認対象である「Option Aの方向性」は解決済み。N03及びN06はその方向性の再承認要求ではなく、今回追加確認したAddress変更とDEV Root制約の差分である。

4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR06	Multi-AZで共有Public TableとBinderの一意性が衝突	AZ別配置、旧Path検査、Root制約、AWS Route仕様を照合	Public Table／IGWだけを共通Identityとし、Private／Firewall Table、NAT、Endpoint等はAZ別。全Association・全Returnを独立Inventoryから再構成	PARTIALLY_RESOLVED	S01–04,S08–12,F01–05	既存DEVは1 NAT限定。N04の供給までMulti-AZの受入れ禁止
CR07	Inline IGWとStandalone Returnの混在	Provider Documentation、Schema、Create／Update／Read／Delete、Associationを確認	単一管理へ統一。実Standalone StateなしならA2を第一候補。旧Stateありなら別管理移行評価	PARTIALLY_RESOLVED	S02–05,S16,F06–12	実State、Address及び変更権限
CR16	共有Binderの競合	E118、E140、Security Runtime、Promotion Caller、Flat Companionを追跡	Entry Pointと既存Digestを維持。O-23局所比較と版付き供給依存を分離。RC03／04／06と共有変更要求を明示	REFINED	S08–13,S17	§9–11のAtomic Integration
5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R03	Shared Public Route Table、単一Route管理	AWS Routing上成立。既存Rootで保護2-AZは不成立	同一AZ Firewall／NAT、全Protected CIDRの対称Return、単一Writer、全Public Association、IPv6迂回なし	N03、N04、N06、R00	新規差分OD-N01・OD-N02のみ
OD-R05	Splunk Cloud Platform 10.7／ES 8.5を参照候補	Network境界と矛盾なし	FA Ingestion、FA Search、ES Detectionの分離	採用Edition、Connector、実配置、権限	Network理由による再承認なし
OD-R06	AWS／VendorのObject単一Writer	Network境界と矛盾なし	S3 Subscriber、LAKEFORMATION Subscriber、FA Provider、Index、ES Content別Owner	認証済み配置と各管理主体の既存Reader	Network理由による再承認なし
OD-R08のDatadog Stage分離、OD-R04のHelix時刻処理、OD-R01／02のArtifact・Argoについて独自変更なし。
6. Detailed Technical Findings

6.1 RC05-A01／A02、N06：固定SourceのTopology

対応：SA03-D01、X03、I03-C/D、B11B-T03／V05／V06、CR06、OD-R03。

以下はCommitted非機密設定及びSource宣言であり、実Deploymentの表ではない。
対象	固定Sourceの宣言	根拠
Environment	DEV、ca-central-1、per_az	S01
VPC	10.40.0.0/16、DNS support／hostnames true、generated IPv6 false	S01–02
Private a	private1 10.40.1.0/24、ca-central-1a	S01
Private b	private2 10.40.2.0/24、ca-central-1b	S01
Public a	public1 10.40.10.0/24、ca-central-1a	S01
Public b	public2 10.40.11.0/24、ca-central-1b	S01
Active workload	ca-central-1a	S01
Public Route Table	module.network.aws_route_table.public[0] 1件	S02
Public Association	"module.network.aws_route_table_association.public[""public1""]、[""public2""]から同じTableへ"	S02
Public Default	0.0.0.0/0 → aws_internet_gateway.this[0]、Inline	S02
Private Route Tables	"aws_route_table.private_by_az[""ca-central-1a""]、[""ca-central-1b""]"	S03
Private Associations	Private Subnet Key別。対応AZのTableを選択	S02
Legacy Private Table	aws_route_table.private[0]は`legacy_shared`限定。DEVの`per_az`では0件。既存`moved`を保持	S02
NAT	"aws_nat_gateway.this[""ca-central-1a""]、zonal／public、public1、対応`aws_eip.nat`"	S01,S03
Private Default a	"aws_route.private_nat[""ca-central-1a""]からNAT a。inspection=null時"	S01,S03
Private Default b	Committed値で`nat_az_by_private_az`にbなし。一般IPv4 Default未宣言	S01,S03
Firewall Subnet	inspection.firewall_subnetsから生成。既定null、確定CIDRなし	S04
Firewall Table	aws_route_table.firewall_by_az[AZ]、aws_route_table_association.firewall[key]	S04
Firewall→NAT	aws_route.firewall_nat[AZ]、NATを持つFirewall AZのみ	S04
Private→Firewall	aws_route.private_firewall[AZ]、Endpoint-boundのみ	S04
NAT Return	aws_route.public_return[private_key]、同じPublic Tableに当該Private Subnetの全CIDRを登録	S04
IPv6	VPC自動割当なし。Private／Public／Firewall各Subnetの作成時IPv6割当なし。対象ModuleにIPv6 Internet Defaultなし	S02,S04
Interface Endpoints	private1にec2、ec2messages、ecr.api、ecr.dkr、elasticloadbalancing、logs、ssm、ssmmessages、sts。HTTPS SG、Private DNS	S01,S05
S3 Gateway Endpoint	Root既定`{}`。未選択。選択時は`aws_vpc_endpoint.gateway`が`route_table_ids`を所有	S05
DynamoDB Gateway	dynamodb_gateway_endpoint既定null。独立Module	S05
Database／Warehouse	既定null。専用TableをPublic／Protected Privateに混入しない	S05
NACL	対象Network Root／VPC ModuleにCustom NACL宣言なし。実効Default／Custom ACLは未確認	S05
Network Firewall	Rootの`configuration`、Rule Group、Policy、saas_egress_contractはいずれもM2aでnull必須。Childは限定Fixtureのみ	S06–07
DNS Firewall	Root configurationからのClosed Draft。DNS制御成立の証拠なし	S07
RootとChildの制約の積集合

P＝`inspection.protected_private_azs`、N＝`keys(nat.public_subnet_key_by_nat_az)`、W＝`active_workload_az`とする。
- Network Root variables.tf:141–144：DEVでは`|N|=1`かつ`N={W}`、nat_az_by_private_az[W]=W。
- VPC Child inspection.tf:50–56：全`z∈P`について`nat_az_by_private_az[z]=z`かつ`z∈N`。
- 従って`P⊆{W}`。inspection!=nullでは`|P|>0`ゆえ`P={W}`。
- Committed値ではW=a。bを保護対象に追加するだけでは成立しない。b→NAT aという入力に変えてもChildの同一AZ条件に反する。
- 同一AZ内にPrivate Subnetが複数存在する場合、同じPrivate Tableを共有し、各CIDRに個別Return Routeが必要。
Round 1で示された「Multi-AZで共有TableとBinderが矛盾」は一般化したChild構成及び将来のMulti-AZ設計について正しい。一方、現行DEVの許容入力集合では、その矛盾を生じる2-AZ保護構成へ到達する前にRootのNAT制約に抵触する。 これはSource上の追加制約であり、実環境だけの問題ではない。

Classification：A01／A02 ALREADY_SATISFIED、N06 OWNER_DECISION_REQUIRED（DEVで2-AZ保護を要求する場合のみ）。

6.2 RC05-A02：Phase別Routeと障害時の動作

B=keys(inspection_active)、P−BをPending AZとする。
Phase	Direct NAT	Private Firewall Default	Public Return	許容判定
inspection=null	明示された通常NATのみ	なし	なし	VPC SaaS経路のPositive Proof不可
Pあり、B空	Pではなし	なし	なし	Pending。対象WorkloadのActivation不可
BがPの真部分集合	P全体でなし	Bのみ	B内の全Private CIDR	部分構成。全対象の準備完了とはしない
B=P	Pではなし	各z→Endpoint z	全保護CIDR→同じEndpoint z	Candidateのみ。実効性の独立証明必須
Endpoint撤回	Pを保持する限り直接NATなし	撤回AZから除外	撤回AZ分を除外	非活性。自動迂回不可
inspection自体を解除	通常NATが復活し得る	なし	なし	保護選択中・Consumer稼働中は禁止
inspection=nullへの変更と、Endpoint mapからの個別撤回は意味が異なる。nat_routesは現在入力しか参照しないため、前世代に保護対象だった事実を自律的に復元できない。既存B09／B10の世代・変更権限・Consumer停止条件が不可欠。Source上の`activation_permitted=false`だけでRuntimeの経路遮断を証明しない。

また、既存のPrivate Subnet Associationは`aws_route.private_nat`及び`aws_vpc_endpoint.gateway`に明示依存するが、保護用3 Routeの完全性やFirewall外部Rootの準備を証明しない。private_nat削除と`private_firewall`追加は異なるResource Addressで同一Table／Default Destinationを扱うため、単一Planで安全かつ無停止の置換が行われるとは断定できない。既存の段階的準備と独立Readbackを保持する。

6.3 RC05-N03：Terraform Route Ownershipの正式判定

対応：SA03-D01／B36、CR07、X03、I03-D、OD-R03。

固定ProviderはNetwork、Network-protectionとも`hashicorp/aws 6.72.0`。公式Tag v6.72.0のCommitは`c23a48ea3fa342114a023f36518bc7ae1a5498ff`。
論点	正式仕様・Provider Sourceで確認した挙動	既存Sourceへの適用
InlineとStandalone	同じTableへの併用は競合・上書きを生じる	Public TableのIGW Inlineと`public_return`が衝突
route省略	Optional＋ComputedのTypeSet。既存Routeを管理対象として明示しない	A1では完全に省略。空配列を指定しない
route=[]	管理対象Routeを削除する明示要求	既存Publicに適用不可。Legacy Privateの現行用途は別
Inline更新	Destination単位に新旧を比較。同じDestinationでTarget変更ならReplaceRoute、新規ならCreateRoute、除外ならDeleteRoute	IGWだけをInline宣言するとStandalone Returnが削除対象になり得る
Standalone Create	既存Destinationを検索。Origin=CreateRouteならexisting route error	Inlineを除去し新規Standalone aws_routeを加えるだけで既存IGW Routeを取得できない
Standalone Identity	route_table_id及びDestinationはForceNew。Target変更のUpdateはReplaceRoute	同一AddressでもTable／CIDR変更に注意
Local	AWS自動作成、既知のlocalを通常の新規Routeとして作成できない	Localの自動Import／Adopt／置換を提案しない
Propagated	Providerの`flattenRoutes`はVGW propagation等を除外	Terraform Stateに見えないことを不存在証明にしない
Gateway Endpoint	Prefix List＋VPCEのサービスRouteは通常Route管理から除外される	既存Endpoint側関連付けを利用し、Standalone Routeを追加しない
VPCE Readback	EC2のRoute応答で`GatewayId=vpce-…`をProviderは`vpc_endpoint_id`へ正規化	VpcEndpointIdというCreate入力のFieldがReadでも必ず存在するとは仮定しない
Association	subnet_id、gateway_idはForceNew。route_table_id変更はReplaceRouteTableAssociationを呼び新Association IDを格納	Option BでTerraform Addressを保持してもAWS Association Identityは変わり得る
lifecycle	ignore_changesは更新差分の無視。所有競合を解決しない	採用不可
moved	既存Resource／Module Addressの移動	Inline要素と独立Resourceの間の同一性を架空のAddressで表現しない
count／`for_each`	既知のIndex／KeyがResource Instance Identityを規定	public[0]、Private Key、AZ Keyを安易に変更しない
Import	Table ID、RouteのTable ID＋Destination、Associationの関連Resource ID＋Table IDは別契約	今回は実施禁止。将来も所有・State別承認なしの使用禁止
Conflict RC05-CF01
- Statement A：AWSはVPC CIDRに対するLocal Routeを自動作成する。
- Statement B：Terraform Providerは特定の既存Local RouteをImport／AdoptしてTargetを管理できる。
- Resolution：自動作成と、既に存在するLocal Routeを明示管理へ移す操作は異なる。新規Local Routeの作成を許可するものではない。今回のPublic ReturnはLocalの置換ではなく、保護対象Subnetの全CIDRに一致する、より具体的な独立Routeである。
Conflict RC05-CF02
- Statement A：CreateRouteの`VpcEndpointId`はGateway Load Balancer Endpointに限定される。
- Statement B：AWS Network FirewallはFirewall EndpointをSubnet RouteのNext Hopとする。
- Resolution：AWS公式のRouted Firewall EndpointはGateway Load Balancer基盤のEndpoint。vpce-形式だけで許可せず、選択済みFirewallの実`SyncStates[].Attachment`との同一性を必要とする。Interface EndpointやS3 Gateway Endpointへ一般化しない。
Conflict RC05-CF03
- Statement A：一部のAWS公式ArchitectureではWorkload→NAT→Firewall→IGWの配置を例示する。
- Statement B：固定SourceはWorkload→Firewall→NAT→IGW。
- Resolution：NATをInspectionの前後どちらに配置するかでFirewallから観測されるSource IPが異なる。AWSのRouted Firewallは元のIPを維持し、独立NATへルーティングできる。今回の`HOME_NET=protected_private_subnet_cidrs`及び既存Sourceは後者を前提とする。他方の図を根拠に直接NATを追加しない。
6.4 共有Public Route Tableの成立条件と往復経路

記号：
- S_z：AZ zの保護Private Subnet集合
- T_z：そのPrivate Route Table
- F_z：Firewall専用Subnet
- U_z：Firewall Subnet Route Table
- E_z：Firewallの当該AZ実Endpoint
- N_z：当該AZのZonal Public NAT
- P_z：NATを配置するPublic Subnet
- Tpub：承認された単一Public Route Table
- G：同じVPCにAttachされたIGW
AZ	Forward Path	Reverse Path	固定DEV判定
ca-central-1a	private1→`T_a:0/0→E_a`→`U_a:0/0→N_a`→`Tpub:0/0→G`→承認先	G→N_aで逆変換→`Tpub:10.40.1.0/24→E_a`→`U_a:VPC CIDR→local`→private1	NAT a宣言あり。Firewall及び保護Routeは未選択
ca-central-1b	private2→`T_b:0/0→E_b`→`U_b:0/0→N_b`→`Tpub:0/0→G`→承認先	G→N_bで逆変換→`Tpub:10.40.2.0/24→E_b`→`U_b:VPC CIDR→local`→private2	NAT bなし。現行DEV Root制約下では保護2-AZ不成立
同一AZの追加Private Subnet	同じ`T_z,E_z,U_z,N_z,Tpub,G`	個々のSubnet CIDR単位に`Tpub→E_z`	全件必須、代表1件不可
10.40.1.0/24及び`10.40.2.0/24`は本Committed値の場合のみ。実際の期待値は認証済みSubnet集合から導出する。

AWSのLongest Prefix Matchでは、保護Subnet全体に一致する`/24` RouteがVPC Localの`/16`より具体的になる。TpubでPrivate SubnetごとのEndpointへ戻し、U_zでは対象Private宛のLocal Routeを保持することで、同一Endpointでの対称経路を構成できる。U_zに同じReturn-to-Endpoint Routeを導入しない。Firewall Subnetへ一般Workloadを置かない。

以下が同時に必要である。
1. Tpubは全Public Subnetで同一。全Public Subnetの実Associationは個別に一意で、Associated状態。Main Tableへの暗黙Fallbackではない。
2. T_zは同一AZの全Private Subnetで同じ。異なる保護AZで異なる。
3. U_z、N_z、P_z、F_z、E_zは異なる保護AZ間で一意。
4. Tpub、全`T_z`、全`U_z`は用途間で相互に交差しない。
5. Private／Public／Firewall Subnet ID集合は相互に交差しない。CIDRはVPC内でCanonicalかつ非重複。
6. Gは全経路同一。N_zは同一VPC、当該Public Subnet、zonal、public、available、対応EIP、正確なAZ。
7. Tpubの通常管理対象Route集合は`0.0.0.0/0→G`及び全`S_z`の`subnet.cidr_block→E_z`。各`(table,destination)`に単一Target。不要な他Vendor Routeを追加しない。
8. 各`T_z`の一般Defaultは`E_z`のみ。各`U_z`の一般Defaultは`N_z`のみ。S3／DynamoDB等の明示承認済みサービス経路は別集合で比較。
9. Tpubを使うNAT以外のPublic ENIからProtected Private宛の通信も個別評価する。Private→PublicがLocal、Public→PrivateがFirewallとなる非対称経路を、SaaSの経路成立だけで容認しない。実Public ENI／Ingress Inventoryから影響を除外できなければ該当構成を保留。
10. Routeの欠落、blackhole、予期しないより具体的な経路、Routing Loop、未承認のPropagation、Endpoint誤対応、IPv6／NAT64経路、迂回可能なProxy・別ENI・別Routeを拒否する。PermitされたPrivate AWS Service経路は、同じ許可先に限定されていることを独立確認する。
11. 専用Firewallの全Primary Attachment、ConfigurationSyncStateSummary=IN_SYNC、Status=READY、各Attachment Status=READY、期待Policy等を確認。AWSで追加Endpoint構成が可能であることと、今回の承認済みEndpoint集合は区別する。
12. Firewall障害時にPrivate DefaultをNATへ張り替える仕組みを追加しない。障害時のRoute及びConsumer停止をRuntime Evidenceで確認する。
この判定はAWSのルーティング仕様と固定Sourceから導いた設計上の成立条件であって、経路を実測した結果ではない。

6.5 Option A1／A2／B比較

p＝Public Subnet数、z＝保護対象を含むPublic AZ数、k＝Endpoint-boundなPrivate Subnet数、k_state＝実State上のStandalone Return件数。比較は同じ保護要件に対する管理方式差分であり、別途必要になるNAT／Inspection Resourceを含めない。
比較項目	A1：共有＋Standalone	A2：共有＋Inline	B：AZ別Table
Public Table	既存1件	既存1件	z件。既存1件を維持できても少なくともz−1件追加
IGW	Inlineを除去しStandalone 1件追加	既存Inline 1件維持	各Tableに1 Default、合計z件
Return	既存`public_return[private_key]`を保持	public[0]のInlineにk件集約。Standalone宣言を廃止	同一AZのTableへ各CIDRを配置。すべてのPublic発信元が全CIDRに到達する要件なら別途全組合せ検討必須
Association	p件すべて既存	p件すべて既存	既存Tableを残すAZ以外は再関連付け。2 AZ各1 Subnetなら最低1件
Terraform Address	IGW用に新規1 Address	新規Route Addressなし。既存Return Addressは宣言から外れる	Table／Route Key追加。countから`for_each`全面変更なら既存Addressも移行対象
実State	既存IGW Routeがあれば新規Createでは解決しない	k_state=0と所有衝突なしが最小条件。k_state>0なら別移行	複数Resource／Associationに影響
Dependency	IGW Defaultの独立Resourceへの依存を再設定	既存Public Table→IGW及びNAT→Table／Associationを維持可能	AZ別依存再構成
Failure Isolation	共有Table誤変更は全Publicに影響	同左。Inline更新の管理集合全体に注意	Table単位分離。一方で既存契約の変更範囲増大
既存Output	単一Public IDを保持	単一Public IDを保持	単一IDでは全AZを正しく表現不能
Binder	共有Tableの強い検証が必要	同左	現行AZ間Public Table差分とは一部整合するが、他の不足は残る
セキュリティ	完全な独立Inventory必須。未管理Route混入を検出	完全な独立Inventory必須。意図しないRoute削除も防止	同一AZ経路の明示性は向上。未承認再設計不可
運用複雑性	新規IGW Addressと既存Routeの所有移行	未配備／既存Standaloneなしなら最小	最大
結論	条件付き代替	条件付き第一候補	比較専用。採用しない
A1の正確な変更境界
- infra/modules/vpc/main.tfの`aws_route_table.public`からInline routeを省略。route=[]に変更しない。
- 将来の新規Address候補`module.network.aws_route.public_igw[0]`。count=local.public_enabled ? 1 : 0、Tableは`aws_route_table.public[0].id`、Destinationは`0.0.0.0/0`、Targetは`aws_internet_gateway.this[0].id`。
- aws_route.public_returnは既存KeyとTargetを維持する。
- Public AssociationのIGW Default準備依存を明示し、既存NATのPublic Association依存を保持する。新しいIGW RouteをNATへ依存させない。
- 既存IGW Routeの所有移行が未承認なら適用しない。Create時のAlreadyExistsを自動Importや削除再作成で処理しない。
- legacy_sharedのPublic利用Callerにも新規Addressを発生させる。既存確認契約及び費用・登録境界に対する影響がA2より大きい。
A2の正確な変更境界
- infra/modules/vpc/main.tf:191–200の`aws_route_table.public[0]`、既存Inline IGW Route、count、vpc_id、Tagsを維持。
- 同じResource内で`local.inspection_return`をKey付き反復対象にするInline routeを追加する設計。各要素の`cidr_block=対応するcidr`、vpc_endpoint_id=対応するendpoint。NAT／Gateway等の別Targetを同じ要素へ混入させない。
- infra/modules/vpc/inspection.tf:137–143のStandalone aws_route.public_returnを同じAtomic Change Groupで廃止する。local.inspection_returnの生成と既存Validationは維持。
- inspection=null又はEndpoint未割当でReturn集合が空の場合も既存Inline IGW 1件を維持する。public_enabled=falseではTable自体を増設しない。
- aws_route_table.publicは`local.inspection_return`を通じて既存入力に依存する。Firewall Endpointの供給は既存分離Rootからの段階的契約とする。同じApply内で未確定のEndpoint集合から循環的にBase Networkを成立させない。
- 同一Tableの全Static Routeが管理対象になるため、未承認の所有者が存在する場合は差分を上書きせず保留。
- Source変更前提は、対象Stateに`public_return`管理Instanceが存在しないこと、旧管理主体との衝突がないこと、宣言廃止に対する限定権限、実装対象の個別Path許可。
- k_state>0の場合は、Standalone宣言を単に削除するだけではAWS Route削除を招き得る。既存Resourceの削除とInline管理への移管を同じものと扱わない。無断State操作禁止。
最小変更案の判定
1. 未配備、又は単一Writerの正式Inventoryで`k_state=0`、既存Public TableとIGWのみ、未管理Static Routeなしを確認可能：A2。
2. Standalone Returnが既に有効な管理対象：A1／A2それぞれのState移管影響を別承認。A1にはIGWの新規Address、A2にはReturn管理Address退役が伴う。
3. 全State Addressを宣言レベルでも一切増減できない場合：A1とA2の双方が全面的には成立しない。既存閉鎖を維持。
4. DEVにNATを2件必要とする要件がある場合：Route管理方式とは独立にN06を解消するまで不成立。
5. Option Bへの自動切替なし。
6.6 Resource Identity／State Address／Writer影響

すべてのVPC Addressは実Rootの`module.network.`を接頭辞とする。
Resource／契約	A2におけるIdentity／State	Writer・影響
aws_vpc.this	変更不要	PR-C／C1
aws_subnet.private[key]、public[key]	Key、AZ、CIDR、Subnet Identity維持	PR-C／C1
aws_internet_gateway.this[0]	変更不要	PR-C／C1
aws_route_table.public[0]	Address維持。Inline要素集合変更	PR-C／C1、管理集合に対する移管確認
aws_route_table_association.public[key]	同一Subnet／同一Table、変更不要	PR-C／C1
aws_route_table.private_by_az[AZ]	維持	PR-C／C1
aws_route_table.private[0]／既存`moved`	変更不要	旧Caller互換
aws_nat_gateway.this[AZ]／`aws_eip.nat[AZ]`	現DEVではaのみ。A2自体に追加なし	b追加は独立N06
aws_route.private_nat[AZ]	通常経路の所有維持。保護中は対象AZ除外	private_firewallとの同時所有禁止
aws_subnet.firewall[key]、aws_route_table.firewall_by_az[AZ]、aws_route_table_association.firewall[key]	維持	PR-C／C1
aws_route.firewall_nat[AZ]、aws_route.private_firewall[AZ]	維持	PR-C／C1
aws_route.public_return[private_key]	A2で宣言廃止候補。既存State有りなら移行影響	N03。無断削除／移管不可
aws_vpc_endpoint.gateway[service]、interface[service]	変更不要	Gateway Route所有を奪わない
network、network_v2、network_inspection、network_inspection_candidate	既存型と意味を保持。新規Output不要	Network Ownerによる意図、独立Readerによる実効性を分離
network-protectionのRule Group／Policy／Firewall	既存Identity及びM2aを保持	PR-S／S7。導入・Policy Attach権限なし
scripts/ci/draft_interface_binding.py	Route比較専用。Stateなし	CI-INT、共有Source
scripts/local-workflow/handoff.py	A2で変更不要	GUARD-01を維持
cicd/promotion/selection_contract.py	既存Callerの証拠構造と目的集合の互換性を維持	RC02連携。RC05による独自変更なし
固定Source上、infra/modules/network_firewall_policy及び`network_firewall_rule_group`の個別Directoryに対する専用Writerを`ownership.json`の`network_firewall`行から推定していない。network_firewallという別DirectoryのOwnerが自動的に適用されるとは認定しない。

6.7 23 Route Laneの変更影響表

D＝Committed DEV選択、S＝実行時の正式選択、V＝VPC Workload、M＝AWS Managed Service、E＝External Managed Service／外部Runner、I＝Private/Internal、H＝Hybrid。

全23件でDはNot Selected。Sは認証済みの今回実行用Selection未供給のためSelection Contract Unconfirmed。以下のSelected条件は将来の正式選択から導出する。現在実Tenantで動作しているという報告ではない。

V必須とは、§6.4、§7、§9、§13の全経路、承認済みFQDN・DNS、SG、NACL、AZ、Firewall、往復、NAT、Private AWSアクセス、IPv4／IPv6、迂回防止の検査をすべて要求する意味である。
ID	Lane	Selected条件／区分	Approved Destination・独立境界	A2変更影響
R01	Datadog Agent	or.apm=datadog／V	Site別Agent FQDN、実Agent／SA／Namespace、Secret Metadata	V必須。R02を代用不可
R02	Datadog OTLP Relay	同APM＋当該Relay／V	otlp.<datadog_site>、HTTP Traces、専用SA、api-key	V必須。Agentと送信範囲・Credentialを分離
R03	Datadog SIEM	or.siem=datadog_cloud_siem／M	Security Lake Subscriber→Managed Rule→Target→API Destination／Connection、承認Siteの`/api/intake/aws/securitylake`	Managed区間はPublic Table変更対象外。RC01の実使用証明必須
R04	Dynatrace	or.apm=dynatrace／V	<environment_id>.live.dynatrace.com/api及び承認済み追加通信先、DynaKube／Operator	V必須
R05	New Relic Kubernetes	or.apm=new_relic／V	承認US/EUの`otlp.nr-data.net`又は`otlp.eu01.nr-data.net`、実Collector、専用License参照	V必須
R06	New Relic AWS Metric Stream	同APM＋Metric Stream／M	Firehose→承認US/EUの`/cloudwatch-metrics/v1`、E116、Secret／Failure Backup	Managed区間は影響なし。R05と独立
R07	Splunk Observability	or.apm=splunk_observability_cloud／V	承認RealmのIngest／API、組織、Collector、Credential	V必須。旧新Domainを自動合併しない
R08	Splunk HEC	or.log_analytics=splunk／M	E114 HEC、E115 Backup、Delivery Role、HEC ACK、Token参照	Managed区間は影響なし
R09	Splunk Native ES	or.siem=splunk_enterprise_security／H	S3/SQS IngestionとLAKEFORMATION Search別。Vendor側FA Provider、Index、ES Contentも別	M／Eは別判定。VPC Collector採用時のみV必須。10.7／8.5実導入未確認
R10	AppDynamics OTIS	or.apm=splunk_appdynamics＋`otis_direct`／V	承認Regional OTLP、Controller Account、DEV限定、2027-04-01T00:00:00Z未満、時刻証拠30分以内	V必須。期限延長なし
R11	AppDynamics OTIG	同APM＋`otig_gateway`／H	Customer-hosted Gateway、受信CIDR／Port、TLS CA、Gateway→Controller実配置	I／V／E分離。正式Package／配置不足時BLOCKED。OTIS代替なし
R12	Elastic Logs	or.log_analytics=elastic_stack／I	Private ECK Logs Endpoint、CA、Publisher Identity	内部通信をPublic Tableへ出さない
R13	Elastic Security	or.siem=elastic_security／H	Private ECK、Fleet、Security Lake Agent、IRSA、STS、S3/SQS、E113	内部・AWS経路を別証明。追加の外部区間だけV必須
R14	Elastic AI	or.ai_search=elasticsearch／I	Private ECK、専用Query Identity、Index	外部Route追加なし
R15	Sumo Native	or.siem=sumo_logic_cloud_siem／H	Dedicated Amazon Security Lake Source、Hosted Collector、Subscriber、承認済み通知先	Managed区間は影響なし。秘密EndpointをStateへ入れない
R16	Sumo Complementary	同SIEM＋実Complementary Source／H	Audit／PollingとNativeの非重複。sumologic_collector=trueならK8s Collectorの実設定	VPC CollectorのみV必須。単一証拠で両経路を通さない
R17	SolarWinds	optional.solarwinds_observability=true＋`solarwinds_hybrid=true`／H	承認地域の`otel.collector.<region>.cloud.solarwinds.com`等、Hybrid配置、SA、Namespace	VPC部分はV必須。外部部分は別
R18	PagerDuty Adapter	and.pagerduty=trueかつAlertmanager直接経路なし／V	E117／E118、https://events.pagerduty.com/v2/enqueue、実Lambda、Routing Integration	V必須。個別Approval
R19	PagerDuty Alertmanager	同選択＋`pagerduty_alertmanager=true`／V	実AlertmanagerConfig／Receiver、monitoring/pagerduty-routing-key、送信元	V必須。R18のE117／E118を流用しない
R20	Helix	optional.bmc_helix=true＋承認済み`eventbridge`／V	E138／E139／E140。承認済み単一Host、/events-service/api/v2.0/events、同一OriginのVisibility、別Credential	V必須。E118非依存。E139との実Function／SG結合
R21	JFrog Publisher	or.artifact_registry=jfrog_artifactory＋対象Publisher／E又はH	/access/api/v1/oidc/token、実Registry Host、Repository、Issuer、Audience、Subject、ID、Ref	外部Runnerは独自Egress証明。VPC配置の場合だけV必須
R22	JFrog Pull	同Registry＋対象Cluster／H	Cluster OIDC、専用SA、Credential更新、Node／Runtimeの実Pull、E135、E056維持	各VPC外部区間にV必須。Registry到達とCredential更新を別判定
R23	JFrog CodeBuild	同Registry＋Delivery Project／V	実Build VPC、Subnet、SG、Registry Host、Read Token参照、Prefix List／承認経路	V必須。allow_internet_https=false維持。到達不明ならBLOCKED
変更影響の共通原則：
- M及びEの独立Managed区間に、架空のVPC内Firewall経路を要求しない。
- V区間が存在する場合にManaged Serviceの証拠だけで充足扱いしない。
- I区間を理由に未選択SaaSのFQDNを追加しない。
- saas_egress_associationsの13種類は適格な選択識別子であり、23 Laneの固定件数ではない。1 Selectorで複数Laneを持てるが、Selectionだけで全LaneのConsumer実在を推定しない。
- Committed DEVの技術選択は`apm=cloudwatch_application_signals`、artifact_registry=amazon_ecr、log_analytics=unselected、siem=unselected、ai_search=unselected、PagerDuty・SolarWinds・Helix=false。未選択LaneのPermitは0件とする。
- EKS NodeのCommitted HTTPS先はVPC CIDR及びS3 Prefix List。これを任意の公開APM／Registryへの到達性と認定しない。実Pod／Nodeの送信元、実効SG、NetworkPolicy、Private DNSを照合する。
- ECRのS3 Layer取得はCommitted構成ではNAT依存。Inspection準備中の影響を考慮し、既存Private S3経路契約と同一世代で確認する。SaaS用の経路拡大は禁止。
6.8 RC05-N04／N05：既存Binderと供給不足

既存契約：
1. E004 firewall-refは`endpoint_ids_by_az_id`、subnet_ids_by_az_id、firewall_arn、policy_arnを持つ。
2. E005 firewall-readinessは`ready_az_ids`、policy_sha256、logging_ready、firewall_arnを持つ。
3. E008 route-readinessは`protected_route_table_ids_by_az_id`、activation_phase、direct_nat_route_presentを持つ。
4. _legacy_source_inputはE004のEndpointとSubnetのKey集合、E005のlogging、E008の`VERIFIED`及びDirect NAT falseを確認する。これらだけではPublic Tableの全Return、Association、全Route実在、経路非対称性を判定できない。
5. network_v2はAZ名とAZ IDを保持する。Firewall-refはAZ ID、egress_allowlist_reference_candidateはAZ名。文字列切断やAZ名末尾からAZ IDを生成せず、承認済み同Account／Regionの実対応表で結合する。
6. _o23_networkはARNとEndpointのZone集合等を確認する。_o23_pathsはCallerが与えた各Pathの識別子を再利用して期待Dictを構築する。これでは一部の識別子が独立した実Topologyに結合されない。
7. _o23_inputはPagerDutyのE118専用。_helix_egressはE140専用。後者は`helix-network-identity-v1`と`helix-function-v1`を比較する。前者をHelix用に流用しない。
8. bind_handoff_bundleが先に成立し、bind_security_runtimeがそのBundleを再取得する。従って後段の`route_readbacks`だけにTopologyを入れると、前段で必要な共通Tableの検証と依存循環が生じる。
9. bind_security_runtimeの現行`version=1`は`identity_readbacks`、credential_readbacksのみ。_sec_recordsは当該2集合から`purpose_ids`を導出する。selection_contract.py:_proofも同じ2集合から導出している。Lane IDをそのまま`purpose_ids`へ追加するとCallerと衝突する。
10. _lake_documentの個別Document上限は131,072 bytes、Security Observationは4,000,000 bytes、共通Bundle上限を維持する。既存`_storage_refs`はApproval 1件＋Evidence最大128件。全API取得原文を無制限に1 Documentへ詰め込む設計は不適合。
したがって、Round 1の`route_readbacks`候補は有効だが、それだけで全変更を解決する案には修正が必要。前段Topology Evidence、後段Lane Evidence、Runtime実観測の3段階を分離する。

7. Confirmed Source Implementation Contracts

7.1 RC05-N01：既存Path検査の不足を拒否側で強化
- 主判定：SOURCE_READY
- Delta：REFINED
- Related：SA03-D01、S19、CR06／CR16、X03、I03-D、B11B-V05／V06、OD-R03
- Change Path：scripts/ci/draft_interface_binding.py
- Blob：48786dbf77ed726cef88a743c07655ed88720d88
- Existing Owner／Writer：CI-INT、scripts/ci、EXCLUSIVE、FU null。将来の実効許可は別。
- Existing Symbols：_o23_network(payload)、_o23_paths(paths, private, payload)、L2611–2663
- Caller：_o23_input L2666–2696、_helix_egress L3703–3733
- Read-only References：S01–08、S11–12、F01–05
- Protected Purpose：選択済みO-23の狭いNetwork比較。共通Digest、Entry Point、Selection、Approval、Runtime権限を変更しない。
既存入力の完全な型：
- paths：dict[str,dict]。Keyは`protected_private_subnets`中の実`subnet_id`。
- private：_o23_networkが返すSubnet ID→`{subnet_id,cidr_block,availability_zone}`。
- payload：既存`egress-allowlist-ref/1`又は`helix-egress-allowlist-ref/1`。
- Pathの必須Field：
  - private_route_table_id、firewall_route_table_id、nat_route_table_id：rtb-＋小文字16進8又は17桁
  - nat_subnet_id：subnet-＋同桁数
  - nat_gateway_id：nat-＋同桁数
  - nat_ipv4_default_target：igw-＋同桁数
  - availability_zone：対応するPrivate SubnetのAZ名
  - private_ipv4_default_target、nat_return_target：対応する`endpoint_ids_by_az[az]`
  - firewall_ipv4_default_target：同Pathの`nat_gateway_id`
  - nat_return_cidr：当該PrivateのCanonical CIDR
  - ipv6_default_route：厳密にnull
  - alternate_egress_targets：厳密に空配列
- Optional Fieldなし。上記明示null以外のnull、Defaultによる補充、異型、追加Field、重複Keyを認めない。
変更契約：
1. _o23_networkの既存ARN、Private CIDR、Endpoint集合、重複、Direct NAT排他を保持。
2. _o23_pathsで非空の`private`及び`paths`を要求。全Privateを含まない場合は既存の不完全扱いを維持し、未知Subnetは即拒否。
3. 各Pathの既存完全一致判定を維持。そのうえでAZ別に`private_route_table_id`を一つに固定。同一AZで異なるPrivate Tableを拒否。
4. 全Pathの`nat_ipv4_default_target`を一つに固定。異なるIGWを拒否。
5. 全Protected AZについてPrivate Table集合とFirewall Table集合とPublic Table集合の交差を拒否。異なるAZで同じPrivate Tableを拒否。
6. 同一AZでのNAT Gateway、NAT Subnet、Firewall Table、Public Tableの既存一致を保持。
7. 供給契約N04がない間は、現行の異AZPublic Table一意性検査を単独で削除しない。 旧Pathによる共有Table Multi-AZ Positive Proofを新設しない。現行DEVの単一保護AZで成立する拒否条件強化だけを独立に実装可能。
8. 新しい共有Table受入れは§9.2の別版かつ既存全比較を含む契約でのみ扱う。
出力は既存`bool`、既存`BindingError`／呼出元のBLOCKED経路。新規永続化、Retry、Activation、Schema変更、State変更、Caller Signature変更なし。digest()の正規化は`json.dumps(...,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)`のUTF-8 SHA-256を維持。既存PathのDigest Preimageを変更しない。

静的受入条件：
- 同一AZ内の全SubnetでTable、Endpoint、NAT、IGWが一致し、各SubnetのReturn CIDRだけが個別となる。
- 同一AZ内でPrivate Tableが異なる、別AZのPrivate TableとFirewall Tableが衝突、IGW不一致、対象外Subnet、欠落、IPv6 Default、別経路、誤ったReturnの各ケースは拒否。
- E118の独立Vendor Pair、E140のField、HelixのSG検査が不変。
- 既存v1で共有Multi-AZの未証明受入れを行わない。
- Reader、実経路証明、N04の版付き比較は未成立のまま残す。
7.2 RC05-N02：Domain境界と既存Schemaの長さ不一致を拒否側で統一
- 主判定：SOURCE_READY
- Delta：NEW_FINDING
- Related：SA03-S19／S20、CR16、X03、I03-D、B11B-V05／V06、OD-R03
- Atomic Change Group：RC05-ACG02
- Change Paths：
  1. infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf:149–166、Blob 8a81feec58f1ab33984d0f6a1a6348076d7d7718、PR-S／S7
  2. scripts/ci/draft_interface_binding.py:2566–2608、Blob 48786dbf77ed726cef88a743c07655ed88720d88、CI-INT
- Read-only Reference：infra/catalog/interfaces/contracts.json L2952–3015、4624–4686。
- Interface：_o23_domains(data, selection, context, observation, now, expected="and.pagerduty=true")。Signature変更なし。
新規確認事項：
- Terraformの`review.evidence_ref`は`^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$`。現行E118／E140両Schemaは`{0,127}`。従って129～255文字はTerraform側で通り得るが正式Payload Schemaで拒否される。
- Terraformは先頭`.を除いたDomain文字数を253以下に限定する。既存BinderはRegexとCatalog側長さ上限を利用し、先頭.`のない254文字を明示的に除外していない。
- _o23_domainsのHelix単一Literal Host検査は`selector==expected`内にある。PagerDuty側で同じ全Route Inventoryを確認する場合、他Selectorとして存在するHelixのShapeにも同一の狭い条件を適用する余地がある。
契約：
1. review.evidence_refは両層で同じ既存Catalogの1～128文字Regexとする。Catalogの上限を広げない。
2. domainは既存小文字DNS Regex、先頭`.を1文字だけ除いた本体長1～253、末尾.なし、Wildcardなし。先頭.とsuffix_approved`の厳密Booleanを一致させる。
3. Helix Selectorが存在する場合、expectedに関係なくHelix Routeは1件、domainsはその1件にLiteral Hostひとつ、先頭`.`不可。Helix非選択時は追加要求しない。
4. PagerDuty Selectorの`domains`は既存の`{"events.pagerduty.com"}`のみ。指定SelectorのRouteが唯一である既存要件を保持。
5. 既存Domain・Evidence Referenceの重複拒否、選択済みSelector、Scope、o23-domain-review-v1 Subject、OFFLINE／VERIFIED、有効期限、Digest、allowed_domains／`reviewed_suffixes`の完全一致を維持する。
6. 同一Selector内の複数Laneが同じHostを使用する場合は、既存の単一Route Domain RecordをLane別Evidenceから参照する候補とする。既存の全体重複検査を削除しない。異なるSelector間で同一Hostが必要な場合は、既存Schemaとの適合を独立確認するまで保留。
7. M2aの全null制約、Rule Group／Policy、既存`expected`既定値、Endpoint、Credential、Resource及びStateは不変。
出力：既存Route ID又は不完全時`None`、不正時既存拒否経路。Raw／Canonical Digestに新規Fieldを加えない。非機密Evidenceの原文を既存手順で再署名・再承認する必要がある場合は、別の実行フェーズに限定する。

受入条件：
- 128文字の正規Refは他の条件成立時に候補可。129文字以上は両層で拒否。
- Domain本体253文字以内かつ既存ラベル条件を満たすもののみ候補可。先頭`.`のない254文字を拒否。
- HelixのSuffix、Wildcard、複数Host、複数Route、PagerDuty Hostの変更、未知Selector、失効、自己証明は拒否。
- 既存のDomain ApprovalをLane別Credential／Reader／経路実証明へ転用しない。
- 実Gateway、Monitoring、Activationは変更しない。
SOURCE_READYの2件はいずれも静的な安全性強化であり、O-23全経路の受入れ完了を意味しない。
8. Existing Implementation Already Satisfied
ID	変更不要箇所	Round 2での確認差分
RC05-A01	Public Table Identityと既存単一Output	network_v1／`network_v2`、compose_network_v1_binding、verify_network_versionsがPublic全体を単一Tableへ結合していることを確認
RC05-A02	nat_routes、inspection_active、inspection_return	保護要求時点でDirect NAT除外、Endpoint-bound時だけDefault／Return生成、AZ内全Private SubnetのCIDR単位でReturn生成
RC05-A03	E118／E140の別Selector・別比較	E117 Pair、E140の別Subject、Helix実Function／Network Document、E139との結合を再確認。別RouteのApprovalへ代用不可
これらは部分的な既存Source要件の充足である。Network Firewallが稼働している、Approved Domainが存在する、独立Readbackが成立した、という認定ではない。

9. Shared Source Change Contract

9.1 共有変更要求一覧
Shared File／Owner	Target Symbol／現行Signature	Existing Input→Output	Proposed Change	Affected Caller／競合・統合条件
scripts/ci/draft_interface_binding.py／CI-INT	_o23_network(payload)	Route Payload→Private ID map又はNone	N01の既存Validation維持。Network Inventory照合は別段階	_o23_input、_helix_egress。RC03のTransport等へ影響させない
同上	_o23_paths(paths, private, payload)	各Subnet Path→bool	N01の拒否強化。共有Multi-AZ受入れの新契約はN04	E118／E140の両Callerを同時対応。未証明の共有許可は禁止
同上	"_o23_domains(data, selection, context, observation, now, expected=""and.pagerduty=true"")"	全Route・審査済みDomain→指定Route ID／None	N02。共通Reviewの意味を変更しない	両Edge。RC04のOriginと同一Host
同上	_o23_input(data, selection, context, observation, now, fields, details, identity, hashes)	E118→PagerDuty Projection	既存Consumer fields不変。N04時にTopologyの独立証明追加要求	_egress_vault_comparison。E119／Vaultへ波及禁止
同上	_helix_egress(data, selection, context, review, now, fields, details, body)	E140→Helix fields	E139との一致、SG、Hostを維持。N04のTopology証明要求	_notification_source_input。RC03の共通Document検査、RC04のHelix Authorityと同時整合
同上	_sec_records(context,bundle,now,doc,raw_sha,approval_ref,evidence_refs,generations)	v1 roles／credentials→docs、identity	N05のv2 SubjectとRoute用証明の分離要求	bind_security_runtime。既存`purpose_ids`の意味は維持
同上	bind_security_runtime(*,expected_scope,root_phases,observation,now,security_observation_bytes,security_observation_sha256,approval_ref,evidence_refs)	Security Observation→SECURITY_BOUND_OFFLINE又はBLOCKED	同じEntry Point、同じKeyword引数。v2 Dispatchは供給契約全体と連動	_helix_route_binding、selection_contract.py:_proof。RC02／03／04／06が独立に変更しない
network-protection/network-firewall-rule-group.tf／PR-S S7	"variable ""saas_egress_contract""、egress_allowlist_reference_candidate"	既存null限定の候補	N02のRef長制限のみ。Output Shape不変	Binder両Edge及びCatalogを狭い側に合わせる
infra/modules/vpc/main.tf、inspection.tf／PR-C C1	aws_route_table.public、aws_route.public_return	共通Table＋Route	N03の条件付きA2	両Path同時。旧State管理差分と変更許可解消前は保留
handoff.pyは現行共有Public Table契約を既に表現しているため、A2のための変更要求なし。Datadog Subscriber Script、KMS及びEvent Adapter RuntimeのWriter変更要求なし。

9.2 RC05-N04：Network Evidenceの閉じた比較候補

主判定：EXTERNAL_CONTRACT_REQUIRED。以下は依存先へ渡す最小提案Schemaであり、現行供給済みSchemaとはしない。

既存E118／E140 Payload schema_version=1、Envelope schema_version=2、Helix helix-network-identity-v1及び各独立Approvalを保持する。旧SchemaのUnknown Fieldを許可して新しい証明を通さない。
先行Network Inventory
提案識別子：o23-network-inventory-v2。比較専用。既存承認済みReaderが供給できることを前提とする。
Field	Type／Cardinality	意味・必須照合
schema_version	strict int、2	現行v1との混在拒否
kind	literal o23-network-inventory-v2	他用途の文書不可
scope	既存5 Field object	project、environment、partition、account_id、region完全一致
consumer_commit,consumer_tree	40桁lowercase hex	Reviewed Commit／Tree
selection_payload_sha256,profile_binding_sha256	64桁lowercase hex	同じSelection／Profile
producer_generations	root→既存`source_commit,source_tree,state_identity`	Network、Network-protection、対象Consumerの各世代。別Root間で同一Stateを要求しない
network_v2_sha256,inspection_candidate_sha256	SHA-256	正式認証済み既存OutputのCanonical Digest
vpc_id,vpc_cidrs	ID、非空Canonical CIDR配列	実VPC全CIDR。未承認追加CIDRは拒否
az_ids_by_name	AZ name→AZ ID	名前と実IDの一対一対応
internet_gateway_id,public_route_table_id	非空ID	承認された共有Table／IGW
subnets	Subnet ID→object	subnet_key,tier,availability_zone,availability_zone_id,cidr_block,vpc_id,route_table_id,association_id,network_acl_id。tier別全件
route_tables	Table ID→object	vpc_id,owner_id,associations,routes,propagating_vgws。関連Table、Main及び迂回候補を含む
nat_gateways_by_az	AZ→object	nat_gateway_id,subnet_id,vpc_id,availability_mode,connectivity_type,state,allocation_ids
firewall	object	firewall_arn,policy_arn,rule_group_arn,vpc_id,status,configuration_sync_state_summary,attachments_by_az,policy_sha256,rule_group_sha256,logging_ready
protected_private_subnet_ids	一意・昇順ID配列、1～64	承認済みNetworkと選択済みSourceから再導出
security_group_inventory_sha256,network_acl_inventory_sha256,endpoint_inventory_sha256,dns_inventory_sha256,workload_inventory_sha256,ipv6_inventory_sha256	SHA-256	各独立原文への照合。Digest単独で実在認定しない
acquisition_id,reader_principal_id,reader_authority_ref,approval_ref,revocation_ref	非空の認証済み参照	独立性、失効、承認範囲を外部契約と照合
observed_at,valid_until	既存UTC秒精度形式	observed_at<=now<valid_until及び関連期限すべて
source_documents	監査対象API／資料別の非空Map	operation,scope_sha256,raw_sha256,canonical_sha256,evidence_ref,page_count,complete。実取得の正規化結果と照合
Associationの必須Projection：

association_id,route_table_id,association_state,main,subnet_id,gateway_id
- mainは厳密Boolean。
- Subnet／Gateway Associationの非適用Fieldだけ明示null。
- Public／Private／Firewall Subnetは実際の明示的なAssociated状態を要求。
- 未関連付けのSubnetがMainを使用する事実を見落とさない。暗黙の関連付けに架空のAssociation IDを生成しない。
Routeの必須Projection：

destination_type,destination,target_type,target_id,state,origin
- destination_type：ipv4、ipv6、prefix_listの排他的な1種類。
- 対象Routeの`target_type`：local、igw、nat、firewall_endpoint、gateway_endpointを承認済み用途別に区別。未知Targetを許可集合へ追加しない。
- state=activeのみ。blackhole、未取得、欠落拒否。
- originの`CreateRouteTable`、CreateRoute、EnableVgwRoutePropagation等を正式な取得値から識別。未承認のPropagation、別経路は拒否。
- APIの`GatewayId=vpce-…`と承認済みAttachmentの一致、Prefix List及び実Endpoint種別を用いてFirewall EndpointとGateway Endpointを分離する。
- (route_table_id,destination_type,canonical_destination)単位で重複・矛盾を拒否。Prefix ListのContents／Versionを別取得し、CIDRとの競合も確認する。
Firewall Attachmentの必須Projection：

availability_zone,availability_zone_id,subnet_id,endpoint_id,status

既存`firewall-ref`、firewall-readiness、network_v2、egress_allowlist_reference_candidateと照合する。READYという単一Booleanの自己申告は不可。VPCごとに同じFirewallの正しいDeployment Mode、Policy、Rule Group、LoggingとPrimary Endpointを結合する。
先行比較順序
1. Anchor済みContext、Consumer Commit／Tree、Scope、Selection、Profile、各Root Generation、期限、独立性を確認。
2. Network v1／v2の既存互換性とAZ名／ID対応を確定。
3. 対象全SubnetとAssociationを列挙し、Protected集合を再導出。候補側の部分集合だけを母集団にしない。
4. FirewallとPublic NATの各実体及びPrivate／Firewall／Public Tableの関係を再構成。
5. 全RouteをCanonical化・重複拒否し、§6.4の期待集合と全件比較。
6. 各Private CIDRについてForward／Reverseを別々に再計算し、同一Endpointへ結合。承認済みAWS Private経路、DNS及びIPv6も独立確認。
7. 従来の`route_paths_by_private_subnet`を実Inventoryから導出した値と比較。Callerが提供した識別子をそのまま期待値に使わない。
8. E118では`destination_readback`、E140では`source_readback`及び`helix-network-identity-v1`の既存Projectionと照合。新しいNetwork証拠を比較する場合は、各Edgeの正式な別版Readback及び独立Subjectで拘束する。既存v1文書へ未登録Fieldを混入させない。
9. 新しいTopology証明はBinding対象Bundle自身のDigestに依存させない。先行する各Generation・Selection・Profile・Network証拠のDigestを拘束し、後段N05で成立したBundle Digestへ結合する。自己参照Digestを作らない。
10. 一部欠落はBLOCKED。既存v1の単独Positive Proofを新しい共有Multi-AZの受入れへ昇格しない。
Collectionは既存上限内、Map Key重複、無効UTF-8、未知Field、Float、Booleanの整数扱い、時刻不正、未承認Scope、欠落、Partial Visibility、Approval失効、無効なReaderを拒否。正式な原文保管／供給／署名形式が確定していないため、上記ProposalのIssuerとTransportは未確定。新サービスや新Authorityの追加を許可しない。
9.3 RC05-N05：Lane Evidenceの版付き拡張候補

現行：

version,scope,consumer_commit,consumer_tree,bundle_sha256,profile_binding_sha256,selection_payload_sha256,identity_readbacks,credential_readbacks

候補：
- version=2とし、上記の既存Fieldに`route_readbacks`を追加。
- route_readbacksは§6.7で定義したRound 1 Laneに対応する有限Map。新規識別子は比較専用であり、現在のTerraform routesの任意Keyと同一であるとは仮定しない。
- 認証済みSelection、実Owner構成、route_context及び対象Operationから必要なLane集合を導出。選択済みだがPlacement又はRouting方式未確定ならBLOCKED。非選択Laneの要素は拒否。
- 各Laneの共通必須Field候補：
  route_id,selection_id,source_owner,source_generation_sha256,transport_kind,workload_identity,tenant_identity_sha256,destinations,credential_refs,configuration_sha256,readback_ref,observed_at,valid_until,approval_ref,revocation_ref
- destinationsは非空の型付き配列。scheme,host,port,path,region_or_realm,tls_identity_sha256,domain_review_ref。既存のField固有限定がある場合のみhttps及び正確なPathを許可。一般URL検査を緩和しない。秘密Endpointそのものは保持せず、承認済み非機密Identity参照による専用型を必要とする。
- V：network_inventory_sha256,network_evidence_ref,vpc_id,subnet_ids,security_group_ids,eni_or_workload_ids,route_paths_sha256,domain_inventory_sha256。
- M：サービス、対象Resource ARN、Delivery Configurationの承認Digest、Role ARN、Endpoint Identity、Connection／Failure Destinationの用途別参照。
- I：Cluster、Namespace、Service Account、Service Identity、CA、NetworkPolicy、必要AWSアクセス参照。
- E：Runner／Vendor Owner、実配置、承認Egress Policy、該当時のみOIDCのIssuer／Audience／Subject／Repository ID／Ref。
- H：少なくとも2つの明確な区間に分ける。1区間の成功で他区間を代替しない。
- 非適用Fieldを汎用の空文字列や空Mapで補充しない。型ごとの閉じたSchemaを確定後に使用する。
Subject候補：security-runtime-offline-v2。既存v1のIdentity、Raw／Canonical、Purpose ID及びGenerationに加え、route_ids及び`route_readbacks_sha256`を分離して拘束する。

purpose_ids=sorted(identity_readbacks.keys() ∪ credential_readbacks.keys())を維持する。Route IDをIdentity／Credential Purposeへ混ぜない。既存の`reserved_refs`比較と証拠の排他性を破らない。独立したRoute用Evidence参照を追加する場合は、同じ承認済みContext及び既存`evidence_refs`の上限と用途に整合した正式供給が必須。

Digest：
- Raw：取得済み原文bytes全体のSHA-256。
- Canonical：既存Binderの`digest()`。
- 順序を持たない集合はID単位で一意化する前に重複を拒否し、全件を安定ソート。
- 既存の入力Digest、Profile／Selection Digest、Bundle Digest自体の意味を変えない。
- 同じ実Inventoryを複数Edgeで参照しても、各Edgeの個別Approval・Evidence Reference及びSubjectは別とする。既存の同一Domain Review Identityの再利用以外を一般化しない。
既存`_sec_records`は全Evidenceの消費・残余を検査するため、v2用Evidenceの分割を行わず従来関数へ混ぜる変更は拒否される。_proof側で`reserved_refs`及び`purpose_ids`を分離したまま、新版の受入れ条件を明記する必要がある。_current_phasesは候補Phaseの導出に過ぎず、正規の独立比較を代替しない。Build、Bootstrap、通常Promotionの証拠経路を混同しない。

既存Security Runtimeの成功上限は`SECURITY_BOUND_OFFLINE`、activation_permitted=false。v2要求のv1降格禁止。既存の正式なv1歴史比較を、全Laneの受入れ証明や実行許可へ転用しない。

10. Cross-Task Dependencies
Dependency ID	Upstream→Downstream	Source File／Symbol	Required Input→Output／Type	Trust Boundary・既存契約	不整合・Failure／Integration
RC05-D01	RC03→RC05	Binder _notification_documents,_source_consistency	E138／E139のFunction・Role・Queue・Key世代→Networkの同一Function・VPC・SG参照	E139 FunctionとE140 Adapter Function完全一致	世代・ARN不一致で拒否。RC05はKMS比較を再定義しない
RC05-D02	RC05→RC04	_helix_egress,_helix_route_binding	E140、実Host、Network Identity、Origin→Mutation／Visibilityの承認同一Host	Credential・Tenant・Runtime AuthorityはRC04	Host、Credential世代、Scope不一致を拒否。O-23でRuntime権限を代用しない
RC05-D03	RC01→RC05	configure_datadog_subscriber.py、既存Vendor Reader	Managed Rule、Subscriber、Target、API Destination、Connection、Role、非機密Endpoint Identity→R03のM経路	OD-R08、Stage別承認、Independent Reader	NOTIFICATION_CREATED_UNVERIFIEDを成功としない。既存Mutationへ操作追加なし
RC05-D04	RC01→RC05	Splunk／Sumoの既存Owner構成	Subscriber別Identity、Hosted Source／Collector配置、実配送境界→R09／15／16の区間集合	OD-R05／06／07、AWSとVendor別Writer	不明構成は保留。S3とLAKEFORMATIONの混用、秘密Endpoint記録不可
RC05-D05	RC02↔RC05	selection_contract.py:_proof,_current_phases、R/registry/delivery.tf	同一Bundle、Registry、Runner／Node／Build配置、各Credential参照→R21–23の別経路証明	OIDC、E056、E135、allow_internet_https=false	新版Evidenceの`purpose_ids`／`reserved_refs`衝突時拒否。Build／Bootstrapを通常Callerに置換しない
RC05-D06	RC06↔RC05	Binder _lake_comparison,bind_handoff_bundle、Elastic Reader	E113、Fleet／ECK、AWS Endpoint、SQS・S3・STS実Identity→R13のPrivate／AWS経路	E113はTransport限定、Detection Evidenceと区別	同一世代に結合。偽の外部Firewall許可を追加しない
RC05-D07	Network Owner→CI-INT	network_v2,network_inspection_candidate,_o23_paths	AZ ID、全Subnet、全実Route・Association→N04の認証Inventory	RootのSource Intentと実Readerの観測を分離	未取得／部分一覧／同じ主体の自己申告ならBLOCKED
RC05-D08	Network-protection Owner→CI-INT	egress_allowlist_reference_candidate,_o23_network	公式Reviewed Domain、実Firewall、Policy、Endpoint、Logging→全FQDNとTopologyの一致	M2a、単一Writer、E004／005、E118／140別Subject	Candidate ARNだけでは不成立。実Attachmentなしなら拒否
全依存で共通のScope、Consumer Commit／Tree、Selection・Profile、各ProducerのGeneration、期限、独立ApprovalとReaderを必要とする。他Taskの変更をRC05の判断だけで確定しない。

11. External Contracts Required

RC05-X36-A／N04：Independent Network Inventory
- Product：AWS EC2／VPC、AWS Network Firewall Routed Firewall、Terraform AWS Provider v6.72.0
- Capability：全関連Route Table、Association、Subnet、NAT、IGW、Firewall Attachment及び代替経路の完全な独立観測。
- API：EC2 DescribeVpcs、DescribeAvailabilityZones、DescribeSubnets、DescribeRouteTables、DescribeInternetGateways、DescribeNatGateways、DescribeNetworkInterfaces、DescribeNetworkAcls、DescribeSecurityGroupRules、DescribeVpcEndpoints、関連Prefix Listの既存Reader。Network Firewall DescribeFirewall、DescribeFirewallPolicy、DescribeRuleGroup、Logging設定の既存Reader。
- Required Owner：既存Network／Network-protection管理主体及び独立した承認済みAWS Reader。新規RoleやWriterを前提としない。
- Public Support：F01–05、F13–18。取得APIとRouting仕様は公開済み。
- Missing Schema／Authority：§9.2の非機密Inventoryを署名又は既存正規Anchorで拘束する正式な取得契約、Reader Principalと対象Scope、実効Visibility、全件性・欠落の判定、失効、ページング原文の参照形式。
- Minimum Nonsecret Input：取得主体ID、取得対象VPC、承認Scope、対象Root Generation、各取得Operation、ページ数、対象集合、取得時刻、原文／正規化Digest、Approval及び失効参照、正規化版。
- Closure：既存の認証済みReaderから、全件の取得原文とProjectionが対応し、§6.4及び§9.2で完全比較可能になること。部分結果、Unknown Scope、アクセス不可を空結果と扱わない。
- Independent Work：N01・N02を独立実施可能。A2の技術設計も独立。
RC05-X36-B／N05：Lane Evidence発行とCaller版契約
- Product：既存Binder／Handoff／Promotion、EKS、各Managed Service
- Target Version：現行Security Observation v1。Network用v2は提案段階であり正式版未供給。
- Required Capability：認証済みSelection・実Owner構成から必要Lane集合を決定し、独立したSource、Review、Current、Reader、Approvalを供給すること。
- Required API／Schema：§9.3。既存`bind_security_runtime`と`_sec_records`、_proof、_helix_route_bindingに適合する版付きObservation。Scope、Generation、Subject、Raw／Canonical、Reserved Referenceの正式な分割規則。
- Required Authority／Owner：既存CI-INT、承認済みReader／Verifier管理主体、該当Application・Delivery・Vendor Owner。承認権限の追加なし。
- Confirmed Limitation：_sec_inventoryはCredential候補を導出するが、実Network観測を発行しない。現行v1はRoute専用Mapを受けない。E118／E140を消費しない他のLaneには別の証拠結合が必要。
- Minimum Nonsecret Input：Lane ID、実Workload／Managed Service Identity、対象配置、承認済み送信先、各証拠種別の参照、Scope・Selection・Profile・Bundle・Generation、取得時刻、失効、非機密Credential参照。
- Closure：全対象Operationで、必要Lane集合が独立に再計算でき、前段Topologyと後段Bundleを循環なく照合し、未選択Laneを除外できること。
- Independent Work：既存拒否条件、Anchor及びCaller互換検討。
RC05-X36-C：既存SA03-X36のVendor別残存部分

Round 1の実Placement、Tenant、実Approved Domain、CA、Namespace、Endpoint、実Runner不足を維持する。RC05のRoute管理方式を確定してもこれらは供給されない。

特にOTIG正式PackageとGateway配置、SolarWinds／Sumo実配置、Splunk 10.7／ES 8.5候補の実Edition・Connector・FA権利、Datadog通知の独立関連、JFrog実Build・Pull経路は別契約。Credential値、Token、秘密Endpointそのものを要求しない。

解除条件は§6.7各該当LaneのOwnerから、現行契約に合う非機密Destination、Tenant・Realm・Site、Transport Kind、実行主体及び配置、Credential Version参照、TLS・Failure境界が独立検証可能な形式で提供されること。
12. Codex Environment Checks Required
ID	Round 2で静的に確定	実装時又は指定環境の残存確認
C01	指定固定Commit及びStorage資料の技術参照	実Checkout、HEAD、Tree、Parent、Worktree、Index、Untracked、Origin、Local／Remote一致、適用AGENTS、Workflow、PR等。現在の状態を推定しない
C02	§16のPath・Blob、VPC PR-C/C1、Network-protection PR-S/S7、Binder CI-INT、Handoff GUARD-01、両Network RootのAWS Provider 6.72.0、対象候補Pathの100644を確認	将来の個別実装許可、該当Branchと実効Writer、Protected Purpose、変更時点のBlob一致、N03のAddress差分。旧68 Path権限の復活不可
C03	_o23_pathsの2 Caller、bind_security_runtimeのCaller、旧v1の制限、実際の独立Inventory発行接続が存在確認できない点を特定	実Host上の認証済みReader／Verifier注入、Principal、Approval失効、独立性、Launcher、Cleanup、実Callerの同一性
C04	RC05にはDecoder Host対象なし	RC06の担当。RC05実行なし
C05	Provider公開Source確認済み。Binaryや実Artifactの適格性を証明していない	RC05では実Artifact取得・検査なし
C06	Committed値、各既存Schema、Version、Root Validation、Selector・候補Outputの形状を確認	承認済み非機密Network Inventory、AZ実対応、実Filter／Placement、API Projection版、Provider Lockの当該Checkout一致、Scope／Owner／期限
既存Stateの具体的内容及びManaged Instance有無は実運用管理主体による別承認の対象。今回のC02でStateを参照する指示ではない。

13. Runtime Evidence Required

RC05-R00：共有Table全体
- Evidence Type：実Topology／Route／所有／双方向通信の独立観測。
- Producer：既存Network、Network-protection、Workload及びサービス管理主体。
- Independent Reader：既存の正規認証済みAWS Network Reader、EKS Reader及び該当する独立監査主体。
- Environment：正式承認されたDEV、ca-central-1。Scope、実Account、VPC、Deployment Identityを完全一致。
- Generation：Network Root、Firewall Root、Consumer Root、承認済みSource、関連設定の世代を対応付ける。
- Observation Time：既存承認Window内。observed_at<=now<valid_until、全Approval・Reader・証拠の実効期限の最短値を適用。独自延長不可。
- Revocation：Role、Endpoint、Policy、SG、NACL、Route、Credential、Tenant、配置、Prefix List、DNS変更又は承認取消で再評価。判定不能時は失効扱いで保留。
- Completeness：取得対象の全件、先頭から終了までの連続したページ、欠落／反復Tokenなし、同一Scope、世代不変、打切りなし。Secretを含む取得原文を報告へ複製しない。
観測対象	比較条件	拒否条件
VPC・Subnet	CIDR、AZ Name／ID、全Interface・Association・Private／Public／Firewall配置	未登録CIDR、共有先不明、暗黙Mainへの切替
Route Table	Actual Table ID、全Destination／Target／State／Origin、Local、Endpoint、Propagation、Overlap	Missing、Duplicate、blackhole、Unknown Target、余分なStatic Route、未承認迂回
NAT・IGW	実Public、Zonal、Subnet／AZ、同VPC、EIP、Attachment、全Public Default	別AZ、未承認NAT、異なるIGW、対象不明
Firewall	実Primary Attachment、Policy、Rule Group、Status、Sync、Logging、HOME_NET、全Domain	非READY、部分的Sync、未審査Host、無関係なEndpoint、無効な規則
SG・NACL	送信元ENIに付与された全SGの和集合とNACLの両方向・優先順位	TCP443の存在だけ、Return許可不足、追加SGの未確認、意図外許可
DNS／TLS	Resolver、Private DNS、CNAME、実Host、SNI、証明書、CA、Tenant／Region	DNS自己申告、SNIだけ、誤Tenant、未承認Redirect／Proxy、証明不明
IPv6	全CIDR、ENI Address、Default以外も含む全IPv6 Route、Egress-only IGW、DNS64／NAT64	未承認IPv6利用可能経路、未取得Inventory
Private Service	Endpoint種別、実サービス、Prefix List版、関連Table、Endpoint Policy、少なくとも必要なAWSアクセス	一般公開先への経路と混同、S3／DynamoDB経路の過剰利用
双方向実効性	実送信元と宛先を関連付ける承認済み観測、同一AZ Endpointで両方向を確認	Route宣言だけ、片方向のみ、相関不能
障害時	Pending／Endpoint不成立／撤回時の既存保護維持、Direct NATなし	Active Consumerのまま保護解除、一般NAT自動復旧、観測不明
Network Firewallの`TLS_SNI`はクライアントが提示した名前を判定するもので、DNS解決IPや最終Tenantの同一性をそれだけで保証しない。aws:drop_establishedとStrict Order、aws:alert_established、Stateless Default／Fragmentの`aws:forward_to_sfe`、Priority 10、DROP又は`REJECT`、実Policy付与をそれぞれ検証する。別製品機能や追加Target Typeへ無断移行しない。

RC05-R01～R23：Lane別Runtime

§6.7の各行をそれぞれ独立したRuntime判定明細とする。対応するSelectionが真のときだけ実取得された証拠が必要。False時は該当Laneの追加Route／Credential／Delivery構成がないことを比較し、非選択をRuntime合格件数に変換しない。
- V：該当する実ENI／Pod／Node／Lambda／Build ProjectについてR00の全検査と、独立したApproved Destination・Credential・Scopeの結合。
- M：実Service Configuration、Subscriber／Delivery／Target、IAM、TLS、Notification、Failure Backup、適用先の独立関連付け。
- E：実Operator／Runner、Vendor側取得経路、Organization・Realm・Tenant、許可された送信先。
- I：実Cluster、CA、Service、Namespace、SA、権限、Private AWSアクセス。
- H：各区間を別々に確認し、最終的なDelivery及び責任分界を結合。
未観測、証拠欠落、権限不足、未知の結果に対して自動再送、自動修復、権限追加、Route変更を許可しない。

14. New Owner Decisions Required

OD-N01：共有Tableの単一Route管理に伴うAddress差分
- Existing Approved Decision：OD-R03。Option Aを第一候補とする承認は有効。
- New Technical Fact：Inline IGWには独立Terraform Resource Addressがなく、Returnは現在独立Resourceとして宣言されている。A1は新規IGW Address、A2はStandalone Return宣言の廃止が必要。
- Evidence：S02–04、S16、F06–12。
- Why Existing Approval Is Insufficient：共有方式の採用方向と、既存Address・実State所有の移管又は新Addressの許可は別。今回の変更権限はCLOSED。
- Minimum Additional Decision：実Stateの有無を独立確認したうえで、最小のAddress差分及び対象Pathの変更目的を限定承認すること。
- Option A2：既存Standalone管理Instanceが存在せず、追加の所有衝突なしなら、public[0]を維持しReturn宣言のみInlineへ統合。新規Addressなし。旧Instance存在時の無断適用は危険。
- Option A1：既存`public_return`を維持する価値が高い場合。IGW専用新規Addressと既存Route管理移管が必要。
- Option C：上記の差分を承認しない場合、対象経路の閉鎖を継続。
- Recommended Option：条件を満たす場合A2。既存Instanceが存在する場合は管理移管の影響を先に判定し、自動切替しない。
- Impact if Deferred：CR07の実装は保留。N01・N02の独立安全強化は妨げない。
OD-N02：DEVの保護対象AZ数とNAT数
- Existing Approved Decision：OD-R03の同一AZ Firewall／NAT及び既存Architecture維持。
- New Technical Fact：R/network/variables.tf:130–151がDEV NATを正確に1件に制限し、Childの`inspection.tf:50–56`は全保護AZで同一AZ NATを要求する。
- Evidence：S01、S03、S04、F01、F05。
- Why Existing Approval Is Insufficient：2-AZをDEVで実現するには既存の単一NAT設計、Resource数及び費用境界を変更する。共有Tableの統一判断だけでは解消できない。
- Minimum Additional Decision：DEVで2-AZの同時保護を実現することが必須の場合のみ、同一AZ NATを各保護AZに設けるArchitecture・費用・Resource追加の差分を個別判断する。
- Option 1：既存DEVの1 Active AZ・1 NATを維持。保護対象をそのAZに限定。2-AZ同時保護の実現を主張しない。
- Option 2：別承認でDEVの複数保護AZを認める。その場合も各AZでNAT、Firewall Subnet、Endpoint、Table、EIP、Return及びCapacity／費用の整合が必要。
- 不採用：bからaのNATを利用することで保護2-AZを成立扱いする方式、FirewallなしのNAT、STG／PRODの活性化。
- Recommended Option：現在はOption 1を維持し、Multi-AZ比較契約を将来条件として確定する。実際の2-AZ構成が必須と判断された場合だけOption 2の差分を扱う。
- Impact if Deferred：現行DEVで2-AZ実効完了とは認定できない。単一AZの閉鎖的比較検討は継続可能。
今回、既存のO-23、OD-R03、Splunk責任分離、M2a、Q3、Helix各承認事項自体の再承認を要求しない。
15. Official Reference Register

確認日：2026-12-16。AWS資料はCommercial AWS公開現行版、HashiCorp AWS Providerはv6.72.0固定Tag。Terraform CLIは固定Rootの`~> 1.17.0`を対象とし、公開言語仕様の該当機能を確認。実導入CLIのPatch Versionは認定しない。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
F01	ROUND1_RECHECKED	AWS	Avoiding asymmetric routing	latest	AWS (https://docs.aws.amazon.com/network-firewall/latest/developerguide/asymmetric-routing.html)	Both directions	同一Firewall Endpointが必要	実経路の証明ではない
F02	ROUND2_NEW	AWS	Subnet route tables	latest	AWS (https://docs.aws.amazon.com/vpc/latest/userguide/subnet-route-tables.html)	Association／Local route	複数SubnetでTable共有可能。Localより具体的なSubnet全CIDR Route条件	Target制約あり
F03	ROUND1_RECHECKED	AWS	How route priority works	latest	AWS (https://docs.aws.amazon.com/vpc/latest/userguide/route-tables-priority.html)	Longest prefix／Propagation／Prefix lists	最長一致、IPv4とIPv6独立	全Routeの観測必須
F04	ROUND2_NEW	AWS	VPC route table configuration／Routed firewall	latest	Route tables (https://docs.aws.amazon.com/network-firewall/latest/developerguide/vpc-config-route-tables.html)・Firewall (https://docs.aws.amazon.com/network-firewall/latest/developerguide/what-is-aws-network-firewall.html)	Routing、Routed firewall	双方向更新、元IP保持、独自NAT経路	NAT／Proxy Modeを自動採用しない
F05	ROUND1_RECHECKED	AWS	NAT gateway basics／NAT gateways	latest	Basics (https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html)・Translation (https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html)	AZ、応答変換	Zonal NAT分離と逆変換	現行RootのNAT数はSourceで判定
F06	ROUND1_RECHECKED	HashiCorp	aws_route_table	v6.72.0	Documentation (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route_table.html.markdown#L119-L152)	Argument Reference	省略と空配列、Inlineとの混在禁止	実Stateは別
F07	ROUND2_NEW	HashiCorp	aws_route	v6.72.0	Documentation (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route.html.markdown)	Notes、Destination、Import	Route管理、Target、Import Identity	Import権限なし
F08	ROUND2_NEW	HashiCorp	vpc_route_table.go	v6.72.0	Source (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route_table.go)	L89–96、293–354、476–525、584–615、876–912	Optional／Computed Set、差分更新、通常除外Route	Provider実行結果を保証しない
F09	ROUND2_NEW	HashiCorp	vpc_route.go	v6.72.0	Source (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route.go)	L78–108、203–279、343–360、380–449	Table／Destination ForceNew、既存Route拒否、VPCE正規化、ReplaceRoute	実Route Originは未取得
F10	ROUND2_NEW	HashiCorp	aws_route_table_association	v6.72.0	Documentation (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/website/docs/r/route_table_association.html.markdown)・Source (https://github.com/hashicorp/terraform-provider-aws/blob/v6.72.0/internal/service/ec2/vpc_route_table_association.go#L143-L171)	Schema、Update、Import	Subnet ForceNew、Table更新と新Association ID	無停止保証なし
F11	ROUND2_NEW	HashiCorp	Terraform meta-arguments	Terraform言語仕様	count (https://developer.hashicorp.com/terraform/language/meta-arguments/count)・for_each (https://developer.hashicorp.com/terraform/language/meta-arguments/for_each)・depends_on (https://developer.hashicorp.com/terraform/language/meta-arguments/depends_on)	Identity、Known keys、Dependencies	Index／Keyと暗黙・明示依存	実Planなし
F12	ROUND2_NEW	HashiCorp	Attributes as Blocks／Lifecycle／Refactoring	Terraform言語仕様	Attributes (https://developer.hashicorp.com/terraform/language/attr-as-blocks)・Lifecycle (https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)・Refactoring (https://developer.hashicorp.com/terraform/language/modules/develop/refactoring)	Empty lists、ignore_changes、moved	空配列と省略の区別、Address移動機能	Inlineから独立Resourceへの自動移管根拠なし
F13	ROUND2_NEW	AWS	DescribeRouteTables／Route／RouteTableAssociation	EC2 API	Describe (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeRouteTables.html)・Route (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_Route.html)・Association (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_RouteTableAssociation.html)	Response、Pagination	暗黙Main、関連付け、active／blackhole	取得権限は別
F14	ROUND2_NEW	AWS	CreateRoute／Deployment models for AWS Network Firewall	EC2 API／Routed architecture	API (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_CreateRoute.html)・Official architecture (https://aws.amazon.com/blogs/networking-and-content-delivery/deployment-models-for-aws-network-firewall/)	VpcEndpointId、How AWS Network Firewall works	GWLB Endpoint要件及びFirewall Endpointの基盤	全vpce許可ではない
F15	ROUND2_NEW	AWS	FirewallStatus／Attachment／SyncState	Network Firewall API	Status (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_FirewallStatus.html)・Attachment (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_Attachment.html)・SyncState (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_SyncState.html)	READY、IN_SYNC、Endpoint	状態とAZ別Attachmentを区別	今回Routed構成限定
F16	ROUND2_NEW	AWS	DescribeFirewall／DescribeFirewallPolicy／DescribeRuleGroup	Network Firewall API	Firewall (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_DescribeFirewall.html)・Policy (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_DescribeFirewallPolicy.html)・Rule Group (https://docs.aws.amazon.com/network-firewall/latest/APIReference/API_DescribeRuleGroup.html)	Response Syntax	実Firewall、設定、Rule Groupを別取得可能	Runtime未取得
F17	ROUND1_RECHECKED	AWS	Stateful domain list rule groups／Suricata evaluation	latest	Domain lists (https://docs.aws.amazon.com/network-firewall/latest/developerguide/stateful-rule-groups-domain-names.html)・Evaluation (https://docs.aws.amazon.com/network-firewall/latest/developerguide/suricata-rule-evaluation-order.html)	TLS SNI、Strict Order	SNI判定の限界、Established Action	Tenant／DNS単独証明不可
F18	ROUND2_NEW	AWS	Gateway endpoints／Network ACLs／Security groups	latest	Gateway (https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)・ACL (https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html)・SG (https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)	Routing、Statefulness、Resolver	AWS Prefix List Route、NACLとSG、Resolver境界	実許可は別
F19	ROUND2_NEW	AWS	EC2 Describe APIs	latest	AZ (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeAvailabilityZones.html)・Subnets (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeSubnets.html)・NAT (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeNatGateways.html)・ENI (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeNetworkInterfaces.html)	AvailabilityZone、一覧、Pagination	AZ IDとName、取得境界	API存在のみ
F20	ROUND2_NEW	AWS	EC2 network policy inventories	latest	ACL (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeNetworkAcls.html)・Security Group Rules (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeSecurityGroupRules.html)・Endpoints (https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeVpcEndpoints.html)	NextToken、Response	全件取得の必要性	Reader実効性は別
F21	ROUND2_NEW	AWS	Amazon VPC quotas	latest	Route tables (https://docs.aws.amazon.com/vpc/latest/userguide/amazon-vpc-limits.html)	Routes per route table	非伝播Routeの公開既定上限500、IPv4・IPv6別。既存最大64 Protected CIDR＋IGWだけで直ちに超過しない	実Quota及び他のRouteは別確認
R1-V01–15	ROUND1_REUSED	各Vendor	SA03 §12 V01～V15	各旧Registerの対象版	Datadog (https://docs.datadoghq.com/agent/configuration/network/)・New Relic (https://docs.newrelic.com/docs/opentelemetry/best-practices/opentelemetry-otlp/)・Sumo (https://www.sumologic.com/help/docs/send-data/hosted-collectors/amazon-aws/amazon-security-lake-source/)・PagerDuty (https://docs.pagerduty.com/developer/send-alert-event)・JFrog (https://docs.jfrog.com/administration/reference/oidctokenexchange)	全15資料の個別URL・版はRound 1 §12に保持	§6.7のVendor区間定義を再利用	全Vendorの再調査ではない。Splunkの旧版例を10.7／8.5実証明には使用しない
Provider公式Source Blob：
- vpc_route_table.go：3f88bf22acd1679c7fac716467dd59c676624e41
- vpc_route.go：286fb0568e58e05ee3ab59773bd4b0a429ed5d61
- vpc_route_table_association.go：0d1197f050a06355732228e2de10cda0f6c6190b
16. Source Evidence Register

共通Repository：takayuki-ishida-engineer/aws-terraform-portfolio。以下の`C`は固定Commit 53b654884e472e1f8029566f771d23cb9a6ff5fb。R/＝`infra/services/dev/ca-central-1/`、M/＝`infra/modules/`、B＝`scripts/ci/draft_interface_binding.py`。複数PathのBlobは順に識別用接頭辞を記載する。主要変更対象は全文SHAを併記した。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
P01	APPROVED_SPECIFICATION	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0、U03/U04、§5、X03、I03-D、E140	5–24、95–101、140–175、1079、1188–1204、1988–2016、2131–2133	FINAL v1.0	全Lane比較、既存Helper、同一世代、E118／140分離、非活性
P02	APPROVED_SPECIFICATION	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	Security、O-23、O-02、O-13／O-21	p.8–9、抽出409–469付近	v19.1	単一Writer、Address保全、選択Vendor、FQDN、Managed境界
P03	OWNER_APPROVED_DECISION	Pasted text(2).txt	C4 OD-R03、D4、RC05	指示文該当節	v1.3	共有Table、単一Route管理、追加影響の明示
R1	ROUND1_REUSED	dots調査結果(1).md	SA03-D01、X36、N01–N23、S19–26、F29–32、V01–15	3532–3572、3850–3918、4054–4069、4080、4115、4162–4184、4209–4217、4226–4227	B11B-POST3-RESEARCH-01	全23区間、Blocker、旧Candidate
R1-D	ROUND1_REUSED	同上	SA06 E113、SA04 Helix、SA05 Managed、SA01 Authority、SA02 JFrog	651、1520–1531、1582、1599、2210–2215、2271–2293、2631、2652、2785、3041、3339–3343	Round 1	担当間のNetwork依存
S01	FIXED_SOURCE	R/network/main.tf,terraform.tfvars,variables.tf,versions.tf, .terraform.lock.hcl（最後のPathは`R/network/.terraform.lock.hcl`）	module.network、active_workload_az、nat	12–31／9–39／121–151／1–9／4–6	C／454b46cf08、be3ae240e1、a78a6f38c0、b7966db81f、8ec623b378	DEV単一NAT、2-AZ Subnets、Child接続、6.72.0
S02	FIXED_SOURCE	M/vpc/main.tf	aws_vpc.this,aws_subnet.private/public,aws_internet_gateway.this,aws_route_table.public,aws_route_table_association.*	1–19、42–56、123–216	C／`04b173fe8095b4094266571d45967eaa70de082f`	単一Public Table、IGW Inline、Association、CIDR
S03	FIXED_SOURCE	M/vpc/routing.tf	nat_routes,private_by_az,aws_nat_gateway.this,private_nat	1–44	C／`bfa502f54fb1152851823d37bfef3c7213d4408a`	Zonal NAT、保護AZのDirect NAT除外
S04	FIXED_SOURCE	M/vpc/inspection.tf,R/network/inspection.tf	inspection_active,inspection_return,firewall_nat,private_firewall,public_return,network_inspection_candidate	18–175／1–33	C／`a35aee967840bf2aeed47816b1799526a0673c88`、a543d6e424	同一AZ NAT、全CIDR Return、既定null、Pending
S05	FIXED_SOURCE	M/vpc/endpoints.tf,M/vpc/outputs.tf,R/network/outputs.tf,R/network/data-tier.tf,M/vpc_database_tier/main.tf,M/dynamodb_gateway_endpoint/main.tf,R/network/README.md	Endpoint、SG、network・network_v2、Data Tier、Custom NACL境界	64–188／1–175／1–42、199–253／22–147／30–49／10–17／21–38、114、197–234、274–275、505	C／898befc4a1、ca3ebad5d9、0f7c936c6a、cfc9c57085、ea112b19dd、cf906a24e7、d0be001d0a	Endpoint所有、単一Public Output、S3依存、制御境界
S06	FIXED_SOURCE	R/network-protection/network-firewall-rule-group.tf	saas_egress_contract,saas_egress_associations,egress_allowlist_reference_candidate	18–83、120–190、193–231、238–343	C／`8a81feec58f1ab33984d0f6a1a6348076d7d7718`	M2a null、13 Selector、Ref長、Policy、全Payload
S07	FIXED_SOURCE	R/network-protection/main.tf.json,features.auto.tfvars,.terraform.lock.hcl,M/network_firewall/main.tf.json,M/network_firewall_rule_group/main.tf,M/network_firewall_policy/main.tf,M/dns_firewall/main.tf.json	configuration、Fixture、Sync States、TLS_SNI、Strict Order	10–15、35–48／1–2／4–6／16–20、46–62、93–106／23–50／35–58／25–78	C／d67d2e8003、c31c785e2a、8ec623b378、e8e289c9a7、1a395318dc、bd0dbc0e4a、342ab16aab	Policy候補と実Firewall Attachmentの分離
S08	FIXED_SOURCE	infra/catalog/interfaces/contracts.json,infra/catalog/dependencies.json	firewall-ref、firewall-readiness、route-readiness、E118／E140 Schema、Network V1／V2	1246–1318、1534–1565、2825–3118、4497–4788、4797–4950、6112–6486／2310–2330、2769–2789	C／5f38760998、5ead0cb437	既存閉じたSchema、AZ ID、128文字Ref及びEdge分離
S09	FIXED_SOURCE	B	digest,_strict,compose_network_v1_binding,_legacy_source_input	37–43、316–331、875–926、3285–3326	C／`48786dbf77ed726cef88a743c07655ed88720d88`	単一Public ID、Observationと既存Readinessの限界
S10	FIXED_SOURCE	B	_o23_domains,_o23_network,_o23_paths,_o23_input,_egress_vault_comparison,_egress_vault_group	2566–2696、2777–2812、2829–2860、2909–2942	C／48786dbf77	Public ID一意性衝突、Path、PagerDuty Pair、Domain確認
S11	FIXED_SOURCE	B	_notification_documents,_helix_egress,_notification_source_input,_source_leaf,_source_consistency	3462–3513、3703–3733、3789–3800、3868–4007、4078–4087	C／48786dbf77	E140実Function・Network Document、世代とSG
S12	FIXED_SOURCE	B	_bundle_phases,_bind_bundle,_sec_inventory,_sec_records,_sec_credentials,bind_security_runtime,_helix_route_binding	4434–4459、4477–4520、4602–4638、4861–4883、4965–5012、5068–5151、5393–5466	C／48786dbf77	v1、二つのPurpose集合、先行Bundle、独立取得の不足
S13	FIXED_SOURCE	cicd/promotion/selection_contract.py,M/technology_selection/main.tf,R/technology-selection/terraform.tfvars	_proof,_current_phases,environment_defaults	664–705、755–800／9–22、83–120／20–104	C／1a1a8a9204、d8e7f3008e、c19fcc33f5	Security Caller・Committed選択・実Scope差
S14	FIXED_SOURCE	R/platform/terraform.tfvars,R/platform/main.tf,M/eks_platform/security.tf,R/registry/delivery.tf,M/delivery_pipeline/main.tf,M/event_integration_adapter/main.tf,R/observability/preimpl-event-integration.tf	Nodes HTTPS、CodeBuild SG、Adapter HTTPS	50–74／23–29／57–93／89–100／203–240、336–340／155–168、207–208／24–74	C／0428617639、dbcf748d7e、c450ae1f6b、d81aaa2fc5、4be0e2dbed、4704e7cec8、4a9241e6d8	EKS／CodeBuild到達制約とAdapter SG形状
S15	FIXED_SOURCE	AGENTS.md,infra/catalog/ownership.json,scripts/local-workflow/handoff.py	関連統制、CI-INT、PR-C、PR-S、verify_network_versions	AGENTS関連統制／26–35、476–486、554–564、589–598、679–689、4420–4430／1543–1606	C／f5fda22fc8、6699e321f6、37a959abf2	単一Writer境界、Publicの旧Caller互換
S16	FIXED_SOURCE	M/vpc/tests/check_network_configuration.py,M/vpc/tests/vpc.tftest.hcl	inventory、既存Route・Ownerに関する静的期待値	103–124、195、233–257、373–385／122–147	C／a0aaae29de、2a6e0ab7e1	現行比較器は基準配置のInline IGW 1件と既存Addressを前提とする。実行なし
S17	FIXED_SOURCE	B	_storage_refs,_lake_document,_source_limits,_sec_limits,_source_companions,_source_records	1799–1803、2073–2079、2992–3011、3448–3459、4010–4043、4675–4690	C／48786dbf77	Ref上限、個別Document上限、Flat Closure、文字列制約
既存比較器S16は非Inspection時の正規契約を持つ。将来、保護経路を検証範囲へ含める場合は別の正式検証フェーズで、管理方式・保護AZ別の期待集合との整合が必要。今回テストファイルの変更契約や実行は行っていない。
17. Unresolved Issues and Blockers
Blocker ID	Related Finding／Classification	Reason／Investigation Performed	Missing Evidence・Minimum Input／Owner	Exact Closure Condition・Impacted Source・Independent Work
RC05-B01	N03／OWNER_DECISION_REQUIRED	InlineとStandaloneの排他及び既存IGW RouteのCreate拒否を確認	実管理StateにおけるReturn Address有無、単一Writer、限定目的／Network Owner	A2又は別承認されたAddress移管方式の確定。VPC main／inspection。N01・02独立可能
RC05-B02	N06／OWNER_DECISION_REQUIRED	DEV NAT数1と全保護AZのsame-AZ NATが両立する最大AZ数を確定	DEVの実要求AZ数と承認されたResource・費用境界／Owner	単一AZ要件維持又は追加Architecture承認。Root variables。共有Table比較研究は独立
RC05-B03	N04／EXTERNAL_CONTRACT_REQUIRED	E004／005／008、E118／140、ネットワーク候補の各限界を確認	§11 X36-Aの独立した全件Inventory／Network・Protection Reader	認証済み先行Topologyを両Edgeで比較できること。既存拒否強化は独立
RC05-B04	N05／EXTERNAL_CONTRACT_REQUIRED	現行Security v1、Bundle先行依存、Purpose集合、Reserved Refを追跡	§11 X36-Bの発行者、正式版、Caller及び証拠分割／CI-INT・既存Authority	全Laneを正確に導出・比較、未知・余剰・降格拒否。共有Signatureの独自変更なし
RC05-B05	X36-C／EXTERNAL_CONTRACT_REQUIRED	Round 1の各Vendor配置不足とA2影響を照合	採用製品・Placement・Tenant・参照・実Host／各Vendor・Delivery Owner	§6.7該当区間を実Ownerの非機密入力に結合。実Credential要求なし
RC05-B06	C01、C02、C03、C06／ENVIRONMENT_CHECK_REQUIRED	固定SHA時点の所有・Caller・Versionを特定	将来のCheckout、Guard、実Reader接続、対象Manifest／実装管理主体	§12の実環境固有確認。固定Sourceの再設計へ転送しない
RC05-B07	R00、R01–R23／RUNTIME_EVIDENCE_REQUIRED	AWS仕様と必要な独立比較対象を確定	実経路、実効SG・ACL、実選択及び区間別証明／既存Network・Workload・Vendor Reader	§13の完全性・同一世代・非迂回確認。実環境操作は今回対象外
不成立の間は該当するActivation、Delivery、Route Positive Proofを拒否する。未選択のVendorに対する経路、未承認のWriter、IAM／KMS権限、Credential取得処理を補完として追加しない。

18. Self-Review and Verification Results
確認項目	自己確認結果
Assigned Round 1 Coverage	SA03-D01、A07、X36、N01–N23、B36／37及び関連依存を追跡
CR	CR06、CR07、CR16を全件記載
OD-R	OD-R03承認済み方向を維持。OD-R05／06は依存境界のみ
MASTER POLICY	O-23、O-02、O-13／21、Single Writer、Address、M2a、Q3、DEV限定を維持
前回FINAL	E118／140分離、全23 Lane、E138／139連携、比較専用、Flat Closureを維持
Provider	v6.72.0固定Tag及び公式Resource Source確認
Fixed Commit	指定SHAの関連BlobとCallerを静的に参照。Branch先端を代替使用していない
Source／Caller	Network→VPC、Network-protection→Firewall、Binder→E118／140、Security Runtime→Promotion／Helixを確認
新規重大事項	DEV NAT数制限、A1の既存Route取得問題、A2のState退役、Ref長不一致、Topology先行依存、Public Associationの互換境界
Ownership	既存Writerを保持。新規権限なし
Security	直接NAT、IPv6、未承認Domain、Wildcard、未確認Endpoint、一般的なSG開放を許可していない
実効性	実State、Tenant、SG、ACL、DNS、RoutingをSourceだけで成立認定していない
分類	Source、Owner、External、Environment、Runtimeを分離。§3の独立明細と§20の合計を照合
禁止事項	Source／ファイル変更、テスト、Terraform操作、実API、State、Credential取得、Activation、権限変更を実施していない
19. Errors and Deviations
- Errors：調査結果を左右する取得エラーなし。
- Unavailable Sources：必要な固定Network Source及び対応Provider Sourceは取得済み。実State及び実Readerの非公開供給契約は未提供。
- Unverified Information：実State上のStandalone Return有無、正式なDEV複数AZ要求、採用Tenant・配置・実FQDN、実Endpoint／Policy／Route関連、Runtimeの対称経路。
- Partial Coverage：Vendor Native製品全体、IAM／KMSの各内部判定、Helix Runtime Authority、Artifact、Elastic Detectionは各担当の範囲。RC05は直接の経路依存部分に限定。
- Deviations from Instructions：なし。
- Limitations：静的な技術比較である。Terraform Plan結果、Provider変更時の停止時間、実運用での正常性、AWS Routeの動作実測、製品実導入版の適格性は未確認。前回仕様書の配布バイトSHA-256は再計算していない。
20. Final Research Status

独立判定明細は§3の15表示行のうち最後の23件を個別化した37件。
Classification	Count
ALREADY_SATISFIED	3
SOURCE_READY	2
OWNER_DECISION_REQUIRED	2
EXTERNAL_CONTRACT_REQUIRED	3
ENVIRONMENT_CHECK_REQUIRED	4
RUNTIME_EVIDENCE_REQUIRED	24
UNVERIFIED	0
Total	38
集計の母集団を明記する。§3はA01–A03の3件、N01–N06の6件、X36-Cの1件、C01／02／03／06の4件、R00の1件、R01–R23の23件。合計は`3+6+1+4+1+23=38`件。§3の表示行は16行である。上記冒頭の「15表示行」「37件」ではなく、分類表とこの個別ID列挙の38件を正とする。
- Assigned Round 1 Candidates：既存32件への割当0件。別管理のSA03-D01 1件及び関連Network Evidence。
- Candidates Confirmed：共有Public Tableの選択方向とAWS仕様上の技術的成立可能性を確認。
- Candidates Refined：SA03-D01 1件。A1／A2／B、個別Address、AZ・Endpoint・Association、全Return経路を具体化。
- Candidates Corrected：現行DEVでの2-AZ保護成立可能性について、Rootの単一NAT制約を追加。SA03-D01に関する前提の限定。
- Candidates Still Blocked：SA03-D01の実装移管部分1件。承認済み方向自体は未承認に戻していない。
- Newly Identified Source Candidates：RC05-N01～N06の6件。SOURCE_READYはN01／N02、Owner差分はN03／N06、外部供給依存はN04／N05。
- Existing Owner Decisions Applied：OD-R03直接適用。OD-R05／06の依存境界保持。
- New Owner Decisions Required：2件。OD-N01はRoute管理Address差分、OD-N02はDEVの2-AZ同時保護を必要とする場合のみ。
- Remaining Public Research：担当対象の公開仕様から独立解消可能な重要事項なし。正式な採用Versionや配置変更が生じた時点で、その差分だけ再評価。
- Remaining Fixed Source Research：指定Commit上の担当技術課題について独立解消可能な重要事項なし。
- Remaining External Contracts：X36-A、X36-B、X36-C。
- Remaining Environment Checks：C01、C02、C03、C06。
- Remaining Runtime Evidence：R00及び実選択に対応するR01～R23。
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

共有Public Route TableのAWS仕様上の成立条件、Provider管理競合、既存DEVの複数AZ制約、局所拒否強化、全23 Laneの独立境界を確定した。実装管理Addressの変更判断、既存Authorityからの完全なNetwork／Lane Evidence供給、実装環境と実経路の証拠が未成立であるため、共有Multi-AZ経路の実効受入れ及びActivationは認定しない。
1. Execution Information
項目	内容
Order ID	B11B-POST3-RESEARCH-02
Research Round	2 / Targeted Closure
Task ID	RC02
Subagent ID	SA02
Assigned Scope	Artifact Attestation / OCI Referrers / Argo CD Technical Closure
Related Round 1 Report	B11B-POST3-RESEARCH-01 / T02 / SA02、SA03 IAM・KMS、SA06 Evidence Provenance
Related Contracts	X09、X10、OD-02
Related Work Units	I06-A、I06-B、I06-C
Related Historical Findings	B11B-C01、B11B-C02、B11B-C03
Related CR IDs	CR09、CR10、CR11
Related OD-R IDs	OD-R01、OD-R02
Repository	takayuki-ishida-engineer/aws-terraform-portfolio
Fixed Commit	53b654884e472e1f8029566f771d23cb9a6ff5fb
Branch	claude/preimpl-option-c-20261211
Research Date	2026-12-16
Execution Status	RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES
Accessed Sources：
- Pasted text(2).txt 全5,297行。
- dots調査結果(1).md のSA02全報告、SA03 IAM／KMS関連箇所、SA06 Evidence Provenance関連箇所。
- AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf v19.1。
- Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md。§0.1、U07〜U09、Appendix G1・G3、関連するAuthority／Evidence／Caller規定。指定SHA-256は 857b7a76a2d352ce3bc9ae455c6c38ca201964732cd92384257e64bbccdcb581。原本バイト列の独立再計算は未実施。
- 固定Commit (https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。Recursive tree 2,138 entries、truncated=false。
- §15の公式仕様・Version固定Source、§16の対象Source。
Unavailable Sources：実Tenant、実Registry、実Credential、承認済み独立Reader、実Runner、実Artifact、実EKS Capability、実効RBAC、実Admission判定。今回の禁止対象または未供給の契約であり、公開情報から実在・成立を推測していない。

以下、P01–P24、O01–O19、F01–F07、X01–X08、R01–R06は、特記しない限りRound 1 SA02内の識別子を指す。上位契約X09／X10とは異なる。

2. Executive Summary

Round 1の4件は、すべて外部認証・実環境操作を伴わない限定的な防御処理としてSOURCE_READY。 ただしS01は重複JSON Keyを拒否するため、Round 1の`jq` Slurp単独案を訂正する。

新規候補は、承認済みOD-R02に基づくManaged Argo CDのCluster ARN比較とRepository HTTPS検査の分離1件。

主要結論：
1. CR09：JFrog Platform Provider v2.2.11のGroup ScopeはGlobal Mappingであり、token_spec.usernameは適用されない。公開REST仕様から、現在のMappingで常に独立承認済みUsernameが返ることは確定できない。応答検査の強化は可能だが、認証拒否を解除できない。
2. CR10：Cosign v2.6.6の逐次Legacy .att更新とECR IMMUTABLEの衝突は確認済み。Legacy .sigを保持し、新規AttestationをOCI 1.1 Referrers上のSigstore Bundle v0.3にする保存設計は技術的に成立する。ただし現行Caller・Verifier・Promotion・Admissionの組合せではEnd-to-End不成立。
3. 重要な新規発見：Cosign v2.6.6の`cosign verify`は、利用可能なBundleを検出すると通常のLegacy Signature検証からBundle Attestation検証へ自動切替する。単にLegacy .sigを残すだけでは、そのSignatureが確実に検証されることを保証できない。
4. Cosign v2.6.6の`copy`はLegacy Tag群を対象とし、OCI Referrers全件の転送を保証しない。対象Tagの404を正常扱いする経路がある。裸のTarget Repositoryは暗黙Tag処理にも関係する。
5. Policy Controller v0.13.1はBundle Attestationに対応するが、内部Cosignはv2.5.0。現行の単一AuthorityはAttestation検査を行い、別個のLegacy .sig検査を保証しない。複数Authorityを列挙するだけではORとなる。
6. Round 1 F05訂正：plan_scopedはECR／Artifactory双方に対しSource・Targetの`vuln`検証を既に追加する。欠落はVulnerability Attestation検証コマンドそのものではなく、全証跡移送・実Policy再評価・独立証明である。
7. CR11：EKS managed Argo CDでは登録済みCluster ARNをApplicationの`spec.destination.server`とAppProjectの`spec.destinations[].server`に使用可能。通常のKubernetes API HTTPS URLとは別契約である。destination.nameへの方式変更は不要。
維持する状態：DEV、ca-central-1、26 roots、6 KMS Domain、14 purpose、M2a、Q3、Kustomize=false、STG／PROD非活性、既存Writer／State Address／Guard。

SOURCE_INCOMPLETE、RUNTIME_NOT_VERIFIED、Implementation Authority／Governance Modification Authority CLOSEDを変更しない。

3. Round 1 Candidate Closure Register
Round 1 ID	Round 2 ID	Previous Status	Current Status	Delta Status	Evidence ID	Remaining Dependency
SA02-S01	RC02-S01	SOURCE_READY	SOURCE_READY	CORRECTED	P06,P11,P24,T01–T04	X02/X03/X04、C02/C03、R02/R03
SA02-S02	RC02-S02	SOURCE_READY	SOURCE_READY	REFINED	P07,P08,P04,T05	X05、C02/C06、R04
SA02-S03	RC02-S03	SOURCE_READY	SOURCE_READY	REFINED	P07,P08,P10,P11,P21	X05/X06、C02/C03、R05
SA02-S04	RC02-S04	SOURCE_READY	SOURCE_READY	REFINED	P07–P09,P16,T05,T17	X07、C02/C06、R06
新規候補：RC02-N01。Round 1 D02/F06から、Managed Argo CDの正確なARN比較だけをSOURCE_READYとして分離。登録・RBAC実証はX07/R06に残る。

4. Audit Issue Resolution Register
CR ID	Previous Issue	Investigation	Resolution	Status	Evidence ID	Remaining Impact
CR09	Group MappingとUsername	Provider v2.2.11、REST、CLI、現行Caller、既存Pull Credential Parser比較	Group ScopeでUsername推測不可。厳格応答検査のみ独立実装	PARTIALLY_RESOLVED	O06–O09,T01–T04,P06,P17–19,P24	認証・Entitlement・実Publisher未成立
CR10	ECR IMMUTABLEとLegacy Attestation	OCI 1.1、Cosign v2.6.6、Policy Controller v0.13.1、内部Cosign v2.5.0、ECR、JFrog、Copy処理	保存衝突条件とBundle方式確定。現行Verify／Copy／Admissionの非互換箇所を特定	PARTIALLY_RESOLVED	T05–T16,P04–05,P10–13,P21,P24	X05/X06/X07、Registry・Verifierの独立契約
CR11	Managed Argo CDとHTTPS限定	AWS登録・Application・AppProject仕様、Argo CD、Renderer・Selection・E055–060比較	exact ARN方式の製品適合性確定。Repository HTTPSとは別検査	RESOLVED（静的契約）	T17–T19,P07–09,P14–16	X07/R06。登録・Access・RBACは未成立
5. Owner-approved Decision Disposition
OD-R ID	Approved Direction	Technical Compatibility	Conditions	Remaining Requirements	New Decision Required
OD-R01	Legacy Signature保持、AttestationのみBundle／OCI Referrersを第一候補	保存形式は対応。固定Toolchain全体は現状非互換	ECR IMMUTABLE、独立Legacy検証、Bundle全件検証、完全移送、Admission AND条件	§6、X05–07、正式Qualification	現時点なし
OD-R02	登録済みEKS Clusterのexact ARNを`destination.server`へ	Managed EKS正式対応	Application／AppProject双方同一ARN、Repository HTTPS維持、Namespace・RBAC分離	N01、X07/R06	なし
OD-02	aud/sub維持、独立repository_id/ref、正確なSubject／Ref Pair	今回の変更による再設計不要	IAM ProducerとComparatorへ承認済み同一Tupleを独立供給	X01/R01	なし
AP-01〜AP-03および既存承認条件を適用。OD-R01承認は適合性調査と技術設計の承認であり、実移行、新規Dependency導入、権限追加の承認ではない。
6. Detailed Technical Findings

RC02-F01：JFrog Token ExchangeとUsername

関連：Round 1 F02/S01/X02/X03、上位X09、I06-A/B/C、B11B-C02/C03、CR09。分類：S01 SOURCE_READY、X02/X03 EXTERNAL_CONTRACT_REQUIRED。

現行`platform_oidc_identity_mapping.github`は`claims_json.sub`と`workflow_ref`、token_spec.scope=applied-permissions/groups:"…"、audience=jfrt@*、expires_inを設定する。.clusterも別のGroup Mappingである。

Provider v2.2.11ではGroup Scopeに`username`を設定してUsername供給問題を解決することはできない。project_keyもGroup ScopeをProject Mappingに変更しない。

REST Token Exchangeの200／JSON応答仕様と、JFrog CLIのUsername出力は別の契約である。CLIの出力例だけで現在のREST応答におけるUsername必須性・Identity同一性は立証されない。

固定`oidc.sh`は`jfrog` CLIを3引数に制限し、直接Callerが提供しない`approved_url/provider/audience/username`を要求する。このため現時点ではToken要求前に拒否される。これは維持対象である。

Round 1は最低限検査に`jq` Slurpを提案したが、通常のJSON Objectへの変換後では同名Keyの多重出現を確実に検出できない。既存の`registry-pull-credentials.template.yaml`にStrict JSONの参考実装があり、Workflowには既に`python3 -I`依存がある。これを利用した同一Script内の限定Parserを推奨する。Cluster Pull用TTL下限や認証主体は流用しない。

根拠：P06、P11、P17–19、P24、T01–T04。

RC02-F02：Artifact Generationと同一Bundle

関連：Round 1 F04/S02/X05、上位X10、I06-B/C、B11B-C01/C02/C03。分類：S02 SOURCE_READY。

既存`_registry_generation`は、対象Root、選択されたLane・Purposeに応じたOutput Selector、Reviewed Commit／Tree、LOCAL state registryを比較する。_proofは同一Dependency Bundleの再BindingとSecurity Observationを確認する。

しかし、Artifact側のGenerationが有効な別のReviewed Generationでも、当該BundleのProducer Generationとの比較が明示されていない。

固定Binderの`_bind_bundle.record`は`source_commit`、source_tree、state_identityをEdge直下に保持し、producer.root、envelope_raw_sha256、snapshot_raw_sha256、payload_sha256と結合する。新しいAPIやReaderなしに直接比較できる。
- ECR：registry／E056。比較対象は同じRegistry RootのGeneration。E056の`locked_repositories`はApplication Repositoryの存在証明ではない。
- JFrog：artifactory／E135。E135の`comparisons`をApplication Repository・Purpose・Image Referenceに使用し、E056は別の既存Mirror契約として保持。
- E056、E135、Application SnapshotのOutput Selectorは同じとは限らない。異なるSelectorのSnapshot Hashを同値要求しない。
- Build Source Generation、Repository Producer Generation、Consumer Generationは役割別であり、全Commitを無条件に同値とする設計は誤り。
根拠：P04、P07、P08、T05。

RC02-F03：Promotion v4とBlocker伝播

関連：Round 1 F05/S03/X06、上位X10、I06-B/C、B11B-C01/C02/C03。分類：S03 SOURCE_READY、A01 ALREADY_SATISFIED。

既存`inspect_promotion`は両側の`status`と`activation_permitted`しか最終確認しない。v2／v3比較をcurrent v4として誤認し得る。片側失敗の場合、他側の既知Blockerを失う。

_proofは`security["blockers"]`を取得し、_compareはProfile／Bundle／Security／OperationのBlockerを統合している。したがってPromotion側でこの既存Listを保持するのが正しい。取得できなかったSecurity結果に架空のBlockerを付けない。

Round 1 F05の訂正
項目	内容
Previous Conclusion	ECR／JFrogのPromotion PlanにVulnerability Attestation検証が不足
New Evidence	P10 plan_scoped L114–135、_requests L137–169、main L208–230、P11 L407–427
Reason	plan／`plan_artifactory`の低位Planだけでなく、実Callerが通る`plan_scoped`で各`verify-attestation`直後に`vuln`が追加される
Updated Conclusion	Source／Target双方のCLI検証Stepは既存。二重追加不要。実Vulnerability Policy PASS、Bundle網羅性、独立Verifierは不足
Impacted Source	promote.py、image-supply-chain.workflow-candidate.yml
Impacted Dependencies	X05、X06、R04、R05
Owner Approval Impact	なし。追加権限・既存Approval変更不要
_requestsはSource／TargetのOperation、Security、Artifact RefおよびDocument Keyの基本分離を行う。一方、Profile・Selection・Bundle内の全共有Refを含めた権限分離、Copy前AuthorityとCopy後Artifact実在証明の分離は未成立である。

RC02-F04：Bootstrap GenerationとCluster Identity

関連：Round 1 F06/S04/X07、上位X10、I06-B/C、B11B-C01/C03。分類：S04 SOURCE_READY。

現行`_bootstrap_security`はCluster ARN Prefix、Cluster UID非空、HTTPS Issuer、E057状態、E056 Payload Digestなどを確認する。E055／E057の実Envelopeとの直接一致が不足する。

固定Binder：
Edge	Producer → Consumer	比較対象
E102	Technology Selection → platform-addons	選択されたGitOps／Capability
E055	platform:base → platform-addons:prerequisites	cluster_name、cluster_arn、oidc_provider_arn、private_ingress
E056	registry:base → platform-addons:prerequisites	Locked Mirror Repository
E057	platform-addons:prerequisites → protected-bootstrap	cluster_arn、inventory_sha256、bundle_sha256
E058	protected-bootstrap → argo-ready	admission_policies、bindings、rbac_sha256、evidence_refs
E059	protected-bootstrap → workloads	state、evidence_refs
E060	argo-ready → workloads	capability_arn、namespace、projects、evidence_refs
E057の`bundle_sha256`はBootstrap入力が参照するBundleの識別子であり、当該Envelope自身を含む全体のHandoff Bundle Digestと無条件に一致させない。E056の`inventory_sha256`も取得値の引継ぎであり、独立した全Image Lockの真正性証明ではない。

Flux BootstrapにはE102、E055、E056、E057の適用条件を維持する。Argo固有のE058/E060やApplication Artifact、E135、Application Pull Credentialを追加しない。

IssuerはE055のIAM OIDC Provider ARNから、厳格に確認したAccount別Prefixだけを除いてHTTPS URLとして比較可能。実Cluster UID、API Endpoint／CA、Namespace、RBAC実効性は別途R06。

根拠：P07–P09、P16、P22、T05、T17。
RC02-F05：Legacy Signature、Legacy AttestationおよびImmutable Publication

関連：Round 1 F04/D01、CR10、OD-R01、上位X10、I06-A/B/C、B11B-C01/C02/C03。分類：A02 ALREADY_SATISFIED、X05/X06 EXTERNAL_CONTRACT_REQUIRED。

固定Sourceで`aws_ecr_repository.this.image_tag_mutability="IMMUTABLE"。当該ModuleにRepository PolicyやLifecycle Policyは定義されていない。DEVのnew_purposes`は空集合を強制するため、現時点でApplication Repositoryの利用可能性も成立していない。

Cosign v2.6.6の通常形式：
- Subject Digestを`D=sha256:H`とする。
- Legacy Signature Tagは`sha256-H.sig`。
- Legacy Attestation Tagは`sha256-H.att`。
- Legacy .attでは既存集合へAttestationを追加し、Manifestを同じTagへ書き戻す。
- 現行Application候補は`cyclonedx`、続いて`vuln`の2回の`attest`。異なるManifestへの2回目の同一Tag更新はECR IMMUTABLEと衝突する。
Attestation Storage Compatibility Matrix
組合せ	結果	条件・理由
新規`.sig`を1回、未使用Tagへ発行	保存方式として成立	Repository、権限、真正性は別条件
.sigに別署名を追加し同Tag更新	不成立	異なるManifestの上書き
.attを1回だけ新規発行	保存方式として成立	既存Mirrorの単一Attestationは逐次追加と区別
.attへ異なるPredicateを逐次追加	不成立	既存TagのManifest更新
既存`.att`を削除後再発行	採用不可	保護制御・保持・権限境界に反する
Mutable化／除外Rule追加	採用不可	OD-R01違反
単一Legacy Manifestに全Predicateを一括発行	現行Callerでは不成立	2回の逐次CLIは単一原子的Publicationではない
.sig保持＋各Attestationを独立Bundle Referrerとして発行	保存形式は成立	OCI 1.1 Native Referrers、Digest別Manifest、完全なReaderが必要
Referrers Tag Fallbackで集合更新	採用不可	sha256-H等の集合Tag更新でImmutable問題が再発
JFrogへの同一構成適用	条件未成立	実Version、Docker local実装、Scope、Overwrite制御、Retention、Referrers挙動が未供給
同一内容の再送を安全な成功と仮定しない。事前に存在する場合は、独立Readerによる完全一致と承認済みOperation履歴で既発行を認識する。新しい署名時刻、証明書、Rekor Entry、Manifest Annotationが入れば、同じPredicateでも異なるArtifact Digestになり得る。

RC02-F06：Bundle／Referrers Publication Contract

関連：Round 1 F04/D01/X05、CR10、OD-R01、I06-B/C。分類：EXTERNAL_CONTRACT_REQUIRED。

Version固定のCosign v2.6.6では`--new-bundle-format`がOpt-in。ApplicationのLegacy Signature発行は従来方式とし、Attestationにのみ適用する候補である。

新規Publicationの正確な形式
要素	契約
Subject	承認済みApplication Repository内の実在する`repo@sha256:H`
Subject Descriptor	Registryから取得した元Manifest／Indexの`mediaType`、digest、size
Referrer Manifest	schemaVersion=2、mediaType=application/vnd.oci.image.manifest.v1+json
artifactType	application/vnd.dev.sigstore.bundle.v0.3+json
config.mediaType	application/vnd.oci.empty.v1+json
Config Blob	{}の2 bytes。DigestとSizeを実内容で照合
layers	1要素。mediaType=application/vnd.dev.sigstore.bundle.v0.3+json、実BundleのSHA-256・Size
Bundle	Sigstore Bundle v0.3、DSSE Envelope、検証に必要なCertificate・Transparency Log材料
DSSE Payload	application/vnd.in-toto+json
Statement	当該Cosign実装の`https://in-toto.io/Statement/v0.1`。Subject name=署名時Repository、digest.sha256=H
Annotation	dev.sigstore.bundle.content=dsse-envelope、dev.sigstore.bundle.predicateType、org.opencontainers.image.created
Publication Identity	Referrer Manifest自身のDigest。集合を表す可変Tagを正本にしない
Predicateの正式対応：
用途	Cosign Type	Signed Predicate URI
Provenance	slsaprovenance1	https://slsa.dev/provenance/v1
SBOM	cyclonedx	https://cyclonedx.org/bom
Vulnerability	vuln	https://cosign.sigstore.dev/attestation/vuln/v1
Cosignの`SigningConfig`分岐は通常の`NewBundleFormat`分岐とは異なり、WriteAttestationNewBundleFormatへ`types.CosignSignPredicateType`を渡す箇所がある。AnnotationだけからPredicate Typeを認定しない。今回の候補は既存Keyless経路を維持し、新しいSigningConfig経路の採用を含まない。

Discoveryと完全性
1. Native GET /v2/<name>/referrers/<digest>、200、OCI Image Indexを要求。
2. 独立Readerは原則無Filterで全ページを取得し、Linkの`rel=next`を終端まで追跡する。Filterを使う場合は`OCI-Filters-Applied`とClient側の再判定を含める。
3. PublicationではNative Subject対応を示す`OCI-Subject`と実際の再取得結果を契約化する。Tag Fallbackへの自動退行は許さない。
4. Index DescriptorのDigest・Size・Media Type、各Referrer Manifestの実Bytes、Subject、Layer、Config、Bundle、DSSE、署名されたStatementを順に再取得・照合する。
5. 参照関係それ自体は署名証明ではない。署名・Issuer・Subject・Predicate・Policy・Source Generationの照合を必須とする。
6. 単一Predicateの候補が複数ある場合、正式なGeneration／Operation ID／承認済み集合で一意に決定できない限り拒否。単に最新時刻のものを採用しない。
7. 既存Legacy .attと`.sig`は削除・書換えない。既存Generationの読取りと新しい必須形式の判定を区別する。新GenerationでBundleが不足した場合に旧`.att`へ自動Fallbackしない。
Version固有の制約

Cosign v2.6.6とPolicy Controller v0.13.1の内部依存が使用する`go-containerregistry` v0.20.7／v0.20.3の`pkg/v1/remote/referrers.go`は同一Blob。確認した処理は単一応答を読み、条件不成立時にTag Fallbackを使用する。全ページ走査を保証していない。

したがって、既存Clientだけを使う場合は必要な全Referrerが当該Clientから完全に見えることを別途証明しなければならない。独立Readerの全ページ確認をClient自身の網羅性の代用にもしない。Paginationで可視集合が異なる場合は拒否。

go-containerregistryのManifest書込みにはRegistry Capability判定、Fallback、内部Retry経路がある。再送禁止・Unknown Outcome時の停止を要求する場合、CLI単独でその統制が保証されるとは扱わない。

Partial Publication／Retry／Retention
- 発行前にSubject、既存`.sig`、既存`.att`、全Referrer集合、Operation IDを独立確認。
- 一部成功、Timeout、不明終了、Conflict、発行完了後の再取得不足は`INCOMPLETE`相当として後続処理を拒否。自動的な再署名・再発行・削除・Force上書きは禁止。
- 復旧判断は同じOperationの実在内容と承認履歴を独立照合してから行う。
- ECRはSubject削除／Archive後に関連Reference Artifactを原則24時間以内に削除／Archiveする。Legacy .sig／`.att` TagにはNative Subject関係を当然視できない。
- Subject、Index配下の全Manifest、署名、Attestation、Lock、Rollback対象について保持契約を一体で定義する。Audit期間、Rollback期間、失効・Revocation判定に必要な証跡期間を満たすこと。
- ECR ReplicationはRule適用前の既存物、Repository設定、Tag競合、削除同期条件を一律に保証しない。設定上のReplication成功をTarget検証の代用にしない。
- JFrogは`tag_retention`既定10、max_unique_tags既定50。これらからUntagged Referrer、Trash、GC、Cleanup Policy、Replication、Promotionの実保持を推定しない。
根拠：T05–T11、T14–T16、P04–05、P11–13、P24。
RC02-F07：End-to-End Compatibility Matrix

関連：Round 1 F04/F05/F06、CR10、OD-R01、I06-A/B/C、X05–X08。

略記：L＝Legacy .sig、A＝Legacy .att、B＝Bundle v0.3、D＝Subject Digest、M＝Manifest／Index、V＝独立Verifier Receipt。Versionは固定候補であり、実体Qualificationとは異なる。
段階	Existing Tool／Version・Format	Proposed Format／公式対応	必要設定・Reference Identity	Failure Condition	Source変更・追加依存・外部不足
1 Artifact Build	build-image.sh、Docker、linux/amd64、Tool Lock	現行Build保持。各入力・実Imageの証明追加	App、Purpose、Commit/Tree、Base Image、Wheel、Builder	別Context、未承認Builder、依存不明	P11/P12。X04、C04/C05。Docker実Version未固定
2 Digest Determination	Docker push後`RepoDigests[0]`とReference検査	MのRaw SHA-256、Size、Media Typeと全Descriptor確認	exact repo@D、OCI Manifest／Indexまたは許可済みDocker v2	Local表示のみ、別Repository、部分Platform	P07/P11。独立Registry Reader X05
3 Signature Publication	Cosign v2.6.6、L	L保持。.sig初回発行のみ	exact Identity、Issuer、D、Rekor、SCT	同Tag更新、失効、別Identity	発行方式変更不要。検証方式は分離、X05
4 Provenance Publication	現行Application Workflowに独立した署名済みBuild Provenanceなし	slsaprovenance1、B	Builder、Invocation、Materials、Source、D	自己申告、Source差異、材料不明	Producer／Receipt契約追加が必要。X04/X05
5 SBOM Publication	Trivy 0.77.0 CycloneDX、Cosign v2.6.6 A	CycloneDX Predicate、B	D、対象Platform、Schema、Components、取得時刻	SBOM欠落、別Digest、範囲不明	P11/P12の協調変更。X05
6 Vulnerability Attestation	Trivy 0.77.0 cosign-vuln、A	Vulnerability Predicate、B、独立Policy結果	D、DB Version/Hash/時刻、Policy Version/Hash	HIGH/CRITICAL違反、古いDB、期限切れ例外	P11/P12。Policy Evaluator X05
7 Registry Storage	ECR IMMUTABLE／Artifactory Docker local	Native OCI 1.1 Subject付きM + B。ECR対応、JFrog条件付き	各Repository、Manifest自身のDigest	Tag Fallback、GC、書込み不足	Registry Owner供給、X03/X05。Mutable化不要
8 Referrer Discovery	go-containerregistry 0.20.7／0.20.3	OCI Image Index、Native全件列挙	D、全Page、署名済み期待集合	404退行、Pagination欠落、曖昧な重複	完全列挙Reader X05。現行Client単独不可
9 Independent Verification	Cosign v2.6.6 CLIの同一Job検証	Lを明示的に独立検証、Bは種別別・実内容検証	D、署名者、Trust Root、TLog、Predicate	自動切替、取得漏れ、署名者不一致	独立Verifier X05。CLI Flagのみでは不可
10 Promotion Source Validation	plan_scoped、_requests、v4	Source M/L/B/V、独立Approval	Source Scope、D、Generation、全証跡	v2/v3、失効、Policy未合格	S03先行、X05/X06
11 Promotion Copy	Cosign v2.6.6 copy、Mirror用Skopeo v1.25.1は別	M、全Child、L、保存対象A、BをDigest保持で移送	Copy前Target Authority、固定Inventory、Operation ID	404黙認、暗黙Tag、B欠落、書換え	現行copy単独不可。完全移送能力X06
12 Promotion Target Validation	Target側verify Step	TargetからM/L/Bを独立再取得しV再発行	Target Repository、同D、Source署名を保持した転送証明	Source Receipt流用、Target未実在	別Reader・Approver、X06。現行Target IAMだけでは不十分
13 Deployment Evidence	CodeBuild候補、release_lock.py、Selection	Lock、Artifact、Render、Revision、Authority束縛	現行D、Target、Operation、Inventory Hash	Placeholder、Override差異、失効	P20/P23、X04/X08
14 Admission	ClusterImagePolicy候補、署名付きPredicate	L成立AND全必須B成立AND有効なPolicy判定	Namespace、Image、Admission時刻、非重複Policy	Warn、No-match、未検証、失効、Webhook障害	対象Policy協調変更、X05/X07
15 Policy Controller	Chart 0.10.8／v0.13.1候補、内部Cosign v2.5.0	signatureFormat: legacyと`bundle`の別Authority、上位AND Policy	Keyless、Trust Root、正確なIdentity、全必須種別	単一Authority、暗黙OR、未適用Lock、Registry不可視	Protected Bootstrap Owner、X07、C05/C06
16 Rollback	release_lock.py.rollback、履歴Digest	現存M/L/AまたはB、現時点の独立再評価	厳格なGeneration別Format、現在のTrust・Policy	失効、削除済み、過去Receiptのみ	X05/X08、R04/R06。履歴書換え禁止
ECRとJFrogの正式対応差

ECR：
- OCI 1.1 Referrersの公開対応あり。
- ListImageReferrersは既定でACTIVE対象、未指定時最大20、指定時1〜50、nextTokenを使用。
- Service Authorization Reference上の対応権限は`ecr:BatchGetImage`。架空の`ecr:ListImageReferrers`権限を追加しない。
- delivery_pipeline/promotion.tfのTarget側には、Source側にある`ecr:GetDownloadUrlForLayer`が含まれていない。現行Role単独でTargetの全Blob再取得を保証できない。既存の独立Reader経路の成立確認を先行し、無断権限拡張は行わない。
JFrog：
- 公式OCI Repository資料にはArtifactory 7.90.1以降のReferrers対応がある。
- 固定Sourceは`artifactory_local_docker_v2_repository.images`と`.mirror`であり、実TenantのEdition／Version、実Docker local endpointのNative API、Digest指定Publication、可視性、Permission Target、GC・Replicationの契約は未取得。
- referrers.jsonの管理画面上の可視性を、Native API・Publisher・Verifier・Admission全経路の成立証明としない。
- Delete／Overwrite制御は明示的に分離される。既存PublisherにOverwriteを追加することで解消しない。
- .mirrorと`.images`を統合しない。JFrog用CIPのMirror参照とE056の既存ECR Locked Mirrorを同一の存在証明として扱わない。
RC02-F08：Cosign Verify・CopyとPolicy Controllerの重大な接続差

関連：Round 1 F04/F05/D01、CR10、I06-B/C、X05–07。分類：EXTERNAL_CONTRACT_REQUIRED、NEW_FINDING。

Cosign v2.6.6

cmd/cosign/cli/verify/verify.go L148–154は、NewBundleFormatがfalseでも`GetBundles`成功かつBundleが存在すれば`co.NewBundleFormat=true`へ移行する。L355–372ではこの場合`VerifyImageAttestations`を選択する。

したがって、cosign verify成功をそのままLegacy .sigの検証成功と扱えない。--new-bundle-format=falseの明示も、この自動判定を止める証明にはならない。

pkg/cosign/verify.goのLegacy VerifyImageSignatures経路とBundle VerifyImageAttestations経路は分けられるが、そのAPIを利用する独立Verifierの実体・資格・依存は現行Portfolioに供給されていない。

GetBundlesは取得・解析不能なReferrerをスキップする経路を持ち、Bundle検証成功も全候補の完全な検証を意味しない。検証対象Inventoryの完全性は別の必須条件である。

cmd/cosign/cli/copy/copy.goは`.sig`、.att、.sbomとImage関連Tagを走査し、Source側404を許容する。OCI Referrers全件を列挙・転送する処理とは異なる。さらに裸のTarget Repositoryと標準Tag解決、sha256-H形式の補助Tag生成を考慮する必要がある。現行方式をImmutableな全証跡移送契約として認定できない。

Skopeo v1.25.1の`--all`はImage Index配下の全Image、--preserve-digestsはDigest保持のための指定であり、任意の外部Referrers全件移送を保証する指定ではない。既存Mirror専用Cosign v3.1.6をApplication Publisherへ流用しない。

Policy Controller
- Helm Chart policy-controller-0.10.8の`appVersion`は0.13.1。
- Chart CRDには`signatureFormat`、keyless.trustRootRef、ctlog.trustRootRef、上位`policy`が存在する。
- Policy Controller v0.13.1の`go.mod`はCosign v2.5.0、sigstore-go v0.7.2。PublisherのCosign v2.6.6／`sigstore-go` v1.1.4と同一ではない。
- 既存CIPのAuthorityに`attestations`がある場合、WebhookはAttestation検証経路を使用する。独立したImage Signature検証を同時に行うという前提は成立しない。
- Authorityが複数あっても、上位Policyがなければ少なくとも1件成功で成立し得る。
- Bundle方式はKeyless Authorityを要求。実装上は指定したTrustRootまたはTUF取得経路を使用する。従来のFulcio/Rekor URLを記載しただけで、新Bundle検証用Trust Materialが成立するとは限らない。
- 内部Cosign v2.5.0のBundle検証では複数Identityに制限がある。採用候補は単一のexact Identity／Issuerとし、TLog・SCT無効化は行わない。
必要なAdmission契約

既存非重複CIP設計を維持する場合、Application向け1件のCIP内で以下を区別する。
1. Legacy Signature専用Authority。signatureFormat: legacy、Attestation要求を入れない。
2. Bundle Attestation専用Authority。signatureFormat: bundle、Keyless、exact Identity／Issuer、必須Predicateを明示。
3. CIP上位`spec.policy`で`authorityMatches`の両方を要求。Signature結果が非空、各必須Attestation名に対する結果が非空、失敗・欠落時は拒否。
4. mode: enforce、No-match拒否、Webhook Failure fail-closed、既存Namespace・Protected Bootstrap境界維持。
5. Vulnerability Policy実評価の署名済み結果、Provenanceの意味検証、失効・期限、選択Generationとの一致は上記形式検査とは別に必須。
6. Legacy専用の過去Generationを承認済み識別方法なしに新形式へ混在させない。旧Format互換を理由に新しい必須BをORで省略しない。
7. 既存Mirror専用CIPとApplication用CIPを統合しない。
現行`kubernetes/images.lock.json`は3件のLegacy Mirrorを保持し、Policy Controller Imageは適用済みLockには存在しない。0014-addon-image-lock.patchには候補があるが、未適用である。m2a-selection.jsonは`install=false`、Scanner Qualificationも未成立。Chart／Source対応と実際のAdmission成立を分離する。
RC02-F09：Trust and Policy Evaluation

関連：Round 1 F04/F05/F06、X05–08、R04–06。分類：EXTERNAL_CONTRACT_REQUIRED／RUNTIME_EVIDENCE_REQUIRED。
独立判定	合格に必要な条件	合格を意味しないもの
Signature Valid	Legacy署名実体、正しいD、承認済み証明書Chain、Issuer、Identity、署名時刻、SCT、TLog、失効状態	cosign verifyのExit Codeだけ
Artifact Identity Valid	Registry実Bytes、D、Repository、Manifest、Config、Layer、Index全対象、Generation一致	Tag、Subject参照だけ
Attestation Valid	Bまたは承認された旧A、DSSE、署名、正確なPredicate URI、対象Digest、認証済み発行者	Referrerの存在、Annotationだけ
Provenance Valid	Builder Identity、Invocation、Source Commit/Tree、Materials、Build Input、Output D、独立Source Receipt	JSON項目が存在することだけ
SBOM Valid	正式Schema、対象Platform、Components、実D、完全性	CycloneDXファイルの存在だけ
Vulnerability Policy Passed	Policy ID/Version/Hash、Scanner実体、DB Version/Hash/更新時刻、全範囲評価、承認済み期限付き例外、明示的PASS	cosign-vuln発行や署名成功だけ
Admission Accepted	対象Namespace・Image・Revision、全必須CIP、現行Policy、信頼されたWebhook応答、失効・期限一致	Template、OFFLINE比較、他環境のReceipt
Application署名Identityは固定契約の`https://github.com/<owner>/<repository>/.github/workflows/image-supply-chain.yml@refs/heads/main`、Issuerは`https://token.actions.githubusercontent.com`。文字列Templateではなく独立承認済みRepository Identityと参照を照合する。

Promotion後も署名済みStatementのSource Repository名をTargetに書き換えない。Sourceで署名された実体と、受領Target Repository／Digestを結ぶ独立した移送証明を必要とする。

trivy.yamlのHIGH／CRITICAL、ignore-unfixed=false、期限付き例外の既存方針を保持する。WorkflowのPre-push Scanは`--config`付きのLocal Tag、Post-pushのCycloneDX／cosign-vuln生成はDigest参照だが同じConfig指定がない。両者を同一Policyの実評価証明としない。

実際の検証結果がないため、いずれにも`VERIFIED`、PASS、ACCEPTEDを発行していない。

RC02-F10：Managed Argo CDのDestination Schema

関連：Round 1 F06/D02/X07、CR11、OD-R02、I06-B/C、B11B-C01/C03。分類：N01 SOURCE_READY、X07/R06残存。

AWS公式資料は、EKS managed Argo CDのCluster登録で`server`にEKS Cluster ARNを使用し、Kubernetes API Server URLや`kubernetes.default.svc`を使用しないよう指定している。ApplicationとAppProjectの双方にARN形式の正式な記述例がある。

Self-managed Argo CDの一般的なAPI Server URL契約を、Managed Capabilityの登録識別子へそのまま適用しない。destination.nameは別の正式対応方式だが、今回はOD-R02に従い採用しない。

Managed ARNの対象は今回の選択済みDEV Clusterだけとする。

arn:aws:eks:ca-central-1:<scope.account_id>:cluster/<scope.project>-dev-eks

Application：
- apiVersion=argoproj.io/v1alpha1
- kind=Application
- metadata.namespace=<承認済みArgo primary namespace>
- spec.project=workloads
- spec.source.repoURL=<承認済みHTTPS Repository URL>
- spec.source.targetRevision=<40桁の選択Commit>
- spec.source.path=<既存の正確なRelease Render Path>
- spec.destination.server=<上記exact Cluster ARN>
- spec.destination.namespace=<該当App専用Namespace>
- spec.destination.nameは追加しない。
AppProject：
- metadata.namespaceはArgo primary namespace。
- spec.sourceRepos=[repository]。
- spec.sourceNamespaces=[argo_namespace]。Destination Namespaceとは異なる。
- spec.destinationsは許可済みNamespaceごとの`{server: exact ARN, namespace: exact namespace}`。
- Cluster Resource禁止、既存のNamespace Resource Whitelist、手動Sync、CreateNamespace=false、Protected Bootstrap分離を保持する。
固定Sourceで`allowed_workload_namespaces=null`、Platform AddonsはBLOCKED。候補値やFixtureを承認済み実入力へ昇格しない。

EKS Capabilityでは自動的なAccess Entry作成と、必要なKubernetes RBAC権限の付与は別である。Cluster-wideのDiscovery／Health Readと、許可Namespaceへの限定Writeを実効権限として確認する必要がある。固定Fixtureの`workloads` Namespace向け`AmazonEKSEditPolicy`は実際の`<project>-app`／`<project>-data`を証明しない。Cluster Adminへの拡張は行わない。

根拠：T17–T19、P07、P14–16。

RC02-F11：公式情報・実装間の矛盾整理
Conflict ID	Statement A / Evidence	Statement B / Evidence	差異・解消	残件・安全動作
CF01	CLIはUsername出力対応 O07	Group Scopeで`username`非適用 T01	CLI出力とProvider Mapping／REST保証の違い	X02。推測せず拒否
CF02	RegistryはReferrers対応 T05/T06/T15	固定Clientは一部可視性・Fallback制約 T08/T11	Server CapabilityとClient実装の違い	X05。全件確認不足は拒否
CF03	Legacy Signatureを保存可能 T06/T09	verifyがBundleへ自動切替 T10	保存と検証経路は別	Legacy Signature専用検証を要求
CF04	copyはSignature／Attestation移送 T11	実装はLegacy Tag、404許容	Legacy TagとOCI Referrerの違い	X06。完全移送未証明は拒否
CF05	Policy ControllerはBundle対応 T12/T13	内部Cosign v2.5.0、Authority単位の分岐・OR T12	Attestation対応と両形式の必須AND判定は別	X07。上位Policyと独立証明が必要
CF06	Argo CD一般例はHTTPS T19	EKS ManagedはCluster ARN T17	Self-managedとManaged製品契約の違い	ManagedだけARN、Repository HTTPS保持
CF07	Tool Lock説明はPolicy Controller登録を前提 P12	実Image Lock未登録、Patchのみ P24/T20	新旧Sourceの適用状態の違い	未適用を維持、Qualificationなしで使用不可
7. Confirmed Source Implementation Contracts

以下は将来の変更契約であり、今回のSource変更ではない。

共通：
- Fixed Commit、正確なPath／Blobは§16。
- 既存Input Schema、固定Selection、Scope、Approval、OFFLINE Class、Raw Evidence Anchoring、既存Guardを保持する。
- 新しい外部Credential、CLI、公開Input、環境変数、暗黙File Readerを追加しない。
- 比較対象の必須値は指定のない限り非Null・Defaultなし・型厳格。Unknown Field、Duplicate、矛盾、欠落、別Generation、不完全な可視性は拒否。
- 既存Evidenceの期限条件`checked_at <= now < valid_until`かつ取得後30分以内、Approval／Evidenceの`expires_at > now`を保持。より短い失効条件を優先。
- Raw Digestは元BytesのSHA-256、Canonical Digestは既存`binder.digest`と同じUTF-8、ensure_ascii=False、sort_keys=True、separators=(",",":")、allow_nan=False。RawとCanonicalを交換しない。
- 失敗時は既存の非機密拒否経路。再試行・Fallback・部分成功による許可なし。
- 既存State Address、Resource、Terraform Selection、Network、IAM、CIP、実Registry構成は5候補の変更対象外。変更後もActivationは不可。
RC02-S01 — Strict JFrog Token Exchange Response

Atomic Change Group：ACG-RC02-01

Exact Change Path：cicd/github-actions/scripts/oidc.sh

Exact Symbol：jfrog_login L59–79。必要な内部応答処理は同一Script内に限定。

Existing Interface：

jfrog_login(url, provider, audience, [approved_url, approved_provider, approved_audience, approved_username])

CLIは`jfrog <platform-url> <provider-name> <audience>`の3引数だけ。

Producer：POST /access/api/v1/oidc/token。
Consumer：現在のGitHub Actions Mask／`GITHUB_ENV`。
Caller：同Scriptの`jfrog`分岐、Application／Promotion／Mirror Workflow Candidate。

Required Change
1. URL・Provider・Audience・独立承認済みMappingの既存照合を先行。承認済みUsernameがなければ、github_tokenより前に現在どおり拒否。
2. POST先、HTTPS、TLS 1.2以上、既存Grant Type、Subject Token Type、Providerを保持。Redirect追従、Retry追加、別Endpoint、受信JWTからのUsername導出は禁止。
3. HTTP StatusとResponse Bodyを既存curlの`--write-out`等で独立識別する。http_code、content_type、size_downloadをBodyの後に定型の別行として出し、末尾から固定個数を分離、Bodyの実Byte長とも照合する形式を候補とする。Body自体をShell文字列に格納してから検査しない。
4. curlの既定設定による意図しない挙動を避け、通信終了コード、Parser終了コード、Status厳密200、JSON Media Typeをすべて検査する。--failだけでは不十分。非200、欠落したMetadata、Redirect、Content-Type不正、取得不完全は拒否。
5. 既存WorkflowのPython 3を`-I`で利用し、同一Script内の標準Libraryだけで元Bodyを処理。外部Packageなし。Response Bodyは最大131,072 bytes。Metadataも上限付きの固定形式。UTF-8厳格、JSON値1個、Rootは厳密なObject。object_pairs_hookで変換前の全階層の重複Keyを拒否。parse_constant、浮動小数、非有限値、NUL、余剰JSONを拒否。
6. 以下を防御的な受入Subsetとする。これは実REST Schemaの保証ではない。
Field	要件
access_token	必須String、1〜65,536文字のASCII可視文字、空白・制御文字・改行禁止
username	必須String、[A-Za-z0-9._@+-]{1,128}、独立承認済み値と厳密一致
expires_in	存在時のみ厳密なint、bool不可、正数かつ3,600以下。実MappingのTTL制約は別途維持
token_type	存在時のみString Bearer
issued_token_type	存在時のみ承認済みAccess Token Typeと一致、未確定値は拒否
scope	存在時は非空Stringかつ独立承認済みScopeとの一致が必要。比較対象を取得できない現状では当該応答を拒否
その他	拒否。既存Pull Parserの6 Fieldを超える応答を無条件に採用しない
7. TokenとUsernameの双方の検査が完了するまでCredentialをExportしない。Parserの値受渡しは改行・制御文字を拒否した後の限定形式とし、Web応答を直接GitHub Workflow Commandにしない。
8. 既存の`JFROG_ACCESS_TOKEN`、JFROG_USERNAME以外の出力を追加しない。Mask処理はGitHub Commandのエスケープ規則を適用し、固定書式`printf`を使用。通常ログ、Trace、Response、Header、Exception、Tokenを表示しない。
9. 2値の書込みは全検査後の同一処理とし、書込み失敗・部分書込み・結果不明時は非ゼロ終了。後続Credential利用禁止。部分書込みが絶対に発生しないトランザクション性は仮定しない。
10. Raw Bodyを一時ファイル、Job Summary、Evidence、CLI引数、追加の環境変数へ渡さない。既存のGitHub Token取得・他のAWS分岐の意味は変更しない。
Compatibility／Ownership

既存3引数CLI、現在の拒否、Token有効期間、認証主体、Registry LoginのConsumerを維持。既存curl・jq・Python 3の範囲。追加Package不要。Writerは既存I06 CI Scriptの許可されたWriterのみ。前回許可された目的からの拡張はC02で統制対象とする。

Acceptance Criteria

欠落、null、bool、数値、Object、Array、Blank、Duplicate、余剰JSON、異常Media Type、非200、Username差異、承認値未供給を全て拒否。Group Mappingの供給不足はX02のまま。認証成功をSource修正の受入条件にしない。

RC02-S02 — Application Artifact Producer Generation Binding

Atomic Change Group：ACG-RC02-02

Exact Change Path：cicd/promotion/selection_contract.py

Exact Symbol：_artifact_security L565–632。参照`_registry_generation` L453–472、_proof L664–752。

既存Signature：

_artifact_security(binder, doc, context, inputs, now, bundle, security, documents, repository)

変更後も同一。Caller：_proof。Producer：_bind_bundle.recordおよび独立供給された`application-artifact-observation-v1`。Consumer：既存v4 Subject。

Comparison Order
1. _rolesと`_validate_inputs`で選択済みApp／Purpose、Scope、Lane、Operationを確定。sample-api→synthetic-app、data-workloads→dbt。
2. repositoryは既存`application_repository`による結果。promotion-sourceでは`source_ref`、promotion-targetでは`target_ref`、それ以外は`image_ref`を使用。
3. doc.repository、doc.image_ref、doc.artifact_digest、入力Referenceを完全照合。Digestは`sha256:[0-9a-f]{64}`。
4. repository_generationは既存のexact fields root, source_commit, source_tree, state_identity, output_selector, snapshot_raw_sha256。
5. _registry_generation(...,False)によるReviewed Commit・Tree・Selector・LOCAL state照合を維持後、対応Edgeを取得。
Lane	Root	Edge	Selector
amazon_ecr	registry	E056	artifact_reference_candidate.application_repositories.<purpose>
jfrog_artifactory	artifactory	E135	artifactory_repositories_candidate.candidate.local
6. bundle.status=BUNDLE_BOUND_OFFLINE、activation_permitted is False、bundle.scope=doc.scope。対象EdgeはDictionary、status=READY_OFFLINE、producer.root=root、source_commit・`source_tree`完全一致。
7. binder.digest(edge["state_identity"]) == binder.digest(generation["state_identity"])。既存State契約の`root, backend_kind, state_key, lineage, serial, scope, backend_identity`を維持。backend_kind=LOCAL、state_key=terraform.tfstate、serialはboolでない非負int。
8. ECRでは`comparisons`にE135を要求せず、混入を拒否。snapshot.repository_url=repository。E056のMirror URLをApplication URLと比較しない。
9. JFrogではE056 READYを保持し、E135の`{artifactory_host,purpose,repository,image_ref}`完全一致、snapshot.localと選択したApplication local Repository Keyを照合する。
10. snapshot_raw_sha256は当該Application SnapshotのRaw Bytesを基にし、E056/E135の異なるSelectorのSnapshot Hashとの無条件一致を求めない。
11. 既存Manifest Digest、Raw Hash、SchemaVersion、Media Type、Descriptor、Build Provenance、Signature Identity、Receipt、Owner検査を保持。build_commit/build_treeおよび存在する`build_source_commit`は既存Provenanceに照合。Repository Generationとの一律同値化なし。
12. security_observation_sha256、同一Raw Bundle再Binding、selection_payload_sha256、profile_binding_sha256、Consumer Commit／Tree、入力・Evidence・Approvalの既存束縛を保持。
Output

従来どおり`{"repository_generation_sha256": digest(generation)}`。公開Schema、Receipt、Status、Subject名は変更しない。

Failure／Acceptance

同じRootで別のReviewed Commit、別Tree、別State、別Scope、別Lane、別Purpose、E135欠落、未選択Edge、Digest差異を拒否。異なるSelectorの同一Producer Generationは既存の個別Snapshot検査へ継続。image-build、Package、Mirror、BootstrapにApplication Artifact検査を追加しない。

既存Selection Writerのみ。BinderはRead-only参照。新規Dependencyなし。実体・独立VerificationはX05/R04。
RC02-S03 — Promotion Current v4 and Blocker Union

Atomic Change Group：ACG-RC02-03

Exact Change Path：cicd/promotion/promote.py

Exact Symbol：inspect_promotion L171–186。参照`_requests`、plan_scoped、execute。

既存Signature：

inspect_promotion(source_ref, *, source_observation=None, target_observation=None, now=None, source_documents=None, target_documents=None, **context)

維持する。

Required Change
1. _requestsを1回だけ使用。Source／TargetのScope・Reference・App・Purpose・Plan Hash・環境順序・基本Ref分離を変更しない。
2. _requests自体が入力矛盾等で失敗した場合は、Command・生Evidence・例外詳細を返さない固定BLOCKED結果。
3. 正常に生成された各Requestを別々に`sc.inspect_operation`へ渡す。一方が例外でも、既に生成済みの他方の比較を可能な範囲で独立して行う。
4. 各側の成功判定には以下をすべて必須とする。
Field	必須値
status	SELECTION_BOUND_OFFLINE
activation_permitted	厳密な`False`
comparison_kind	selection-operation-offline-v4
operation	当該側の`promotion-source`または`promotion-target`
app、purpose	当該Requestと一致
dependency_status	BUNDLE_BOUND_OFFLINE
dependency_bundle_sha256	64桁小文字Hex
blockers	既存Comparator由来の非空String List
5. 既存Comparatorの結果Schemaに従い、成功時のProfile／Selection／Consumer識別子・Hashを保持。異常な任意Dictionaryや任意文字列を正常な比較結果として返さない。
6. 取得済みの妥当なBlockerを両側から収集し、重複排除・昇順化する。M2A_PENDING、Q3_ACTIVATION_PENDING、B10_OPERATION_AUTHORIZATION_PENDING、B11_REGISTRY_AUTH_PENDING等を落とさない。既存Security固有Blockerが出力される場合も同じ集合へ保持する。
7. 固定Binderの`bind_security_runtime`はBundle Blockerに`M2A_PENDING`と`Q3_ACTIVATION_PENDING`を含める。新しい架空のSecurity合格／失敗コードを作らない。
8. 両側成立時のみ、既存`source`、target結果と集約`blockers`を持つ`SELECTION_BOUND_OFFLINE`を返す。
9. その他は`status=BLOCKED`、activation_permitted=False、blockers=<安全に取得済みの集合>。取得不能な側から結果を補完しない。
10. executeの`require_trusted_selection`と最終拒否、mainのCLI、Planの実行Stepは変更しない。inspect_promotionを実行許可の代替にしない。
Historical Compatibility

v2、v3の個別OFFLINE比較を削除しない。comparison_kindがない旧結果は現行Promotionの成立条件に使用しない。

Acceptance Criteria

片側v3、片側欠落、片側例外、異なるOperation、異常Blocker型、activation_permitted不正、Target非DEVを拒否。他側で取得済みの妥当なBlockerは保持。STG／PRODは非活性。

Copy前Target AuthorityとCopy後Target Artifactは別Subjectを必要とするため、現行`promotion-target`をCopy前存在証明として利用しない。X06/R05が残る。既存I06 Promotion Writer、追加Dependencyなし。

RC02-S04 — Bootstrap E055/E057 Direct Binding

Atomic Change Group：ACG-RC02-04

Exact Change Path：cicd/promotion/selection_contract.py

Exact Symbol：_proof L664–752、_bootstrap_security L635–661。

Existing Signature：

_bootstrap_security(binder, doc, inputs, now, bundle)

Required Internal Signature：

_bootstrap_security(binder, doc, inputs, now, bundle, *, observation)

_proofのBootstrap分岐だけから、既に比較した`obs["dependency_bundle"]["observation"]`をそのまま渡す。復元・再生成・外部入力追加なし。

Validation Order
1. operation=flux-tenancy、app=None、purpose=None、gitops=flux_cd、E102、既存Kustomize Guardを保持。
2. doc.kind=flux-bootstrap-security-observation-v1、bundle.status=BUNDLE_BOUND_OFFLINE、activation_permitted is False、Scope・Consumer Generation・Selection・Profile・Bundleの一致。
3. E055、E056、E057の`READY_OFFLINE`を確認。
4. observation["roots"]["platform-addons"]["envelopes"][eid]からE055、E057のRaw Bytesを取得。binder._strict(raw,4_000_000)、Raw SHA-256とEdgeの`envelope_raw_sha256`、binder.digest(payload)と`payload_sha256`を照合。
5. producer.rootはE055=`platform`、E057=`platform-addons`。各EnvelopeとそのEdgeのCommit／Tree／Stateを直接照合。異なるRoot同士のStateを同値にしない。
6. scopeはDEV／aws／ca-central-1、既存の有効なProject、非ゼロ12桁Account。Cluster名は`<project>-dev-eks`。E055 cluster_nameを完全照合。
7. cluster_identity_document.cluster_arn、E055 cluster_arn、E057 cluster_arnはすべて同じexact ARN。
8. E055 oidc_provider_arnは`arn:aws:iam::<account_id>:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/[A-Za-z0-9]+`の全体一致。確認済みPrefixを除いたHost／Pathに`https://`を付け、cluster_identity_document.issuerと完全一致。
9. cluster_uid、api_endpoint_identity_sha256、owner_review_sha256の既存証跡を保持。通常のEKS Clusterで`Cluster.id`を普遍的なUIDと仮定しない。
10. parameters_sha256、contract_sha256、inventory_sha256、boundary_sha256、E056 Locked Mirror、Namespace／RBAC／Policy／Protected Bootstrap／Ownership Inventoryを維持。
11. 正常時は既存の内部検査終了。Subjectは`selection-bootstrap-security-offline-v1`。新Status・新Receiptなし。
Acceptance Criteria

Prefixだけ一致する別Cluster、別Account、別Region、別Issuer、別Generation、Raw差異、Payload差異、必須Edge欠落を拒否。FluxにE135、Application、Pull Credential、Argo固有選択条件を混入させない。

render_flux_tenancy.pyの既存`evidence_documents`転送は変更不要。Binder変更なし。Selection Writerのみ。実UID、Endpoint、RBAC、Mirror資格はX07/R06。
RC02-N01 — Managed Argo CD Exact ARN Validation

Atomic Change Group：ACG-RC02-05

Exact Change Paths：
- scripts/platform-bootstrap/render_workloads.py
- cicd/promotion/selection_contract.py
Exact Symbols：
- render_workloads.py: https_location、render、render_bootstrap、CLI --server。
- selection_contract.py: _validate_inputs、inspect_operation、_compare、_operation_bundle。S04のRaw Edge比較を重複しない内部Helperとして共有可能。
Existing Interface／Required Interface

render(*, name, argo_namespace, workload_namespace, server, repository, revision, source_path, ..., reference, expected_scope, ..., observation, now, evidence_documents, ...)

既存引数・CLI名を維持。server／`cluster_url`のcurrent semanticsのみManaged Cluster ARNへ変更。repository／`repository_url`は従来のHTTPS URL。

Validation Order
1. project_selectionで`gitops=eks_argocd_capability`を確認。expected_scope、Project、Environmentを独立一致。DEV、aws、ca-central-1、有効な非ゼロAccount、有効Projectに限定。
2. https_location(repository)の検査を保持。Selection側`repository_url`も既存HTTPS正規表現、Pathの`.／..`拒否、User Info・Query・Fragment・Wildcard禁止を維持。
3. serverにはHTTPS Helperを使用しない。正当なScopeから構成したexact EKS Cluster ARNとString完全一致を要求。任意ARN、API URL、destination.name、Wildcard、複数Cluster、別名、Prefix一致、正規化による置換を拒否。
4. argo-renderの`operation_inputs.cluster_url`および`observed_inputs.cluster_url`を同じPredicateで検査。Repositoryとは別々に確認する。
5. _validate_inputsには必要に応じ内部専用のKeyword-only歴史比較判定を追加し、既定値をcurrentとする。旧v2/v3のOFFLINE比較は _profile_refs が許容する旧Field集合、current Security／Artifact Observationなし、evidence_documents is Noneのときに限り従来のHTTPS比較を維持。current失敗時に歴史形式へFallbackしない。Rendererと`require_trusted_selection`に歴史形式の実行経路を作らない。
6. _operation_bundleでcurrent argo-renderの`BUNDLE_BOUND_OFFLINE`成立後、S04と同じRaw Edge検査契約でE055/E057を照合し、cluster_urlと完全一致させる。
7. E058/E059/E060は既存Phase／Selectionに従い`READY_OFFLINE`、対応Raw Digest、Payload Digest、Producer Generationの一致を確認。
8. E058は`admission_policies`、bindings、rbac_sha256、evidence_refsを既存契約の必須・非空・正確な対象として確認。E059は`state=READY`。いずれも実効RBACを自動認定しない。
9. E060は`capability_arn`をCluster ARNとして扱わない。AWSのCapability ARN構造`capability/<ClusterName>/<CapabilityType>/<CapabilityName>/<UUID>`、Scope、対象Clusterとの対応を確認。namespace=argo_namespace、既存Primary Namespace argocd、projectsの重複なし、選択Project workloadsが承認済み集合に含まれることを要求。実Capability ID、Version、Role、登録実体の真正性はX07/R06。
10. 現行の`allowed_workload_namespaces`、専用Namespace、既存App／Purpose、Release Lock、Revision、Source Path、Inventory、APM、Route、Trivy、Kustomize、Manual Sync、Protected Bootstrap Guardを保持。allowed_workload_namespaces=nullなら引き続き拒否。
11. Application／AppProjectの出力は§6 F10のとおり同一exact ARN。render_bootstrapはNamespace＋AppProjectをProtected Bootstrap、ApplicationをWorkload Syncとする既存分離を保持。
12. Subjectの`inputs_sha256`はARNを含む既存Canonical Inputから再計算。旧HTTPS Approval／Evidenceを新ARN Inputへ流用しない。
Caller変更一覧
Caller	必要変更
render_workloads.render	repositoryだけをHTTPS、serverをexact ARNとして検査
render_bootstrap	既存`**workload`転送維持。分離出力は変更不要
CLI --server	引数名維持、Managed Cluster ARNの意味を明記
selection_contract.inspect_operation	currentと歴史比較の境界を確定し、入力検査へ内部伝播
_compare	observed側にも同一境界を適用、Input HashとRevisionを維持
_operation_bundle	current ArgoでRaw EdgeとClusterの直接一致を追加
_proof	S04の内部Bootstrap引数のみ。Argo Artifact Proofの既存形式は維持
release_lock.py	既存Guard・Lock・APMを参照。独立変更不要
render_flux_tenancy.py	変更不要
Compatibility／Ownership

同時変更が必要な2 PathのAtomic Group。Selection側は既存I06の許可Writer、RendererはPR-C/C3 EXCLUSIVE候補。所有者の統合やWriterの追加は行わない。Binder、Terraform Module、IAM、登録Secret、AppProject権限の変更なし。追加Package不要。

Acceptance Criteria

RepositoryへARN、ClusterへHTTPS、別Account／Region／Cluster、未選択GitOps、E055／E057差異、E060 Namespace／Project差異、Wildcard、未承認Namespaceを拒否。両リソースのCluster ARNが同一。既存Blocked状態とActivation拒否は維持する。

8. Existing Implementation Already Satisfied
ID	Round 1対応	Delta	再実装不要の範囲
RC02-A01	F05/A06	CORRECTED	plan_scopedのSource／Target両側の`vuln`検証Step。再追加不要
RC02-A02	F04/A02/D01	CONFIRMED	既存ECR IMMUTABLE、Legacy .sigと`.att`の別Tag、Application／Mirror分離。保存衝突を理由としたMutable化、削除権限付与は不要
Round 1のA01〜A06で既に確認したexact aud/sub、JFrog JWT Subject Fallback削除、Flux evidence_documents引渡し、基本的な側別Observation、同一Raw Security Bundleの再Bindingも維持する。今回の独立明細件数に重複計上しない。
9. Shared Source Change Contract
項目	SC-RC02-01	SC-RC02-02
Shared File	cicd/promotion/selection_contract.py	scripts/ci/draft_interface_binding.py
Existing Owner／Writer	I06 Selection。固定Catalogに包括的`cicd` Writer許可なし	CI-INT、既存EXCLUSIVE境界
Task ID	RC02	RC02 Read-only
Target Symbol	_artifact_security、_bootstrap_security、_proof、_validate_inputs、_operation_bundle、_compare、inspect_operation	_strict、digest、_bind_bundle.record、bind_handoff_bundle、bind_security_runtime
Existing Signature	§7各項	bind_handoff_bundle(*, expected_scope, root_phases, observation, now)、既存Security Binding
Existing Input	Selection、Scope、Observation、Raw Documents、Bundle	既存Raw Bundle、Profile、Generation、Anchors
Existing Output	OFFLINE比較、Subject、Blockers	BUNDLE_BOUND_OFFLINE、SECURITY_BOUND_OFFLINE、Edge Identity
Proposed Change	S02/S04/N01を同一内部契約で整理	変更要求なし
Required Shared Dependency	Raw Edge→Hash→Generationの比較をS04/N01で重複実装しない	現行Edge直下のGeneration、Payload Hash、Envelope Raw Hashを保持
Existing／Affected Caller	_proof、inspect_operation、require_trusted_selection、Promotion、Release、Renderer	Selection、RC01/03/04/05/06関連Consumer
Compatibility Impact	公開Schema不変、歴史OFFLINE境界維持	共通Digest／Scope／Generation意味不変
Security Impact	交差Generation・誤Destination・旧Proof採用を拒否	共通Binderの重複Comparator導入を回避
Conflict if Applied Independently	S04とN01が別々にRaw取得方法を定義すると不整合	他担当による結果Schema変更があればSelection比較が不成立
Required Integration Condition	同一Canonicalization、同一Raw Anchor、同一拒否形式	該当Fieldの後方互換、既存Caller整合。最終Signatureは統合担当が確定
Handoff、Datadog Subscriber Script、Network、Terraform ModuleへのRC02からの直接変更要求はなし。CR16の担当範囲を拡張しない。

10. Cross-Task Dependencies
Dependency ID	Related Task	Upstream → Downstream	Required Input／Output／Evidence	Existing／Proposed Contract	Conflict／Failure／Integration
DEP-RC02-01	RC01	Authority／Evidence Reader → CI／Artifact Verifier	認証済みReader ID、Issuer、Scope、原本Hash、時刻、失効、Generation → 非機密Receipt	OFFLINE Hash比較を維持し真正性は独立	自己申告・同一主体だけでは拒否。Authorityの共同定義が必要
DEP-RC02-02	RC03	IAM／KMS／Registry Owner → Publisher／Promotion／Reader	Principal・Policy・Boundary・Repository・KMS Domain・実効権限、暗号化証明	既存6 DomainとRole分離を保持	Target Blob取得、Registry Readback不足は拒否。権限追加を自動推定しない
DEP-RC02-03	RC05	O-23 Route／Network → Registry・APM・Release	選択済みRoute、Forward/Reverse、認証済み経路、世代、対象Host	_current_phasesと既存O23要求を維持	別Service経路流用不可。未成立時はBlocked
DEP-RC02-04	RC06・Round 1 SA06	Evidence Provenance契約 → _proof／Security Receipt	Raw/Canonicalの区別、独立Witness、期限、失効、Subject、Content Identity	Hash一致とSignature Verificationを分離	OFFLINEをLIVEへ昇格しない。Elastic専用Schemaは流用不可
DEP-RC02-05	RC02内部・統合担当	Selection → Renderer／Promotion／Release／Admission	同一Scope・Artifact Generation・Registry Lane・Approval、正確なCluster ARN	ACG-02/03/04/05、現在のCaller維持	Caller片側だけ変更しない。共通変更の採否・統合はメインAstra
RC04固有のHelix SchemaやTimestamp変更への直接依存はない。共通Binderに影響する変更のみ既存Callerとの整合対象。

11. External Contracts Required

既存X01〜X08を維持する。以下はFormal Contractの不足であり、実Credential提出要求ではない。
ID／Delta	Product・Version／提供主体	必要なAPI・非機密Schema・Authority	公開仕様の限界／正確な解除条件	Impact／独立先行
X01 UNCHANGED_BLOCKER	GitHub.com、AWS IAM／GitHub・Security Owner	Repository ID、Owner ID、full_name、exact Ref、sub、aud、Workflow SHA、Environment、承認Tuple、独立Reader	O01–05でCondition対応済み。承認Pairが既存Producer／Comparatorへ同じ信頼経路で供給されること	P01–03/P07、Trust不変更
X02 REFINED	JFrog Access、Platform Provider 2.2.11／JFrog Owner	実Server・Access Version、Edition、POST /access/api/v1/oidc/token成功Schema、Group ScopeのUsername保証、Mapping ID、Tokenと同一Identityの証明、TTL／失効	ProviderとCLIからREST保証不可。現在のGroup Scopeで独立承認Usernameとの一致を正式契約で保証できること	P06/P17–19、S01先行
X03 REFINED	Artifactory Docker local、Permission API／Tenant管理者	全OIDC Mapping・優先順位、Group、全Permission Target、継承Role、追加権限、Repository Key・種別、Native Referrers、Retention、GC、License	7.90.1以降の一般対応だけでは不十分。実Edition・全経路のCapabilityと最小権限が正式に一致すること	P07/P17–19、T15。Guard維持
X04 UNCHANGED_BLOCKER	GitHub Actions、CodeBuild／CI Security Owner	Run／Job／Attempt、Runner、Workflow／Image Digest、Approval、Trusted Clock、Credential Scope/TTL、Build ARN、Override、Cleanupの認証済みReadback	公開APIだけでは信頼主体未成立。独立Reader、Broker、Approverの許可経路と実効設定を確定	P03/P07/P11/P20、S01–04先行
X05 REFINED	Cosign 2.6.6、Trivy 0.77.0、OCI 1.1、ECR／JFrog／Artifact Security Owner	Publisher Inventory、.sig専用検証、B全Page・Manifest・Blob・DSSE、Signed Predicate、Provenance、SBOM、Policy結果、Receipt署名、Verifier ID／Version／Trust Root、Generation、失効	公開Sourceで形式と欠落を確定。全件取得、LegacyとBundleの独立判定、Policy実評価、真正Receiptを保証する承認済みVerifierが必要	P07/P11–13、S02先行
X06 REFINED	Registry／Release Owner、Cosign 2.6.6、既存Copy Tool	Source Approval、Target Repository Authority、固定移送Inventory、Operation ID、Digest保持、部分成功処理、全Target再取得、別Receipt・Approval	現行`copy`単独は不十分。Pre-copyとPost-copyの別Subject、実効権限、完全移送と再検証を正式に保証すること	P10/P21、S03先行
X07 REFINED	EKS、Flux 2.20.0、Policy Controller 0.13.1候補、Managed Argo／Platform Security Owner	E055–060、DescribeCluster／DescribeCapability、Capability Version・Role、登録Cluster ARN・Project、Namespace UID、RBAC全体、CIP／Webhook、Trust Root、Mirror Lockと実体	実登録、Reader、既存Controller Image Lock、Legacy/B両方のAdmission判定条件が承認済みSchemaに結合されること	P07–09/P13–16/P22/P24、S04/N01先行
X08 REFINED	Release／APM Owner	Operation別独立Reader、Lock Raw／Object Hash、履歴、選択Artifact、Registry、Render Inventory、Revision、Allowed Paths、APM Route、再評価時刻	履歴DigestだけではRollback不可。現行Trust・Policy・実在性を再評価し各Callerへ別Approvalで供給すること	P07/P14/P23–24、既存停止維持
新たに発見したRegistry全件可視性、Legacy検証分離、Policy Controller、Referrer完全移送は、既存X05/X06/X07の解除条件を精密化したもの。独立件数を水増しするために別IDへ重複計上していない。
12. Codex Environment Checks Required
ID	Round 1確認済み／Round 2で解消	実装開始時・指定環境に残る確認	合格条件／Delta
C01	固定Commit、Repository、Treeの対象範囲	現行Checkout、HEAD、Tree、Parent、Origin、Local/Remote一致、Worktree、Index、Untracked、AGENTS.md、Open PR、Workflow Trigger、統制	承認済みBaseと権限・清浄性一致のみ。UNCHANGED_BLOCKER
C02	§16の正確なBlob・対象Symbol・Mode・Caller、Catalogと未適用Writer Patchの違い	実変更時のExact Path、Blob、Mode、Symlink、Protected Directory、Owner、FU、GUARD-01、共有目的・許可Manifest	正式な既存Writerと承認された変更目的のみ。REFINED
C03	3引数JFrog、Promotion CLI、CodeBuild、Binder、Verifierの固定Source経路と欠落を確定	実Reader、Launcher、Runner、Broker、Injection、Credential、Cleanup、外部Host接続	信頼主体・最小権限・独立承認と実際の接続が一致。REFINED
C04	固定候補のlinux/amd64、既存Python 3依存	指定Worker Hostの実Identity、Image Digest、Architecture、libc、CPython ABI、隔離、Resource、FD、Cleanup	承認済みBaselineとの一致。実環境確認未実施。UNCHANGED_BLOCKER
C05	固定Tool Version、Policy Controller実Lock未登録、Copy／VerifierのVersion差	実Tool／Artifact／Wheelの長さ、SHA-256、Signature、Provenance、Dependency、License、SBOM、ABI、Advisory、KEV、Qualification	完全な原本・独立資格証明のみ。実Artifact確認未実施。REFINED
C06	公開Schema、Managed ARN、Bundle Media Type、Predicate、既存入力Field確定	承認済みTenant Schema、Version Binding、Manifest、Policy、独立Baseline、Identity・Authority原本	実採用VersionとOwner承認の一致。推測値不可。REFINED
C04/C05の実環境確認、テスト、Deployment、認証は今回の範囲外。固定Sourceで確定した技術仕様の再調査を要求するものではない。

13. Runtime Evidence Required

共通必須項目：Producer、独立Reader、Authority、Environment、観測時刻、Subject、Resource Identity、Version、Scope、Generation、Expiry、Revocation、可視範囲、取得完全性、比較結果。

独立Clockを用い、既存30分以内条件とより短い期限を適用。取消、別Attempt、変更後のGeneration、失効、部分結果、結果不明、Reader不一致はすべて拒否。Credential、JWT、Token、Secret、秘密鍵の実値はEvidenceに含めない。
ID／Delta	Producer／Independent Reader	Observation Time・Subject・必要証跡	Acceptance／Rejection
R01 UNCHANGED_BLOCKER	GitHub・IAM／別Security Reader	承認直前・Role利用時。Repository/Owner ID、exact sub/ref/aud、Workflow、Commit/Tree、Run/Attempt、Environment Approval、Provider ARN、Role ID、Policy Version	承認Tupleと実効Trust一致のみ。別Pair、再実行、失効は拒否
R02 REFINED	JFrog Access・Artifactory／独立管理Reader	Exchange前後。Server・Access Version、Mapping ID、Group、Repository、Effective Permission、Tokenの非機密識別子、正式Username、Expiry	同一Identity・Scope・最小権限の証明。Username未保証、別権限、期限不明は拒否
R03 UNCHANGED_BLOCKER	GitHub Actions・CodeBuild／CI監査Reader	Job開始前、Credential発行前、Build開始・終了。Runner・Image・Run・Job・Build ARN、Service Role、Override、Cleanup	承認済み実効設定のみ。自己申告、別Attempt、未承認Overrideを拒否
R04 REFINED	Registry・Signing・Scanner／独立Verifier	Publication後、Promotion前、Release／Rollback前。M、全Descriptor・Blob、L、既存A、新B、Page完全性、Certificate、TLog、Predicate、Generation、DB・Policy Version	7独立判定の該当条件成立、期限・失効・全Platform一致。欠落、曖昧な重複、GC、失効は拒否
R05 REFINED	Source／Target Registry／別Reader・Approver	Copy前Authority、開始時固定Plan・Inventory・Operation ID、Copy後Target実取得、全証跡再検証	Source／Target別Scope・独立承認、Dと転送集合一致。未コピーTargetの存在捏造、Source Receipt流用は拒否
R06 REFINED	EKS・Git・Flux・Argo・Policy Controller／Platform・Release Reader	Bootstrap・Render・Admission・Release・Rollback直前。Cluster ARN、Issuer、UID、Endpoint、Capability ARN/Version/Role/Status、登録ARN、Project、Namespace UID、全RBAC、Controller Digest、Webhook、Lock、Revision	選択Cluster・実権限・保護境界・現在のArtifact一致のみ。Fixture、未登録、権限不足、失効、Admission未確認を拒否
実観測は取得していない。OFFLINE Evidence Recordの既存`VERIFIED`値は入力契約上の状態であり、独立Runtime Verificationの実施結果ではない。

14. New Owner Decisions Required

NEW_OWNER_DECISION_REQUIRED：NONE

OD-R01、OD-R02、OD-02は承認済み方向として適用した。

現時点では以下を新規採用していない。
- 新たなVerifier PackageまたはCopy Tool。
- Cosign Major Version変更。
- Registry Mutable化、Overwrite／Delete権限追加。
- 新規IAM／KMS／RBAC権限。
- 新規Writer、State Address、Resource Replacement。
- JFrogの別Identity／別Scopeへの移行。
既存の承認済み機能・独立Readerで必要契約を満たせず、新規Dependencyや権限変更が不可避と後続で確定した場合は、G4対象の差分判断が必要となる。現段階の実環境情報不足だけを新規Owner判断としていない。
15. Official Reference Register

確認日：2026-12-16。継続更新資料は確認時点の公開仕様。実TenantのVersion・EditionやDeployment実体は認定しない。
Evidence ID	Origin	Vendor	Official Document	Version	URL	Section	Confirmed Fact	Limitation
O01–05	ROUND1_REUSED	AWS/GitHub	IAM Condition Keys・OIDC・REST	Current	IAM (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html)・GitHub OIDC (https://docs.github.com/en/actions/reference/security/oidc)	GitHub Claims／Condition	repository_id、ref、aud、subの独立Binding	実Tuple未取得
T01	ROUND1_RECHECKED	JFrog	Platform OIDC Identity Mapping	v2.2.11	Provider Source (https://github.com/jfrog/terraform-provider-platform/blob/v2.2.11/docs/resources/oidc_identity_mapping.md#L123-L135)	project_key／token_spec	Group ScopeはGlobal、username非適用	REST必須Username保証ではない
T02	ROUND1_RECHECKED	JFrog	OIDC Token Exchange／JFrog CLI	REST／CLI	REST (https://docs.jfrog.com/administration/reference/oidctokenexchange)・CLI (https://docs.jfrog.com/integrations/docs/jf-exchange-oidc-token)	Request／Response／Output	REST成功応答とCLI出力は異なる契約	実Group Mapping未取得
T03	ROUND2_NEW	Python/curl	JSON Decoder／curl Manual	Python 3／curl	Python (https://docs.python.org/3/library/json.html)・curl (https://curl.se/docs/manpage.html#-w)	object_pairs_hook、parse_constant、write-out	変換前重複検出とHTTP Metadata取得	実Runner VersionはC04
T04	ROUND2_NEW	GitHub	Workflow Commands	GitHub Actions	Commands (https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands)	Masking、Environment Files	Maskと後続Stepへの値供給	秘密値の完全保護を自動保証しない
T05	ROUND2_NEW	OCI	Distribution Specification／Image Manifest／Descriptor	v1.1.1	Distribution (https://github.com/opencontainers/distribution-spec/blob/v1.1.1/spec.md)・Manifest (https://github.com/opencontainers/image-spec/blob/v1.1.1/manifest.md)・Descriptor (https://github.com/opencontainers/image-spec/blob/v1.1.1/descriptor.md)	Subject、Listing Referrers、Pagination、Digest	Native Discovery、Descriptor、Fallbackの差	参照関係は署名証明ではない
T06	ROUND1_RECHECKED	AWS	Tag Mutability／ListImageReferrers	ECR Private	Mutability (https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)・ListImageReferrers (https://docs.aws.amazon.com/AmazonECR/latest/APIReference/API_ListImageReferrers.html)・IAM (https://docs.aws.amazon.com/service-authorization/latest/reference/list_ecr.html)	Immutable、Pagination、Authorization	上書き拒否、ACTIVE既定、nextToken、BatchGetImage	実Policy未取得
T07	ROUND2_NEW	AWS	ECR OCI 1.1／Lifecycle／Replication	ECR Private	OCI 1.1 (https://aws.amazon.com/blogs/opensource/diving-into-oci-image-and-distribution-1-1-support-in-amazon-ecr/)・Lifecycle (https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html)・Replication (https://docs.aws.amazon.com/AmazonECR/latest/userguide/replication.html)	Reference Artifacts、Archive、Replication considerations	Subjectとの保持関係・Replication制約	Target全証跡の実在証明なし
T08	ROUND2_NEW	Google	go-containerregistry Referrers／Write	v0.20.7、v0.20.3	Referrers 0.20.7 (https://github.com/google/go-containerregistry/blob/v0.20.7/pkg/v1/remote/referrers.go#L49-L101)・0.20.3 (https://github.com/google/go-containerregistry/blob/v0.20.3/pkg/v1/remote/referrers.go#L49-L101)・Write (https://github.com/google/go-containerregistry/blob/v0.20.7/pkg/v1/remote/write.go#L464-L620)	referrers、commitManifest	単一応答、Fallback、書込み経路	完全可視性は別契約
T09	ROUND1_RECHECKED	Sigstore	Cosign Attest／OCI Write／Bundle	v2.6.6	Options (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/options/attest.go#L118)・Attest (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/attest/attest.go#L126-L358)・Write (https://github.com/sigstore/cosign/blob/v2.6.6/pkg/oci/remote/write.go#L118-L324)・Bundle (https://github.com/sigstore/cosign/blob/v2.6.6/pkg/cosign/bundle/protobundle.go#L36-L78)	Legacy／NewBundleFormat、WriteReferrer	.att更新、B v0.3、OCI Subject、Layer	生成成功・互換性は未実証
T10	ROUND2_NEW	Sigstore	Cosign Verify／Verify Attestation	v2.6.6	Verify CLI (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/verify/verify.go#L148-L154)・Verify branch (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/verify/verify.go#L355-L372)・Attestation CLI (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/verify/verify_attestation.go)・GetBundles (https://github.com/sigstore/cosign/blob/v2.6.6/pkg/cosign/verify.go#L1643-L1769)	自動選択、検証経路、取得失敗	Bundle自動切替、部分結果の制約	全証跡・Legacy必須性は別処理
T11	ROUND1_RECHECKED	Sigstore/Google	Cosign Copy／Default Tag	v2.6.6／v0.20.7	Copy (https://github.com/sigstore/cosign/blob/v2.6.6/cmd/cosign/cli/copy/copy.go#L42-L179)・DefaultTag (https://github.com/google/go-containerregistry/blob/v0.20.7/pkg/name/options.go#L25)	Copy、remoteCopy	Legacy Tag群、404許容、暗黙Tag	OCI全Referrer移送保証なし
T12	ROUND2_NEW	Sigstore	Policy Controller runtime	v0.13.1	go.mod (https://github.com/sigstore/policy-controller/blob/v0.13.1/go.mod)・Webhook (https://github.com/sigstore/policy-controller/blob/v0.13.1/pkg/webhook/validator.go#L518-L639)・Predicate (https://github.com/sigstore/policy-controller/blob/v0.13.1/pkg/webhook/validator.go#L877-L965)・Trust (https://github.com/sigstore/policy-controller/blob/v0.13.1/pkg/webhook/validator.go#L1350-L1422)・Result (https://github.com/sigstore/policy-controller/blob/v0.13.1/pkg/webhook/validator_result.go#L39-L89)	Authority、PolicyResult、Trust Material	Attestation／Signature分岐、OR、上位Policy	Portfolio実適用未成立
T13	ROUND2_NEW	Sigstore	Policy Controller Helm Chart／CRD	0.10.8	Chart (https://github.com/sigstore/helm-charts/blob/policy-controller-0.10.8/charts/policy-controller/Chart.yaml)・CRD (https://github.com/sigstore/helm-charts/blob/policy-controller-0.10.8/charts/policy-controller/templates/crds/clusterimagepolicy.yaml#L196-L294)・Overview (https://docs.sigstore.dev/policy-controller/overview/)	AppVersion、signatureFormat、trustRootRef、policy	Bundle Attestation用Schema	CRD存在はAdmission PASSではない
T14	ROUND2_NEW	Sigstore	Cosign Verification Dependency	v2.5.0	Verify (https://github.com/sigstore/cosign/blob/v2.5.0/pkg/cosign/verify.go#L191-L256)・Bundle Reader (https://github.com/sigstore/cosign/blob/v2.5.0/pkg/oci/remote/signatures.go#L55-L90)・Bundle specification (https://docs.sigstore.dev/about/bundle/)	verificationOptions、Bundle	Trusted Material、単一Identity、SCT／TLog、Bundle形式	v2.6.6 CLIとの差異
T15	ROUND1_RECHECKED	JFrog	OCI Repositories／Docker Information	Artifactory 7.90.1以降の該当機能	OCI (https://docs.jfrog.com/artifactory/docs/oci-repositories)・Docker (https://docs.jfrog.com/artifactory/docs/additional-docker-information)	Referrers、Overwrite	公開機能、Delete／Overwrite制御	Tenant／Docker local独立確認
T16	ROUND2_NEW	Skopeo	skopeo-copy	v1.25.1	Manual (https://github.com/podman-container-tools/skopeo/blob/v1.25.1/docs/skopeo-copy.1.md)	--all、--preserve-digests	Multi-architecture／Digest保持	OCI Referrers全件保証なし
T17	ROUND1_RECHECKED	AWS	EKS Register target clusters／Applications／Projects	EKS Managed Capability	Register (https://docs.aws.amazon.com/eks/latest/userguide/argocd-register-clusters.html)・Applications (https://docs.aws.amazon.com/eks/latest/userguide/argocd-create-application.html)・Projects (https://docs.aws.amazon.com/eks/latest/userguide/argocd-projects.html)	Cluster ARN、Destination、Source Namespaces、Access Entry	ARN方式正式対応、Primary NamespaceとRBAC分離	登録実体未確認
T18	ROUND2_NEW	AWS	DescribeCapability／Service Authorization	EKS API	DescribeCapability (https://docs.aws.amazon.com/eks/latest/APIReference/API_DescribeCapability.html)・Resources (https://docs.aws.amazon.com/service-authorization/latest/reference/list_eks.html)	Capability ARN、Version、Role、Status	CapabilityとClusterのIdentity差	実Version未取得
T19	ROUND2_NEW	Argo Project	Application Specification	Stable、Self-managed参照	Application Specification (https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/)	destination	一般的なServer URL／Name、Namespace	EKS Managed固有契約はAWSを優先
T20	ROUND2_NEW	Sigstore	Chart Default Values	0.10.8	Values (https://github.com/sigstore/helm-charts/blob/policy-controller-0.10.8/charts/policy-controller/values.yaml#L34)	Image Digest	未適用Patch候補と対応	現行Lockへの登録ではない
T21	ROUND1_RECHECKED	Sigstore/SLSA/Aqua	Attestation／Build Provenance／Vulnerability Predicate	Cosign 2.6.6、SLSA 1.2、Trivy 0.77.0	Statement (https://github.com/sigstore/cosign/blob/v2.6.6/pkg/cosign/attestation/attestation.go#L116-L240)・SLSA (https://slsa.dev/spec/v1.2/build-provenance)・Trivy (https://github.com/aquasecurity/trivy/blob/v0.77.0/pkg/report/predicate/vuln.go)	Statement、Builder、Predicate	Provenance／SBOM／Vulnerabilityの意味区別	SLSA Level、実Policy合格を認定しない
主要なVersion固定SourceのCommit：
- sigstore/cosign v2.6.6：75f97a8b8b2e018b75b53bf7ecfa1afce63a0213
- sigstore/policy-controller v0.13.1：ccbb37f3009753a72c7f6ee18002406b857b2204
16. Source Evidence Register

Repository：takayuki-ishida-engineer/aws-terraform-portfolio

全固定SourceのCommit：53b654884e472e1f8029566f771d23cb9a6ff5fb。以下のBlobは直接変更対象を全文、その他は識別用Prefixで記載する。対象変更候補の現行Modeは`100644`。
Evidence ID	Origin	File Path	Symbol	Line Range	Commit／Blob	Confirmed Fact
G01	APPROVED_SPECIFICATION	Portfolio_Codex_Batch11B_3_20261215_FINAL_v1_0.md	§0.1 U07–09 G1 G3	16,112–124,156–158,785–788,1367–1385,2229–2262,2376–2402,2521–2531	§1指定SHA	既存Guard、Authority、旧比較境界
G02	APPROVED_SPECIFICATION	AWS_Terraform_Portfolio_MASTER_POLICY_20261213_v19_1.pdf	O02、O13、O21、O23	該当規定	v19.1	Ownership、Protected Purpose、Route境界
G03	OWNER_APPROVED_DECISION	Pasted text(2).txt	AP-01–03、OD-R01/02、RC02	900–950,1870–2235	Research Round 2	技術適合性の確認範囲
P01/P03	FIXED_SOURCE	infra/services/dev/ca-central-1/registry/delivery.tf、infra/modules/delivery_pipeline/main.tf	module.delivery、aws_iam_role.publish、aws_iam_role_policy.publish、aws_codebuild_project.deploy	13–19,67–151／31–99,103–198,251–354	d81aaa2fc543／`4be0e2dbed74`	Trustと権限、既存Role・Caller
P04	FIXED_SOURCE	infra/services/dev/ca-central-1/registry/purpose_candidates.tf、outputs.tf	new_purposes、artifact_reference_candidate	1–57／33–45	4c2041ff0175／`e9573000969e`	Application未登録、Mirror分離
P05	FIXED_SOURCE	infra/modules/ecr_repository/main.tf	aws_ecr_repository.this	5–32	2db48d681d7f	IMMUTABLE、Lifecycle未定義、暗号化維持
P06	FIXED_SOURCE	cicd/github-actions/scripts/oidc.sh	github_token、export_masked、jfrog_login、registry_login、CLI	29–44,59–117	79997c10cd2245ac96a3cfc088842e19690bf398	独立Mapping拒否、Response検査不足
P07	FIXED_SOURCE	cicd/promotion/selection_contract.py	_roles、_validate_inputs、_profile_refs、_registry_generation、_artifact_security、_bootstrap_security、_proof、_current_phases、_operation_bundle、_compare、inspect_operation、require_trusted_selection	76–134,244–267,317–356,386–472,565–1036	1a1a8a9204a18bfd679e033daf893b87057776cb	S02/S04/N01の現行入力・比較・拒否・Status
P08	FIXED_SOURCE	scripts/ci/draft_interface_binding.py	digest、_strict、_egress_vault_origin、_source_snapshot、_bind_bundle.record、bind_handoff_bundle、bind_security_runtime	37–39,178–183,233,316–330,2548–2563,3232–3263,3340–3381,4477–4638,4934–4962,5100–5151	48786dbf77ed726cef88a743c07655ed88720d88	Raw Edge、Generation、比較結果、Security Blocker
P09	FIXED_SOURCE	scripts/platform-bootstrap/render_flux_tenancy.py	render	59–124	377148befee40a7b6cea93a37326bef036568c32	Evidence転送済み、Bootstrap Scope
P10	FIXED_SOURCE	cicd/promotion/promote.py	plan、_verify_steps、plan_artifactory、plan_scoped、_requests、inspect_promotion、execute、main	49–109,114–233	ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc	v4未必須、Blocker消失、既存vuln追加
P11	FIXED_SOURCE	cicd/github-actions/image-supply-chain.workflow-candidate.yml	static、build-scan-sign、deploy、promotion	85–169,190–265,275–329,361–427	15f270522ebb	Python依存、Legacy逐次Attestation、Promotion CLI
P12	FIXED_SOURCE	cicd/tool-images.lock.json、cicd/trivy/trivy.yaml	cosign、cosign_v3、trivy、skopeo、Severity	6–49／1–15	22b047707ac9／`81b8c4556eba`	固定Tool候補、v3用途限定、Policy
P13	FIXED_SOURCE	kubernetes/platform-bootstrap/security/clusterimagepolicy.template.yaml、clusterimagepolicy-artifactory.template.yaml	authorities、attestations、predicateType	35–90／Application・Mirror定義	20203248dd32／`24e2efb04029`	別Mirror Policy、単一Application Authority
P14	FIXED_SOURCE	scripts/platform-bootstrap/render_workloads.py	https_location、load_contract、allowed_namespaces、render、render_bootstrap、CLI	43–106,122–274	e0eb77d2a49327e5fc1db996c05d9067c9aeb558	HTTPS混在、ARN変更対象、既存出力・Guard
P15	FIXED_SOURCE	infra/services/dev/ca-central-1/platform-addons/main.tf.json、infra/modules/argocd_capability/main.tf.json	E058、Argo Readiness、aws_eks_capability.this、Access Association	116–193／1–55	26708bcb13da／`7f17d9cda400`	BLOCKED、AWS Provider 6.72.0、Fixture制限
P16	FIXED_SOURCE	kubernetes/gitops/projects/m2a-workloads.json、kubernetes/platform-bootstrap/inventory.json	Project、Namespace、Workload Kind	1–8／対象定義	89f69be1a7a1／`4f7e8f8073d9`	Namespace未供給、Protected Bootstrap
P17–19	FIXED_SOURCE	infra/modules/jfrog_platform_oidc/main.tf、outputs.tf、infra/services/dev/ca-central-1/artifactory/main.tf	platform_oidc_identity_mapping.github、.cluster、Permission、artifactory_oidc_candidate	25–105,108–205／出力／47–121	24934128bc90／`27ce6601ce4b`／`2be9103aa505`	Group Scope、Priority、Token Lifetime、Root未成立
P20	FIXED_SOURCE	infra/modules/delivery_pipeline/buildspec-deploy.yml	install、verify、deployment	13–39,56–112	6940ad4dbbb5	CodeBuild候補、Guard、実体未資格
P21	FIXED_SOURCE	infra/modules/delivery_pipeline/promotion.tf	PullFromLowerEnvironment、PushToThisEnvironment	14–158、特に120–140	9b97b90b6a63	Source／Target Layer Readの差
P22	ROUND1_REUSED	kubernetes/gitops/flux/chart.candidate.json、values.template.yaml、kustomizations.template.yaml、tenancy.parameters.json	Multitenancy、ServiceAccount、RBAC	1–13,9–45,16–161,5–38	5df20ff69d／`ab7d1bc136`／`f8aa7db6f9`／`5fbb41372e`	Controller権限とImpersonationの分離
P23	FIXED_SOURCE	cicd/promotion/release_lock.py	record、rollback、require_apm_materialization、_release_inputs、_mapping、candidate_change	193–245,476–502,635–717,867–956	9baea56fb78e	Lock、履歴、Render、APM別Observation
P24	FIXED_SOURCE	cicd/github-actions/image-mirror.workflow-candidate.yml、kubernetes/images.lock.json、kubernetes/platform-bootstrap/security/registry-pull-credentials.template.yaml	Mirror、Lock、unique、send、Exchange Parser	91–188／1–61／190–210,247–262	bc5d4bed6627／`dcd7e9d5a355`／`649a9fafb7da`	Mirror v3限定、3件Lock、Strict Parser別契約
P25	FIXED_SOURCE	infra/catalog/interfaces/contracts.json	argo-readiness、bootstrap-input、bootstrap-readiness、platform-ref、protected-bootstrap-evidence	846–881,996–1041,1465–1533	5f38760998952b373f42203e9913be0371cf1a4e	E055–060の正確なField
P26	FIXED_SOURCE	infra/modules/artifactory_repositories/main.tf、variables.tf	artifactory_local_docker_v2_repository.images/.mirror、tag_retention、max_unique_tags	11–54／19–42	d93628932332／`3d98b81152cc`	Docker local、保持既定値
P27	FIXED_SOURCE	kubernetes/addons/policy-controller/m2a-selection.json、kubernetes/tools/addon_values.py、security/policies/m2a-admission-policy.json	install、Image Lock参照、Qualification	1–11／52–60／1–14	830be055701c／`283547263898`／`ea8ce98f7491`	install=false、Lock・資格不足
P28	FIXED_SOURCE	docs/preimplementation/ci-patches/0014-addon-image-lock.patch	policy-controller候補	235–240	aaeb149229ab	v0.13.1候補、未適用
P29	FIXED_SOURCE	infra/catalog/ownership.json、docs/preimplementation/ci-patches/0007-ownership-preimplementation-writers.patch	writer_catalog、CI-INT、PR-C/C3	11–35,1312–1321／347–356	6699e321f6fa／`096253640420`	Candidate限定、適用済みWriter許可とは別
P30	FIXED_SOURCE	cicd/github-actions/scripts/build-image.sh、cicd/promotion/apps.json	Build Context、image_purpose、namespace_suffix	Build分岐／App定義	28920b41b11c／`882ebfc3afae`	Build、App／Purpose／Namespace対応
17. Unresolved Issues and Blockers

以下のBlockerは§11のX、§12のC、§13のRの追跡用対応表であり、分類件数へ重複加算しない。
Blocker ID	Related Finding／分類	Reason・Investigation・Confirmed Evidence	Missing Evidence／Minimum Input	Responsible Owner／Closure	Impacted Source／Independent Work
B02-01	F01、X01	O01–05、P01–03。OD-02公式Condition対応あり	承認済みRepository ID、Subject／Ref Pair、独立供給経路	GitHub／IAM Owner。両Consumerへ同一正式Tuple	Trust不変更、S01–04先行
B02-02	F01、X02/X03	T01/T02/T15、P06/P17–19/P26。Group ScopeでUsername保証なし	実Version、正式応答Schema、実効Entitlement、Docker local Native契約	JFrog Owner。UsernameとToken Identity、全権限の独立照合成立	oidc.sh、Selection。S01先行
B02-03	F03/F09、X04	P03/P11/P20。候補CallerとGuard確認	Runner、Approval、Credential Broker、CodeBuild実効設定	CI Security Owner。独立Readbackと失効管理成立	Build／Deploy。局所比較先行
B02-04	F02/F05–09、X05	T05–T16/T21、P05/P07/P11–13。保存形式は確定	全件Discovery、独立L/B検証、署名済みProvenance、Policy Receipt、資格	Artifact Security Owner。全必須判定・Inventory・有効期限を証明	Publisher／Verifier。S02先行
B02-05	F03/F07/F08、X06	T08/T11/T16、P10/P21。既存Copyは完全移送不足	Pre-copy Authority、明示的移送集合、Target独立Reader、Post-copy Receipt	Release／Registry Owner。全証跡再取得と承認分離	promote.py。S03先行
B02-06	F04/F08、X07	P08–09/P13/P22/P24/P27–28。Mirror Lock・Policy Controller・RBAC不足	全RBAC、Controller実体、Trust Root、CIP AND判定、既存Mirror資格	Platform Security Owner。Protected Bootstrapの全依存成立	S04先行。Activation禁止
B02-07	F10、X07	T17–T19、P14–16/P25。ARN方式正式対応	登録Cluster、Capability実Version、Project、Namespace、Access、実効RBAC	EKS／Platform Owner。exact ARN・独立読取り・登録一致	N01先行。登録や権限は変更しない
B02-08	F07/F09、X08	P07/P14/P23。Release Guard・履歴確認	Operation別Approval、Lock、Artifact、現在のPolicy、Render、APM経路	Release／APM Owner。各Callerが独立証跡を使用	既存非活性維持
公開情報で確認できるRegistry／Cosign／Policy Controller／Argo CDの仕様差は今回整理した。残るのは、承認済み外部契約、特定環境の実体、実観測および後続の変更統制である。

18. Self-Review and Verification Results
確認項目	結果
Round 1必須候補	4/4対応。§3・§7
CR項目	CR09、CR10、CR11すべて対応
Owner承認済み方針	OD-R01、OD-R02、OD-02保持。再承認要求なし
前回FINAL／Master Policy	U07–09、G1/G3、Ownership、Guard、O23、M2a、Q3を照合
Version一致	Cosign 2.6.6、Mirror専用3.1.6、Trivy 0.77.0、Skopeo 1.25.1、PC 0.13.1／内部Cosign 2.5.0を区別
固定Commit	指定Commitの実Sourceを使用。旧仕様書の行番号を現行Sourceへ流用していない
公式根拠／Source Evidence	§15・§16に対応付け
Producer／Consumer／Caller	CLI、Workflow Candidate、Selection、Binder、Promotion、Renderer、Release、Admissionを追跡
共有変更境界	Binderへの直接変更不要。S04/N01の内部比較共通化条件を識別
Existing Guard	OFFLINE、非活性、Legacy互換境界、Issuer、Scope、Writer、Protected Bootstrap保持
External／Environment／Runtime分離	X01–08、C01–06、R01–06
不明事項	実Tenant／Authority／Artifact／Runtimeを未成立として明示
不要な再調査	既存O01–05、既存Flux等は必要箇所のみ再利用
禁止事項	ファイル作成・Source変更・実行・テスト・CI・操作・Credential取得・実環境確認なし
明細と件数	§20の独立明細27件と分類合計一致
静的なSource・仕様照合を実行テスト合格、動作確認済み、実Security Verification済みとして扱っていない。

19. Errors and Deviations

Errors：
- 一部の公式Repositoryの旧URL／推定PathおよびREST資料のMarkdown取得経路で取得不能が発生した。現行公式Repository、正しいChart Path、公式HTMLで対象情報を取得した。
- Round 1 F05のCLI検証Step不足という記載は、現行`plan_scoped`の到達経路を確認し訂正した。
- Round 1 S01の`jq` SlurpだけではDuplicate Fieldの厳格拒否に不足するため、Parser契約を訂正した。
Unavailable Sources：§1、§11の実環境・外部契約。

Unverified Information：実Registryの挙動・実Permission・Independent Verifier・Admission・EKS登録・Release実効性。公開一次情報で保証できない実Tenantの事項を正式非対応と断定していない。

Partial Coverage：許可されたRC02静的調査について、未処理の必須候補・CR項目なし。実移行、実環境、実行結果は対象外。

Deviations from Instructions：なし。

Limitations：固定Sourceに存在する候補・未適用Patch・Fixture・OFFLINE証跡を実環境成立の根拠にしていない。実装可否の最終統合判断、Exact Allowlist、Writer権限の最終確定は行っていない。

20. Final Research Status

独立判定明細の母集団：
- RC02-A01–A02：2件
- RC02-S01–S04および`RC02-N01`：5件
- X01–X08：8件
- C01–C06：6件
- R01–R06：6件
Finding、CR、Compatibility Matrixの各行、追跡用Blockerは同じ明細の根拠・内訳であり、独立件数に重複算入しない。
Classification	Count
ALREADY_SATISFIED	2
SOURCE_READY	5
OWNER_DECISION_REQUIRED	0
EXTERNAL_CONTRACT_REQUIRED	8
ENVIRONMENT_CHECK_REQUIRED	6
RUNTIME_EVIDENCE_REQUIRED	6
UNVERIFIED	0
Total	27
合計確認：2＋5＋0＋8＋6＋6＋0＝27。

UNVERIFIED=0は、実環境が検証済みという意味ではない。未成立事項を具体的なExternal Contract、Environment Check、Runtime Evidenceへ分類できたことを示す。
項目	結果
Assigned Round 1 Candidates	4
Candidates Confirmed	0（差分なしのCONFIRMED分類）
Candidates Refined	3（S02、S03、S04）
Candidates Corrected	1（S01）
Candidates Still Blocked	0（局所Source処理のみ）
Newly Identified Source Candidates	1（N01）
Existing Owner Decisions Applied	OD-R01、OD-R02、OD-02
New Owner Decisions Required	0
Remaining Public Research	0（今回の対象Version・対象範囲）
Remaining Fixed Source Research	0（今回のRC02対象範囲）
Remaining External Contracts	8
Remaining Environment Checks	6
Remaining Runtime Evidence	6
RESEARCH_COMPLETED_WITH_MIXED_DEPENDENCIES

RC02の4件の既存候補、CR09〜CR11、OD-R01／OD-R02の技術的成立条件およびCaller依存を静的に調査した。局所的な5件のSource変更契約は独立して具体化できた。一方、Legacy SignatureとBundle Attestationの独立検証、Referrer完全移送、Admissionの必須AND判定、JFrog Identity、正式なAuthority、実環境の資格・観測には未成立条件が残る。

B11B-C01、B11B-C02、B11B-C03を完了へ昇格させる根拠はない。RC02の調査完了と実装・Runtime成立は別である。