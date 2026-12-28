# 実行手順（Runbook）

操作方法だけを定めます。権限、調査の制限、やり直しの回数、報告と終了条件は `03_Codex実行指示文.md` に従います。

## 1. 環境

| 項目 | 必要な条件 | 確認方法 |
|---|---|---|
| OS | Linux x86_64（Ubuntu 24.04を想定）、root | `preflight` |
| Python | 3.12（検証本体）。`p04.py` 自体は3.11以上 | `preflight` |
| CPU・メモリ | 4 CPU・8 GB以上を推奨。少ない場合は並列数を自動で減らす | `preflight` |
| 空き容量 | 12 GB以上 | `preflight` |
| ツール | git、curl、openssl、gpg、node、JDK 21以上 | `setup.sh` が不足分だけ導入 |

外部接続は `setup.sh` と `supply` でだけ使います。Codexの環境設定で、次の接続先を許可してください（GETだけ、認証なし）。

- `releases.hashicorp.com`、`www.hashicorp.com`
- `get.helm.sh`
- `github.com`、`release-assets.githubusercontent.com`
- `repo.maven.apache.org`
- `servicereference.us-east-1.amazonaws.com`（AWSの公開資料。AWS APIではない）
- Ubuntuのパッケージ配布元（`setup.sh` で不足分がある場合だけ）

エージェント実行中に外部接続を使えない設定の場合は、環境のセットアップ処理の中で `setup.sh` と `supply` を実行してください。`/tmp/p04` が引き継がれない環境では、エージェント実行中の接続を許可する必要があります。

## 2. 準備

ZIPのSHA-256を開始指示文の値と照合し、`/tmp/p04pkg` へ展開します。`ZIPのパス` は実際の保存先に置き換えます。

```bash
sha256sum ZIPのパス
```

```bash
mkdir -p /tmp/p04pkg && python3 -m zipfile -e ZIPのパス /tmp/p04pkg
```

```bash
cd /tmp/p04pkg/P04 && sha256sum --quiet -c MANIFEST.sha256 && echo MANIFEST_OK
```

```bash
bash setup.sh
```

```bash
python3 -B p04.py supply
```

`supply` は、同梱した履歴からmainを復元し、Commit・Treeを照合します。続いて、固定したSHA-256で外部資材を取得・照合します。何度実行しても同じ結果になり、取得済みの資材は再利用します。失敗した部分だけのやり直しもできます。

```bash
python3 -B p04.py supply --only files maven
```

```bash
python3 -B p04.py preflight
```

`fatal` に項目があると開始できません。`notes` と `blocked` は記録だけで、影響するIDだけが「実行不能」になります。

`gpg/gpgv are not the bytes that CI pins` の注意は、`CI-terraform` と `CI-closure` に関係します。この2件はGitHub runnerのGPG実体を固定値で確認するため、別の環境では「実行不能」になり得ます。固定値は変えないでください。同じ工程はGitHubの必須CIで確認できます。

## 3. 全検証

```bash
python3 -B p04.py run --background
```

```bash
python3 -B p04.py status --wait 300
```

- `status` は、`active=False` かつ `finished=` に時刻が出るまで繰り返します。`not started` と出た場合は開始できていないため、`/tmp/p04/runs/first/console.log` の `P04_STOP` の理由を確認します。
- 実行名の既定値は `first` です。
- 上限時間は検証IDごとに決まっており、超えた検証だけを終了して「失敗」とします。
- 終了コードは、0がすべて成功、10が成功以外を含む完走、2が開始不能です。

## 4. 中断したとき

```bash
python3 -B p04.py run --resume --background
```

- 完了した検証はやり直しません。IC-FU、IC-FU-TF、IC-PY、IC-TF、ADD-TFは、合格済みのファイル単位で続きから始めます。
- 途中だった検証は、残ったプロセスを終了してから新しい作業領域でやり直します。
- 環境を直した後に「実行不能」だけをやり直す場合:

```bash
python3 -B p04.py run --resume --retry-blocked --background
```

- メモリ不足で「実行不能」になった場合は、上のコマンドに `--cpus 2` を加えて並列数を減らせます。合格条件は変わりません。
- `/tmp/p04` が失われた場合は、`supply` からやり直します。`evidence.tar.gz` が残っていれば、`runs` だけを復元できます。

```bash
tar -xzf evidence.tar.gz -C /tmp/p04 runs
```

実行全体を止める場合は、`run --background` が表示したPIDを終了してから、残ったプロセスを終了します。結果とログは残ります。

```bash
kill -KILL 表示されたPID
```

```bash
python3 -B -c "import p04; print(p04.stop_leftovers(p04.Run(p04.Home('/tmp/p04'), 'first')))"
```

## 5. 結果の判定

| 結果 | 意味 |
|---|---|
| 成功 | 合格条件（終了コード、固定件数、ID集合、必要な出力、追跡ファイルの無変更）をすべて満たした |
| 失敗 | 実行して合格条件を満たさなかった。上限時間の超過を含む |
| 未実施 | 前提の検証が成功していない、または開始していない |
| 実行不能 | 資材、接続、GPG実体、メモリなど、環境の条件が満たされない |

結果は `/tmp/p04/runs/<実行名>/` に保存されます。

| ファイル | 内容 |
|---|---|
| `REPORT.md` / `RESULT.csv` / `result.json` | ID別の結果と、成功以外の詳細 |
| `logs/<ID>.attempt<n>.log` | 試行ごとのログ全文 |
| `cases/<ID>/cases.jsonl` | 試験1件ごとの結果 |
| `evidence.tar.gz` / `EVIDENCE.sha256` | 証跡一式とハッシュ |

原因は、自動生成のREPORT.mdではなく、`PROBLEMS_template.md` を複製した `PROBLEMS.md` に書きます。

理由が `harness:` で始まる実行不能は、このパッケージ側の不具合です。Codexは直さず、ログとともにPMへ報告してください。

## 6. 是正後の再検証

受領物は指示書の7章にあります。更新版パッケージを受け取った場合は、別のディレクトリへ展開し、`supply` を一度実行してから、そのディレクトリで以降のコマンドを使います。

公式認可リファレンスの取得から24時間を超えると、`CI-reference` と `CI-lambda_workload` は実行不能になります。その場合は先に取り直します。

```bash
python3 -B p04.py supply --only references
```

是正パッチは対象mainからの累積差分です。2回目以降の是正でも、同じコマンドで候補を作り直します。

```bash
python3 -B p04.py candidate --patch /tmp/fix.patch --expect-tree 期待TREE
```

```bash
python3 -B p04.py run --run fix1 --candidate --only ID1 ID2 --background
```

```bash
python3 -B p04.py status --run fix1 --wait 300
```

```bash
python3 -B p04.py report --runs first fix1
```

- `--only` は `IC-TF::infra/modules/vpc/tests/network.tftest.hcl` のように、試験ファイル単位でも指定できます。
- 前提の検証は自動で加わります。再検証一覧に指定がある場合だけ、`--with-dependents` を付けて後続の検証も加えます。
- 2回目以降は実行名を `fix2`、`fix3` と変え、`report --runs first fix1 fix2` のように、古い順にすべて並べます。
- `report` は、再検証の範囲に入っていない以前の失敗を「成功」にしません。

## 7. 検証の仕組み

- 検証は、同梱した全履歴から実行単位ごとに作る独立した複製の中で行います。HOME、一時領域、Provider cacheも分かれています。
- CI工程（`CI-*`）は、対象Commitの `.github/workflows/terraform-offline-ci.yml` から本文を取り出し、計画に固定したSHA-256と照合して実行します。手で写した本文は使いません。
- 結合契約（`IC-*`）は、Repositoryの検査関数を直接呼び、登録された試験を全件実行します。`integration_catalog.py run-contracts` を手元でそのまま実行すると、対象なしで終了コード0になるため、使いません。
- 検証中の `curl` は、取得済みの資材だけを返します。資材にないURLは失敗します。その他の通信を遮断する仕組みではありません。
