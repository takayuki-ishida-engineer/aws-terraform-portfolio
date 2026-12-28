# 問題報告（実行名: fix2）

CI-closure はパッケージが「既知」と判定した失敗。原因調査なし。IC-PY は以下の2ケースが失敗し、ID単位では「既知」の表示なし。

## 検証ID: IC-PY

- 結果（失敗・未実施・実行不能）: 失敗
- 期待結果: 指定27ファイルの全ケース成功、スキップ0、件数一致
- 実際の結果: exit 1 in IC-PY。ReuseTests.test_committed_source_agrees と RealTreeTest.test_the_closure_rules_reproduce_the_committed_contract が失敗。
- エラー本文（原文のまま、各例外箇所の抜粋）:

```text
AssertionError: Lists differ: ['region:new place:cicd/dependency-versions.json:ca-central-1'] != []

First list contains 1 additional elements.
First extra element 0:
'region:new place:cicd/dependency-versions.json:ca-central-1'

- ['region:new place:cicd/dependency-versions.json:ca-central-1']
+ []

AssertionError: {'bas[14419 chars]y': 'ca0342fd60f5d33d4f8ded84e33810810432e1c8'[114166 chars]e.'}} != {'bas[14419 chars]y': 'a3038e7d07f42507c686d46a7df627c63cb2417a'[114166 chars]e.'}}
Diff is 217277 characters long. Set self.maxDiff to None to see it.
```

- ファイルと行（1）: cicd/contracts/test_reuse.py 21行、cicd/contracts/reuse.py 87行、cicd/dependency-versions.json 1565–1567行
- 直接原因（1）: 3つの参照パス内の ca-central-1 が固定リージョンとして検出された。cicd/dependency-versions.json は infra/catalog/reuse.json のリージョン使用箇所に登録されておらず、空リストを期待した検査が失敗した。
- ファイルと行（2）: scripts/ci/test_dependency_proposal.py 254–259行、scripts/ci/integration_contract.json 551・1925行
- 直接原因（2）: scripts/local-workflow/run.py のR3のBlobとClosureに記録された旧Blobが異なり、再構成結果と記録が一致しない。
- 調査で見たもの: logs/IC-PY.attempt1.log 76–93・188–199行、cases/IC-PY/cases.jsonl と done.jsonl、上記Sourceとrun.pyのBlob。再現なし。
- 後で実施するための条件（未実施・実行不能の場合）: 該当なし。
