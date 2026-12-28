# 証明書の発行・更新・失効

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

CloudFront から API、API から Istio、メッシュ内の三つの信頼範囲を分離する。切替時は新証明書、巻戻し時は旧証明書の承認と失効を照合する。書込み後は SSM 参照と ACM 証明書を読み直し、確認できない場合は再照合に回す。

## 関連する実装と仕様

- [docs/certificate-rotation.md](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/docs/certificate-rotation.md)
- [infra/services/prod/ca-central-1/security-baseline/certificate-rotation.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/security-baseline/certificate-rotation.tf)
- [ops/lambdas/certificate_rotation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/certificate_rotation)
- [ops/lambdas/certificate_admission](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/certificate_admission)
- [ops/lambdas/certificate_control](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/certificate_control)
- [ops/lambdas/approved_operations/origin_state.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/approved_operations/origin_state.py)
- [ops/lambdas/approved_operations/verify.py](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/approved_operations/verify.py)

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[certificate_automation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_automation)|`aws_acm_certificate`, `aws_ssm_parameter`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_automation/tests)|
|[certificate_rotation](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_rotation)|`aws_cloudwatch_event_rule`, `aws_cloudwatch_event_target`, `aws_cloudwatch_log_group`, `aws_cloudwatch_metric_alarm`, `aws_dynamodb_table`, `aws_iam_role`, `aws_iam_role_policy`, `aws_kms_key`, `aws_lambda_function`, `aws_lambda_permission`, `aws_sfn_state_machine`, `aws_ssm_parameter`|[protected_functions](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/protected_functions) → [承認付き運用・保守と費用管理](operations.md)|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_rotation/tests)|
|[private_ca](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ca)|`aws_acmpca_certificate`, `aws_acmpca_certificate_authority`, `aws_acmpca_certificate_authority_certificate`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/private_ca/tests)|
|[purpose_certificate_authorities](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/purpose_certificate_authorities)|`aws_acmpca_certificate`, `aws_acmpca_certificate_authority`, `aws_acmpca_certificate_authority_certificate`, `aws_s3_object`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/purpose_certificate_authorities/tests)|

## 状態表と鍵の権限

|主体|許可する鍵の操作|制限|
|---|---|---|
|発行元制御の 7 Role|`kms:Decrypt`|運用用の鍵だけ。DynamoDB を経由する場合に限る。|
|証明用の鍵の管理者|`kms:GetKeyRotationStatus` を含む管理操作 10 件|Provider が鍵を読み取る時に必要な状態確認を含む。アカウントの root への委任はない。|

`kms:GenerateDataKey` と `kms:CreateGrant` は関数に与えない。外部で作成する送信者の表が別の鍵で暗号化されている場合は、有効化の前にその鍵の権限を確認する。定義は [origin-control.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/certificate_rotation/origin-control.tf) にある。

## 切替と障害時の処理

|段階|照合・更新|
|---|---|
|切替前|対象の状態、台帳の先頭、証明書の失効記録を照合する。停止中、処理待ち、世代不一致、未承認なら書込みを拒否する。|
|切替・巻戻し|対象に応じて SSM の参照先を更新する。状態の読取りと SSM 更新の間には時間差がある。|
|独立確認|SSM の値と版、ACM の証明書から得たダイジェスト、再取得した承認状態を照合し、VERIFIED または RECONCILE に分ける。|
