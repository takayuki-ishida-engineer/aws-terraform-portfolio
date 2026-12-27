# Phase 03-03 B-01 調査・実装の証跡

**B-01 の正式解除は HOLD です。** このページでは、作業 `P0303-B01-01` の提出物を、Owner が `P0303-B01-EV-01` で許可した範囲で公開します。PM の最終判断、技術検証、採用、デプロイの承認は含みません。

## 調査結果を読む

| 資料 | 内容 |
| --- | --- |
| [調査報告書](delivery/02_Investigation.md) | 比較対象、判定の根拠、管理ビルドに関する未確認事項 |
| [CVE_by_package.csv](delivery/public/CVE_by_package.csv) | パッケージ別の公表範囲と比較結果。見出しを除く323行 |
| [調査・実装の完了報告](delivery/00_Report.md) | 当時の判断、ソースの識別値、引継ぎ事項 |
| [優先照会一覧](delivery/public/CVE_priority.csv)・[出典一覧](delivery/public/sources.csv) | 照会優先度と、当時の取得日時、URL、応答のハッシュ |
| [受領候補](delivery/01_B01_Receipt_Candidate.md)・[実装・引継ぎ](delivery/03_Implementation.md) | 未受領項目、実装範囲、残る判断 |
| [完全差分](delivery/git/complete.diff)・[前回のGitHub読戻し](delivery/git/github.json) | [実装コミット](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/a9343d561e68fcabc3fdc9478e9b9abe3a95a261) の記録 |

## 一括取得と照合

[提出時のZIP](P0303-B01-01-a9343d561e68.zip) は210,805バイトです。SHA-256 は `801a1a547d46d603504f887e16e20944068cb4715632fcc5a0585831e61579ec` です。[delivery/](delivery/) には同じ34ファイルを元の相対パスとバイト列のまま保存しました。CSVの文字コードや改行も保持しています。

1. 公開コミットを指定してこのディレクトリを取得します。ZIPだけを取得した場合は、展開前にそのSHA-256を上記と照合します。
2. ディレクトリ全体を取得した場合は、この場所で `sha256sum -c SHA256SUMS` を実行すると、[MANIFEST.json](MANIFEST.json)、[再配布目録](REDISTRIBUTION_INVENTORY.json)、案内、元ZIP、展開済み34ファイルを照合できます。[SHA256SUMS](SHA256SUMS) 自身は計算対象外です。
3. ZIPの展開先または `delivery/` 内で `sha256sum -c SHA256SUMS.txt` を実行すると、元の一覧自身を除く33ファイルを照合できます。元の一覧を含む34件のサイズとSHA-256は公開用MANIFESTにも記録しています。

## 公開前の自己確認（Mandatory Self Review）

- 指定ZIPのSHA-256、全メンバーのCRC、34件のパスとバイト列、元のハッシュ一覧を照合しました。差分と増分Git bundleは公開済みの実装を記録した資料です。実装ブランチの履歴はこの証跡ブランチに結合していません。
- 認証情報、署名付きURL、非公開の個人情報、実際のStateや保存済みPlanは見つかりませんでした。bundleにあるStateのファイル名はパラメーター化した文字列です。元コミットには公開済みのサービス識別子が含まれます。削除・マスキングはありません。
- 外部資料については当時の比較結果、識別子、版、URL、ハッシュ、ライセンス表示を収録しています。第三者の配布物、勧告本文、取得した生データ、依頼時の入力ZIPは同梱していません。依存物そのものの再配布条件や採用可否は前回報告のまま未確定です。
- 今回は証跡公開のみです。追加調査、実装変更、技術検証、CI起動、PR作成、Merge、実環境操作は行っていません。独立した査読者による公開物の照合は未了です。
