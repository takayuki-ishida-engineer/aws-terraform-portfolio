"""Configuration, clients and messages that the three functions share. AWS SDK clients are created on first use only."""
from datetime import datetime, timezone
import json
import os
import re

import decide

NAMES = ("ACCOUNT", "REGION", "PROJECT", "ENVIRONMENT", "TABLE", "TOPIC", "ESCALATION_TOPIC", "INTAKE_QUEUE", "ACTION_QUEUE", "EVIDENCE_BUCKET",
         "ISOLATION_GROUP", "FIREWALL_ARN", "POLICY_PATH", "METRIC_NAMESPACE")
LISTS = ("BOUNDARY_ARNS", "APPROVER_ROLE_IDS", "PROTECTED_USERS", "KNOWN_USERS", "PROTECTED_ROLES", "PROTECTED_INSTANCES", "SCHEDULED_INSTANCES",
         "FRAMEWORK_NAMES", "OWN_NAMES", "FORWARD_RULES")
SERVICES = ("dynamodb", "sns", "sqs", "ec2", "iam", "autoscaling", "s3", "cloudwatch", "network-firewall", "cloudwatch-us-east-1")


def checked_writer(client):
    """Only the final release transaction has this retry budget. Check cached clients as well."""
    retry = getattr(getattr(getattr(client, "meta", None), "config", None), "retries", None)
    if not isinstance(retry, dict) or retry.get("mode") != "standard" or type(retry.get("total_max_attempts")) is not int or retry["total_max_attempts"] != 1:
        raise ValueError("release_retry_policy")
    return client


def final_writer(factory, config_type):
    config = config_type(retries={"mode": "standard", "total_max_attempts": 1})
    return checked_writer(factory("dynamodb", config=config))


class Clients(dict):
    def __missing__(self, name):
        if name not in SERVICES and name != "dynamodb-finish":
            raise KeyError(name)
        import boto3  # noqa: PLC0415
        if name == "dynamodb-finish":
            from botocore.config import Config  # noqa: PLC0415
            self[name] = final_writer(boto3.client, Config)
            return self[name]
        self[name] = boto3.client("cloudwatch", region_name="us-east-1") if name == "cloudwatch-us-east-1" else boto3.client(name)
        return self[name]


def load(environment=os.environ):
    """Read and check the settings. A wrong limit stops the function, and the queue keeps the events."""
    config = {name.lower(): environment[name] for name in NAMES}
    config.update({name.lower(): json.loads(environment[name]) for name in LISTS})
    config["policy"] = json.loads(environment["RESPONSE_POLICY"])
    config["prefix"] = config["project"] + "-" + config["environment"]
    errors = decide.policy_errors(config["policy"])
    if errors or not re.fullmatch(r"[0-9]{12}", config["account"]) or not all(isinstance(config[name.lower()], list) for name in LISTS):
        raise ValueError("response_settings:" + ",".join(errors))
    return config


def now():
    return datetime.now(timezone.utc)


def send(clients, url, body):
    clients["sqs"].send_message(QueueUrl=url, MessageBody=json.dumps(body, sort_keys=True))


def metric(clients, config, name, value=1):
    clients["cloudwatch"].put_metric_data(Namespace=config["metric_namespace"], MetricData=[{"MetricName": name, "Value": value, "Unit": "Count"}])


def tell(clients, config, subject, body, urgent=False):
    """Notify people. False when a topic did not accept the message; the caller keeps the notice open for the watch function.

    Every topic is tried by itself, so a failure of the first contact never keeps an urgent notice from the second one.
    """
    text, missed = json.dumps(body, sort_keys=True, indent=1), False
    for topic in [config["topic"]] + ([config["escalation_topic"]] if urgent else []):
        try:
            clients["sns"].publish(TopicArn=topic, Subject=subject[:100], Message=text)
        except Exception:  # noqa: BLE001 - a notification problem must not hide the decision
            missed = True
    if missed:
        metric(clients, config, "NotificationFailed")
    return not missed
