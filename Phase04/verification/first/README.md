# Phase 04 初回検証の引渡し（Claude向け）

段階Aの `first` は完走。**成功52件、失敗10件、未実施0件、実行不能3件、計65件**。初回の自動判定を維持した。段階B・C、是正、追加検証は未着手。独立レビュー、必須CI、Mergeの承認を示すものではない。

[全結果](REPORT.md) ・ [65件のCSV](RESULT.csv) ・ [原因とエラー原文の公開用コピー](PROBLEMS.md) ・ [環境](preflight.json) ・ [準備時の失敗記録](preparation.md)

## 対象と来歴

- takayuki-ishida-engineer/aws-terraform-portfolio の [対象main](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/commit/56c279229f909396e5d6ec8851717ed6e4bd586f)
- Commit `56c279229f909396e5d6ec8851717ed6e4bd586f`、Tree `accc21abf0d46094cd337281ff78c3044b0aa62f`
- Owner決定 `OD-P04-VERIFY-20261228-01` による段階A。今回の追加承認はCodexによる専用ブランチへの証跡保存と読戻しに限定。
- Phase04_Verification_Package.zip の SHA-256 は `74fd2d66f8b357ba28556fe1aa96c562b5e0f32e69a9b7973cd0d813a34f9936`。初回にZIPと[原パッケージの一覧](package/MANIFEST.sha256)を照合済み。
- [検証計画](package/data/verification-plan.json) の SHA-256 は `d84da362dad6262978bd8817560839b651b83e01fccbed84bddac4adf0803916`。Terraformの保存済みplanと区別するため、公開用コピーのみ data/plan.json から改名。内容は同一。
- [対象と順序](package/01_検証対象一覧及び実行順序.md) ・ [期待値](package/data/expected.json) ・ [実行手順](package/02_Runbook.md) ・ [当時の実行指示](package/03_Codex実行指示文.md) ・ [実行プログラム](package/p04.py) ・ [アダプター](package/adapters/) ・ [セットアップ](package/setup.sh)。参照用の抜粋であり、新たな実行権限は含まない。

## 環境と制約

2026-12-28 10:08:09〜10:50:33 UTC。Debian 13、Linux 6.18.64、4 CPU、16.0 GB、開始前空き30.6 GB、Python 3.12、非root。再開、実行不能の再試行、原因調査用の再現はいずれも0回。Mavenの資材取得だけ準備中に1回再試行した。

## 成功以外の13件

各IDから該当ログまたは準備記録を参照できる。環境に起因する失敗も初回の判定を保った。

| IDと証跡 | 判定 | 直接原因 |
|---|---|---|
| [CI-ci_policy](logs/CI-ci_policy.attempt1.log) | 失敗 | 比較元がNoneの状態で登録断片が存在し、base_fragments が拒否。75試験中3エラー |
| [CI-terraform](logs/CI-terraform.attempt1.log) | 失敗 | RUNNER_OS=Linux と RUNNER_ARCH=X64 の同時成立を確認できず拒否 |
| [IC-PY](logs/IC-PY.attempt1.log) | 失敗 | Nodeを検索できず、子プロセスの実行ファイルがNone。[該当ログ](cases/IC-PY/06d6c58dcafe45ff.log)・[ケース](cases/IC-PY/cases.jsonl) |
| [ADD-TF](logs/ADD-TF.attempt1.log) | 失敗 | edgeの入力に cloudfront_distribution.origin_client_cert_arn が欠落。[該当ログ](cases/ADD-TF/84148b60116c414c.log)・[ケース](cases/ADD-TF/cases.jsonl) |
| [ADD-PY-O1](logs/ADD-PY-O1.attempt1.log) | 失敗 | datadog_endpoint_binding.py 6行で integration_catalog を解決できない |
| [ADD-PY-S2](logs/ADD-PY-S2.attempt1.log) | 失敗 | identity_center_prerequisite.py 5行で integration_catalog を解決できない |
| [ADD-PY-S4](logs/ADD-PY-S4.attempt1.log) | 失敗 | control_readback.py 6行で integration_catalog を解決できない |
| [ADD-PY-S6A](logs/ADD-PY-S6A.attempt1.log) | 失敗 | test_certificate_parameter の読込中、origin_client_pki.py 8行で integration_catalog を解決できない |
| [ADD-PY-S6B](logs/ADD-PY-S6B.attempt1.log) | 失敗 | test_origin_client_pki の読込中、origin_client_pki.py 8行で integration_catalog を解決できない |
| [ADD-ENTRY](logs/ADD-ENTRY.attempt1.log) | 失敗 | offline_mock_unreviewed_infra で停止。P04-KI-01と一致 |
| [CI-closure](logs/CI-closure.attempt1.log) | 実行不能 | /usr/bin/gpg の実体がCI固定値と不一致 |
| [ADD-JAVA-1](supply/receipt.json) | 実行不能 | JDK 21以上がなくMaven資材準備に失敗。P04-KI-02は未確認 |
| [ADD-JAVA-2](preflight.json) | 実行不能 | 同じJDK不足でMaven資材を準備できず機能試験開始前に停止 |

## 未確認事項と再検証時の環境条件

- Javaの2件に個別試行ログはない。Surefire Provider 3.6.1の取得可否、8試験、jar生成はいずれも未確認。javacを含むJDK 21以上とMaven資材準備の成功が必要。
- CI-terraform の環境変数の個別値は未確認。プラットフォーム条件、CI固定値に合うgpg・gpgv、固定検索パス上のNode、OSツール導入に必要な権限が環境上の確認点。参照資料の有効期間はRunbookに従う。
- Phase 04引継ぎ前提および独立静的レビュー04-02の完了は未確認。是正内容と再検証範囲は未決定。

## 原本との対応と公開範囲

[原本対応表](ORIGINS.csv) は各原本のパス（/tmp/ 起点）、原本と公開版のSHA-256、加工種別と件数を記録。[公開版のSHA-256一覧](SHA256SUMS) は一覧自体を除く全ファイルが対象。README、準備記録、対応表、一覧は引渡し時に作成。

- runtime は非公開のPython配置先を `<PYTHON_RUNTIME>` に置換。userinfo は試験用URLの認証情報形式を除去し、REDACTED-USERINFO と記録。filename は検証計画のファイル名のみ変更。原本は維持した。
- evidence.tar.gz の原本は180,196バイト、307ファイル。SHA-256 は `22409dbd58b8285d4d4a872cde4ccb4e1d201d4a0f3752311b3d20ba5c5b1c4b`。内部パス、認証情報形式の試験URL、対象外の生ログを含むため公開せず、必要な記録を個別に収録。
- 成功IDの個別ログ、空のケースログ、全体コンソールと内部状態の重複記録、背景資料は対象外。Git履歴bundle、原ZIP、依存物、バイナリ、Provider、キャッシュ、作業コピーは収録しない。原パッケージのMANIFESTは省略したファイルも記載している。
