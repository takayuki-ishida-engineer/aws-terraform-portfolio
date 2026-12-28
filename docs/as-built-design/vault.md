# Vault とワークロードの秘密情報

[機能索引](README.md) · [main 35751afb](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4)

## 設計と制約

クラスタ側で Vault に必要な AWS 依存関係を用意し、Vault 側の設定は専用 Root で受け取る。ワークロードへの資格情報配布は選択した方式と実際の認証経路を分けて確認する。

## 関連する実装と仕様

- [infra/services/prod/ca-central-1/platform-addons](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/services/prod/ca-central-1/platform-addons)
- [kubernetes/gitops/alternatives](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/kubernetes/gitops/alternatives)

## PROD · [vault-config](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/services/prod/ca-central-1/vault-config)

**入力変数**　`project`, `selection_receipt_candidate`, `technology_selection_reference`, `vault_address`, `vault_ca_cert_file`, `vault_platform_config`, `vendor_credential_route_context`, `w1_consumer_scope`

**既定値が null の入力**　`selection_receipt_candidate`, `technology_selection_reference`, `vault_ca_cert_file`, `vault_platform_config`, `vendor_credential_route_context`, `w1_consumer_scope`

**出力**　`effective_selection_candidate`, `hashicorp_vault_reference_candidate`, `vault_platform_config_candidate`, `w1_selection_boundary_candidate`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/services/prod/ca-central-1/vault-config/main.tf)|`vault_platform_config`|[vault_platform_config](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/modules/vault_platform_config)|
|[technology-selection-input.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/services/prod/ca-central-1/vault-config/technology-selection-input.tf)|`selection_binding`|[technology_selection_binding](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/modules/technology_selection_binding) → [構成選択と環境境界](foundation.md)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/services/prod/ca-central-1/vault-config/tests)

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[vault_platform_config](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/modules/vault_platform_config)|`vault_audit`, `vault_auth_backend`, `vault_database_secret_backend_role`, `vault_kubernetes_auth_backend_config`, `vault_kubernetes_auth_backend_role`, `vault_mount`, `vault_policy`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/35751afb7f3a4fbc5950687b34f8c6264ab847c4/infra/modules/vault_platform_config/tests)|

## 接続の前提

`secrets_management` で `hashicorp_vault` を選択し、Vault 専用の入力を渡す。既定の `vault_platform_config = null` では作成しない。トークンは承認された運用端末の環境から供給し、変数ファイルには保存しない。HTTPS と CA による検証を維持する。
