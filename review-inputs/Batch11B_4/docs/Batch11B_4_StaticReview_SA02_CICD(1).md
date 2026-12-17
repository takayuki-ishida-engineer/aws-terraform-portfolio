# Batch 11B-4｜実装前独立静的レビュー SA02

**CI/CD・Promotion・JFrog・Flux・Argo**　｜　Patch v1.2　｜　2026-12-17 01:10 UTC（資料照合時点）

## 1. Executive Summary

**最終判定：CORRECTION_REQUIRED**

最優先は RC02-N01。提案は、1回の render で Application と AppProject の宛先を正しく一致させる。一方、既存の2つの Release Unit を同じ環境で扱うと、同じ識別子 `argocd/workloads` に対して異なる AppProject が必要になる。後者の定義には前者の宛先がない。実際の登録・上書きが起きたという意味ではない。現行の null、未リリース、認可停止は維持されている。

ほかに、許可 Namespace の入力型、E060 の Capability 種別の束縛、Manifest の子 Descriptor、Flux の所有台帳の ID に局所的な不足がある。新規差分と既存コードからの持ち越しは §5 で区別した。JFrog の独立 Mapping 欠落と上位環境の Promotion 拒否は**維持すべき停止**であり、不具合に数えない。

静的に確認できたのは提案差分の挙動まで。実装、格納、実行、署名の真正性、稼働環境での有効性は認定しない。担当5件のみの判定であり、他担当の判定と統合していない。

## 2. Scope and Evidence

### 2.1 読取対象・独立性

- 取得・判定者：SA02。Patch 作成・実装・他担当の評価には参加せず、指定資料と固定 Commit のファイルを読取専用で対照した。GitHub の保存済み Commit / Tree / File を SHA 指定で参照。リモート先端、未確定の後続 Commit、ローカル作業ツリーは根拠にしていない。
- Repository：[takayuki-ishida-engineer/aws-terraform-portfolio](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/53b654884e472e1f8029566f771d23cb9a6ff5fb)。指示上の Branch：`claude/preimpl-option-c-20261211`。
- Base：[53b654884e472e1f8029566f771d23cb9a6ff5fb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/53b654884e472e1f8029566f771d23cb9a6ff5fb)。Tree `ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6`、Parent `3851c3f6b6ff63f216780f6247ea702ced2748ae`。
- P＝添付の `Batch11B_4_v1_2.patch`（受領表示名 `Batch11B_4_v1_2(1).patch`）。61,211 bytes。指定 SHA-256 `9a8008844ff3d51cc749e60b0c3dbf40bf9f537a14fdd9f7574c685e788c66ba` は指示書および Review 記載値。原文を読んだが、バイト列からの独立再計算は未実施。後 Blob は設計値に限る。
- 適用基準：MASTER INSTRUCTION DOTS v1.3 §§3–5, 7, 9–12、MASTER POLICY v19.1 L56,70,96–97,129,244、T＝`Batch11B_4_Technical_v1_0.md` L12–29,75–80,245–315,366–370、R＝`Batch11B_4_Claude_Review_v1_2.md` L27–32,41–72 および内包技術条件。T・R は指示で指定された同名の保存済み原文を参照。R の実装後 Git 条件は今回の対象外。
- 以下の L は変更前 Source、P は受領 Patch 自体の行、T・R は各文書行。Diff の `@@` は旧・新開始行。固定 Source と提案を並べて読んだもので、適用・構文検査・実行の結果ではない。

### 2.2 直接担当 Path と Diff

|ID / 固定 Source|Base Blob（全て 100644）|P / 対象 hunk（旧→新開始）|
|---|---|---|
|[F04 cicd/promotion/selection_contract.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/selection_contract.py)|`1a1a8a9204a18bfd679e033daf893b87057776cb`|586–720：314→314, 351→371, 577→599, 632→658, 643→669, 739→775, 854→891, 901→950, 1004→1053|
|[F05 cicd/promotion/promote.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/promotion/promote.py)|`ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc`|721–791：171→171|
|[F06 cicd/github-actions/scripts/oidc.sh](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/cicd/github-actions/scripts/oidc.sh)|`79997c10cd2245ac96a3cfc088842e19690bf398`|532–585：66→66|
|[F11 scripts/platform-bootstrap/render_workloads.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/53b654884e472e1f8029566f771d23cb9a6ff5fb/scripts/platform-bootstrap/render_workloads.py)|`e0eb77d2a49327e5fc1db996c05d9067c9aeb558`|792–823：130→130, 183→183, 194→195|

上述4件は Base の取得 Blob と P の旧 index、T/R の Base 指定が一致。変更前の対象記述、隣接 Context、関数内の位置とインデントに目視上の矛盾は見当たらない。後 Blob・適用可能性の判定はしていない。F01＝`scripts/ci/draft_interface_binding.py` は関連する Binder 入出力と呼出依存のみ、F19＝`infra/catalog/interfaces/contracts.json` は該当 Schema のみを参照。ほかの根拠 Path は当該段落に示す。

## 3. Candidate Coverage Matrix

|順 / 単位|Candidate|対象・重点番号（指示§7）|局所差分の評価|契約全体の静的判定・根拠|
|---|---|---|---|---|
|7 / ACG-05|RC02-S01|F06、1–4|独立 Mapping 前置、応答単独判定、拒否時の出力抑止は整合|PASS（局所比較）。実認証は BLOCKED_EXTERNAL。§4.1、U01・X01|
|8 / ACG-06|RC02-S02|F04・F01 接点、5–7|追加世代比較は整合。別 Selector の raw を等置していない|FAIL。既存 Descriptor 検査が T281 に不足。C04|
|8 / ACG-06|RC02-S03|F05・F04、8–11,18|現行 Producer の v4 行と Subject が対応。正常側のコードを保持|PASS（固定 Producer の組合せ）。未知コードへの防御は L01。上位環境成功は対象外|
|9 / ACG-07|RC02-S04|F04・F15 接点、12–14,17–18|E055/E057 の同一 Cluster と OIDC、E056 の別用途が整合|FAIL。既存 Inventory ID の厳密型に不足。C05。共通 Namespace 読取は C02|
|9 / ACG-07|RC02-N01|F04・F11・F16 接点、12–18|current の同一 ARN、historical の HTTPS 分離は整合|FAIL。共有 AppProject、許可型、E060 種別。C01–C03|

PASS は表に示した比較に限る。外部条件や動作未確認を含む包括的な合格ではない。

## 4. File and Function Review

### 4.1 F06｜RC02-S01：認証と応答

1. **入口・到達性**（L27–43,59–68,111–116、P536–542）。`jfrog` は3引数のみ。URL は小文字 HTTPS origin の既存式、provider は2–63文字、audience は非空。別の4–7引数から来る承認済み URL/provider/audience および username を必要とする。現行 CLI ではそれらが空になり、`github_token` より先に拒否。JWT Subject の転用や追加入力なし。既存の `cicd/github-actions/image-supply-chain.workflow-candidate.yml` L165,199–211,359–367,389–405 も3引数のみ。候補 Workflow を実行可能な署名者と見なさない。
2. **HTTP**（P541–567）。既存 Grant、HTTPS、TLS 下限、POST 先を維持。curl の先頭に `-q`、`--fail` と受信上限、末尾に status・size_download・content_type を LF 区切りで付す。末尾3区画を分離するため本文内 LF で切り詰めない。全体を最大132,098 bytes 読み、132,097超を拒否。本文131,072以下、200、size の十進表現と本文 byte 数一致、MIME 512 bytes 以下、セミコロン前の trim・小文字化後が application/json。上限丁度は他条件次第で可。MIME パラメータ全体の文法検査ではない。redirect 追随・再試行なし。
3. **JSON・型**（P552–581）。`python3 -I -c` の json/re/sys はコード内 import。厳格 UTF-8、単一 object、全階層重複 key と非標準定数の拒否。必須2値は欠落・型違いも例外で停止。username は許容文字1–128かつ承認値と一致、access token は可視 ASCII 1–65,536、TTL は省略可・int 限定1–3,600、token_type は省略可・Bearer のみ。省略時の内部既定値は実 TTL の証跡ではない。独立承認値のない issued_token_type と scope は存在すれば拒否。未処理の余剰応答を採用しない。
4. **出力**（L27,39–43,78–79、P578–584）。検査完了後の token はコマンド置換の内側のみ。username は比較済みの承認値を使用。pipefail と代入失敗時の exit により失敗した pipeline の値は export しない。外向きの正常経路は既存 add-mask と GITHUB_ENV への2書込。例外内容・応答原文を新たにログに出す分岐なし。既存の argv、runner、書込失敗・マスク実効性は U01。変数の `$token` と `$provider` への括弧省略は引用内で意味差なし、必要な機能変更でもない。

### 4.2 F04｜RC02-S02：Artifact と Registry

|段階|根拠・判定|
|---|---|
|事前選択|L43–73,118–133,244–267,317–339,453–562,1002–1004。sample-api → synthetic-app、data-workloads → dbt。E104、JFrog 時 E093、Trivy。image-static/build では後段 dependency_bundle を拒否。build 用 builder/repository の Selector・Snapshot と、post-build の6 Key は別。E135・完成 image への先行依存を追加していない。|
|後段実体|L448–472,565–583,675–683,743–746,1036–1053、P630–640,678–681。kind、選択 lane・scope・app・purpose、checked_at ≤ now < valid_until、経過30分以内。promotion-source は source_ref、target は target_ref、ほかは image_ref。対応 repository + @ + 小文字 sha256 Digest に完全一致。P680 の operation 再照合は L690 と重複するが、間で operation を書換えてはいない。|
|世代|L453–472、P634–637、F01 L2548–2563,4504–4520,4592–4607。repository_generation は root / source_commit / source_tree / state_identity / output_selector / snapshot_raw_sha256。reviewed commit→tree、LOCAL、context.state_registry と照合後に READY_OFFLINE と producer.root を見て、各3値を canonical digest 比較。state_identity は root・backend_kind・state_key・lineage・serial・scope・backend_identity。serial は厳密 int、scope は doc と一致。戻り値は L632 の digest(generation)。|
|ECR|F01 L179,3369–3374,4934–4940、F04 L455–456,580–581,681–683。E056 は registry の locked_repositories。Application 用 application_repositories.&lt;purpose&gt; の snapshot.repository_url と目的 repository を比較。Mirror と Application の raw hash を同じにしていない。E135 の比較値・選択 Payload 混入は拒否。|
|JFrog|F01 L233,3211–3222,4623–4625,4941–4962、F04 L582–583,815–816,847–856。E056 READY を残し、E135 の artifactory_host / purpose / repository / image_ref を完全比較。E135 自体の Selector は candidate、Application 観測は candidate.local、snapshot.local はパス中の local key。固定 `infra/services/dev/ca-central-1/artifactory/main.tf` L114–116 と `infra/modules/artifactory_repositories/outputs.tf` L1–8 が示す candidate の local はキー。比較に渡す snapshot は local を持つ object が必要であり、末端文字列そのものではない。独立 Reader の実際の投影は未確認。|
|Manifest|L584–603,713–738。外側の閉じた5項目、raw bytes の SHA と OCI の prefix 付 Digest、repository・image_ref・content の mediaType を対応。schemaVersion は int 2。image は config と各 layer、index/list は非空 manifests。判別する外側4型と、各要素の mediaType の厳しさは異なる（C04）。|
|Provenance 等|L604–632。reviewed build_commit/tree、入力に存在する build_source_commit 等を照合。artifact digest、固定 issuer と image-supply-chain.yml@refs/heads/main、証明時刻範囲、signature・cyclonedx・vuln の3 Receipt の別 digest と個別内容、Owner の repository・digest、付随文書の参照を維持。実署名検証、完全移送、Admission ではない。|
|Security|L664–751,980–988、F01 L4965–5011,5102–5151。既存の同じ dependency を独立比較に再使用。raw security_observation_sha256 と decoded body の digest は別 Field として Subject に保持。Artifact が比較するのは Security 戻り値の canonical 側。selection、profile_binding、bundle、consumer 結合、予約 Ref の分離、正規 OFFLINE 記録、期限と Subject 照合を維持。個別原文は4,000,000 bytes、対象文書合計は16,000,000 bytes 上限。|

### 4.3 F05・F04｜RC02-S03：Promotion と Approval

- F05 L23–42,49–135,138–168。json、re、sc は既存 import。plan_scoped は同一 project と registry、DEV→STG または STG→PROD の1段、同じ purpose・digest と destination を限定。各 verify-attestation の対応する vuln 手順は既存計画で追加済み。新たな検証呼出はない。共通の plan_sha256 は steps の digest。Target Ref の予定値は実移送先の観測でない。
- `_requests` は scope の project / region / partition を照合。両側が供給されたとき、documents のキー同士、operation/security/artifact の approval・evidence refs の各側集合を相互排他にする。Source/Target の全 raw bytes が相違することや独立発行者を保証する処理ではない。両 observation が存在して一方の必須 Ref が欠落すれば、この段階で生成失敗し得る。
- P732–750。1回だけ生成し、順序を固定。生成失敗は `BLOCKED / false / []` で未取得コードを捏造しない。生成後は片側ごとに `inspect_operation` を呼び、例外・欠落・旧版・不整合の行を成功に含めず次へ進む。Comparator が他方で既に得た正規コードは消えない。
- P751–779。F04 L984–992 が返す現行の15 Key に一致。status、厳密 False、comparison_kind v4、dependency_status、各 SHA、operation/app/purpose、consumer、edges、非空かつソート済み重複なしの blocker を検査。L76–83 の sc._unique / sc._invalid_number を使用する重複・浮動小数・不正定数拒否は、F01 L316–332,345–349 を通った context の再読取と矛盾しない。

|P756–773 の照合対象|固定実装上の供給元|照合の意味|
|---|---|---|
|approvals[operation_approval_ref].subject|F04 L863–878,927–930,957–967|operation の承認。L747 の proof_subject（別 kind）ではない。独立アンカー確認は F04 側。|
|kind / scope / inputs_sha256|L927–930 → L938–939 → L706–709|v2 → bundle 付 v3 → Artifact の v4。入力は digest(inputs)。F04 L142–147 と F01 L37–39 は同じ整列・区切り・UTF-8・NaN 拒否。|
|profile_sha256 / profile_binding_sha256 / selection_payload_sha256|L882,892–894,921–930,989–992|profile の2値は別物。selection は reference 全体の digest であり内側の宣言 sha256 でない。|
|edges / dependency_bundle_sha256|L244–267,927–939,984–992|edges は要求された Selection Edge ID のソート済み列。Bundle 内の Edge Identity 辞書や dependency_edges_sha256 ではない。依存側の比較は bundle_sha256 と対照。|
|consumer_commit / consumer_tree|L869–881,922–923,929–930,991–992|当該 observation の Consumer。同名の Producer Commit/Tree に置き換えていない。|

P780–787 は有効行だけからコードを和集合・昇順化。2行未満では行そのものも command も原本も返さない。2行なら source/target を返してなお activation=false。F04 L807,1010–1016 の DEV 限定により、現状では target は必ず上位環境となり、両側成功は意図的に成立しない。DEV→STG は正規 Source だけが成立し得る。STG→PROD は Source も上位環境。F05 L189–204,223 では CLI は plan_scoped / execute であり inspect_promotion 自身を呼ばない。execute の両側 require_trusted_selection と計画側の false を変更していない。

### 4.4 F04｜Raw Bundle と Flux Bootstrap

`_operation_bundle` は L806–846 で context_bytes、context_digest、consumer_commit/tree の一致を求め、L755–803 により現行の必要 Phase を閉じる。raw は request.observation。P676 の `_proof → _bootstrap_security` は同じ `obs["dependency_bundle"]["observation"]` を第6引数として渡す。P645–646 で受け側も同時更新。別の JSON や新たな証跡入力はない。

P601–611 の `_bound_payload` の経路は `raw.roots.platform-addons.envelopes[eid]`。Consumer 側の保管場所と Producer の Root は異なり得る。F01 L3914–3946,4504–4520,4537–4561,4592–4630 に envelope raw、source_commit/tree、state_identity、producer、consumer、payload_sha256、status がある。Envelope の比較対象は deployment_scope と resource_scope で、架空のトップレベル scope を使っていない。4,000,000 bytes までの strict parse、raw SHA、payload canonical digest、3つの世代値と両端 identity を比較。F01 で世代を Producer Root ごとに揃え、異なる Root の State を強制一致しない。予約 Ref は F01 L4500–4514,4531–4535 と F04 L681–705,843–846,933–951 の既存処理を使用する。

|Edge|固定定義・型|現行提案での使用|
|---|---|---|
|E055|F01 L178,3232–3235,3340–3343。platform → platform-addons|platform の cluster_name、cluster_arn、oidc_provider_arn は payload 直下。Flux は3値、Argo は ARN を使用。|
|E056|F01 L179,3369–3374。registry → prerequisites|Flux は locked_mirror_document の canonical digest と payload_sha256 を比較。L682 で READY を先に確認。|
|E057|F01 L180,3375–3376。platform-addons 内|bootstrap-input の cluster_arn。E055 の State でなく E057 自身の世代で束縛。|
|E058|F01 L181、F19 L1493–1533|admission_policies / bindings は非空文字列配列、P698 が重複拒否。evidence_refs は Schema で非空・一意、rbac_sha256 は64桁 hex。実効 RBAC の確認とは異なる。|
|E059|F01 L182,3377–3378|readiness の state=READY を再確認。Edge の READY_OFFLINE と区別。|
|E060|F01 L183,3379–3380、F19 L846–882|managed_argo 時、argocd、projects に workloads、重複拒否。Cluster ARN から capability 側の接頭辞を得る。種別の限界は C03。|

Flux は F04 L244–251,321–323,436–437,635–661,706–707、P650–669 により app/purpose=None、flux_cd、E102、Kustomize、parameters/contract/inventory/boundary を維持。aws / ca-central-1 / 非ゼロ12桁 / DEV の `<project>-dev-eks` で cluster_identity_document、E055、E057 を照合。同じ account の IAM OIDC provider の厳密な host/path から構成した HTTPS issuer と完全比較。UID は空白のみを拒否し、2つの hash を検査。E135 を混在させず、Pull Credential も追加しない。戻りの比較種別は selection-bootstrap-security-offline-v1。4種の各1–1,024件、全体での gvk/namespace/name の一意性、台帳 digest は維持するが C05 が残る。F15 `scripts/platform-bootstrap/render_flux_tenancy.py` L59–79 は既に evidence_documents を渡す。変更不要。

### 4.5 F04・F11｜RC02-N01：Argo の入力、出力、版分離

- P595–598,615–628,703–720。新たな current 引数は F04 L904 の observed_inputs と L1007 の operation_inputs の両方に渡る。前者は _profile_refs の dict 制約通過後、後者は type 確認後に artifact_observation の**キー存在**で選ぶ。ほかの operation の入力規則に ARN を広げない。project は F04 L43–55 の既存検査済み。current argo-render は eks_argocd_capability、cluster_url は完全な Cluster ARN、argo_namespace は argocd 固定。L905,908–909 で実測と要求の値・digest、revision と Consumer Commit を再照合。
- L406–422,927–960。historical は旧 base または +dependency_bundle、profile schema_version=2 なら notification の2項目も必要。旧 v2/v3 の比較は evidence_documents is None の場合のみ。旧 repository/cluster の HTTPS 条件を維持。artifact キーの値が null でも current として失敗し、security 単独等の異形も拒否。bootstrap/build の専用形は L942–944 の operation 条件で Argo から除外。失敗後の historical 再試行なし。欠落時の PROFILE_REQUIRED は成功ではない。旧版は L1027–1033 で実行を許可しない。
- P688–699 は current argo-render のみ。F11 L127–154,167–173、P802 は sc._eks_destination の同じ値を server に要求。repository は HTTPS のみ、userinfo・wildcard・dot 相対成分・query/fragment と空の ?/# も拒否。F04 の URL 正規表現も同じ主要禁止事項を保持。DNS の実在・ポート疎通確認ではない。専用 Namespace は project と apps.json の suffix から限定。F11 は default、kube-、制御 Namespace との同一名、未許可値も拒否。F04 の単独比較は許可表ファイルを再読せず、suffix と C3 識別値・観測/承認の対応を検査する境界である。
- F11 L108–119,145–183。40桁非ゼロ revision、app 別の固定 Path、RELEASED、environment、purpose、registry、image の digest と repository、raw lock hash と parsed lock digest、rendered inventory を区別。F16 `cicd/promotion/release_lock.py` L476–498,582–595,625–632 は APM・lock・inventory であり server の変換元ではない。ARN 化で inputs_sha256 が変わり旧承認は流用不可。Trivy・条件付き Kustomize・sample-api の APM を除去していない。
- F11 L185–235,242–252,255–273、P807–823。AppProject metadata.namespace と sourceNamespaces、Application metadata.namespace は argocd、sourceRepos/repoURL は同一 repository。双方の server と workload_namespace は1回の描画内で同じ。destination.name・alias・余剰宛先なし。cluster scope 拒否、明示的手動同期、CreateNamespace=false、protected_bootstrap と workload_sync の分離を維持。L172 の認可停止が先にあるため、新しい workloads 検査と実描画は現行のままでは到達不能。実装抜けではなく意図された停止であり、停止後に置かれた出力契約自体の問題 C01 とは区別する。

## 5. Findings Register

### SA02-C01｜共有 AppProject の同一 ID に別々の宛先集合が定義される

- **Severity / Candidate ID / 判定：** HIGH / RC02-N01 / Blocking（提案による条件付き回帰）
- **Exact Path / Base Source Line：** `scripts/platform-bootstrap/render_workloads.py` L142–154,185–197,208–227,242–252。
- **Patch Hunk / Function：** P807–823、`@@ -183,6 +183,7`、`@@ -194,7 +195,7`。render / render_bootstrap、AppProject.spec.destinations。
- **Expected Contract：** T313 の専用宛先・余剰なしと、既存アプリの project 参照が両立すること。同じ識別子の定義を同一環境内で矛盾させない。
- **Actual Proposed Behavior：** 旧版は許可表を列挙。新版は呼出中の1件だけを返すが、どちらの app でも namespace=argocd、name=workloads。Application も同じ project を参照する。個別の出力は T313 の単一宛先に合うが、複数 Release Unit 間で同一リソースの定義が一致しない。
- **Concrete Failure Scenario：** 同一環境、同一 Cluster・repository で両 Unit を別々に描画する条件が将来成立した場合、app 側定義は data の宛先を含まず、data 側定義は app の宛先を含まない。どちらを唯一の AppProject としても片側の宛先が許可集合外になる。現在の登録失敗・実際の上書きを主張しない。
- **Evidence：** `cicd/promotion/apps.json` L6–20,26–39 の suffix は app/data。`kubernetes/platform-bootstrap/inventory.json` L3–6 は単一 workloads。`docs/preimplementation/c3/m2a-workloads.candidate.json` L3–13 は2件を併記するが BLOCKED の候補であり承認値でない。P819–820 の差がこの条件で定義の不一致を生む。
- **Required Correction：** 同一 project に対する複数の異なる定義を許す前提を置かない。現契約で単一宛先しか確定できない場合、複数宛先の共有契約を検出して明示停止し、併存要件と T313 の対応を Main/Owner に差し戻す。許可表全件への無条件復帰・独自別名化は不可。
- **Related Candidate / Dependency / Confidence：** ACG-07、E060、C3、release lock。定義の衝突は高、運用上の同時採用は未確認。

### SA02-C02｜許可 Namespace の配列型を確認していない

- **Severity / Candidate ID / 判定：** MEDIUM / RC02-N01（RC02-S04 にも波及）/ Blocking（既存不足）
- **Exact Path / Base Source Line：** `scripts/platform-bootstrap/render_workloads.py` L59–80,98–105,142–151。
- **Patch Hunk / Function：** P796–805,815–823、旧130/194付近。allowed_namespaces は無変更、render の入力と宛先出力に影響。
- **Expected Contract：** T75–80,313。承認された非空の文字列配列のみを許可し、null、型違い、重複、未知の形式は拒否する。
- **Actual Proposed Behavior：** null は拒否するが、配列であることを調べず反復する。object の場合は値ではなくキーが名前集合になる。set 化後の重複検査と DNS 検査は入力コンテナの型を保証しない。
- **Concrete Failure Scenario：** 許可表の形式が配列から名前と真偽値の対応表に変わった際、値が否定でもキーだけで許可表検査に合う。独立承認の通過や実配置を意味しない。
- **Evidence：** L102 の反復、L143 の membership、F15 L67–71 が同じ helper を利用。候補文書 L6–9 は配列。正本の null は引き続き拒否。
- **Required Correction：** 既存の展開前に非空 list と各項目の厳密 str を要求し、型違いを既存の拒否経路に統一する。重複、予約名、アプリ対応の検査を維持。既存 Writer 境界外の編集は別判断。
- **Related Candidate / Dependency / Confidence：** C3・Flux tenancy との共通入力。高。

### SA02-C03｜E060 の種別が managed Argo に束縛されない

- **Severity / Candidate ID / 判定：** MEDIUM / RC02-N01 / Blocking（提案の比較範囲に不足）
- **Exact Path / Base Source Line：** `cicd/promotion/selection_contract.py` L440–445,806–846,854–857。
- **Patch Hunk / Function：** P684–700、`@@ -854,6 +891,18`。_operation_bundle の argo-render。
- **Expected Contract：** T78–79,309,313。managed_argo 選択と同じ Cluster の Argo Capability であり、Cluster ARN とは別の識別子を扱う。
- **Actual Proposed Behavior：** prefix と ClusterName、2区画、UUID の形は確認するが、CapabilityType と CapabilityName はともに区切り・空白以外の非空文字列。選択した種別との一致は比較していない。namespace と projects は別 Field。
- **Concrete Failure Scenario：** 同じ Cluster の別種別の形式適合 ARN が argo-readiness に誤記されても、ほかの確認値と証跡がその記録で揃えば、この条件自体は種別の矛盾を検出しない。実際に別種別が登録済みとは判断しない。
- **Evidence：** F01 L3379–3380 も広い capability path、F19 L846–882 は汎用 ARN。`infra/modules/argocd_capability/main.tf.json` L15–21,25–36,63–66 は type=ARGOCD だが configuration は null または合成 Fixture。出力の実際の大文字小文字や本番名の根拠ではない。
- **Required Correction：** 既承認の正規表現形式で識別可能な種別と対象の対応を比較し、正規のシリアライズや対象が未確定なら正の判定を保留する。Fixture の文字列を運用向け比較値に推測転用しない。
- **Related Candidate / Dependency / Confidence：** E060、managed_argo、独立登録契約。比較欠落は高、実 ARN 表記は未確認。

### SA02-C04｜子 Descriptor の mediaType は空でないことしか確認しない

- **Severity / Candidate ID / 判定：** MEDIUM / RC02-S02 / Blocking（既存不足。新しい世代比較の誤りではない）
- **Exact Path / Base Source Line：** `cicd/promotion/selection_contract.py` L584–603,713–738。
- **Patch Hunk / Function：** P630–640、`@@ -577,6 +599,10` 直後の無変更部分。_artifact_security。
- **Expected Contract：** T78,281。各 Descriptor の size、digest、mediaType を厳密に検査。
- **Actual Proposed Behavior：** size は非負の厳密 int、digest は SHA 形式だが、mediaType は str かつ truthy。外側 Manifest の4種制限は子には適用されない。
- **Concrete Failure Scenario：** config、layer または index 内の descriptor で mediaType が空白だけでもこの検査は成立する。raw digest が正確でも、記載された型の妥当性までは証明しない。
- **Evidence：** L591–599 の外側分岐と L600–603 の要素検査。L737–738 の strict JSON 読取は Media Type 検証ではない。
- **Required Correction：** 少なくとも空白のみ・不正構造を拒否し、用途別に承認済みの型契約がある箇所で厳密比較する。外側の4種を子の許可リストに流用しない。受理集合が未確定なら補完せず保留。
- **Related Candidate / Dependency / Confidence：** RC02-S03、Artifact、署名・Attestation の対象同一性。高。

### SA02-C05｜Flux 所有台帳の ID は型違いでも一致し得る

- **Severity / Candidate ID / 判定：** MEDIUM / RC02-S04 / Blocking（既存不足）
- **Exact Path / Base Source Line：** `cicd/promotion/selection_contract.py` L635–661,723–742。
- **Patch Hunk / Function：** P641–670、旧632/643付近。_bootstrap_security 内の無変更ループ。
- **Expected Contract：** T78–79,311。必須 ID は非空文字列、対象の identity と owner/uid/spec の台帳が一致すること。
- **Actual Proposed Behavior：** cluster_uid は厳格化したが Inventory の gvk/name/owner/uid は真偽評価のみ。namespace は digest への入力で、scope 別の型検査はない。全キー一致と台帳一致だけでは ID の型を保証できない。
- **Concrete Failure Scenario：** UID を数値として記録した Inventory に同じ型の台帳が添付された場合、正の数値は truthy で同じ digest が生成される。件数と重複検査はこれを除かない。
- **Evidence：** L655–661。L723–738 は付随 digest を裏付けるが ID の文字列型を検査しない。
- **Required Correction：** 所有台帳を作る前に必須 ID 全てで非空・空白のみ不可の厳密 str を要求する。namespace の扱いは既存の cluster scoped / namespaced の区別を保ち、未定義の null 規則を足さない。
- **Related Candidate / Dependency / Confidence：** Flux、protected-bootstrap、独立所有 Reader。高。

### SA02-L01｜Promotion のコード検査は現行 Producer の閉集合に依存

- **Severity / Candidate ID / 判定：** LOW / RC02-S03 / Non-blocking（固定 Source での実害は確認せず）
- **Exact Path / Base Source Line：** `cicd/promotion/promote.py` L171–186、`cicd/promotion/selection_contract.py` L968–992。
- **Patch Hunk / Function：** P751–785、`@@ -171,19 +171,56`。inspect_promotion。
- **Expected Contract：** T294–296。正当に得た Comparator コードのみを保持する。
- **Actual Proposed Behavior：** 形式、ソート、一意性と Q3/B10/B11 の3コードを再確認。M2A_PENDING は必須部分集合に含まれず、文字形式だけでコードの意味は識別できない。
- **Concrete Failure Scenario：** 将来、Producer のコード体系から M2A が欠落するか同形式の未知語が混じったとき、この再検査だけでは識別できない。現行コードは外部から結果行を受け取らない。
- **Evidence：** F01 L1227,1682–1701,4549,5148 から M2A を含む既存コードが供給され、F04 L978–992 が集合化する。現在の有効側から M2A が削除される根拠はない。
- **Required Correction：** 固定 Producer の必須コードと再確認側の前提を同期する。未知語を正規と推測したり欠落コードを補ったりしない。
- **Related Candidate / Dependency / Confidence：** RC02-S02、Profile/Security Comparator。固定集合への依存は高、将来の変更は未確定。

### SA02-U01｜JFrog 実行環境と出力完了

- **Severity / Candidate ID / 判定：** UNVERIFIED / RC02-S01 / 静的差分では Non-blocking、実運用受入は Blocking。
- **Exact Path / Base Source Line：** `cicd/github-actions/scripts/oidc.sh` L27–43,59–80,82–108。
- **Patch Hunk / Function：** P536–585、`@@ -66,15 +66,41`。jfrog_login / export_masked / registry_login。
- **Expected Contract：** T249–261。通信・解析・両値の出力完了、未知の書込結果を後続利用しないこと。
- **Actual Proposed Behavior：** bash・jq・curl に加えて当該 pipeline で python3 -I と標準ライブラリが必要。size_download の十進表現、受信制限の実効性は対象 curl に依存。2回の書込は一括確定ではない。
- **Concrete Failure Scenario：** 正しい応答でも実行環境が不足すれば出力前に停止する。第2書込が失敗すれば終了失敗となっても第1書込の残留まで否定できない。
- **Evidence：** L27,39–43 と P550–584。既存 github_token の header・jq の引数、runner の mask、ログ収集、失敗時の環境ファイル破棄は応答 parser では確認できない。漏洩があったとする証拠なし。
- **Required Correction：** 現行停止を維持。正式な環境・出力処理・後続拒否の保証が得られるまでは運用受入不可。今回の調査では実行確認も依存追加もしない。
- **Related Candidate / Dependency / Confidence：** X09/X10、runner。依存の存在は高、実挙動は未確認。

### SA02-X01｜独立 Mapping の正式供給なし

- **Severity / Candidate ID / 判定：** EXTERNAL_CONTRACT_REQUIRED / RC02-S01 / Patch 欠陥としては Non-blocking、認証は Blocking。
- **Exact Path / Base Source Line：** `cicd/github-actions/scripts/oidc.sh` L59–68,111–116。
- **Patch Hunk / Function：** P536–539、旧66付近。dispatch → jfrog_login。
- **Expected Contract：** T247,255–261,366。独立 Mapping がなければ事前拒否。
- **Actual Proposed Behavior / Concrete Failure Scenario：** 指定された3引数だけでは承認欄が空であり、正規の URL 等を与えても認証には進まない。仕様どおり。
- **Evidence：** §4.1 の2つの Workflow 呼出。ユーザー名・Group Scope・本番 TTL を JWT や response から補完できない。
- **Required Correction：** 現行 Patch では不要。X09/X10 の正式供給と独立承認を別条件とし、CLI に承認引数を増設しない。
- **Related Candidate / Dependency / Confidence：** Registry 認証、Promotion。高。

## 6. Cross-file Dependencies

|境界|接続と影響|
|---|---|
|F19 → F01 → F04|P5–39 の Catalog 追加と _compile の条件は F01 L345–373 の raw/canonical anchor と context 自己 digest の検査下。F04 L756,878 も同じ入口を通る。旧 Catalog のアンカーを据え置いたまま current 比較に使えない。historical の URL 互換は古い Catalog 証跡の自動免除ではない。|
|F01 → _operation_bundle → _proof|変更された個別 Binder 条件が選択された依存を拒否した場合、F04 の bundle 成功条件を満たせない。P397–433 の追加比較を含め、関連しない Edge の処理が無条件に全経路へ入るとは判断しない。P601–611 は Binder を置換せず、成功済みの raw と identity を再対応させる。|
|F04 → F05|内部 _validate_inputs の2呼出、_bootstrap_security の1呼出を同期。_bound_payload の Caller は Flux と current Argo。F05 は inspect_operation の公開引数と Operation Subject を用いる。生成失敗と片側比較失敗の処理は異なる。|
|F04 ↔ F11、F15、F16|F11 の sc._eks_destination は F04 と同時反映が前提。F15/F16 に server の変換を移植しない。F11 の Namespace 読取 helper は Flux も使うため変更時はそのまま影響する。|
|F06 と F05|認証候補と比較・計画は別段階。F05 が login 成功を保証するわけでも、F06 の受信検査が transfer / Admission を証明するわけでもない。|

関連する公開関数の署名の変更や新たな CLI はない。F04 は既存 re・sha・digest・check、F05 は既存 json・re と sc の内部 parser、F11 は既存 sc を使用する。目視範囲で新規の未定義参照、引用符・括弧・分岐・字下げの明白な破綻は見つからない。外部利用者や動的呼出先の網羅、構文成立、実行時 import の保証ではない。

## 7. Security and Regression Assessment

- **非活性維持：** M2a、Q3、Kustomize=false、DEV 制約および F04 L1019–1033 の最終拒否は残る。image-static 以外は current kind も要求する。比較成功と実行許可を区別し、旧版を代替にしない。
- **実際の停止点：** `kubernetes/gitops/projects/m2a-workloads.json` L3–8 は BLOCKED / null。両 `kubernetes/apps/{sample-api,data-workloads}/releases/dev.json` L3–7 は NOT_RELEASED / image=null。`infra/services/dev/ca-central-1/platform-addons/main.tf.json` L115–149,161–177 では E057–060 の該当 Producer 出力は BLOCKED / null。候補ファイルは実値でも承認でもない。これらを解除して C01 の整合性を示すことはできない。
- **差分と仕様：** C01 は1回の出力単体では専用宛先に一致するものの、既存の共有単位では矛盾する。C03 は追加照合の限界。C02・C04・C05 は既存からの不足。L01 は固定 Producer との組合せでは正規コードを保持。U01・X01 は外部前提。新たな権限付与、実際の漏洩・誤配信、署名検証成功を認める証拠はない。
- **既存 Guard 背後の欠落：** 正の証跡が供給されない現在も、型や宛先の不一致を「Guard があるため適合」とは扱わない。逆に仕様上の停止だけで正常系回帰と判断しない。

## 8. Remaining Unverified Items

|区分|未確定事項・受入限界|
|---|---|
|UNVERIFIED|Patch の独立 byte hash、実適用と全 resulting Blob、構文・実行・異常系の実挙動、Runner の Python/curl/jq・受信量・出力失敗時の保証。|
|EXTERNAL_CONTRACT_REQUIRED|X09/X10、正式な Mapping、TTL・Group Scope・Writer、実 Registry / Application snapshot、独立した発行者・署名・Attestation・Referrers 全件移送・Vulnerability 評価と実 Admission。|
|EXTERNAL_CONTRACT_REQUIRED|独立 UID・endpoint identity、Owner Review、Inventory と RBAC、Argo Capability の実識別・登録、承認済み C3、release と環境別実観測。|
|UNVERIFIED|STG/PROD での成功、実際の同時登録・同期、アンカー再発行後の正規 Evidence による成功。限定比較の範囲外。|

追加調査、一般 Web 調査、Patch 適用、Git 操作による取得・書込、テスト、Lint、構文検査、Import、Build、検証スクリプト、Terraform、CI/CD、実サービス・Credential 操作、Activation、実装・権限変更はいずれも行っていない。独立報告の原本のみ作成。

## 9. Acceptance Criteria Evaluation

### 9.1 固定格納 Manifest 12件

R の Push 後の受入12行はすべて **NOT_APPLICABLE_PREIMPLEMENTATION**（下表 N/A）。新 Commit、親・Message・Actor・排他・Push 回数・非発火・権限の終了等も同じ扱い。Base 目視は格納判定でない。

|ID|Path|格納|
|---|---|---|
|F01|`scripts/ci/draft_interface_binding.py`|N/A|
|F03|`cicd/security-lake/configure_datadog_subscriber.py`|N/A|
|F04|`cicd/promotion/selection_contract.py`|N/A|
|F05|`cicd/promotion/promote.py`|N/A|
|F06|`cicd/github-actions/scripts/oidc.sh`|N/A|
|F07|`ops/lambdas/event_forwarder/forwarder.py`|N/A|
|F08|`infra/modules/event_integration_adapter/main.tf`|N/A|
|F09|`infra/modules/instance_schedule_controller/main.tf`|N/A|
|F11|`scripts/platform-bootstrap/render_workloads.py`|N/A|
|F12|`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`|N/A|
|F14|`cicd/appdynamics/configure_controller.py`|N/A|
|F19|`infra/catalog/interfaces/contracts.json`|N/A|

### 9.2 技術範囲と実行軸

19件のうち担当は5件。担当外14件は所在のみを示す。以下の「担当外」は合否や他者の完了を表さない。

|ID|担当|技術判定|
|---|---|---|
|R3-03-001|SA01|担当外|
|RC03-S01|SA01|担当外|
|RC03-S03|SA01|担当外|
|RC03-S04|SA01|担当外|
|RC03-S05|SA01|担当外|
|RC05-N01|SA01|担当外|
|RC05-N02|SA01|担当外|
|RC02-S01|SA02|PASS（応答比較）／認証 BLOCKED_EXTERNAL|
|RC02-S02|SA02|FAIL：C04|
|RC02-S03|SA02|PASS（現行結果の照合・保持）、L01|
|RC02-S04|SA02|FAIL：C05、共通 C02|
|RC02-N01|SA02|FAIL：C01、C02、C03|
|RC01-S05|SA03|担当外|
|RC01-S07|SA03|担当外|
|RC01-S08|SA03|担当外|
|RC04-S01|SA03|担当外|
|RC04-S02|SA03|担当外|
|RC04-S04|SA03|担当外|
|RC04-N02|SA03|担当外|

**実行検証：UNVERIFIED。** 今回の明示的禁止事項であり、成功を推定しない。5候補の静的対照、18の重点事項と関連する既存 Caller の確認を本書の範囲で実施。実装・受入権限を行使していない。

## 10. Final Recommendation

**CORRECTION_REQUIRED。** まず C01 の単一宛先と既存共有 AppProject の整合を Main/Owner に差し戻す。C02–C05 は既存の承認済み比較範囲で型・対象の曖昧さを除き、確定できない正規値は保留する。L01 は防御上の改善候補。U01・X01 を解消目的の Guard 緩和に使わない。10段階・19件・既存12ファイル・単一不可分 Commit の条件を変えず、本書による部分実装、別方式採用、Git 書込、Runtime 移行の承認はない。
