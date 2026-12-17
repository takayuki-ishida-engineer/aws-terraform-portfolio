# Batch 11B-4 ｜ Codex専用適用指示 v1.2

**未発効・NO-GO**。本書を受け取っただけでは開始しない。旧v1.1の差分・Method C・Dots向け試験条項は今回の格納手順に使わない。下記の実行条件が正式に成立した後に限り、一人の指定Codexが適用と格納を行う。仕様・コードを補完しない。実装担当が選択する箇所はない。

## 1　固定開始点

- Repository takayuki-ishida-engineer/aws-terraform-portfolio
- Branch claude/preimpl-option-c-20261211（同名のorigin refのみ）
- Base 53b654884e472e1f8029566f771d23cb9a6ff5fb
- Parent 3851c3f6b6ff63f216780f6247ea702ced2748ae
- Tree ec57a5f387478c2b1dec6aad2b5e7db07ddbd8d6
- MASTER POLICY v19.1、Phase 02、DEVのみ。26 roots、6 KMS domains、M2a、Q3、Kustomize=false、既存Resource/State identity・Guard・Approval消費・非活性経路を維持する。

## 2　確定順序と不可分性

以下19件を順に既存Fileへ反映する。各行の両端と全行を単一Commitに含める。変更済みFileをBaseから再生成しない。1件でも不一致なら全体停止。部分Commit、担当判断による省略・追加禁止。具体的な編集内容は固定差分のみ。行番号はBase基準。F-IDは下表、R2等の過去資料番号は出典のみで取得不要。

|順|対象|編集先|不可分条件|
|---|---|---|---|
|1|I02-A R3-03-001|F19 F01|同一登録と現行世代照合|
|2|08 RC03-S05|F08 F09|両ProducerでCMK時のmanaged引数をnullに統一|
|3|08 RC03-S01/S04、09A RC03-S03|F01|1、2のIdentityを再利用。KMS Policyは不変|
|4|12 RC05-N01/N02|F12 F01|入力と検査を同期。共有Tableを旧版で受理しない|
|5|01 RC01-S05|F14|既存の比較と更新投影のみ。Host変更なし|
|6|04 RC01-S07/S08|F03|入力と既存Stage 2の拒否だけ。Secret、Approval、通知成功判定不変|
|7|05 RC02-S01|F06|既存の認証拒否を維持。応答検査だけ|
|8|06 RC02-S02/S03|F04 F05|ArtifactとPromotionの段階を分離|
|9|07 RC02-S04/N01|F04 F11|current ARNを両端で同期。historicalは隔離|
|10|10 RC04-S01/S02/S04、11 RC04-N02|F07|既存Reader、送信後不明、Claimを保持。新規Record開始条件のみ追加|

## 3　今回の除外

26件中7件を除外。RC01-S01/S04/S03/S06はF02の非委任・Secret前Subject依存。RC01-S09は正規Callerなし。RC04-S03/S05は真正な版供給・Baselineの実接続未成立。F02は参照専用。契約の移植、別Host、新Issuerで迂回しない。

先行保留RC01-S02/N01、RC03-S02/S06/S07、RC04-S06/N01、RC06-S01〜06、09B/Cは全て変更禁止。実Alarmタグ・Timestamp拡張、外部Reader、IAM、実Policy、Route、State移行、Config専用宛先、S3 Provider構造是正、OD-A01〜07追加差分、STG/PROD Root、12A/B、テスト・文書・依存・Workflow・管理正本は対象外。

## 4　固定Manifest

既存の通常ファイル12件。結果Blobは差分の設計値であり、実装済みの証拠ではない。ファイルの作成・削除・改名・属性変更・別Pathへの移植禁止。

| ID | Path | Base Blob | Result Blob | Mode |
|---|---|---|---|---|
|F01|`scripts/ci/draft_interface_binding.py`|`48786dbf77ed726cef88a743c07655ed88720d88`|`1b21c59b255a870b83c3d24850c8718453371d4d`|100644|
|F03|`cicd/security-lake/configure_datadog_subscriber.py`|`678a0c3c9d8436aa7e2fdd6caade688b09ad248a`|`6d81f65e3a0ce096ac514704b7506e158ef1c7b7`|100644|
|F04|`cicd/promotion/selection_contract.py`|`1a1a8a9204a18bfd679e033daf893b87057776cb`|`f570fc368437b3e240bb69fb9d655260055c6e3f`|100644|
|F05|`cicd/promotion/promote.py`|`ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc`|`795ed18934024d1e1ba00c1abd90de15e567be11`|100644|
|F06|`cicd/github-actions/scripts/oidc.sh`|`79997c10cd2245ac96a3cfc088842e19690bf398`|`621254b8236859ab75bf0bf68b92079998feaeab`|100644|
|F07|`ops/lambdas/event_forwarder/forwarder.py`|`74e3a6cd2c6553764a482395d69ca99fb379dfcd`|`9055ff76c223822f09c1be969ec9382d15359e92`|100644|
|F08|`infra/modules/event_integration_adapter/main.tf`|`4704e7cec8c9a1617d44fe8fba67f743207c2510`|`507e247237b3d60327b0c8bcc381a7a1668ca2a8`|100644|
|F09|`infra/modules/instance_schedule_controller/main.tf`|`a37e0092d8b9ece21893a1a50d61b33b467254a4`|`2770cfb28c225dd0ad863a427a5d9c0ddf3c3781`|100644|
|F11|`scripts/platform-bootstrap/render_workloads.py`|`e0eb77d2a49327e5fc1db996c05d9067c9aeb558`|`0761d9449e2ea09d35d0bfecff9663935339ea08`|100644|
|F12|`infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf`|`8a81feec58f1ab33984d0f6a1a6348076d7d7718`|`8fcdcb0b5773716c347e8d3f29320536dfec8cb8`|100644|
|F14|`cicd/appdynamics/configure_controller.py`|`caefd51f082fc8d31aa7bb97ac27fe33d2e926ae`|`1d016bbeb0d9ac14b753dd4bd9d82b0b6496f9f2`|100644|
|F19|`infra/catalog/interfaces/contracts.json`|`5f38760998952b373f42203e9913be0371cf1a4e`|`dcf525d2079823d728ded41968db1594cf9288f9`|100644|

## 5　実行の前提

- Ownerの新規Decisionが本書の版とSHA-256、下記Patch SHA-256、全12行、対象Branch、単一Actor、別のClaude Reviewer、UTC開始・失効、格納・停止条件を特定し、対象Actorの実行・Commit・通常Pushを明示許可していること。旧許可、方針承認、過去の成功は無効。
- 信頼済みBase側で12件のWriter/FU・保護条件、排他、兼務、O-02、該当するO-13/O-21、O-25維持、先行Branch継続、AGENTSの工程競合と検証延期が正式に解決済みと示されていること。自らの資格を自己発行しない。技術判断や権限判断が残ればSTOP。
- 支給済みの正式な作業領域だけを使う。認証開始、別環境への転送、clone、fetch、checkout切替、設定変更、別経路、再委譲は不可。既存制御を回避しない。

## 6　操作の順序

1. 既存の非機密な読取手段で対象Repo、originの唯一の取得・送信先、Branch、実Actor、実効権限・排他、保護、hook、現在のOpen PR 0件と自動実行なしを照合。Owner側の承認証跡で、適用時点のWorkflow、PR同期、外部連携が検証・CI・課金を誘発しないことを確認。不足・変更がある場合、実装担当による追加調査は禁止。
2. local HEADと対象remote refの双方が§1 Base、ParentとTree一致、Branchが指定先、worktree・index・untrackedがclean、対象12 Pathの実体・親がsymlinkでなく各BlobとModeが§4に一致すること。AGENTS.mdのBlobは f5fda22fc8c78bddb453b86b1359dde360608e56、infra/catalog/ownership.json は 6699e321f6fa61de519726fad7dc782f547cbba2。適用指示・保護の差異、filter・改行変換・hook等による追加書換えの可能性があれば停止。Git識別情報、範囲、格納結果の読取だけを許可。
3. §8のdiffフェンス内を先頭のdiffから末尾LFまで一字も変えず使用。添付の単独Patchは同一バイト列の転送用コピー。ファイルが添付されていればその原本を使い、本文と二重適用しない。非Repo領域の入力をSHA-256と長さで照合。欠落、切断、再整形、選択が必要な場合は停止。作業ツリー内に指示書やPatchを置かない。
4. Repo直下で標準入力に原文を与え、`git apply --index --whitespace=nowarn` を1回。§2の10段階は設計上の順序。F01は①③④、F04は⑧⑨を統合して各1回だけ変更する。これが明示stageを兼ねる。別のadd、手編集、3-way、reject、部分適用、自動補修禁止。
5. indexは§4の12行だけがMでResult Blob・Mode完全一致、未stage・未追跡なし。変更範囲を目視。条件、期限、権限、排他、Remote Base不変を再確認。差分の内容を改善・変更しない。
6. 単一親Baseの通常Commitを次のコマンドで1回だけ作成する。既存署名要件を維持し、恒久設定を変更しない。

```bash
GIT_AUTHOR_NAME='Takayuki Ishida' GIT_AUTHOR_EMAIL='353623640+takayuki-ishida-engineer@users.noreply.github.com' GIT_COMMITTER_NAME='Takayuki Ishida' GIT_COMMITTER_EMAIL='353623640+takayuki-ishida-engineer@users.noreply.github.com' git commit -m 'Implement Batch 11B-4 bounded source contracts'
```

7. Commit SHA、唯一のParent、Tree、Message、両Identity、全変更Pathと結果Blob・Mode、clean、Branch、origin、Remote Base、Actor・排他・有効期限・保護・PR・非発火を直前照合。すべて成立した場合は同じ承認単位で `git push origin HEAD:refs/heads/claude/preimpl-option-c-20261211` を必ず1回だけ実施する。途中Push禁止。
8. Push応答取得でGit操作を終了。成功後の照会はしない。失敗・不明も再送しない。実装者による独立監査は禁止。

## 7　共通停止・報告

どの段階でも不明・不一致・競合・制御拒否・想定外変更・期限切れ・費用発生の恐れで直ちに全体停止。失敗状態を保全。reset、stash、amend、rebase、force、再試行、別Branch、PR、Merge、hook回避禁止。ソース実行、テスト、構文検査、静的解析、Lint、format、Build、git diff --check、git apply --check、Terraform、CI/CD、Runtime、依存追加、Secret取得、State、Activation等は禁止。

既取得情報だけで NOT_STARTED / STOPPED_BEFORE_COMMIT / COMMITTED_NOT_PUSHED / PUSH_REJECTED / PUSH_UNKNOWN / PUSHED のいずれかを報告。Decision・Actor・Base・Branch、19件の適用有無、実際の変更Path、Commit/Parent/Tree、両Identity、Push回数・非機密応答、停止箇所と期待値・観測値、未処理、委任終了を含める。Push成功もSOURCE_COMPLETE・検証済みを意味しない。修正は別Decision、別Base、別Patch。

## 8　承認対象の固定差分

UTF-8 without BOM、LF、61211 bytes。SHA-256 `9a8008844ff3d51cc749e60b0c3dbf40bf9f537a14fdd9f7574c685e788c66ba`。

```diff
diff --git a/infra/catalog/interfaces/contracts.json b/infra/catalog/interfaces/contracts.json
index 5f38760998952b373f42203e9913be0371cf1a4e..dcf525d2079823d728ded41968db1594cf9288f9 100644
--- a/infra/catalog/interfaces/contracts.json
+++ b/infra/catalog/interfaces/contracts.json
@@ -8189,5 +8189,20 @@
       "projection": "helix-egress-allowlist-ref",
       "input_name": "comparison_only"
     }
+  },
+  "signal_contracts_v1": {
+    "cloudwatch.composite.primary": {
+      "owner": "observability",
+      "phase": "observability:signals",
+      "fu": "O2",
+      "kind": "cloudwatch-composite",
+      "metric_resource_address": "module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this[\"candidate\"]",
+      "composite_resource_address": "module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this[\"candidate\"]",
+      "r5_refs": [
+        "B194",
+        "B195",
+        "B198"
+      ]
+    }
   }
 }
diff --git a/scripts/ci/draft_interface_binding.py b/scripts/ci/draft_interface_binding.py
index 48786dbf77ed726cef88a743c07655ed88720d88..1b21c59b255a870b83c3d24850c8718453371d4d 100644
--- a/scripts/ci/draft_interface_binding.py
+++ b/scripts/ci/draft_interface_binding.py
@@ -48,7 +48,12 @@
     return _compile(*(strict_json((ROOT / path).read_text(encoding="utf-8")) for path in CATALOG_PATHS))
 
 
+_PRIMARY_SIGNAL = "cloudwatch.composite.primary"
+_SIGNAL_REGISTRY = {'cloudwatch.composite.primary': {'owner': 'observability', 'phase': 'observability:signals', 'fu': 'O2', 'kind': 'cloudwatch-composite', 'metric_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_metric_alarm.this["candidate"]', 'composite_resource_address': 'module.composition.module.observability_alarms.aws_cloudwatch_composite_alarm.this["candidate"]', 'r5_refs': ['B194', 'B195', 'B198']}}
+
+
 def _compile(contracts, dependencies, inventory):
+    require(contracts.get("signal_contracts_v1") == _SIGNAL_REGISTRY, "primary-signal-registry")
     payloads = {**contracts["interface_payload_schemas"],
                 "network-v1": contracts["network_v1_schema"], "network-v2": contracts["network_v2_schema"]}
     return (
@@ -1508,6 +1513,7 @@
             and inventory["notification_routes"] == routes == sorted(set(routes))
             and scope["account_id"] not in ("000000000000", "123456789012", "111122223333")
             and scope["project"] not in ("project", "myproj"), "notification-inventory")
+    require(set(routes) <= {"sns", "eventbridge"}, "notification-route-kind")
     roots = inventory["roots"]
     require(roots.keys() == {"observability", "ops-automation"}.intersection(profile["roots_selected"])
             and (not routes or "observability" in roots), "notification-roots")
@@ -1536,14 +1542,24 @@
             require((topic is not None) == ("sns" in routes), "notification-topic")
             if topic is not None:
                 observed(topic, "topic_name signal_id")
-                require(topic["signal_id"] == "cloudwatch.composite.primary" and signal is not None
+                require(topic["signal_id"] == _PRIMARY_SIGNAL and signal is not None
+                        and type(topic["topic_name"]) is str and 1 <= len(topic["topic_name"]) <= 80
                         and topic["topic_name"] != scope["project"] + "-dev-eventbus-ops", "notification-topic-owner")
+                require(re.fullmatch(re.escape(scope["project"]) + r"-dev-[A-Za-z0-9_-]{1,220}",
+                                     topic["topic_name"]), "notification-topic-name")
                 purposes.add("obs.alarm-topic")
             if signal is not None:
                 observed(signal, "name namespace metric_name dimensions threshold suppressor_arn")
                 require(signal["name"].startswith(scope["project"] + "-dev-") and signal["namespace"]
                         and signal["metric_name"] and type(signal["dimensions"]) is dict
                         and type(signal["threshold"]) is int, "notification-metric")
+                dimensions = signal["dimensions"]
+                labels = [signal["namespace"], signal["metric_name"], *dimensions, *dimensions.values()]
+                alarm = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:"
+                require(len(dimensions) <= 30 and all(type(v) is str and re.fullmatch(r"[!-~][ -~]{0,254}", v)
+                                                      for v in labels)
+                        and re.fullmatch(re.escape(scope["project"]) + r"-dev-[A-Za-z0-9_-]{1,220}", signal["name"])
+                        and len(alarm + signal["name"] + "-composite") <= 255, "notification-signal-shape")
             adapters = conf["event_integration_adapter"]
             if adapters is None:
                 adapters = {}
@@ -1556,7 +1572,7 @@
                 observed(adapter, "delivery_mode source_topic_arns source_event_rule_arns alarm_topic_arn queue_kms_key_arn "
                          "table_kms_key_arn log_kms_key_arn destination_host secret_metadata_sha256")
                 require(adapter["delivery_mode"] == "bmc_helix_v2" and adapter["source_topic_arns"] == []
-                        and len(adapter["source_event_rule_arns"]) == 1 and signal is not None, "helix-source")
+                        and adapter["source_event_rule_arns"] == [_helix_rules(scope)[1]] and signal is not None, "helix-source")
                 purposes.update(("obs.helix.events", "obs.helix.processing-dlq", "obs.helix.lifecycle", "obs.helix.function-logs"))
         else:
             _sec_shape(conf, "operations_design ssm_runbooks")
@@ -1586,6 +1602,9 @@
             if profile["flags"]["kms_mode"] != "customer_managed" or "kms" not in profile["roots_selected"]:
                 return False
             consumers[name] = dict(source_inventory_sha256=digest(row), purposes=sorted(purposes))
+    if helix:
+        require("eventbridge" in routes and "ops.notification-topic" in consumers["ops-automation"]["purposes"]
+                and "obs.helix.events" in consumers["observability"]["purposes"], "helix-routing")
     _sec_exact(plan["key_consumers"], consumers)
     return True
 
@@ -2573,9 +2592,14 @@
                                   envelope["approval_ref"], *envelope["evidence_refs"]}
     domains, suffixes, routes = set(), set(), []
     complete = True
+    helix = "optional.bmc_helix=true"
+    require(sum(r["selection_id"] == helix for r in payload["routes"].values()) == int(helix in selected),
+            "helix-route-count")
     for route_id, route in payload["routes"].items():
         selector = route["selection_id"]
         require(selector in selected, "egress-route-selection")
+        require(route["domains"] and (selector != helix or
+                (len(route["domains"]) == 1 and not next(iter(route["domains"])).startswith("."))), "route-host")
         if selector == expected:
             routes.append(route_id)
             if expected == "optional.bmc_helix=true":
@@ -2585,6 +2609,8 @@
         for domain, review in route["domains"].items():
             ref = review["evidence_ref"]
             suffix = domain.startswith(".")
+            require(type(ref) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}", ref)
+                    and len(domain.removeprefix(".")) <= 253, "domain-review-bound")
             require(domain not in domains and ref not in refs and review["suffix_approved"] is suffix
                     and re.fullmatch(r"[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}", domain),
                     "egress-domain")
@@ -2637,6 +2663,9 @@
 
 def _o23_paths(paths, private, payload):
     require(type(paths) is dict and paths.keys() <= private.keys(), "egress-route-inventory")
+    if not private or not paths:
+        return False
+    owners, private_tables, gateways = {}, {}, set()
     by_zone = {}
     for subnet, path in paths.items():
         az = private[subnet]["availability_zone"]
@@ -2647,6 +2676,12 @@
                               ("nat_gateway_id", "nat"), ("nat_ipv4_default_target", "igw")):
             observed[field] = path[field]
             require(re.fullmatch(prefix + "-([0-9a-f]{8}|[0-9a-f]{17})", path[field]), "egress-route-id")
+        require(private_tables.setdefault(az, path["private_route_table_id"]) == path["private_route_table_id"],
+                "zone-private-table")
+        gateways.add(path["nat_ipv4_default_target"])
+        require(len(gateways) == 1, "single-igw")
+        for field in ("private_route_table_id", "firewall_route_table_id", "nat_route_table_id"):
+            require(owners.setdefault(path[field], (az, field)) == (az, field), "route-table-owner")
         require(len({v for k, v in observed.items() if k.endswith("route_table_id")}) == 3
                 and observed["nat_subnet_id"] not in private
                 and observed["nat_subnet_id"] not in payload["firewall_subnet_ids_by_az"].values(), "egress-route-tables")
@@ -3549,14 +3584,91 @@
              Action=["kms:DescribeKey"], Resource="*")]
 
 
+def _topic_contract(body, scope, primary, sources):
+    account = scope["account_id"]
+    topic = body["topic_arn"]
+    statements = []
+    if sources:
+        allow = dict(Effect="Allow", Principal={"Service": "cloudwatch.amazonaws.com"},
+                     Action="sns:Publish", Resource=topic,
+                     Condition={"ArnEquals": {"aws:SourceArn": sources[0] if primary else sources},
+                                "StringEquals": {"aws:SourceAccount": account}})
+        if not primary:
+            allow["Sid"] = "HelixDispatchOnly"
+        statements.append(allow)
+    deny = dict(Effect="Deny", Principal="*", Action="sns:*", Resource=topic,
+                Condition={"Bool": {"aws:SecureTransport": "false", "aws:PrincipalIsAWSService": "false"}})
+    if not primary:
+        deny["Sid"] = "DenyInsecureTransport"
+        _sec_exact(body["subscriptions"], [])
+    else:
+        require(len(sources) == 1 and type(body["subscriptions"]) is list, "primary-subscriptions")
+        # The caller keeps primary access unavailable without an independent subscriber population.
+    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements + [deny]))
+    _sec_exact(body["publishers"], sorted(sources))
+
+
+def _fault_sources(scope):
+    prefix = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:" + scope["project"]
+    return [prefix + "-dev-alarm-helix-" + name for name in ("dlq", "backlog", "errors", "permanent")]
+
+
+
+def _helix_rules(scope):
+    prefix = scope["project"] + "-dev"
+    rule = "arn:aws:events:ca-central-1:" + scope["account_id"] + ":rule/"
+    return (rule + prefix + "-rule-helix-forward",
+            rule + prefix + "-eventbus-ops/" + prefix + "-rule-helix-dispatch")
+
+
+def _queue_contract(body, scope, lane, helix=True):
+    prefix = scope["project"] + "-dev"
+    account = scope["account_id"]
+    name = prefix + {"Q": "-sqs-helix", "PD": "-sqs-helix-dlq", "TD": "-eventbus-ops-dlq"}[lane]
+    base = "arn:aws:sqs:ca-central-1:" + account + ":"
+    arn = base + name
+    require(body["queue_arn"] == arn and body["sqs_managed_sse_enabled"] is False
+            and body["queue_url"] == "https://sqs.ca-central-1.amazonaws.com/" + account + "/" + name,
+            "queue-identity")
+    forward, dispatch = _helix_rules(scope)
+    deny = dict(Sid="DenyInsecureTransport", Effect="Deny", Principal="*", Action="sqs:*",
+                Resource=arn, Condition={"Bool": {"aws:SecureTransport": "false"}})
+    statements = [deny]
+    q = base + prefix + "-sqs-helix"
+    if lane == "TD":
+        deny["Condition"]["Bool"]["aws:PrincipalIsAWSService"] = "false"
+        if helix:
+            statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
+                Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
+                Condition={"ArnEquals": {"aws:SourceArn": [forward, dispatch]}}))
+    elif lane == "Q":
+        statements.insert(0, dict(Sid="HelixDispatchOnly", Effect="Allow",
+            Principal={"Service": "events.amazonaws.com"}, Action="sqs:SendMessage", Resource=arn,
+            Condition={"ArnEquals": {"aws:SourceArn": dispatch}}))
+        _sec_exact(body["redrive_policy"], dict(deadLetterTargetArn=q + "-dlq", maxReceiveCount=5))
+        _sec_exact([body[k] for k in ("visibility_timeout_seconds", "message_retention_seconds",
+                                     "receive_wait_time_seconds")], [185, 345600, 20])
+    else:
+        _sec_exact(body["message_retention_seconds"], 1209600)
+        _sec_exact(body["redrive_allow_policy"], dict(redrivePermission="byQueue", sourceQueueArns=[q]))
+    _sec_exact(body["policy"], dict(Version="2012-10-17", Statement=statements))
+
+
+
 def _notification_keys(info, docs, data, inventory, scope):
     root = data["consumer"]["root"]
     row = inventory["roots"][root]
+    _source_keys(data["payload"], scope)
+    require(info["edge_id"] == {"observability": "E033", "ops-automation": "E035"}[root],
+            "notification-edge-owner")
+    require((data["consumer"]["root"] in ("observability", "ops-automation"))
+            and row["resource_purposes"] == sorted(set(row["resource_purposes"])), "notification-owner")
     require(info["producer_generation_sha256"] == digest(_subset(data, "source_commit source_tree state_identity payload_sha256"))
             and digest(info["consumer_state_identity"]) == digest(row["producer_state_identity"])
             and info["source_inventory_sha256"] == digest(row)
             and sorted(info["bindings"]) == row["resource_purposes"] and info["bindings"], "notification-key-set")
     used, resources, unavailable = set(), set(), set()
+    shared_records = {}
     policies, additions, grant_sets, tables = {}, {}, {}, {}
     selected = {purpose for owner in inventory["roots"].values()
                 for purpose in owner["resource_purposes"]}
@@ -3568,6 +3680,7 @@
         signal = inventory["roots"]["observability"]["configuration_projection"]["observability_signal_design"]
         require(re.fullmatch(re.escape(prefix) + "-[A-Za-z0-9_-]+", signal["name"]), "alarm-name")
         alarms["obs.alarm-topic"] = [alarm_prefix + signal["name"] + "-composite"]
+        require(len(alarms["obs.alarm-topic"][0]) <= 255, "primary-alarm-size")
     if {"ops.notification-topic", "obs.helix.events"} <= selected:
         alarms["ops.notification-topic"] = sorted(alarm_prefix + prefix + "-alarm-helix-" + name
                                                    for name in ("dlq", "backlog", "errors", "permanent"))
@@ -3584,6 +3697,10 @@
             ref = item[field + "_document"]
             record = docs[ref]
             require(record["kind"] == kind and record["owner_root"] == owner, "consumer-document-owner")
+            if field in ("key_metadata", "policy", "grants"):
+                _sec_exact(shared_records.setdefault((kind, key_arn), record), record)
+            elif field == "resource":
+                require(ref not in used, "consumer-resource-reuse")
             used.add(ref)
             return record["body"]
 
@@ -3594,10 +3711,15 @@
         require(policy["key_arn"] == key_arn, "consumer-key")
         _sec_exact(policies.setdefault(domain, policy), policy)
         additions.setdefault(domain, {})
+        require(policy["base_policy"]["Version"] == "2012-10-17"
+                and type(policy["base_policy"]["Statement"]) is list
+                and type(policy["actual_policy"]["Statement"]) is list, "consumer-policy-format")
         grants = read("grants", "kms-grants-v1", "kms")
         require(grants["key_arn"] == key_arn and type(grants["grants"]) is list, "consumer-key-grants")
         _sec_exact(grant_sets.setdefault(domain, grants["grants"]), grants["grants"])
         base, actual = policy["base_policy"]["Statement"], policy["actual_policy"]["Statement"]
+        require(len(json.dumps(policy["actual_policy"], ensure_ascii=False, separators=(",", ":")).encode()) <= 32768,
+                "notification-policy-size")
         require(actual[:len(base)] == base and policy["statement_digests"] == sorted({digest(s) for s in actual[len(base):]}),
                 "consumer-key-statements")
         sids = [s["Sid"] for s in actual if "Sid" in s]
@@ -3644,6 +3766,9 @@
                 "obs.helix.function-logs": ("logs-group-v1", "log_group_arn")}[purpose]
             body = read("resource", kind, root)
             require(body[field] == arn and body["kms_key_arn"] == key_arn, "consumer-resource-key")
+            if kind == "sqs-queue-v1":
+                _queue_contract(body, scope, {"obs.helix.events": "Q", "obs.helix.processing-dlq": "PD",
+                                              "ops.transport-dlq": "TD"}[purpose], "obs.helix.events" in selected)
             if kind == "logs-group-v1":
                 require(arn == "arn:aws:logs:" + regional + "log-group:/aws/lambda/" + prefix + "-lambda-helix", "consumer-logs")
                 statement = dict(Sid="B11BNotificationFunctionLogs", Effect="Allow",
@@ -3657,6 +3782,9 @@
                              if purpose == "obs.alarm-topic" else prefix + "-eventbus-ops")
                     require(arn == "arn:aws:sns:" + regional + topic and body["publishers"] == alarms.get(purpose, []),
                             "notification-publishers")
+                    primary = purpose == "obs.alarm-topic"
+                    sources = alarms[purpose] if primary else (_fault_sources(scope) if purpose in alarms else [])
+                    _topic_contract(body, scope, primary, sources)
                     if purpose == "ops.notification-topic":
                         require(not body["subscriptions"], "notification-feedback")
                 # SNS/SQS resource policies do not establish KMS request conditions.
@@ -3681,6 +3809,7 @@
     for domain, policy in policies.items():
         base = policy["base_policy"]["Statement"]
         expected = dict(policy["base_policy"], Statement=base + list(additions[domain].values()))
+        require(len({digest(s) for s in actual}) == len(actual), "consumer-policy-duplicate")
         _sec_exact(policy["expected_policy"], expected)
         _sec_exact(policy["actual_policy"], expected)
         ids, covered = set(), set()
@@ -3688,6 +3817,8 @@
             _sec_shape(grant, "grant_id grantee_principal retiring_principal operations constraints")
             require(grant["grant_id"] and grant["grant_id"] not in ids and grant["grantee_principal"]
                     and grant["operations"], "consumer-grant")
+            require(type(grant["operations"]) is list and len(grant["operations"]) == len(set(grant["operations"]))
+                    and all(type(op) is str and op for op in grant["operations"]), "consumer-grant-operations")
             ids.add(grant["grant_id"])
             constraint, = grant["constraints"].values()
             name = constraint["aws:dynamodb:tableName"]
@@ -3753,6 +3884,8 @@
         require(payload["notification_routes"] == routes and _sec_hash(details["configuration_sha256"]) in hashes
                 and (topic is not None) == ("sns" in routes) == (details["topic_key_arn"] is not None), "alarm-topic")
         if topic is not None:
+            require(details["configuration_sha256"] == config["alarm_topic_design"]["configuration_sha256"],
+                    "alarm-topic-configuration")
             require(topic == "arn:aws:sns:ca-central-1:" + scope["account_id"] + ":" +
                     config["alarm_topic_design"]["topic_name"], "alarm-topic-owner")
         return payload
@@ -3762,7 +3895,7 @@
         design = config["observability_signal_design"]
         prefix = "arn:aws:cloudwatch:ca-central-1:" + scope["account_id"] + ":alarm:"
         metric, composite, suppressor = (details[k + "_alarm"] for k in ("metric", "composite", "suppressor"))
-        signal = "cloudwatch.composite.primary"
+        signal = _PRIMARY_SIGNAL
         require(details["signal_id"] == signal and details["notification_routes"] == routes
                 and details["configuration_sha256"] == design["configuration_sha256"]
                 and design["configuration_sha256"] in hashes, "notification-config")
@@ -3774,6 +3907,8 @@
                    arn=prefix + name, period=60, evaluation_periods=3, comparison_operator="GreaterThanThreshold",
                    statistic="Sum", treat_missing_data="missing", actions_enabled=False))
         _sec_shape(suppressor, "arn name owner_receipt_sha256")
+        require(type(suppressor["name"]) is str and 1 <= len(suppressor["name"]) <= 255,
+                "signal-suppressor-name")
         require(suppressor["arn"] == prefix + suppressor["name"] == design["suppressor_arn"]
                 and _sec_hash(suppressor["owner_receipt_sha256"]) in hashes
                 and suppressor["name"] not in (name, name + "-composite"), "signal-suppressor")
@@ -3808,13 +3943,24 @@
         archive = body("archive", "event-archive-v1", "ops-automation")
         dlq = body("transport_dlq", "sqs-queue-v1", "ops-automation")
         fault = body("failure_topic", "sns-topic-v1", "ops-automation")
+        _topic_contract(fault, scope, False, _fault_sources(scope))
+        regional = "ca-central-1:" + scope["account_id"] + ":"
+        name = scope["project"] + "-dev-eventbus-ops"
+        suffix = regional + name
+        bus_arn = "arn:aws:events:" + regional + "event-bus/" + name
+        require(fault["topic_arn"] == "arn:aws:sns:" + suffix and bus["event_bus_arn"] == bus_arn
+                and archive["archive_arn"] == bus_arn.replace(":event-bus/", ":archive/")
+                and bus["rule_arns"] == [_helix_rules(scope)[1]]
+                and transport["bus_rule_arns"] == bus["rule_arns"]
+                and transport["redrive_sources_by_queue_arn"][dlq["queue_arn"]] == [], "helix-bus-identity")
+        _queue_contract(dlq, scope, "TD")
         require(all(item["kms_key_arn"] == payload["ops_key_arn"] for item in (bus, archive, dlq, fault))
                 and bus["event_bus_arn"] == archive["source_bus_arn"] == payload["event_bus_arn"]
                 and bus["archive_arns"] == [archive["archive_arn"]] and archive["state"] == "ENABLED"
                 and dlq["queue_arn"] == payload["transport_dlq_arn"] and fault["topic_arn"] == payload["failure_topic_arn"]
                 and fault["topic_arn"] == adapter["alarm_topic_arn"]
-                and not transport["queue_consumers_by_arn"][dlq["queue_arn"]]
-                and not transport["sns_subscriptions_by_topic_arn"][fault["topic_arn"]]
+                and transport["queue_consumers_by_arn"][dlq["queue_arn"]] == []
+                and transport["sns_subscriptions_by_topic_arn"][fault["topic_arn"]] == []
                 and dlq["queue_arn"] not in transport["pipe_sources_by_arn"].values(), "helix-transport")
     else:
         _sec_shape(details, " ".join(payload) + " events_queue_document processing_dlq_document table_document "
@@ -3839,6 +3985,15 @@
                 and queue["visibility_timeout_seconds"] == 185 and queue["message_retention_seconds"] == 345600
                 and queue["receive_wait_time_seconds"] == 20 and dlq["message_retention_seconds"] == 1209600
                 and queue["redrive_policy"]["deadLetterTargetArn"] == dlq["queue_arn"], "helix-queue")
+        require(re.fullmatch("[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", mapping["uuid"])
+                and transport["queue_consumers_by_arn"][dlq["queue_arn"]] == []
+                and transport["redrive_sources_by_queue_arn"][queue["queue_arn"]] == []
+                and not {queue["queue_arn"], dlq["queue_arn"]}.intersection(transport["pipe_sources_by_arn"].values()),
+                "helix-transport-isolation")
+        require(set(transport["rule_targets_by_arn"]) == set(_helix_rules(scope)),
+                "helix-rule-population")
+        _queue_contract(queue, scope, "Q")
+        _queue_contract(dlq, scope, "PD")
         _sec_exact(mapping, dict(uuid=mapping["uuid"], event_source_arn=queue["queue_arn"], function_arn=function["function_arn"],
                    state="Disabled", batch_size=10, maximum_batching_window_in_seconds=5,
                    function_response_types=["ReportBatchItemFailures"], maximum_concurrency=2))
@@ -3856,6 +4011,19 @@
         for lane in ("forward", "dispatch"):
             rule = body(lane + "_rule", "helix-rule-v1", "ops-automation")
             target, = rule["targets"].values()
+            forward = lane == "forward"
+            prefix = scope["project"] + "-dev"
+            regional = "ca-central-1:" + scope["account_id"] + ":"
+            bus_name = prefix + "-eventbus-ops"
+            bus_arn = "arn:aws:events:" + regional + "event-bus/" + bus_name
+            require(rule["event_bus_arn"] == ("arn:aws:events:" + regional + "event-bus/default" if forward else bus_arn)
+                    and target["role_arn"] == ("arn:aws:iam::" + scope["account_id"] + ":role/" + prefix
+                                               + "-role-ops-helix-bus-forward" if forward else None)
+                    and target["arn"] == (bus_arn if forward else queue["queue_arn"])
+                    and target["dead_letter_arn"] == "arn:aws:sqs:" + regional + bus_name + "-dlq",
+                    "helix-target-lane")
+            require(rule["rule_arn"] == _helix_rules(scope)[lane == "dispatch"]
+                    and set(rule["targets"]) == {target["id"]}, "helix-rule-identity")
             _sec_shape(target, "id arn role_arn dead_letter_arn retry_policy input input_path input_transformer")
             require(rule["state"] == "DISABLED" and target["id"] == ("helix-bus" if lane == "forward" else "helix-queue")
                     and target["input"] is target["input_path"] is target["input_transformer"] is None
@@ -4057,7 +4225,7 @@
             for proof in (leaves[key].get("proofs") or {}).values():
                 if proof["kind"] in ("kms-policy-v1", "kms-key-v1", "kms-grants-v1"):
                     identity = (proof["kind"], proof["body"]["key_arn"])
-                    _sec_exact(shared.setdefault(identity, proof["body"]), proof["body"])
+                    _sec_exact(shared.setdefault(identity, proof), proof)
     if "E065" in values:
         telemetry = values["E065"]
         logs = [arn for k in ("E136", "E137") if k in values for arn in values[k]["log_group_arns"]]
@@ -4069,6 +4237,11 @@
             require(leaves["E067"]["details"]["expected_sns_topic_arn"] == telemetry["alarm_topic_arn"], "signal-topic")
     if "E138" in values:
         bus = values["E138"]
+        for field in ("bus", "archive", "transport_dlq", "failure_topic"):
+            entry = leaves["E138"]
+            document = entry["proofs"][entry["details"][field + "_document"]]
+            require(sum(digest(record) == digest(document) for record in leaves["E035"]["proofs"].values()) == 1,
+                    "helix-operations-generation")
         require(bus["ops_key_arn"] == values["E035"]["keys"]["ops"]["key_arn"], "helix-bus-key")
         if "E066" in values:
             require(bus["event_bus_arn"] == values["E066"]["event_bus_arn"], "helix-bus")
@@ -4083,6 +4256,15 @@
         def proof(edge, field):
             entry = leaves[edge]
             return entry["proofs"][entry["details"][field + "_document"]]
+        for key_edge, edge, field in (
+                ("E033", "E139", "events_queue"),
+                ("E033", "E139", "processing_dlq"),
+                ("E033", "E139", "table"),
+                ("E033", "E139", "log_group")):
+            matching = [doc for doc in leaves[key_edge]["proofs"].values()
+                        if doc["kind"] == proof(edge, field)["kind"]
+                        and digest(doc) == digest(proof(edge, field))]
+            require(len(matching) == 1, "helix-resource-generation")
         _sec_exact(proof("E138", "transport_inventory"), proof("E139", "transport_inventory"))
         _sec_exact(proof("E140", "adapter_function"), proof("E139", "function"))
         for lane in ("forward", "dispatch"):
diff --git a/infra/modules/event_integration_adapter/main.tf b/infra/modules/event_integration_adapter/main.tf
index 4704e7cec8c9a1617d44fe8fba67f743207c2510..507e247237b3d60327b0c8bcc381a7a1668ca2a8 100644
--- a/infra/modules/event_integration_adapter/main.tf
+++ b/infra/modules/event_integration_adapter/main.tf
@@ -13,7 +13,7 @@
   base     = "${var.name_prefix}-%s-${var.purpose}"
   function = format(local.base, "lambda")
 
-  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = false, kms_master_key_id = var.queue_kms_key_arn }
+  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }
 
   tags = merge(var.tags, { service = "lambda" })
 }
diff --git a/infra/modules/instance_schedule_controller/main.tf b/infra/modules/instance_schedule_controller/main.tf
index a37e0092d8b9ece21893a1a50d61b33b467254a4..2770cfb28c225dd0ad863a427a5d9c0ddf3c3781 100644
--- a/infra/modules/instance_schedule_controller/main.tf
+++ b/infra/modules/instance_schedule_controller/main.tf
@@ -38,7 +38,7 @@
     local.weekdays == "MON,TUE,WED,THU,FRI"
   )
 
-  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = false, kms_master_key_id = var.queue_kms_key_arn }
+  queue_sse = var.queue_kms_key_arn == null ? { sqs_managed_sse_enabled = true, kms_master_key_id = null } : { sqs_managed_sse_enabled = null, kms_master_key_id = var.queue_kms_key_arn }
 
   tags = merge(var.tags, { service = "schedule" })
 }
diff --git a/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf b/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
index 8a81feec58f1ab33984d0f6a1a6348076d7d7718..8fcdcb0b5773716c347e8d3f29320536dfec8cb8 100644
--- a/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
+++ b/infra/services/dev/ca-central-1/network-protection/network-firewall-rule-group.tf
@@ -149,15 +149,20 @@
   validation {
     condition = var.saas_egress_contract == null ? true : try(
       length(local.saas_egress_routes) > 0 &&
+      length([for r in values(local.saas_egress_routes) : r if r.selection_id == "optional.bmc_helix=true"]) ==
+      (contains(local.saas_egress_selected_ids, "optional.bmc_helix=true") ? 1 : 0) &&
       alltrue([for key, route in local.saas_egress_routes :
         can(regex("^[a-z0-9][a-z0-9._-]{0,127}$", key)) &&
         contains(local.saas_egress_associations, route.selection_id) &&
         contains(local.saas_egress_selected_ids, route.selection_id) &&
         length(route.domains) > 0 &&
+        (route.selection_id != "optional.bmc_helix=true" ||
+          (length(route.domains) == 1 && !startswith(keys(route.domains)[0], "."))) &&
+        (route.selection_id != "and.pagerduty=true" || (length(route.domains) == 1 && contains(keys(route.domains), "events.pagerduty.com"))) &&
         alltrue([for domain, review in route.domains :
           can(regex("^[.]?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?[.])+[a-z]{2,63}$", domain)) &&
           length(trimprefix(domain, ".")) <= 253 &&
-          can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$", review.evidence_ref)) &&
+          can(regex("^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$", review.evidence_ref)) &&
           review.suffix_approved == startswith(domain, ".")
         ])
       ]), false
diff --git a/cicd/appdynamics/configure_controller.py b/cicd/appdynamics/configure_controller.py
index caefd51f082fc8d31aa7bb97ac27fe33d2e926ae..1d016bbeb0d9ac14b753dd4bd9d82b0b6496f9f2 100644
--- a/cicd/appdynamics/configure_controller.py
+++ b/cicd/appdynamics/configure_controller.py
@@ -341,7 +341,7 @@
     require(type(actual) is type(wanted))
     if isinstance(wanted, dict):
         for key in actual.keys() - wanted.keys():
-            require(actual[key] in DEFAULTS.get(path, {}).get(key, ()))
+            require(any(type(actual[key]) is type(v) and actual[key] == v for v in DEFAULTS.get(path, {}).get(key, ())))
         same = True
         for key, value in wanted.items():
             field = f"{path}.{key}" if path else key
@@ -388,6 +388,11 @@
                 if "anomalyEvents" in events:
                     fields["events"] = {k: v for k, v in events.items() if k != "anomalyEvents"}
                 require("anomalyEvents" not in payload["events"])
+                payload = dict(payload, events=dict(payload["events"]))
+                for key in ("otherEvents", "customEvents"):
+                    if key in events:
+                        require(type(events[key]) is list and not events[key])
+                        payload["events"][key] = []
             operation = "NOOP" if equivalent(fields, payload) else "UPDATE"
         pending.append((kind, payload, number, operation))
 
diff --git a/cicd/security-lake/configure_datadog_subscriber.py b/cicd/security-lake/configure_datadog_subscriber.py
index 678a0c3c9d8436aa7e2fdd6caade688b09ad248a..6d81f65e3a0ce096ac514704b7506e158ef1c7b7 100644
--- a/cicd/security-lake/configure_datadog_subscriber.py
+++ b/cicd/security-lake/configure_datadog_subscriber.py
@@ -93,6 +93,7 @@
     names = cfg["source_names"]
     require(type(names) is list and names and all(type(n) is str and n in SOURCES for n in names))
     require(len(names) == len(set(names)))
+    require("CLOUD_TRAIL_MGMT" in names)
     validators = {
         "site": lambda s: type(s) is str and s in HOSTS,
         "bucket_arn": lake_bucket,
@@ -409,6 +410,8 @@
     owned = cfg["owned_subscriber_id"]
     require(owned is not None)
     item = inspect_subscribers(securitylake, cfg, context=context)
+    require(role_in_account(item.get("roleArn"), cfg["scope"]["account_id"])
+            and item["roleArn"] != cfg["notification_role_arn"])
     if item.get("subscriberEndpoint") not in (None, "") or item.get("subscriberStatus") != "READY":
         return {"status": "EXISTING_NOTIFICATION_REVIEW_REQUIRED"}
     context.authority.require_fresh_notification_absence(owned)
diff --git a/cicd/github-actions/scripts/oidc.sh b/cicd/github-actions/scripts/oidc.sh
index 79997c10cd2245ac96a3cfc088842e19690bf398..621254b8236859ab75bf0bf68b92079998feaeab 100644
--- a/cicd/github-actions/scripts/oidc.sh
+++ b/cicd/github-actions/scripts/oidc.sh
@@ -66,15 +66,41 @@
      "${audience}" == "${approved_audience}" && "${approved_username}" =~ ^[^[:space:][:cntrl:]]+$ ]] ||
     { echo "Independent JFrog mapping required" >&2; exit 1; }
   token="$(github_token "${audience}")"
-  response="$(jq -n --arg t "${token}" --arg p "${provider}" \
+  response="$(jq -n --arg t "$token" --arg p "$provider" \
       '{grant_type:"urn:ietf:params:oauth:grant-type:token-exchange", subject_token_type:"urn:ietf:params:oauth:token-type:id_token", subject_token:$t, provider_name:$p}' \
-    | curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
-        -H 'Content-Type: application/json' --data @- "${url}/access/api/v1/oidc/token")"
-  local access_token username
-  access_token="$(jq -er '.access_token' <<<"${response}")"
-  username="$(jq -er '.username | select(type == "string" and length > 0) |
-    select(all(explode[]; . > 32 and . != 127))' <<<"${response}")"
-  [[ "${username}" == "${approved_username}" ]] || { echo "JFrog identity mismatch" >&2; exit 1; }
+    | curl -q --fail --silent --show-error --proto '=https' --tlsv1.2 --max-filesize 131072 \
+        -H 'Content-Type: application/json' --data @- --write-out '\n%{http_code}\n%{size_download}\n%{content_type}' \
+        "${url}/access/api/v1/oidc/token" | python3 -I -c '
+import json,re,sys
+def reject(*args):
+    raise ValueError
+def unique(items):
+    obj=dict(items)
+    return obj if len(obj)==len(items) else reject()
+try:
+    wire=sys.stdin.buffer.read(132098)
+    if len(wire)>132097:
+        reject()
+    raw,status,size,mime=wire.rsplit(b"\n",3)
+    if status!=b"200" or size!=str(len(raw)).encode() or len(raw)>131072 or len(mime)>512:
+        reject()
+    if mime.split(b";")[0].strip().lower()!=b"application/json":
+        reject()
+    doc=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
+    if type(doc)!=dict or doc.keys()-{"username","access_token","expires_in","token_type"}:
+        reject()
+    ttl=doc.get("expires_in",1)
+    if type(ttl)!=int or not 0<ttl<=3600 or doc.get("token_type","Bearer")!="Bearer":
+        reject()
+    if not re.fullmatch("[A-Za-z0-9._@+-]{1,128}",doc["username"]) or doc["username"]!=sys.argv[1]:
+        reject()
+    if not re.fullmatch("[!-~]{1,65536}",doc["access_token"]):
+        reject()
+    print(doc["access_token"])
+except Exception:
+    sys.exit(1)
+' "$approved_username")" || exit 1
+  local access_token="$response" username="$approved_username"
   export_masked JFROG_ACCESS_TOKEN "${access_token}"
   export_masked JFROG_USERNAME "${username}"
 }
diff --git a/cicd/promotion/selection_contract.py b/cicd/promotion/selection_contract.py
index 1a1a8a9204a18bfd679e033daf893b87057776cb..f570fc368437b3e240bb69fb9d655260055c6e3f 100644
--- a/cicd/promotion/selection_contract.py
+++ b/cicd/promotion/selection_contract.py
@@ -314,7 +314,27 @@
                                  artifactory_host=data["artifactory_host"])
 
 
-def _validate_inputs(data, reference, scope, op, app, purpose):
+def _eks_destination(scope):
+    check(scope["partition"] == "aws" and scope["region"] == "ca-central-1" and scope["environment"] == "dev"
+          and re.fullmatch(r"[0-9]{12}", scope["account_id"]) and scope["account_id"] != "0"*12)
+    return "arn:aws:eks:ca-central-1:{account_id}:cluster/{project}-dev-eks".format(**scope)
+
+
+def _bound_payload(binder, raw, bundle, edge):
+    value = raw["roots"]["platform-addons"]["envelopes"][edge]
+    identity = bundle["edges"][edge]
+    check(identity["status"] == "READY_OFFLINE" and sha(value) == identity["envelope_raw_sha256"])
+    obj = binder._strict(value, 4_000_000)
+    check(all(binder.digest(obj[k]) == binder.digest(identity[k]) for k in
+              ("source_commit", "source_tree", "state_identity", "producer", "consumer"))
+          and obj["deployment_scope"] == obj["resource_scope"] == bundle["scope"]
+          and obj["producer"]["root"] == ("platform" if edge == "E055" else "platform-addons"))
+    check(binder.digest(obj["payload"]) == identity["payload_sha256"])
+    return obj["payload"]
+
+
+
+def _validate_inputs(data, reference, scope, op, app, purpose, current):
     _bounded(data)
     c3 = {"contract_sha256", "inventory_sha256", "boundary_sha256"}
     nullable = set()
@@ -351,7 +371,9 @@
                   and data["workload_namespace"] != data["argo_namespace"])
             for key in ("workload_namespace", "argo_namespace", "application_name"):
                 check(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", data[key]))
-            for key in ("repository_url", "cluster_url"):
+            if current:
+                check(data["cluster_url"] == _eks_destination(scope) and data["argo_namespace"] == "argocd")
+            for key in (("repository_url",) if current else ("repository_url", "cluster_url")):
                 check(re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?(?:/[A-Za-z0-9._~-]+)*/?", data[key])
                       and not {"..", "."}.intersection(data[key].split("/")))
         else:
@@ -577,6 +599,10 @@
     generation = doc["repository_generation"]
     root = _registry_generation(context, generation, doc["lane"], doc["purpose"], False)
     snapshot = documents[generation["snapshot_raw_sha256"]]
+    edge = bundle["edges"]["E056" if root == "registry" else "E135"]
+    check(edge["status"] == "READY_OFFLINE" and edge["producer"]["root"] == root
+          and all(digest(edge[k]) == digest(generation[k]) for k in ("source_commit", "source_tree", "state_identity"))
+          and generation["state_identity"]["scope"] == doc["scope"])
     if root == "registry":
         check(snapshot["repository_url"] == repository and "E135" not in bundle["comparisons"])
     else:
@@ -632,7 +658,7 @@
     return dict(repository_generation_sha256=digest(generation))
 
 
-def _bootstrap_security(binder, doc, inputs, now, bundle):
+def _bootstrap_security(binder, doc, inputs, now, bundle, raw):
     exact(doc, ("schema_version kind scope consumer_commit consumer_tree selection_payload_sha256 profile_binding_sha256 "
                 "bundle_sha256 parameters_sha256 contract_sha256 inventory_sha256 boundary_sha256 cluster_identity_document "
                 "locked_mirror_document namespace_inventory_document rbac_inventory_document policy_inventory_document "
@@ -643,8 +669,18 @@
         check(doc[k] == inputs[k])
     cluster = doc["cluster_identity_document"]
     exact(cluster, "cluster_arn cluster_uid issuer api_endpoint_identity_sha256 owner_review_sha256".split())
-    check(cluster["cluster_arn"].startswith("arn:aws:eks:{region}:{account_id}:cluster/".format(**doc["scope"]))
-          and cluster["cluster_uid"] and cluster["issuer"].startswith("https://"))
+    platform = _bound_payload(binder, raw, bundle, "E055")
+    bootstrap = _bound_payload(binder, raw, bundle, "E057")
+    scope = doc["scope"]
+    prefix = "arn:aws:iam::" + scope["account_id"] + ":oidc-provider/"
+    provider = platform["oidc_provider_arn"]
+    check(cluster["cluster_arn"] == platform["cluster_arn"] == bootstrap["cluster_arn"] == _eks_destination(scope)
+          and platform["cluster_name"] == scope["project"] + "-dev-eks"
+          and re.fullmatch(re.escape(prefix) + r"oidc\.eks\.ca-central-1\.amazonaws\.com/id/[A-Za-z0-9]+", provider)
+          and cluster["issuer"] == "https://" + provider[len(prefix):]
+          and type(cluster["cluster_uid"]) is str and cluster["cluster_uid"].strip())
+    _hex(cluster["api_endpoint_identity_sha256"])
+    _hex(cluster["owner_review_sha256"])
     check(bundle["edges"]["E057"]["status"] == "READY_OFFLINE"
           and digest(doc["locked_mirror_document"]) == bundle["edges"]["E056"]["payload_sha256"])
     owned = {}
@@ -739,10 +775,11 @@
     if build:
         subject.update(_build_security(binder, doc, context, inputs, now, parsed))
     elif bootstrap:
-        _bootstrap_security(binder, doc, inputs, now, bundle)
+        _bootstrap_security(binder, doc, inputs, now, bundle, obs["dependency_bundle"]["observation"])
     else:
         repository = application_repository(reference=reference, expected_scope=subject["scope"],
                                             purpose=subject["purpose"], artifactory_host=inputs["artifactory_host"])
+        check(doc["operation"] == subject["operation"])
         subject.update(_artifact_security(binder, doc, context, inputs, now, bundle, security, parsed, repository))
     proof_subject = dict(subject, kind=doc["kind"], observation_sha256=binder.digest(doc))
     for record in [approval, *records.values()]:
@@ -854,6 +891,18 @@
                                                        repository=repo, image_ref=image))
         if operation == "promotion-source":
             check(image == repo + "@" + inputs["artifact_digest"])
+    if operation == "argo-render" and "artifact_observation" in obs:
+        platform, bootstrap, policy, ready, argo = [
+            _bound_payload(binder, raw, bundle, edge) for edge in ("E055", "E057", "E058", "E059", "E060")]
+        arn = _eks_destination(scope)
+        check(platform["cluster_arn"] == bootstrap["cluster_arn"] == inputs["cluster_url"] == arn
+              and ready["state"] == "READY" and policy["admission_policies"] and policy["bindings"]
+              and policy["evidence_refs"] and argo["namespace"] == inputs["argo_namespace"]
+              and "workloads" in argo["projects"] and len(argo["projects"]) == len(set(argo["projects"]))
+              and re.fullmatch(re.escape(arn.replace(":cluster/", ":capability/"))
+                  + r"/[^/\s]+/[^/\s]+/[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}", argo["capability_arn"]))
+        check(all(len(policy[k]) == len(set(policy[k])) for k in ("admission_policies", "bindings")))
+        _hex(policy["rbac_sha256"])
     return bundle
 
 
@@ -901,7 +950,7 @@
             generation = current
         check(_canonical(generation) == _canonical(current))
     actual = obs["observed_inputs"]
-    _validate_inputs(actual, reference, scope, operation, app, purpose)
+    _validate_inputs(actual, reference, scope, operation, app, purpose, "artifact_observation" in obs)
     check(actual == inputs and binder.digest(actual) == binder.digest(inputs))
     if operation in _IMAGES:
         check((inputs["build_commit"], inputs["build_tree"]) == (commit, tree))
@@ -1004,7 +1053,7 @@
             check(operation not in ("image-static", "image-build"))
         if operation_inputs is None:
             return _blocked()
-        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose)
+        _validate_inputs(operation_inputs, reference, expected_scope, operation, app, purpose, type(observation) is dict and "artifact_observation" in observation)
         if observation is None or (type(observation) is dict and set(observation) == _OBSERVATION_FIELDS):
             return _profile_required()
         if now is None or expected_scope["environment"] != "dev":
diff --git a/cicd/promotion/promote.py b/cicd/promotion/promote.py
index ce4a3f332ee75d386ebb3bbdc58267180e8f0bbc..795ed18934024d1e1ba00c1abd90de15e567be11 100644
--- a/cicd/promotion/promote.py
+++ b/cicd/promotion/promote.py
@@ -171,19 +171,56 @@
 def inspect_promotion(source_ref, *, source_observation=None, target_observation=None, now=None,
                       source_documents=None, target_documents=None, **context):
     """Compare each role independently without returning the commands or granting execution."""
-    _, requests = _requests(source_ref, context, source_observation, target_observation, now,
-              source_documents, target_documents)
-    comparisons = []
+    try:
+        _, requests = _requests(source_ref, context, source_observation, target_observation, now,
+                                source_documents, target_documents)
+        if [r["operation"] for r in requests] != ["promotion-source", "promotion-target"]:
+            raise ValueError
+    except Exception:
+        return dict(status="BLOCKED", activation_permitted=False, blockers=[])
+    comparisons, blockers = [], set()
     for request in requests:
         try:
-            comparisons.append(sc.inspect_operation(**request))
-        except ValueError:
-            comparisons.append(None)
-    if not all(row and row["status"] == "SELECTION_BOUND_OFFLINE" and row["activation_permitted"] is False
-               for row in comparisons):
-        return dict(status="BLOCKED", activation_permitted=False)
-    return dict(status="SELECTION_BOUND_OFFLINE", activation_permitted=False,
+            row = sc.inspect_operation(**request)
+            obs = request["observation"]
+            expected_fields = set(("status activation_permitted comparison_kind dependency_status "
+                                   "dependency_bundle_sha256 operation app purpose consumer_commit consumer_tree "
+                                   "profile_binding_sha256 profile_sha256 selection_payload_sha256 edges blockers").split())
+            if type(row) is not dict or set(row) != expected_fields:
+                continue
+            subject = json.loads(obs["context_bytes"].decode("utf-8"), object_pairs_hook=sc._unique,
+                                 parse_constant=sc._invalid_number, parse_float=sc._invalid_number)["approvals"][obs["operation_approval_ref"]]["subject"]
+            if not (subject["kind"] == row["comparison_kind"]
+                    and subject["scope"] == request["expected_scope"]
+                    and subject["inputs_sha256"] == sc.digest(request["operation_inputs"])
+                    and all(row[k] == subject[k] for k in ("profile_sha256", "profile_binding_sha256",
+                            "selection_payload_sha256", "dependency_bundle_sha256", "edges"))
+                    and row["selection_payload_sha256"] == sc.digest(request["reference"])):
+                continue
+            if not (row["status"] == "SELECTION_BOUND_OFFLINE" and row["activation_permitted"] is False
+                    and row["comparison_kind"] == "selection-operation-offline-v4"
+                    and row["dependency_status"] == "BUNDLE_BOUND_OFFLINE"
+                    and re.fullmatch("[0-9a-f]{64}", row["dependency_bundle_sha256"])
+                    and all(row[k] == request[k] for k in ("operation", "app", "purpose"))
+                    and all(row[k] == obs[k] for k in ("consumer_commit", "consumer_tree"))
+                    and all(re.fullmatch("[0-9a-f]{64}", row[k]) for k in
+                            ("profile_binding_sha256", "profile_sha256", "selection_payload_sha256"))
+                    and row["edges"] and type(row["blockers"]) is list and row["blockers"]
+                    and all(type(v) is str and re.fullmatch("[A-Z][A-Z0-9_]{0,127}", v)
+                            for v in row["blockers"])
+                    and row["blockers"] == sorted(set(row["blockers"]))
+                    and {"Q3_ACTIVATION_PENDING", "B10_OPERATION_AUTHORIZATION_PENDING",
+                         "B11_REGISTRY_AUTH_PENDING"} <= set(row["blockers"])):
+                continue
+            blockers.update(row["blockers"])
+            comparisons.append(row)
+        except Exception:
+            continue
+    if len(comparisons) != 2:
+        return dict(status="BLOCKED", activation_permitted=False, blockers=sorted(blockers))
+    return dict(status="SELECTION_BOUND_OFFLINE", activation_permitted=False, blockers=sorted(blockers),
                 source=comparisons[0], target=comparisons[1])
+
 
 
 def execute(source_ref, run=subprocess.run, *, source_observation=None, target_observation=None, now=None,
diff --git a/scripts/platform-bootstrap/render_workloads.py b/scripts/platform-bootstrap/render_workloads.py
index e0eb77d2a49327e5fc1db996c05d9067c9aeb558..0761d9449e2ea09d35d0bfecff9663935339ea08 100644
--- a/scripts/platform-bootstrap/render_workloads.py
+++ b/scripts/platform-bootstrap/render_workloads.py
@@ -130,8 +130,8 @@
     inventory, project, _, candidate, c3 = load_contract(contract, _identity=True)
     if not all(dns_label(value) for value in (name, argo_namespace, workload_namespace)) or workload_namespace in {"default", argo_namespace} or workload_namespace.startswith("kube-"):
         raise ValueError("An exact, dedicated workload namespace and valid resource names are required")
-    if not all(https_location(value) for value in (repository, server)):
-        raise ValueError("Use exact HTTPS repository and cluster URLs without user info or patterns")
+    if not https_location(repository) or "?" in repository or "#" in repository or server != sc._eks_destination(expected_scope) or argo_namespace != "argocd":
+        raise ValueError("Exact repository, namespace and cluster ARN required")
     if not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
         raise ValueError("An exact Git commit is required")
     parts = source_path.split("/")
@@ -183,6 +183,7 @@
         )
 
     project_ref = inventory["workloads_project"]
+    sc.check(project_ref == "workloads", "ARGO_PROJECT_REQUIRED")
     status = "CANDIDATE" if candidate else project.get("status", "BLOCKED")
     labels = {"app.kubernetes.io/part-of": project_name, "platform.c3/contract-status": status.lower()}
     app_project = {
@@ -194,7 +195,7 @@
             "description": "Namespace-only workloads of " + project_name + "-" + environment + "; cluster scope is bootstrap-owned.",
             "sourceRepos": [repository],
             "sourceNamespaces": [argo_namespace],
-            "destinations": [{"server": server, "namespace": n} for n in namespaces],
+            "destinations": [{"server": server, "namespace": workload_namespace}],
             "clusterResourceWhitelist": [],
             "clusterResourceBlacklist": [{"group": "*", "kind": "*"}],
             "namespaceResourceWhitelist": kinds_of(inventory),
diff --git a/ops/lambdas/event_forwarder/forwarder.py b/ops/lambdas/event_forwarder/forwarder.py
index 74e3a6cd2c6553764a482395d69ca99fb379dfcd..9055ff76c223822f09c1be969ec9382d15359e92 100644
--- a/ops/lambdas/event_forwarder/forwarder.py
+++ b/ops/lambdas/event_forwarder/forwarder.py
@@ -423,7 +423,9 @@
 
 
 def _budget(context):
-    remaining = context.get_remaining_time_in_millis() / 1000 - 4
+    milliseconds = context.get_remaining_time_in_millis()
+    _need(type(milliseconds) is int and milliseconds >= 5000)
+    remaining = milliseconds / 1000 - 4
     _need(remaining >= 1)
     return remaining
 
@@ -458,16 +460,28 @@
         _need(re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", bearer))
         headers["Authorization"] = "Bearer " + bearer
     elif action == "LOGIN":
+        _budget(context)
         data = _get_vendor_secret(client, "read", route["readback"]["secret_arn"], authority.reader_version)
     else:
+        _budget(context)
         headers["Authorization"] = "apiKey " + _get_vendor_secret(client, "mutate", config["secret_arn"], authority.writer_version)
     request = urllib.request.Request(route["origin"] + path, headers=headers,
         data=json.dumps(data, separators=(",", ":")).encode(), method="PATCH" if action == "CLOSE" else "POST")
     authority.require_current(route, action)
     with _OPENER.open(request, timeout=min(config["timeout"], _budget(context))) as response:
-        _need(response.status == 200)
+        _need(type(response.status) is int and response.status == 200)
         if action == "CREATE":
-            return _check_bmc_response(response)
+            doc = _strict_json(response.read(65537), 65536)
+            _need(type(response.status) is int and type(doc) is dict
+                  and set(doc) == {"responseTimeStamp", "statusCode", "statusMsg", "results"}
+                  and type(doc["responseTimeStamp"]) is int and doc["responseTimeStamp"] > 0
+                  and doc["statusCode"] == "200" and doc["statusMsg"] == "OK"
+                  and type(doc["results"]) is list and len(doc["results"]) == 1)
+            item = doc["results"][0]
+            _need(type(item) is dict and set(item) == {"position", "id", "status"}
+                  and type(item["position"]) is int and item["position"] == 1
+                  and item["status"] == "SUCCESS" and type(item["id"]) is str)
+            return _event_id(item["id"])
         limit = 262144 if action == "SEARCH" else 65536
         return _strict_json(response.read(limit+1), limit)
 
@@ -481,8 +495,17 @@
              "query":"source_identifier.keyword:" + generation}}]}},
              "sort":{"creation_time":{"order":"desc","unmapped_type":"boolean"}}, "script_fields":{}}
     result = _helix_request(transport, "SEARCH", query, context, bearer=login["json_web_token"])
+    _need(type(result) is dict and type(result["status"]) is int and result["status"] == 200
+          and "error" not in result and type(result["responses"]) is list
+          and result.get("timed_out", False) is False)
+    for part in (result, *result["responses"]):
+        _need(type(part) is dict and not any(k in part for k in ("error", "errors", "failures"))
+              and all(part.get(k, False) is False for k in ("partial", "is_partial", "truncated", "terminated_early")))
     row, = result["responses"]
     shards, hits = row["_shards"], row["hits"]
+    _need(type(row["status"]) is int and "error" not in row and type(hits["hits"]) is list
+          and type(shards.get("skipped", 0)) is int and 0 <= shards.get("skipped", 0) <= shards["successful"]
+          and shards.get("failures", []) == [])
     _need(row["status"] == 200 and row["timed_out"] is False and all(type(shards[k]) is int for k in ("total","successful","failed"))
           and shards["failed"] == 0 and shards["successful"] == shards["total"] > 0
           and hits["total"]["relation"] == "eq" and type(hits["total"]["value"]) is int and hits["total"]["value"] == 1)
@@ -507,6 +530,10 @@
               and _utc(row["open_transition_utc"]) == row["open_transition_utc"] <= row["last_transition_utc"]
               and str(uuid.UUID(row["last_event_id"])) == row["last_event_id"])
         disposition = row["disposition"]
+        if disposition in ("OPEN_CLAIMED", "CLOSE_CLAIMED"):
+            _need(row["revision"] <= 2**63 - 3)
+        if disposition in ("OPEN_ACCEPTED", "CLOSE_ACCEPTED"):
+            _need(row["revision"] <= 2**63 - 2)
         _need(disposition in ("OPEN_CLAIMED","OPEN_ACCEPTED","OPEN_RECONCILED","CLOSE_CLAIMED","CLOSE_ACCEPTED","CLOSED"))
         terminal = disposition in ("OPEN_RECONCILED","CLOSED")
         if terminal:
@@ -546,18 +573,25 @@
     incident = _hash(["helix-incident-v1", *(scope[k] for k in ("project","environment","partition","account_id","region")),
                       event["arn"], route["readback"]["tenant_id"]])
     key = dict(dedupe_key="helix-lifecycle-v1:"+incident, status="lifecycle-v1")
+    _budget(context)
     old = _get_lifecycle(table, key)
     authority = transport[3]
     authority.require_current(route, "TRANSITION")
     state, stamp = event["state"], event["stamp"]
     if old:
         _need(old["generation_sha256"] == _hash(["helix-generation-v1", incident, old["open_transition_utc"]]))
+        if old["disposition"] not in ("OPEN_CLAIMED", "OPEN_ACCEPTED"):
+            expected = "CLOSED" if old["disposition"] == "CLOSED" else "OPEN"
+            _need(old["reconciliation_sha256"] == _hash([old["generation_sha256"], old["accepted_event_id"],
+                                                        route["readback"]["tenant_id"], expected]))
         if stamp == old["last_transition_utc"]:
             _need(state == old["last_transition_state"])
             if old["disposition"] in ("OPEN_RECONCILED","CLOSED"):
                 return
+            _need(old["last_event_id"] == event["event_id"])
             _need(old["disposition"] in ("OPEN_ACCEPTED","CLOSE_ACCEPTED"))
             return _reconcile(table, old, transport, context)
+        _need(stamp > old["last_transition_utc"])
         _need(old["disposition"] in ("OPEN_RECONCILED","CLOSED")
               and (event["prior"], event["previous"]) == (old["last_transition_state"],old["last_transition_utc"]))
     else:
@@ -569,6 +603,9 @@
     opening = state == "ALARM"
     if old and (state == "INSUFFICIENT_DATA" or (opening == (old["disposition"] == "OPEN_RECONCILED"))):
         return _put_lifecycle(table, old, row)
+    _need(row["revision"] <= 2**63 - 3)
+    if opening and old:
+        _need(old["generation"] < 2**63 - 1)
     if opening:
         if old:
             authority.require_incident_free(route, event["prior"], event["previous"])
@@ -576,8 +613,8 @@
                    open_transition_utc=stamp, accepted_event_id=None, reconciled_event_id=None, reconciliation_sha256=None)
     else:
         _helix_readback(transport, context, row["generation_sha256"], row["reconciled_event_id"], False)
+    row.update(claim_id=str(uuid.uuid4()), disposition="OPEN_CLAIMED" if opening else "CLOSE_CLAIMED")
     _budget(context)
-    row.update(claim_id=str(uuid.uuid4()), disposition="OPEN_CLAIMED" if opening else "CLOSE_CLAIMED")
     _put_lifecycle(table, old, row)
     if opening:
         accepted = _helix_request(transport, "CREATE", [{"class":"EVENT","severity":"MAJOR","status":"OPEN",
@@ -645,7 +682,20 @@
         import boto3
         table = boto3.resource("dynamodb").Table(config["dedupe_table"])
     failures = []
-    for record in event.get("Records", []):
+    records = event.get("Records", [])
+    for index_in_batch, record in enumerate(records):
+        if config.get("delivery_mode") == "bmc_helix_v2":
+            try:
+                _budget(context)
+            except Exception:
+                seen = {item["itemIdentifier"] for item in failures}
+                for pending in records[index_in_batch:]:
+                    ident = pending.get("messageId")
+                    _need(type(ident) is str and re.fullmatch("[!-~]{1,256}", ident))
+                    if ident not in seen:
+                        failures.append({"itemIdentifier": ident})
+                        seen.add(ident)
+                break
         message_id = record.get("messageId")
         try:
             if config.get("delivery_mode") == "bmc_helix_v2":
```
