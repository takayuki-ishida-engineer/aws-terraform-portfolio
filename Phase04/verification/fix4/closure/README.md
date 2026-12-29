# Phase 04｜fix4-closure 再検証の証跡

R3b（N-01の是正、5ファイル）に対する再検証。今回の対象 10 IDの結果は 成功 10。引き継いだ 55 IDは再実行していない。

## 対象

- 対象Commit `6137b4e604a2134e1f2b12b53385c31c56df4150`、Tree `b16f92bbd48fa94ee26e6fc49e15a15d4c0c48ca`、比較元main `35751afb7f3a4fbc5950687b34f8c6264ab847c4`
- 実行 2026-12-29T01:47:54+00:00 〜 2026-12-29T01:51:46+00:00
- 範囲と件数の根拠: 検証パッケージの `data/scope.json`（SHA-256 `53f68322a1146b44501c0b6632f00eaf223401b65d60a6d29609a53416663228`）
- 以前の結果: [first](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/1410830f86f419b46c79f847d39cac3da3f4e8bd/Phase04/verification/first) ・ [fix1](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/1410830f86f419b46c79f847d39cac3da3f4e8bd/Phase04/verification/fix1) ・ [fix2](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/1410830f86f419b46c79f847d39cac3da3f4e8bd/Phase04/verification/fix2) ・ [fix3](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/1410830f86f419b46c79f847d39cac3da3f4e8bd/Phase04/verification/fix3)（どれも変更していない）

## 原本と公開版

- [ORIGINS.csv](ORIGINS.csv): 原本と公開版のSHA-256、伏せた箇所の数。`identical` は無加工。`withheld` は公開していないファイルとその理由。
- 実行環境のパス、ホスト名、利用者名、メールアドレス、ネットワークアドレス、12桁の番号を記号に置き換えた。判定、件数、エラーの意味は変えていない。
- 公開 16 ファイル、非公開 0 ファイル。空のログ、内部の進行管理ファイル、作業コピー、取得した資材は対象外。
- 生の evidence.tar.gz は公開しない。SHA-256は `2f58804b2b049190cdd6068321756aeeceb3152ae4eb944803e3fbdd7a27d292`。
- [SHA256SUMS](SHA256SUMS) は、自身を除く全ファイルを対象とする。

これはローカルのオフライン結果で、GitHubの必須CI、独立レビュー、Owner承認の代わりにはならない。
