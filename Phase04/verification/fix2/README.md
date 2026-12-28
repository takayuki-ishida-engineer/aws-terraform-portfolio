# Phase 04｜fix2 再検証の証跡

R3の変更箇所に対する再検証。今回の対象 12 IDの結果は 失敗 2、成功 10。引き継いだ 53 IDは再実行していない。

## 対象

- 対象Commit `07b715ce75a464a651bd4e4dc990446152ae6fa5`、Tree `e9759b0acf6bb0454aec9aae5364126c4827f375`、比較元main `35751afb7f3a4fbc5950687b34f8c6264ab847c4`
- 実行 2026-12-28T23:42:54+00:00 〜 2026-12-28T23:51:27+00:00
- 範囲と件数の根拠: 検証パッケージの `data/scope.json`（SHA-256 `f541a349ed7623ec635e61b9942e0493892878fa7d3f3f0e697016e53d11896a`）
- 以前の結果: [first](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/e7cd62507e820faedcfc6ab6c0ec07e9bfd905f7/Phase04/verification/first) ・ [fix1](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/e7cd62507e820faedcfc6ab6c0ec07e9bfd905f7/Phase04/verification/fix1)（どちらも変更していない）

## 原本と公開版

- [ORIGINS.csv](ORIGINS.csv): 原本と公開版のSHA-256、伏せた箇所の数。`identical` は無加工。`withheld` は公開していないファイルとその理由。
- 実行環境のパス、ホスト名、利用者名、メールアドレス、ネットワークアドレス、12桁の番号を記号に置き換えた。判定、件数、エラーの意味は変えていない。
- 公開 25 ファイル、非公開 0 ファイル。空のログ、内部の進行管理ファイル、作業コピー、取得した資材は対象外。
- 生の evidence.tar.gz は公開しない。SHA-256は `7b9f1c8445e28ff54dc15ff9c3f29ce392bd0577be2b16276d3750ebf4fc0c48`。
- [SHA256SUMS](SHA256SUMS) は、自身を除く全ファイルを対象とする。

これはローカルのオフライン結果で、GitHubの必須CI、独立レビュー、Owner承認の代わりにはならない。
