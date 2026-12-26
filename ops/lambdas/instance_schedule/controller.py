"""Controller Lambda: SQS command queue -> EC2 Start/Stop (pre-implementation, unverified).

Flow (docs/architecture-v2.md): EventBridge Scheduler -> SQS Command Queue ->
Controller Lambda -> EC2 Start/Stop.

Security properties:
- The message selects only the operation ("start" or "stop"). The instance set is the
  Terraform-configured INSTANCE_IDS; a message can never name another instance.
- Commands older than MAX_COMMAND_AGE_SECONDS are dropped as stale (metric
  StaleCommand, alarmed) instead of starting a host long after its window.
- Start/Stop are idempotent: an instance already in the target state is a no-op; an
  instance in a transitional state is retried through the SQS partial batch response
  (ReportBatchItemFailures), then the DLQ after maxReceiveCount.
- No secret is read or logged.
"""

import json
import logging
import os
import time

import boto3

from schedule import load_config

LOG = logging.getLogger()
LOG.setLevel(logging.INFO)

EC2 = boto3.client("ec2")
CLOUDWATCH = boto3.client("cloudwatch")

OPERATIONS = {"start", "stop"}


class RetryLater(Exception):
    """The instance is in a transitional state; let SQS redeliver the command."""


def _metric(config, name, operation, value=1.0):
    CLOUDWATCH.put_metric_data(
        Namespace=config["metric_namespace"],
        MetricData=[{"MetricName": name, "Dimensions": [{"Name": "Operation", "Value": operation}],
                     "Value": value, "Unit": "Count"}],
    )


def _states(instance_ids):
    response = EC2.describe_instances(InstanceIds=list(instance_ids))
    return {i["InstanceId"]: i["State"]["Name"]
            for r in response["Reservations"] for i in r["Instances"]}


def apply_operation(operation, instance_ids):
    """Drive every configured instance towards the target state of operation."""
    states = _states(instance_ids)
    missing = set(instance_ids) - set(states)
    if missing:
        raise ValueError(f"configured instances not found: {sorted(missing)}")
    if operation == "start":
        to_act = [i for i, s in states.items() if s == "stopped"]
        waiting = [i for i, s in states.items() if s in ("stopping", "shutting-down")]
        if to_act:
            EC2.start_instances(InstanceIds=to_act)
    else:
        to_act = [i for i, s in states.items() if s == "running"]
        waiting = [i for i, s in states.items() if s == "pending"]
        if to_act:
            EC2.stop_instances(InstanceIds=to_act)
    if waiting:
        raise RetryLater(f"instances in transition: {sorted(waiting)}")
    return to_act


def handler(event, context):
    config = load_config()
    max_age = int(os.environ.get("MAX_COMMAND_AGE_SECONDS", "1800"))
    failures = []
    for record in event.get("Records", []):
        message_id = record["messageId"]
        operation = "unknown"
        try:
            body = json.loads(record["body"])
            operation = body.get("operation")
            if operation not in OPERATIONS or set(body) - {"operation"}:
                # A malformed command is not retried: it would fail again. It is
                # counted and dropped; the watchdog reports the missing transition.
                LOG.error("rejected command %s: unexpected body keys or operation", message_id)
                _metric(config, "CommandRejected", "unknown")
                continue
            sent_ms = int(record["attributes"]["SentTimestamp"])
            age = time.time() - sent_ms / 1000
            if age > max_age:
                LOG.warning("stale %s command %s (%.0f s old) dropped", operation, message_id, age)
                _metric(config, "StaleCommand", operation)
                continue
            acted = apply_operation(operation, config["instance_ids"])
            LOG.info("%s command %s applied to %s", operation, message_id, acted)
            _metric(config, "CommandProcessed", operation)
        except RetryLater as error:
            LOG.info("%s command %s retried: %s", operation, message_id, error)
            failures.append({"itemIdentifier": message_id})
        except Exception:  # noqa: BLE001 - every other error is retried, then dead-lettered
            LOG.exception("%s command %s failed", operation, message_id)
            _metric(config, "CommandFailed", operation)
            failures.append({"itemIdentifier": message_id})
    return {"batchItemFailures": failures}
