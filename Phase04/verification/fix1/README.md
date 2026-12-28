# Phase 04｜fix1 検証証跡

2026-12-28 の [PR #147](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/147) 向け再検証21件はすべて成功。初回から採用した44件と合わせて65件成功、失敗・未実施・実行不能は各0件。今回の回収では再実行していない。**Phase 04-02のR3適用後の成否はこの記録から判定できない。**

[統合報告](REPORT.md) ・ [ID別結果](RESULT.csv) ・ [実行記録](result.json) ・ [問題報告](PROBLEMS.md) ・ [環境](preflight.json) ・ [ログ](logs/) ・ [ケース](cases/) ・ [原本対応表](ORIGINS.csv) ・ [公開版SHA-256](SHA256SUMS)

## 対象と環境

- 初回 [first](../first/) の対象は `56c279229f909396e5d6ec8851717ed6e4bd586f`。初回結果は成功52、失敗10、実行不能3、未実施0。
- fix1 候補Commit `3514d0f1eb8bb51f498ec3f0e30fdccd938a78d9`、Tree `dc117e266f96e64e415cf61c5df2b85a0c799a9f`。
- 検証パッケージ Phase04_Verification_Package_R2.zip の SHA-256 は `53b955dd979e35da6512eb50b1c83d47ec932c713bb48b225f5a59ef489afa85`。
- 2026-12-28 17:19:32〜17:24:54 UTC。Linux 6.18.64、非root、4 CPU、16 GB、Python 3.12、Node v24.24.0、JDK 21。CI-terraform と CI-closure は proot 経由で固定したGPGを使用。
- 回収決裁 `OD-P04-02-IMPLEMENT-R3-20261228-01`。保存先は証跡ブランチのみ。

## 読み方と制約

RESULT.csv の run 列は判定の採用元。first の44件は初回結果の引継ぎ。fix1 の21件は初回の失敗10件・実行不能3件と影響範囲8件。IC-TF は [operator_sign_in](cases/IC-TF/done.jsonl)、ADD-TF は [edgeのq1g_draft_contract](cases/ADD-TF/done.jsonl) の各1ファイルに限定。LIMの3件は既存ケースによる判定で、独立した試行ログはない。制約付きの機能や実環境操作は統合報告の対象外一覧を参照。

## 原本と公開版

統合 evidence.tar.gz の実測SHA-256 は `f0f7cd5bd0a445190765763485f7dfa4076660d5bd05ed61c95dd9550282c3d6`。報告済みの値と一致。[console.log](console.log) 末尾のハッシュと件数は統合前の21件分。統合後の65件の集計には REPORT.md と RESULT.csv を使用する。

原本対応表の source は検証作業領域からの相対位置。67ファイルのうち66件は統合アーカイブの内容と一致し、PROBLEMS.md は別保存の原本。加工は公開用コピーだけに実施。changes の java、fixture、terraform、work、python、system、proc は実行環境のパス、network はCIDRの置換数。判定は変更していない。SHA256SUMS は自身を除く全ファイルを対象とする。

内部情報を含む生アーカイブは公開しない。空のケースログ76件、内部進行管理ファイル、作業コピー、依存物、初回証跡の重複分は除外。回収対象の結果・環境・判定根拠に取得不能はない。
