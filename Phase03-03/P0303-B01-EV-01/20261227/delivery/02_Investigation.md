# 調査記録　B-01の実在性と解消可否

2026-12-27 UTC　P0303-B01-01　調査担当 Codex

**推奨は「問題あり」。** 上流パッケージの版で該当する勧告を確認した。加えて、起点の内部配布契約には、PR22の追加ソースを安全に渡す経路がなかった。AWSが管理する個別環境への適用は証拠不足。内部の防御はソースに反映したが、外部条件を解除できる情報は得られていない。

## 判断を分けた根拠

- **T08 外部要件**　[外部条件台帳 L25–37](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/12eca54f7b904f36a8ac710db088307539dab2cc/infra/catalog/external_prerequisites.json#L25-L37) のB-01と [同 L1005–1020](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/12eca54f7b904f36a8ac710db088307539dab2cc/infra/catalog/external_prerequisites.json#L1005-L1020) の `mwaa_version` は、修正済み管理版または対象ごとのAWS修正根拠、確定constraints、隔離試験、独立審査を要求する。曖昧な値はHOLD。A3の契約 `docs/step3/pr-a/A3/m2a-contract.json` L46–69、L120–134も候補3.3.1、値null、BLOCKEDの位置付け。
- **T09 内部不足**　起点ではv1のCodeはdbtの3件。PR22が加えた2つのPythonとJobConfigを送る権限・設定の独立認可・切替確認が不足。ファイルだけ存在しても従来の読取は無入力と同じ扱いになり、JSONの重複キーは後勝ちだった。仕様上の一致と業務・権限上の認可を分ける必要があった。[変更と引継ぎ](03_Implementation.md)を参照。
- **判断規程**　管理正本v33 R5（OD-POLICY-V33-01、2026-12-25T03:17:56Z）L641–645とAGENTS.md L49–62。Productionの公開後14日、公式配布、真正性、Lock、License/NOTICE、重大な既知事象、互換性を維持。実使用で該当するCritical/HighまたはKEVはBLOCKING。今回の保留理由は具体的な勧告とB-01固有の不足。通常の変更に網羅調査を追加要件化しない。

### AUD-90の追跡

依頼添付 `Evidence/AUD-90.csv` の `findings/AUD-90@866` は旧表の449行に由来し、`03_Witness_Traceability.json#/findings/89`、Airflow 3.3.1、OSV再照合・constraints・AWS backport、AC-14、OP-13、PL-29／RM-A033を指す。`R5/B260@651` はRM-A045、`od_r/OD-R10@971` はサービス・候補版維持、代替禁止と隔離試験の境界を指す。先行R5aの `06_Trace/Keys_548.csv`（SHA-256 `ce192d8f5cfe4fe2416ed5f4b05b1c865700799644b44c28eebc586472a938f5`）にもAUD-90と外部条件が残る。指定リポジトリの参照可能な履歴・A3契約と手元の提供資料には当時の列挙を確定できる原文がなかった。旧評価 `SATISFIED_WITH_EXTERNAL_BOUNDARY` を解除に読み替えない。今回比較したCVEは別の集合。

## 管理版と公開ソース

以下の資料IDは [sources.csv](public/sources.csv) の取得UTC、URL、応答サイズ、SHA-256で追跡できる。公開情報の読取りのみ。AWS APIの実行、アカウント参照、サポートへの送信、依存物の実行・インストールは行っていない。

|観点|確認したこと|証明できないこと|
|---|---|---|
|地域・時点|[AWS版表](https://docs.aws.amazon.com/mwaa/latest/userguide/airflow-versions.html)、[提供告知](https://aws.amazon.com/about-aws/whats-new/2026/09/amazon-mwaa-apache-airflow-3-3-1/)、[地域表](https://docs.aws.amazon.com/general/latest/gr/mwaa.html)。上流3.3.1の公開は2026-08-12、MWAAは2026-09-01、Python 3.12。全対応地域で提供、Canada (Central) を含む。取得時の上位行は3.3.1。|特定の環境がこの版か、リージョン内で実際に稼働中のイメージのビルド番号・個別パッチ・Pythonマイクロ版。|
|更新|[AWS更新文書](https://docs.aws.amazon.com/mwaa/latest/userguide/update-environment.html) は更新時に最新の変更・セキュリティパッチを反映すると説明。版表は、選択版をアップグレードまで維持すると説明。FORCEDが既定、GRACEFULは旧workerの処理が最長12時間継続し得る。|個別CVEが常に自動修正されること、既存環境で更新が必須／不要なこと、修正の適用開始日、更新後の全workerへの反映。|
|告知範囲|`aws-history` の最新掲載は2026-12-22。`aws-bulletins-feed` の取得分26項目にはMWAAまたはAirflowを名指しする修正根拠を確認できず。|告知が全期間・全修正をカバーすること。未掲載から脆弱／安全のいずれも推測しない。|
|公開イメージ|[AWS公開ソース](https://github.com/aws/amazon-mwaa-docker-images/tree/08b0baaae1bdd8008ccef94f79dc0caff3625647/images/airflow) の参照commitは `08b0baaae1bdd8008ccef94f79dc0caff3625647`（2026-12-24）。3.3.1と3.4.1の非dev Python BOM、Dockerfile.base、制約を比較。|当該commitが管理サービスの対象ビルドであること。公開のDocker用資材は代替ランタイムにも実測値にも使っていない。|
|次版候補|Airflow 3.4.1はPyPIで12月11日公開。AWS公開リポジトリは12月14日に3.4.1を追加し、12月21日の [#688](https://github.com/aws/amazon-mwaa-docker-images/pull/688) でPython 3.14・Java 25へ変更。|管理サービスのca-central-1提供日、採用決裁、後方互換性。公開ソースに当該構成が現れて14日未満。上流単体の経過日数で代替できない。|

[同期説明](https://docs.aws.amazon.com/mwaa/latest/userguide/configuring-dag-folder.html) は、S3からscheduler・workerへのDAGフォルダ同期を約30秒ごととする。9件を同時に切り替える保証は確認できない。[startup](https://docs.aws.amazon.com/mwaa/latest/userguide/using-startup-script.html) の設定が新しくても旧workerの不在は証明できない。同期前の権限遮断と全件の独立照合が必要。

## 版・出所・ハッシュの照合

[constraintsの同一性](public/constraints_identity.json) に、タグ参照、tag object、commit、tree、blob、バイト数とSHA-256を収録した。各タグ経由の内容を、commit固定URLとGitHubのblob本文に照合した。下表はどちらも比較にのみ使用。

|Airflow / Python|上流ファイル|SHA-256|
|---|---|---|
|3.3.1 / 3.12|[18,628 bytes](https://raw.githubusercontent.com/apache/airflow/5cd5e7ad5dab9323050b467ef7318bd72b1098ce/constraints-3.12.txt)・696件の版指定|`ecc0b5b2902beb8a2127e8d38776a3d43a7bb5ea68cf86a1d77db1b16841c699`|
|3.4.1 / 3.14|[19,008 bytes](https://raw.githubusercontent.com/apache/airflow/0db7415e05dd06d5a91a177f7f9c8b0fdebd6040/constraints-3.14.txt)・709件の版指定|`671cc92176e5efa1b110da2026e0a40618759c491656bfdbb62c27f34f2d3d83`|

上流比較には公式constraintsに加えてPyPIの `apache-airflow`、同じ版の `apache-airflow-core`、要求される `apache-airflow-task-sdk`（1.3.1／1.4.1）を含めた。制約に載るだけでインストールされたことにはならない。公式constraints自身が後段のインストールまで固定しない旨を記載している。AWSの公開イメージ内の制約ファイルは注記などがあるため別のバイト列。3.3.1では版にも差がある。

|パッケージ|AWS文書 3.3.1|上流比較 3.3.1|AWS公開BOM 3.3.1|上流比較 3.4.1|
|---|---|---|---|---|
|Amazon provider|9.34.0|9.34.0|9.38.0|9.42.0|
|Common Compat|表に記載なし|1.18.0|1.22.0|1.23.1|
|FAB|3.8.0|3.8.0|3.8.0|3.12.0|
|Standard|表に記載なし|1.17.0|1.17.0|1.22.1|
|CNCF Kubernetes|表に記載なし|10.21.0|収録を確認できず|12.0.0|
|boto3 / botocore|表に記載なし|ともに1.43.56|ともに1.43.56|ともに1.43.117|
|urllib3|表に記載なし|2.7.0|2.7.0|2.8.0|
|Watchtower|依存物導入後2.0.1との説明|3.4.0|3.4.0|3.4.0|

- [AWS接続パッケージ表](https://docs.aws.amazon.com/mwaa/latest/userguide/connections-packages.html) の3.3.1欄に挙がる9種と、[依存物説明](https://docs.aws.amazon.com/mwaa/latest/userguide/working-dags-dependencies.html) を参照。AWS公開3.3.1のconstraints差分はAmazonとCommon Compat。BOMにはDuckDB provider 0.2.0も載る。KubernetesPodOperatorを使うdbtのproviderは実際の導入版と依存の証拠が必要。
- 公開DockerfileのPythonは3.12.16／3.14.11。Python.orgはそれぞれ2026-10-25、12-08公開。公表XZソースのSHA-256は [3.12.16](https://www.python.org/downloads/release/python-31216/) が `b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c`、[3.14.11](https://www.python.org/downloads/release/python-31411/) が `700b6544c39dab58dcde2d9358e77a3408995aa1bf9fa6eb51105432fe4e6335`。実行中のバイナリのハッシュは不明。
- [版表](public/packages.csv) は2組の公式・AWS公開制約・公開BOM・ガイドの和集合742名。[配布メタデータ](public/published_files.csv) は主要89組・405ファイル。取得時に公開から14日以上経過し、取得したメタデータ上で撤回表示はなかった。ハッシュは発行元の表示値。プラットフォーム違いのファイルを含み、インストール対象の確定や署名の検査は行っていない。
- Apacheの3.3.1／3.4.1とAWS公開リポジトリのLICENSE・NOTICEのURLと本文ハッシュは `apache-license*`、`apache-notice*`、`aws-lic`、`aws-note` に記録。AirflowはApache-2.0。公開BOMではpsycopg群のLGPL、text-unidecodeの複数ライセンス表示などもあり、実際の配布範囲、各ライセンス選択・通知義務、真正性は個別に確認が残る。実際の依存Lockは生成も採用もしていない。

## 公開勧告の比較結果

[Apacheの一覧](https://airflow.apache.org/security/) と [RSS](https://airflow.apache.org/security/index.xml) は同じ266個のCVE ID。RSSの更新は2026-12-16 15:49:28 UTC、収録されていた最終公表日は12月14日。Apacheの対象パッケージ別320行と、urllib3メンテナの3件を [CVE_by_package.csv](public/CVE_by_package.csv) にまとめた。個別ページ単位で全件を取得した扱いにはしていない。照合当時のAWS管理環境、OS、全間接依存、新規公開分を網羅する調査ではない。

|比較構成|Airflow関連の版該当ID|うちCVE記録のCritical／High|追加のurllib3|この集合でのKEV|
|---|---:|---:|---:|---:|
|3.3.1 上流比較 699名|58|11／21|3|0|
|3.3.1 AWS公開BOM 217名|42|7／17|3|0|
|3.4.1 上流比較 712名|0|0／0|0|0|
|3.4.1 AWS公開BOM 223名|0|0／0|0|0|

同じCVEを複数パッケージで加算せず、比較列同士も合算しない。3.3.1の両比較の和集合でAirflow関係58件にurllib3の3件を加えた61件が[優先照会表](public/CVE_priority.csv)の対象。このうちCritical 11件、High 23件。3.4.1の0件はこの公表範囲・対象版の組合せに限った結果で、安全認定・配布許可・AWS提供の証明には使えない。

|主なID|比較と判断|
|---|---|
|[CVE-2026-82355](https://airflow.apache.org/security/cve-2026-82355/)|core 3.3.0以上3.3.2未満。3.3.1が範囲内。3.3.2は当該件の修正境界に限られる。|
|[CVE-2026-111421](https://airflow.apache.org/security/cve-2026-111421/)|core 3.0.0以上3.4.0未満。Apache Moderate、CISA-ADP 8.8 High。関連するCVE-2026-59242の修正境界3.3.1に達しただけでは解消しない。|
|[CVE-2026-101030](https://airflow.apache.org/security/cve-2026-101030/)|core 3.4.1未満。3.4.0もこの範囲に入る。|
|[CVE-2026-120352](https://airflow.apache.org/security/cve-2026-120352/)|FAB 2.0.0以上3.12.0未満。ガイドと公開BOMの3.8.0が範囲内。Apache Critical、CISA-ADP 8.8 High。認証方式、該当機能と管理側修正を確認する。|
|[CVE-2026-120353](https://airflow.apache.org/security/cve-2026-120353/)|Standard 1.17.0、CNCF Kubernetes 10.21.0、Common SQL 2.1.0、Common AI 0.7.0がそれぞれの版範囲内。CISA-ADP 9.8 Critical。上限は順に1.22.0、11.0.0、3.0.0、1.2.0未満。対象機能の利用有無は別途確認。|
|[CVE-2026-149051](https://airflow.apache.org/security/cve-2026-149051/)／[86467](https://airflow.apache.org/security/cve-2026-86467/)|Amazon providerの前者は9.34.0以上9.42.0未満、後者は9.38.0未満。9.34.0と9.38.0で該当性が変わり、9.38.0でも前者は残る。|
|[CVE-2026-68982](https://airflow.apache.org/security/cve-2026-68982/)／[76185](https://airflow.apache.org/security/cve-2026-76185/)|core 3.4.0未満とTask SDK 1.2.0以上1.4.0未満。Executor、チーム設定と実装版が必要。|
|[CVE-2026-97687](https://github.com/urllib3/urllib3/security/advisories/GHSA-8988-9cw3-xx77)／[97688](https://github.com/urllib3/urllib3/security/advisories/GHSA-gh4c-6fx4-qh6g)／[97689](https://github.com/urllib3/urllib3/security/advisories/GHSA-vxq7-64xx-v4gw)|urllib3 2.7.0。3件とも修正境界2.8.0。順にHigh、Medium、High。PyPIのGHSAとPYSECは別名として統合した。|

**SMTPの情報差。** PyPI・[OSV PYSEC-2026-4396](https://osv.dev/vulnerability/PYSEC-2026-4396) はSMTP provider 3.0.3にCVE-2026-49267を結び付けている。[Apache 49267](https://airflow.apache.org/security/cve-2026-49267/) とCNAは本体側のcore 3.2.2未満を示し、provider側は別の [41016](https://airflow.apache.org/security/cve-2026-41016/) で2.0.0以上3.0.0未満。件数はApacheの対象区分を使用し、OSV側の差を留保。該当機能を含む実ビルドの確認時に再照合する。

### 照合方法と限界

1. パッケージ名は大文字小文字をそろえ、`-_.` の連続部分をハイフンに統一。Apache記載の `from` を下限含み、`before` を上限除外、`through` を上限含み、特定版は等価、複数範囲は和として扱った。公開BOMは名称・版の記載を比較。記載なしは未導入の証明にならない。
2. CVE ProgramとOSVは版該当61件、旧版のKEV 2件、関連・情報差3件の計66 IDを個別照合。Apacheの重大度、CNA・CISA-ADPのCVSSは別列で保持した。OSVのGit範囲からPython配布版を推測していない。PyPIの別名は [release_advisory_aliases.csv](public/release_advisory_aliases.csv) に収録。
3. [CISA公式公開リポジトリ](https://github.com/cisagov/kev-data) の2026.12.23版1,867件を参照。mainとdevelopは同じ応答ハッシュ、Git blob `99e8752aa439fd63194b337641fd2dfa27876404` と一致。Apacheとの共通IDはCVE-2020-11978（1.10.10以下）とCVE-2020-13927（1.10.11未満）。いずれも両候補版は範囲外。CISA直配信URLと一部のNVDページはHTTP 403だったためその応答は根拠から除外した。
4. 識別値は取得した応答に対するもの。公開ページの更新、ミラーやキャッシュによる遅延があり得る。管理ビルドの欠落を公開BOMで埋めず、確認対象と未受領項目を[独立した受領候補](01_B01_Receipt_Candidate.md)に残した。
