# Instance schedule Lambdas (pre-implementation, unverified)

Source for the developer-access EC2 schedule of `docs/architecture-v2.md`
("DEV RDS developer-access EC2 schedule and failure handling"), deployed by
`infra/modules/instance_schedule_controller`.

| File | Handler | Purpose |
| --- | --- | --- |
| `controller.py` | `controller.handler` | SQS command (`{"operation": "start"\|"stop"}`) to EC2 Start/Stop of the configured instances only; stale commands dropped; partial batch retries |
| `watchdog.py` | `watchdog.handler` | Expected (schedule) versus actual (EC2 state, SSM Online) every 15 minutes; Heartbeat and Drift metrics; SNS on drift |
| `schedule.py` | — | Shared schedule logic and configuration validation |
| `test_instance_schedule.py` | — | Offline unit tests with a fake boto3 (written, not run) |

Runtime: `python3.13` with the boto3 bundled in the runtime; no third-party
dependency. `zoneinfo` needs the time zone database in the runtime image: if it is
missing, `load_config` fails closed and the watchdog/controller error alarms fire;
verify this before adoption, and package the `tzdata` wheel (hash-pinned) if needed.

Packaging (not run; artifact ownership per docs/architecture-v2.md "Delivery"):

```bash
cd ops/lambdas/instance_schedule
zip -X -r instance-schedule.zip controller.py watchdog.py schedule.py
```

Upload the ZIP to the versioned artifact bucket (`s3_artifact_bucket`) and pass its
bucket, key and immutable version ID to the module; Terraform never builds or uploads
code. Unverified: no Lambda has been run, deployed or tested against AWS.
