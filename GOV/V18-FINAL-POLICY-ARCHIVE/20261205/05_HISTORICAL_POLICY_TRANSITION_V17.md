# Historical transition to CI-first completion

> **Historical reference only. Not an executable policy, Writer approval, current security acceptance, or permission to reopen work.** The latest MASTER POLICY governs current decisions. Git main is the source-of-truth for current implementation; this evidence branch must never be merged with main in either direction.

Source: `AWS_Terraform_Portfolio_MASTER_POLICY_20261203_v17_0.pdf`, v17.0 pp. 1–13; unique transition, prior decisions and supersession mapping; remaining technical pages represented by v18.1 pp. 24–49.

Public-safe extracted text snapshot, not a byte-identical PDF, signed original, or layout-preserving transcription. Page order and identifiers are retained; extraction line breaks/control characters and irrelevant local-time labels are normalized. Statements such as “current”, “approved”, “required” or future dates below describe the historical source date, not a new authorization.

## Source page 1

```text
OPERATING STANDARD / CI-FIRST COMPLETION
AWS Terraform Portfolio
MASTER POLICY v17.0
詳細設計維持・実装完成優先・既存Git CIによる完成判定
現行単一正本 / 2026-12-03（[local time zone]）
Ownerの明示承認に基づきv16.0を置換する。詳細設計・対象機能・安全境界は維持し、完成条件と運用順序
を変更する。旧版の独自検証基盤開発を完成の必須条件から外す。
管理項目 現行方針
最終Goal PORTFOLIO_COMPLETE_CI：設計準拠の実装完了、既存必須CI成功、正式Merge、
main読戻し、未検証事項の明記。
設計Scope 20 Roots / 27 FU / 20 Cross Contracts / 32 Typed Root Inputs。120 Witnessは要求
Traceabilityとして保存。
実行経路 残存実装の確認・修正 → 統合 → 既存Git CI → 必要な修正・再CI → 保護されたMerge →
完成。
非必須化 V06独自Scanner資格化、OCI Observer、個別Witness実測、M7独立Emulator
Acceptance、独自Artifact検証基盤。
非交渉条件 追加費用0、実AWS/認証/State/実Deploy禁止、保護・必須CI・Security・License・安
全境界維持。
証跡 既存結果は不変。HOLD/NOT_TESTEDをPASSに置換しない。新たな実装・CI・公開は
別Decision。
改訂の意味
本改訂は品質の偽装や実AWS稼働保証ではない。IaCの設計準拠・CI検証済みSourceとして完成させる。実環境の
稼働性と旧独立検証の達成度は別の主張とし、未検証範囲を明示する。
Decision: OD-POLICY-CI-COMPLETION-17-01 / 基準原本：AWS_Terraform_Portfolio_MASTER_POLICY_20261201_v16_0.pdf（内
包・不変）
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 1 / 39
```

## Source page 2

```text
DOCUMENT MAP
文書マップ・優先順位
Section 内容 Page
01 完成条件・Scope 3
02 権限・安全境界 4
03 実装・統合・Agent運用 5
04 既存CI・保護・Merge 6
05 Security・依存関係・Artifact 7
06 旧Gateの移行と残存条件 8
07 A3/E072・設計差戻し 9
08 Witness・Evidence・完了判定 10
09 現在地・実行引継ぎ・計画 11
A 原本・Annex・旧条項との対応 12–13
B 継承詳細設計（原文参照） 14–39
優先順位（必須）
① 本文v17.0と新Annex 05が現行の実行・完成規範。② 継承した詳細設計は機能・構造・型・依存・安全な
Runtime契約に限り有効。③ 実際のGit、保護Ruleset、CI Run、承認済みDecisionは事実と実行権限の正本。④ 旧
版の実行順・検証必須化・Acceptance条件は履歴参照のみ。
旧Design Annex内のstart、Gate、Witness PASS、EXA、M7、独立資格化、正式Writer開始等は、v17.0の完成条件
と矛盾する限り旧運用として退役する。ただし、実使用・認証・デプロイ・秘密・保護・型・依存・Fail-closedの
技術条件は保持する。
本文の変更だけで実際のCIコードやGitHub Rulesetは変化しない。既存機構が旧運用条件を強制する場合は
§04の限定変更手続を適用し、Required Checkを回避しない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 2 / 39
```

## Source page 3

```text
SECTION 01
目的・完成条件
完成区分 成立条件
DESIGN DEFINED 原設計・型・依存・Owner・Riskが定義済み。動作実証ではない。
SOURCE COMPLETE 全27 FU/20 Rootの設計対象を実装。必須Source欠落・実装矛盾なし。環境依存
の未知入力は型付き・Fail-closed。
CI VERIFIED 最終統合候補の既存必須CI・Required Checkが正しい対象Treeで成功。実AWS
稼働の証明ではない。
PORTFOLIO_COMPLETE_CI SOURCE COMPLETE + CI VERIFIED + 保護された正式Merge + main読戻し +
README/制約・未検証記録。別Decisionで最終確定。
EMULATOR / AWS LIVE 既存Emulator証跡は任意の補助実績。M7独立Acceptanceは完成前提でない。
実AWS/EKS/本番稼働保証は対象外。
設計Scopeの維持
28 Parts相当、20 Roots、27 FU、20 Cross Contracts、32 Typed Root Inputs、37 Deploy Phases / 92 Edges / 33
Interfaces / 66 Predicates / 8 Profilesを維持する。120 Witness・221原契約行（既存台帳）・14 Resolution
Packages・旧42 Node/56 DependencyはTraceabilityを保持する。旧実行DAGを機械的に全実行する必要はない。
対象機能の削除、未実装を無効化で隠す行為、期待値の観測値への合わせ込みは禁止。既定で無効な機能や
Account/Region依存入力は設計のとおり扱い、実デプロイ可能と主張しない。
完了時の停止条件
設計準拠・必須CI・正式Mergeが成立し、具体的な必須Source欠落や実使用のBlocking Securityがなければ開発を
終了する。任意の追加検証、改善、Version探索は新規完成条件にしない。Azure、CloudFormation、MCP、実
AWS構築はScope外。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 3 / 39
```

## Source page 4

```text
SECTION 02
権限・非交渉条件
主体 権限と責務
Owner Scopeと完成方針の決定者。2026-12-03にCI中心の方針を承認。アカウント専用設定・認
証・Billing操作はOwner。
ChatGPT OD-DELEGATION-01の範囲でTask・Version・設計差分・公開・PR/Merge・判定を対象
別Decision化。通常判断の都度Owner承認は不要。
Codex 固定Base/Writer/Files/禁止/停止条件内で実装・統合・CI準備。明示許可時のみPush/PR/
CI。Self Reviewを独立Reviewとしない。
Claude ChatGPTとCodexで具体的課題を解消できない場合の最終Escalation。
絶対禁止・維持する安全境界
追加費用、実AWS Credentials/SSO/STS、認証付きAWS API、実Plan/Apply/Destroy/Import、実State操作、実
EKS/Kubernetes API、実Secret/Private Key、Registry Push、実Deploy/OIDC AssumeRoleは禁止。
最小権限、TLS、IAM/Network/Encryption/PKI、秘密をGit/State/CI/Logに含めない契約、既存Emulatorの
Fake-only隔離を維持。実AWS Fallback、Guard迂回、未承認Version採用、暗黙削除は禁止。
main直Commit、自動Merge、保護Bypass、Force Push/Merge/Delete、無断Ruleset変更、evidenceからmain
へのMerge/PRは禁止。
PD-20のRuntime Approval TTL 1〜900秒、一回消費、副作用前検証は維持。開発判断の委任はRuntime実行権
限でない。
既存必須CIや実効Security Control、License義務を緩和してPASSを得ない。既知Blocking Findingの無根拠な
Risk受容、架空承認・実測・PASSは禁止。
DecisionにはID、Authority、固定Base/Tree、Task/Files/Version、Writer、許可/禁止、根拠、Expected/終了条
件、期限・依存、結果を記録する。Policy改訂自体は実行AuthorizationやGate解除ではない。
• 
• 
• 
• 
• 
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 4 / 39
```

## Source page 5

```text
SECTION 03
実装優先・Agent運用
順序 実行内容
C1 現在地復元 最新main/evidence/review/integration、候補実Tree、PR/CI、既存Decisionと期限を確
認。完成済みは再作成しない。
C2 残存実装 全27 FU/20 Rootと詳細設計を照合し、実際の未実装・不足・矛盾だけ修正。非依存作業
をまとめる。
C3 統合 指定Writerが共有Catalogと全候補を統合。Source、Root、型、依存、Count、Tests、
完全差分を確認。
C4 既存Git CI 保護されたPR経路で既存必須CIを実行。新Treeに必要なCIだけ再実行。
C5 修正・Merge 実欠陥を修正、再CI、独立Reviewを必要箇所に限定。正式Merge・main読戻し。
C6 完成 §08の完了記録、READMEの範囲明記、完成Decision。任意改善を停止。
Preflightと有限処理
Taskは固定Base、Exact Writer/Files、変更理由、Expected CI、禁止、Hard Stopを明確化。既存の承認済み
Tool・Git資産を優先。必要な構文・差分確認は可だが、独立検証のためだけの大型取得や新Harness開発はしな
い。エラーを設計不足／調査不足／検証方法／環境制約／外部仕様の限界に分類する。前提不変の再試行禁止。
Agent運用
ChatGPTが方針・設計・公式Source・独立Reviewを担当し、Codexが実装・Git・既存CIを担当する。Codexの調
査不足をChatGPTが補い、検証不成立時は実行可能な代替方法を先に検討する。両者で解消できない必須課題のみ
Claudeへ。任意検証の不成立はEscalation理由にしない。
Model名・Token残量は実画面を正とし、定型処理Medium、実装Highを目安に最小Effort。重大Trust/CI/Security
変更のみ独立設計Review。追加共有0件を優先し、小さなEvidenceごとの公開を必須化しない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 5 / 39
```

## Source page 6

```text
SECTION 04
既存Git CI・統合・保護
既存CI資産 現行運用
PR Safety CI / static-contracts main PRのRequired Checkを維持。IMPACT/FULLの既存選定、高リスク/
全体統合はFULL。
Terraform offline CI fmt、locked init、validate、terraform test、既存Root/Module/Mock/
Contract。FULLと同等なら重複起動不要。
Integration Full / Trusted Premerge 実際に適用される保護済み経路・Rulesetを維持。旧integrationは無断退
役しない。
Emulator 3 Workflow 既存必須CIに含まれるTestはそのまま実施。別途代表実測・14条件・追加
Harnessを完成の前提としない。
保護された統合の原則
既存7 Workflowの閉集合・60分Hard Timeout・無料Runner・SHA Pin・最小権限・ALLOWED_TRIGGERS・no
bypassを維持。main PR Safety app15368 strict、Conversation Resolution、Linear History、既存integration
Rulesetの実適用条件を確認。旧CI floor 42 Steps / 38 Suites / 154 Expected Countsを削減する変更は本改訂に含
まない。
旧Q3/P1/P2/LANDを方針上の固定工程としては要求しない。ただし実コードには単一FU制約・300ファイル制約・
Protected Base登録等がある。実差分・現在のRulesetに適合する最小PR数を採用する。300超を単純緩和しない。
必要な先行Trust変更または安全な分割は対象別Decisionと独立Review。
旧独自GateをCIが強制する場合、まず具体的な条件を確認。新方針で非必須化された証跡のみの依存を、必要最小
限のレビュー済みガバナンス変更で整合させることを検討する。実効Security・Writer・Required Check・Test/
Expectedの削減や既存保護の無断変更は禁止。候補HEADを自己承認に使わない。
CI判定
Exact HEAD/merge Tree、Run/Attempt、適用Checkの成功・対象網羅・skip/取消/欠落の有無を確認。IMPACTを
FULLと称さない。現行mainのRequired Checkを満たす通常Merge（既存Squash契約等）を使用し、mainの最終
Treeと差分を読戻す。失敗は原因を修正し、同条件の再試行や無制限Correctionを行わない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 6 / 39
```

## Source page 7

```text
SECTION 05
Security・Artifactの通常管理
対象 現在必要な範囲
Terraform/Provider/Tool/Action 正規配布元、固定Version/SHA/Digest、既存Lock、通常の公式Advisoryと適
用される既存CI検査。新規採用は限定Decision。
Chart/OCI/JAR/Python 正式配布元・固定参照・License/NOTICE（適用時）・通常Security確認。設
計に必要な互換性をSource/公式仕様/既存CIで確認。
Release Age 既存production採用の14日条件維持。Age単独で安全としない。未信頼
Binaryを自由実行しない。
V06 / VERIFY / TQ 独自Scanner資格化、二経路Trust Bootstrap、全Layer・全Parser資格化等を
一律の完成前提にしない。通常の安全な既存Tool利用と対象別採用判断へ。
既知脆弱性の扱い（旧§30の安全条件を保持）
KEV掲載、または実CI/採用用途で成立し得るCritical/Highの攻撃前提を有する具体的Findingは実使用のBlocking
条件。修正版への変更を優先し、必要なら固定Subjectの公式Advisoryと使用経路からNOT_AFFECTED_SCOPEDを
評価する。Version文字列・未観測・Network制限だけで除外しない。
安全な代替がない場合は該当する実使用をBLOCKEDとし、設計で許された非Activate構成として残す。必須Source
が欠落する、または必須CIがBlocking Artifactを実行する場合は完成HOLD。任意の外部Runtime実証だけが不足す
る場合は未検証と明記してSource完成と区別する。
非Blocking Residual Riskは根拠と対象を記録。既存禁止Versionや失効したSecurity Recordを自動延長しない。全
世界のAdvisory、全Parser、全推移依存、全実行経路を一律に証明する独自プロジェクトは禁止。具体的Blocking
Findingの解消に必要な範囲だけ調査する。
V06の退役はSyft/Grypeの安全性証明を意味しない。現在のUNSAFE_LINK Guard、既存隔離、秘密境界は維
持する。危険な入力をGuardを迂回して解析しない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 7 / 39
```

## Source page 8

```text
SECTION 06
旧Gate・検証工程の移行
旧項目 v17.0での扱い
V06 / F11 V06独自資格化を完成必須から除外。HOLD / Exit 1 / 9 PASS・1 PARTIAL・1
HOLD、F11 LIMITED ACCEPTANCEを履歴保持。OCI Observer/Fixture/実Layer/
RPM WALの追加調査は停止。
B01 / A3 実装・Provider・設計契約は維持。実MWAA ImportやManaged Runtimeは未検証
で可。実使用のSecurity Blockerは§05適用。
B02/B03/V07 固定Root Identity 33/33の既存Receiptを利用。全Layer・独自資格化を一律要求
しない。正規Lock/License/Security・実使用条件は残る。
B04/B05/B09/D-04 Account/Region/IAM/PKI/Network/Site/FQDN等の設計・型・Fail-closedを保
持。未知外部入力・実効Readbackは未検証。
B06 Glue 40 Class静的Identity限定受入。Lenses Scanner 3件、94 Finding、Worker
Classloader/ABI/RuntimeのHOLD維持。Managed Workerの実測を完成前提にし
ない。
B07 / CORE / TQ 既存CIの実行閉包・固定Pin・具体的Security Blockerを解消。限定候補8件は正式
PASSにしない。別個の広範な資格化は非必須。
B08 / M0-02 歴史的制約を保持。現行PDF同一性と旧原本真正性を区別。
V01/V02/VL01 / RT/NP/EMU 設計・既存必須CIに必要な制御は維持。独立Runtime/Live/Emulator実測、旧
Witness個別受入は完成前提から除外。
OD08–13 / EXA / Q3 / P1/P2 旧Evidence-only工程は退役。実装、Writer、保護・CIに不可欠な要件のみ§03–
04に写像。
旧Gateの状態をCLOSED/PASSに変更しない。完成判定への適用範囲を変更する。実行・採用・デプロイに必
要な既存安全Gateは正式な対象別Decisionなしに解除されない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 8 / 39
```

## Source page 9

```text
SECTION 07
残存設計・A3/E072の扱い
全体再設計は行わない。既存詳細設計から実装できる範囲はそのまま実装する。実装時に見つかった具体的な契約
不足・矛盾のみ設計差戻しする。
課題 実装時の扱い
E071 / E072 既存Interfaceを維持。MWAA環境/Execution Role/DAG Bucketとdbt Namespace/SA/
Image Digest/Pod Roleを同一Scopeに拘束。E072 Producer BLOCKED/null、
Consumer INPUT_REQUIREDの既存状態を捏造で解除しない。
DAG登録 Builderのみでは登録されない。既存設計に沿ったDiscovery経路とMetadataの型/入
力/世代/検証を実装候補として具体化。E071/E072の承認済み入力なしでは登録/実行
をFail-closed。
配布契約 Trusted Input Binding → Immutable Deployment Package → DAG Discovery →
Runtime Activationを分離。READY_OFFLINEやpausedだけを実行許可にしない。
DAG/Metadataの部分同期・欠落・改変・失効に配慮。
Writer Producer C2/PR-C、Consumer A3/PR-A。data/dagsとdata-warehouseはA3候補。
platform-addonsはC2候補。正式Exact Writerは別Decision。
Provider Airflow 3.3.1/Python 3.12、既存156＋8＝164 PackageはMetadata候補。OAuthLib
High 2件HOLD。必要なPin/互換性・通常Securityを確認。実Importは完成必須でな
い。
その他 B05/NP-2B/RT/EMU等の不足は実際に設計Source/必須CIを阻害するもののみ修正。
独自実測の追加は不要。
E072の実行時Trust Anchor、IRSAの実効性、既存Serialized DAGの失効等は配布・実行条件として保持し、実AWS
稼働を主張しない。正式Gateを満たさないままRuntime Activationを有効化しない。
設計の実装不足を「検証不要」で隠さない。一方で、実AWS/MWAA/EKSを使用しない今回のScopeに対し、
Runtime実測を新たな必須条件として追加しない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 9 / 39
```

## Source page 10

```text
SECTION 08
Witness・Evidence・最終完成記録
120 Witnessの扱い
原ID、原要求、FU/Root、Cross Contract、Typed Input、TestとのTraceabilityを保存する。個別Witnessの独立実
測や正式PASSを120件すべて取得することは完成要件としない。既存CIの実行結果を同一対象へ写像し、Source確
認と実測を区別する。
記録状態 意味
CI_COVERED / SOURCE_REVIEWED 該当CIの実結果、または設計・Sourceの照合。異なる保証範囲を混同
しない。
NOT_TESTED / NOT_VERIFIED 実行時・外部条件・独立実測を行っていない／確認していない。
BLOCKED / HOLD / FAIL 既存の事実として保持。v17.0の非必須項目は完成適用外と別欄に記
録。
LIMITED ACCEPTANCE / FORMAL
ACCEPTANCE
既存Decisionで定めた対象と期限内のみ。拡大・再ラベル禁止。
Evidence・公開の恒久条件
EB01–12のpublic orphan evidence、append-only、既存Blob不変、通常Fast-forward、mainへのMerge/PR禁
止、Workflow非起動、EP01–04のnoreply/Privacy、LC01–06の適用License/NOTICE・公開不適格原本の保護を維
持。新規Evidence公開は必要な場合のみ別Decision。個別の小さな調査ごとにPublicationを行う必要はない。
CI原本はGit Run/Attempt/Tree/Log、最終SourceはGit Commit。非公開原本のPath/URI/Digest/Size/保持主体/可
用性を記録し、存在しない原本や独立再実行を主張しない。
完成Decisionの最小記録
最終main Commit/Tree、全27 FU/20 Rootの設計準拠・未解決Source課題の有無、適用必須CIのRun/Attempt、正
式PR/Merge、既知Security/未検証事項、READMEの公開範囲、実AWS未検証を記録する。旧V06/M7等のPASSは
要求しない。条件成立後にPORTFOLIO_COMPLETE_CIを発行し、開発を終了。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 10 / 39
```

## Source page 11

```text
SECTION 09
現在地・引継ぎ・計画
以下は2026-12-03の改訂時点に使用した直近確認/報告。実行開始時はGitおよびローカル原本を再取得し、固定値
を将来の事実にしない。
項目 直近状態
main（独立確認） 9eaf64c91d5732add30ccd8f6ac728db5699c437
review/m2a-full-draft（独立確認） 94462914b1937590cf4ff992bd75e5fbbcf3cd50
実装候補（Codex報告） 6c82df30e6a9d9e7d8909a5b892b0c42e5929349
Tree 54e24615373d59f6fd3d330cd2f3d531475ac3ca / 1,007 Paths / 27 FU / 20
Root / 162 Fragment
直近Review候補（未公開報告） 470d64e5d399cab7bf770d4f522eee9bb0759b1b
旧限定公開Taskは新方針の完成前提でない。原本保存、必要時のみ再
Decision。
既存結果 120 Witness OPEN（38にローカル証跡報告）、V06 HOLD、F11限定、OBS-02
ENOSPC・OBS-03 NOT_RUN、B01/B06/B07等HOLD。
期限（変更なし） OD-HO-06 / REG-R2：2026-12-04 16:25Z
CI-CONS-01 Security：2026-12-04 20:27Z
最初のTask（別Authorizationで開始）
全実装候補と設計の残存差分を一括確認し、実装に必要な不足のみ抽出。Writerと実際のCI/Rulesetに基づく最小
統合経路を確定し、必要なSource修正を進める。V06/OBS/Storageのためだけの追加Taskは停止。実際のCI実行に
必要な容量不足が起きた場合だけ対処する。
工数計画（非拘束）
23–45時間は前回の比較用概算。全体統合CIで重大な不具合や保護経路の障害がないことが条件であり、完了保証
ではない。設計差分の実量を取得した後に更新する。追加費用0・既存安全境界維持。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 11 / 39
```

## Source page 12

```text
SECTION A / 1
継承原本と優先順位
元のv16.0 PDF（71ページ）をバイト同一の添付原本として保持。元の9添付も全件バイト同一で継承する。新
Annex 05とManifestを追加し、旧Execution Contractは履歴として保持する。
添付原本 v17.0での位置づけ
01_Portfolio_Design_Specification.json 技術設計原本。変更なし。
02_Implementation_Task_Contracts.json FU/型/責務/依存等の技術契約。旧実行順・検証必須化
は退役。
03_Witness_Traceability.json 120要求とTraceabilityを維持。旧個別Acceptanceは非
必須。
04_Detailed_Domain_Design.html 詳細設計。変更なし。
FU_Draft_Packets_20261128.json 技術Scope/Writer候補の参照。旧開始条件は退役。
OD_PARALLEL_DRAFT_20261128.json 旧Draft運用履歴。現行権限ではない。
ANNEX_MANIFEST.json / ANNEX_MANIFEST_v16_0.json 旧原本の完全性記録。
05_Completion_Execution_Contract_v16_0.json 旧完成・実行契約。履歴のみ。
AWS_Terraform_Portfolio_MASTER_POLICY_20261201_v1
6_0.pdf
元のPDF全体。技術設計・安全契約参照と履歴保全。
05_Completion_Execution_Contract_v17_0.json 現行実行契約。 本文の構造化版。
ANNEX_MANIFEST_v17_0.json 現行添付のSize/SHA-256/Role（自己除外）。
baseline_pdf_sha256は旧PDFのDigestであり、外側の現行PDFのDigestではない。新Manifest自身は自己Hash対
象から除外する。
v16.0 baseline SHA-256: 99c694d8b9bd516f63f9d5c11d666ebed412e4aa62f50e54cbc69defae7d94c6
11,743,873 bytes / 71 pages / 9 original attachments
次頁の旧条項対照および後続の原文参照ページは、設計の保持と実行規範の置換を明確にするためのもの。
原文ページの旧Gate/Witness/実測要求を単独の実行根拠にしない。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 12 / 39
```

## Source page 13

```text
SECTION A / 2
旧条項との対応・変更管理
v16.0 旧条項 v17.0 現行規範
§01, §08, §20, §20-A, §32–33 §01/03/04/08：完成条件、実行順、最終Acceptanceを全面置換。M6+M7
の旧必須化を退役。
§02–06, §10, §26–27A §02/03/05/08/09：安全・権限・原本・公開を継承。Agent、手順、独立
検証範囲を簡素化。
§07/07-A, §23-P Gitの受入済み基盤は保持。旧Snapshotは履歴。§09で現在地を復元。
§09, §11, §28–31 §05/06：CORE/VERIFY/TQ、旧Gate、独自Scanner/Artifact資格化を実使
用の通常管理へ。具体的Blocking Security、安全境界は保持。
§12–17 Target Architecture、Module/Root/State/Ownership、IAM/Encryption/
PKI/Network/Runtime/REST/Data/Operationsを技術設計として継承。実
測義務は置換。
§18–18I §04：既存CI/Writer/Ruleset/Trustの実効制約を保持。固定P1/P2工程は
退役。無断保護変更やCheck削減は禁止。
§19–19A Emulator設計・Fake-only安全境界と既存証跡を保持。独立M7実測/
Ledger再開発は完成前提外。
§21–23/23-R, §24–25 27 FU、20 Cross Contracts、32 Typed Inputs、設計原本・追加Deltaを保
持。個別120 Witness Acceptanceは§08へ。
§A/旧Annex 05 本§Aと新Annex 05を優先。旧Annex 05は履歴。
原文参照ページの使い方
後続26ページは旧PDFの§12–17、§21–23、§24–25を見読用に配置。各頁の旧番号は原本参照用。旧検証・
Gate・必須実測の文章が残っていても、現行実行/完成方針は本書の先頭13ページに従う。全71ページの原本は添
付で確認できる。
変更管理
今後は詳細設計の具体的な矛盾・実装不足・既存CIの不具合・Blocking Securityのみ修正。設計Scope拡張や任意
検証基盤構築は新規完成条件にしない。旧結果を上書きせず、Gitの実行状態と現行Policyを区別する。
AWS TERRAFORM PORTFOLIO / MASTER POLICY v17.0 EFFECTIVE 2026-12-03
MASTER POLICY | CI-first completion 13 / 39
```
