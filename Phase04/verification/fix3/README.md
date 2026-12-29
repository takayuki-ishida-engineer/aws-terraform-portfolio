# Phase 04｜fix3 再検証の証跡

R3への追加是正（2ファイル）に対する再検証。今回の対象 7 IDの結果は 成功 4、未実施 3。引き継いだ 58 IDは再実行していない。

## 対象

- 対象Commit `4e41ceff5fa37c3cc4c2a3e2fde3d0d7c9a80169`、Tree `9d611d5384c6f37a340405a79638b481552b442b`、比較元main `35751afb7f3a4fbc5950687b34f8c6264ab847c4`
- 実行 2026-12-29T00:27:07+00:00 〜 2026-12-29T00:30:41+00:00
- 範囲と件数の根拠: 検証パッケージの `data/scope.json`（SHA-256 `db944ce942e0f0931c46e9e9bf6e4c65a43476f75480f78e093eb8f4cfbebbd1`）
- 以前の結果: [first](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/dc158afffa3219bc7d7dc6f843a3427176f5cbb6/Phase04/verification/first) ・ [fix1](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/dc158afffa3219bc7d7dc6f843a3427176f5cbb6/Phase04/verification/fix1) ・ [fix2](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/dc158afffa3219bc7d7dc6f843a3427176f5cbb6/Phase04/verification/fix2)（どれも変更していない）

## 原本と公開版

- [ORIGINS.csv](ORIGINS.csv): 原本と公開版のSHA-256、伏せた箇所の数。`identical` は無加工。`withheld` は公開していないファイルとその理由。
- 実行環境のパス、ホスト名、利用者名、メールアドレス、ネットワークアドレス、12桁の番号を記号に置き換えた。判定、件数、エラーの意味は変えていない。
- 公開 16 ファイル、非公開 0 ファイル。空のログ、内部の進行管理ファイル、作業コピー、取得した資材は対象外。
- 生の evidence.tar.gz は公開しない。SHA-256は `a542b00ac5a3ab8550b0bb60373d58f7e36496f1e8f6ec863a3fc0372de93134`。
- [SHA256SUMS](SHA256SUMS) は、自身を除く全ファイルを対象とする。

これはローカルのオフライン結果で、GitHubの必須CI、独立レビュー、Owner承認の代わりにはならない。
