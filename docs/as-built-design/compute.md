# EC2 サービスと稼働計画

[機能索引](README.md) · [R3 実装 07b715ce（main 未 Merge）](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5)

## 設計と制約

ASG とサービス用フリートを区別し、容量スケジュールと個別インスタンスの稼働制御を分ける。イメージ準備は Packer と Ansible の定義を参照する。置換・復旧の実測は別途必要。

## 関連する実装と仕様

- [packer](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/packer)
- [ansible](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ansible)
- [ops/lambdas/instance_schedule](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/ops/lambdas/instance_schedule)
- [infra/catalog/schedulers.d](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/schedulers.d)

## PROD · [ec2-service](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service)

**入力変数**　`binding_witness`, `capacity_schedules`, `compute_reference`, `configuration`, `lt_version`, `operator_inputs`, `prepared`, `scope`, `service_fleet`, `verified_ami`

**既定値が null の入力**　`binding_witness`, `capacity_schedules`, `compute_reference`, `configuration`, `lt_version`, `operator_inputs`, `prepared`, `service_fleet`, `verified_ami`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `capacity_schedule_candidate`, `compute_receipt_check`, `ec2_compute_reference_candidate`, `prepared_capacity`, `schedule_closed`, `service_fleet_candidate`, `verified_ami`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[capacity-schedule.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service/capacity-schedule.tf)|`capacity_schedule`|[capacity_schedule](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/capacity_schedule)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service/main.tf.json)|`ec2_asg_service`|[ec2_asg_service](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_asg_service)|
|[service-fleet.tf](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service/service-fleet.tf)|`ec2_service_fleet`|[ec2_service_fleet](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_service_fleet)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/prod/ca-central-1/ec2-service/tests)

## DEV · [ec2-service](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ec2-service)

**入力変数**　`configuration`, `operator_inputs`, `scope`, `verified_ami`

**既定値が null の入力**　`configuration`, `operator_inputs`, `verified_ami`

**出力**　`candidate_interfaces`, `candidate_operator_fields`, `candidate_resources`, `candidate_scope`, `candidate_state_key`, `verified_ami`

|呼出定義|ローカル名|参照先と担当機能|
|---|---|---|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ec2-service/main.tf.json)|`context`|[context](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/context) → [構成選択と環境境界](foundation.md)|
|[main.tf.json](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ec2-service/main.tf.json)|`ec2_asg_service`|[ec2_asg_service](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_asg_service)|

[試験定義](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/services/dev/ca-central-1/ec2-service/tests)

## 他の構成から受け取る情報

[依存関係表](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/catalog/dependencies.json) の宣言を受取側ごとに掲載。条件欄の「—」は required_when の指定なし。

|ID|提供元 → 受取先|契約|条件|不足時|
|---|---|---|---|---|
|E012|network:ready → ec2-service:base|network-v2|—|BLOCK|
|E045|kms:base → ec2-service:base|key-ref|cmk_ec2_service_base|BLOCK|
|E046|access:base → ec2-service:base|identity-ref|access_ec2_service_base|BLOCK|
|E092|tfstate:bootstrap → ec2-service:base|backend-ref|s3_ec2_service|BLOCK|

## 担当モジュール

モジュールの直接宣言を記載。子モジュールが作成するリソースは呼出先を参照。

|モジュール|リソース型|子モジュール|試験定義|
|---|---|---|---|
|[capacity_schedule](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/capacity_schedule)|`aws_autoscaling_schedule`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/capacity_schedule/tests)|
|[ec2_asg_service](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_asg_service)|`aws_autoscaling_group`, `aws_launch_template`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_asg_service/tests)|
|[ec2_service_fleet](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_service_fleet)|`aws_autoscaling_group`, `aws_cloudwatch_metric_alarm`, `aws_iam_instance_profile`, `aws_iam_role`, `aws_iam_role_policy`, `aws_iam_role_policy_attachment`, `aws_launch_template`|—|[tests](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/07b715ce75a464a651bd4e4dc990446152ae6fa5/infra/modules/ec2_service_fleet/tests)|
