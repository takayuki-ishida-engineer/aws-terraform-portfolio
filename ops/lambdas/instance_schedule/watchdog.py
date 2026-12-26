"""Watchdog Lambda: expected versus actual instance state (pre-implementation, unverified).

Runs on its own schedule (every 15 minutes by default). It detects both failure and
non-execution of START and STOP: whatever went wrong upstream (Scheduler delivery,
SQS, controller, EC2 API), the observable result is an instance in the wrong state.

- expected "running": the instance must be running and its SSM agent Online
  (Session Manager port forwarding is the purpose of the host).
- expected "stopped": the instance must be stopped (unexpected running outside the
  schedule is drift too).
- "transition": inside the grace window after a scheduled action; no drift reported.

It always publishes Heartbeat=1, so a missing heartbeat alarm catches a watchdog that
does not run, and Drift=<count>; on drift it publishes one SNS notification. Messages
carry instance IDs and states only, never secrets.
"""

import datetime
import json
import logging
import os

import boto3

from schedule import expected_state, load_config

LOG = logging.getLogger()
LOG.setLevel(logging.INFO)

EC2 = boto3.client("ec2")
SSM = boto3.client("ssm")
CLOUDWATCH = boto3.client("cloudwatch")
SNS = boto3.client("sns")


def observe(instance_ids):
    response = EC2.describe_instances(InstanceIds=list(instance_ids))
    states = {i["InstanceId"]: i["State"]["Name"]
              for r in response["Reservations"] for i in r["Instances"]}
    online = set()
    running = [i for i, s in states.items() if s == "running"]
    if running:
        info = SSM.describe_instance_information(
            Filters=[{"Key": "InstanceIds", "Values": running}])
        online = {i["InstanceId"] for i in info["InstanceInformationList"] if i.get("PingStatus") == "Online"}
    return states, online


def drift(expected, states, online, instance_ids):
    findings = []
    for instance_id in instance_ids:
        state = states.get(instance_id, "missing")
        if expected == "running" and (state != "running" or instance_id not in online):
            findings.append({"instance_id": instance_id, "expected": "running+ssm-online",
                             "actual": state if state != "running" else "running+ssm-not-online"})
        elif expected == "stopped" and state != "stopped":
            findings.append({"instance_id": instance_id, "expected": "stopped", "actual": state})
    return findings


def handler(event, context):
    config = load_config()
    now = datetime.datetime.now(datetime.timezone.utc)
    expected = expected_state(config, now)
    findings = []
    if expected != "transition":
        states, online = observe(config["instance_ids"])
        findings = drift(expected, states, online, config["instance_ids"])
    CLOUDWATCH.put_metric_data(
        Namespace=config["metric_namespace"],
        MetricData=[
            {"MetricName": "Heartbeat", "Value": 1.0, "Unit": "Count"},
            {"MetricName": "Drift", "Value": float(len(findings)), "Unit": "Count"},
        ],
    )
    if findings:
        LOG.warning("schedule drift: %s", findings)
        topic = os.environ.get("NOTIFICATION_TOPIC_ARN")
        if topic:
            SNS.publish(TopicArn=topic, Subject="Instance schedule drift",
                        Message=json.dumps({"expected": expected, "at": now.isoformat(), "findings": findings}))
    return {"expected": expected, "drift": len(findings)}
