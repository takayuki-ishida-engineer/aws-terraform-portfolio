# instance_schedule_controller (pre-implementation asset)

Developer-access EC2 schedule control from `docs/architecture-v2.md`
("DEV RDS developer-access EC2 schedule and failure handling"):
EventBridge Scheduler → SQS command queue → Controller Lambda → EC2 Start/Stop, with
a separate Watchdog Lambda. Called by the developer-access root (input
`instance_schedule`, null by default). Lambda source: `ops/lambdas/instance_schedule/`.

**Status:** local-branch asset, unverified (no Terraform, test or AWS run).

## Ownership

| Part | Owner |
| --- | --- |
| START/STOP schedules | O5 `ssm_operations` Closed Draft (fixed crons); this module hands it `schedule_group`, `queue_arn`, `scheduler_role_arn` (output `ssm_operations_handoff`) |
| Queue, DLQ, controller, watchdog, watchdog schedule, alarms | this module |
| Notification topic | O7 `eventing` (existing topic passed in) |
| Lambda ZIP | artifact bucket; Terraform never builds or uploads code |

## Resources and names

| Resource | Name |
| --- | --- |
| `aws_sqs_queue.commands` / `dlq` | `<prefix>-sqs-schedule`, `<prefix>-sqs-schedule-dlq` |
| `aws_scheduler_schedule_group.this` | `<prefix>-schedule-instance` |
| `aws_iam_role.scheduler` | `<prefix>-role-schedule-instance` |
| `module.controller` / `module.watchdog` (`lambda_workload`) | `<prefix>-lambda-schedule-controller`, `<prefix>-lambda-schedule-watchdog` |
| `aws_scheduler_schedule.watchdog` | `<prefix>-schedule-instance-watchdog` |
| `aws_cloudwatch_metric_alarm.*` | `<prefix>-alarm-schedule-<class>` |

## Values and reasons

| Setting | Value | Category | Reason |
| --- | --- | --- | --- |
| Schedule | 08:00–19:00 MON–FRI America/Toronto, grace 20 min | Module Default | Approved architecture schedule; grace covers start-up and SSM registration |
| Command age limit | 1800 s | Module Default | A late START must not start a host outside its window; the watchdog reports the miss |
| Visibility timeout | 300 s (10× the 30 s timeout) | Module Fixed | AWS guidance for SQS event sources: at least 6× the function timeout |
| maxReceiveCount | 3 | Module Default | Covers stopping/pending transitions; then DLQ and alarm |
| Queue encryption | SSE-SQS, or a CMK when `queue_kms_key_arn` is set | Module Default | Encryption at rest without key cost; CMK for STG/PROD key-policy control |
| Lambda | python3.13, arm64, 128 MB, 30 s | Module Fixed | Small API-only work; Graviton is the lower price per GB-second |
| ESM concurrency | 2 | Module Fixed | The SQS minimum; Start/Stop is idempotent and the instance set is small |
| Watchdog period | 15 min | Module Default | Detection under one hour; about 3,000 invocations a month |
| Log retention | 30 days | Module Default | DEV debugging window; STG/PROD pass 90 |

## Security

- The controller acts only on the configured instance ARNs; a message carries the
  operation only, and any other key is rejected and counted.
- Scheduler trust: `scheduler.amazonaws.com` with `aws:SourceAccount` and
  `aws:SourceArn` limited to this schedule group.
- `ec2:DescribeInstances` and `ssm:DescribeInstanceInformation` need `Resource "*"`
  (no resource-level support); they are read-only. `cloudwatch:PutMetricData` is
  limited by `cloudwatch:namespace`. KMS use is limited by `kms:ViaService`; the EBS
  grant also by `kms:GrantIsForAWSResource`.
- Both queues deny non-TLS access.
- Stopping the instance does not stop EKS, NLB, NAT or RDS billing.

## Alarms (one per failure class)

DLQ messages, stale queue (oldest > 15 min), controller errors and throttles,
watchdog errors, missing watchdog heartbeat (missing data breaching), schedule drift,
rejected commands, failed and stale START/STOP commands, Scheduler target errors and
dropped invocations (dimension `ScheduleGroup`, to verify).

## Open

- The `ssm_operations` crons are fixed in its Closed Draft; a non-default schedule
  reports `compatible = false` and needs an O5 change.
- `zoneinfo` data in the python3.13 runtime (see the Lambda README).
- Not verified: runtime behaviour, Scheduler metric dimensions, SNS key policy.

Mock test (not run): `tests/instance_schedule_controller_mock.tftest.hcl`.
