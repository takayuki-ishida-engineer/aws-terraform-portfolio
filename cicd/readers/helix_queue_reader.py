"""Read-only Helix queue and transport collector (Batch 11B B7, DUET-11B-203). Not executed here.

Emits the bodies that scripts/ci/draft_interface_binding.py compares:
- "sqs-queue-v2": queue_arn queue_url kms_key_arn policy reader reader_generation
  requested_attribute_names attributes, where attributes holds one typed GetQueueAttributes
  observation per requested name (state VALUE_OBSERVED | ABSENCE_CONFIRMED | UNOBTAINABLE,
  value, raw, requested, reader, observed_at, source_ref, absence_basis);
- "helix-transport-inventory-v2": bus_rule_arns rule_targets_by_arn queue_consumers_by_arn
  sns_subscriptions_by_topic_arn redrive_sources_by_queue_arn pipe_sources_by_arn
  archive_replay_authorized rule_managed_by listing_complete reader reader_generation.

Only read APIs are called, through the AWS CLI with the caller's own environment; this file
holds no credential, endpoint or account value. The reader never sets absence_basis: a basis
comes from registered behaviour evidence, so an absence stays unproven until reviewed.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

QUEUE_ATTRIBUTES = ("MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds", "RedriveAllowPolicy",
                    "RedrivePolicy", "SqsManagedSseEnabled", "VisibilityTimeout")
TIMERS = ("VisibilityTimeout", "MessageRetentionPeriod", "ReceiveMessageWaitTimeSeconds")
LISTINGS = ("ListArchives", "ListDeadLetterSourceQueues", "ListEventSourceMappings", "ListPipes",
            "ListReplays", "ListRules", "ListSubscriptionsByTopic", "ListTargetsByRule")
READER_ID = re.compile(r"[a-z0-9][a-z0-9-]{2,63}")
QUEUE_URL = re.compile(r"https://sqs\.([a-z0-9-]+)\.amazonaws\.com/([0-9]{12})/([A-Za-z0-9_-]{1,80})")
RULE_ARN = re.compile(r"arn:aws:events:[a-z0-9-]+:[0-9]{12}:rule/(?:([A-Za-z0-9._-]+)/)?([A-Za-z0-9._-]+)")


def aws(*args):
    """Run one read-only AWS CLI call and return its JSON result; the CLI follows pagination."""
    done = subprocess.run(["aws", *args, "--output", "json"], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError("aws " + args[0] + " " + args[1] + " failed")
    return json.loads(done.stdout or "{}")


def complete(result):
    """A listing is complete when the CLI returned no continuation token."""
    return "NextToken" not in result and "nextToken" not in result


def queue_arn(url):
    match = QUEUE_URL.fullmatch(url)
    if match is None:
        raise ValueError("unexpected queue URL")
    return "arn:aws:sqs:" + match.group(1) + ":" + match.group(2) + ":" + match.group(3)


def typed(name, raw):
    """Convert one GetQueueAttributes string like the comparison expects."""
    if name in TIMERS:
        if re.fullmatch("0|[1-9][0-9]{0,9}", raw) is None:
            raise ValueError("timer attribute is not a decimal integer")
        return int(raw)
    if name == "SqsManagedSseEnabled":
        if raw not in ("true", "false"):
            raise ValueError("SqsManagedSseEnabled is not a boolean string")
        return raw == "true"
    return json.loads(raw)


def queue_body(url, reader, reader_generation, observed_at, source_ref):
    identity = aws("sqs", "get-queue-attributes", "--queue-url", url,
                   "--attribute-names", "QueueArn", "KmsMasterKeyId", "Policy").get("Attributes", {})
    try:
        returned = aws("sqs", "get-queue-attributes", "--queue-url", url,
                       "--attribute-names", *QUEUE_ATTRIBUTES).get("Attributes", {})
        failed = False
    except RuntimeError:
        returned, failed = {}, True
    attributes = {}
    for name in QUEUE_ATTRIBUTES:
        if failed:
            state, raw, value = "UNOBTAINABLE", None, None
        elif name in returned:
            state, raw = "VALUE_OBSERVED", returned[name]
            value = typed(name, raw)
        else:
            state, raw, value = "ABSENCE_CONFIRMED", None, None
        attributes[name] = dict(state=state, value=value, raw=raw, requested=True, reader=reader,
                                observed_at=observed_at, source_ref=source_ref, absence_basis=None)
    policy = identity.get("Policy")
    return dict(queue_arn=identity.get("QueueArn"), queue_url=url, kms_key_arn=identity.get("KmsMasterKeyId"),
                policy=None if policy is None else json.loads(policy), reader=reader,
                reader_generation=reader_generation, requested_attribute_names=list(QUEUE_ATTRIBUTES),
                attributes=attributes)


def target_entry(target):
    retry = target.get("RetryPolicy") or {}
    return dict(id=target["Id"], arn=target["Arn"], role_arn=target.get("RoleArn"),
                dead_letter_arn=(target.get("DeadLetterConfig") or {}).get("Arn"),
                retry_policy=dict(maximum_event_age_in_seconds=retry.get("MaximumEventAgeInSeconds"),
                                  maximum_retry_attempts=retry.get("MaximumRetryAttempts")),
                input=target.get("Input"), input_path=target.get("InputPath"),
                input_transformer=target.get("InputTransformer"))


def transport_body(bus_name, rule_arns, queue_urls, topic_arns, archive_name, reader, reader_generation):
    listing = {name: True for name in LISTINGS}
    rules = aws("events", "list-rules", "--event-bus-name", bus_name)
    listing["ListRules"] = complete(rules)
    bus_rules = sorted(rule["Arn"] for rule in rules.get("Rules", []))
    managed_by = {}
    for arn in bus_rules:
        found = RULE_ARN.fullmatch(arn)
        if found is None:
            raise ValueError("unexpected rule ARN")
        described = aws("events", "describe-rule", "--name", found.group(2), "--event-bus-name", bus_name)
        value = described.get("ManagedBy")
        managed_by[arn] = (dict(state="VALUE_OBSERVED", value=value, absence_basis=None) if value is not None
                           else dict(state="ABSENCE_CONFIRMED", value=None, absence_basis=None))
    targets = {}
    for arn in rule_arns:
        found = RULE_ARN.fullmatch(arn)
        if found is None:
            raise ValueError("unexpected rule ARN")
        result = aws("events", "list-targets-by-rule", "--rule", found.group(2),
                     "--event-bus-name", found.group(1) or "default")
        listing["ListTargetsByRule"] = listing["ListTargetsByRule"] and complete(result)
        targets[arn] = {t["Id"]: target_entry(t) for t in result.get("Targets", [])}
    consumers, redrive, watched = {}, {}, {}
    for url in queue_urls:
        arn = queue_arn(url)
        watched[arn] = url
        mappings = aws("lambda", "list-event-source-mappings", "--event-source-arn", arn)
        listing["ListEventSourceMappings"] = listing["ListEventSourceMappings"] and complete(mappings)
        consumers[arn] = sorted(m["UUID"] for m in mappings.get("EventSourceMappings", []))
        sources = aws("sqs", "list-dead-letter-source-queues", "--queue-url", url)
        listing["ListDeadLetterSourceQueues"] = listing["ListDeadLetterSourceQueues"] and complete(sources)
        redrive[arn] = sorted(queue_arn(u) for u in sources.get("queueUrls", []))
    subscriptions = {}
    for topic in topic_arns:
        result = aws("sns", "list-subscriptions-by-topic", "--topic-arn", topic)
        listing["ListSubscriptionsByTopic"] = listing["ListSubscriptionsByTopic"] and complete(result)
        subscriptions[topic] = sorted(s["SubscriptionArn"] for s in result.get("Subscriptions", []))
    pipes = aws("pipes", "list-pipes")
    listing["ListPipes"] = complete(pipes)
    pipe_sources = {p["Arn"]: p["Source"] for p in pipes.get("Pipes", []) if p.get("Source") in watched}
    archives = aws("events", "list-archives", "--name-prefix", archive_name)
    listing["ListArchives"] = complete(archives)
    replays = aws("events", "list-replays", "--name-prefix", archive_name)
    listing["ListReplays"] = complete(replays)
    # 11B B7 | Phase 04: confirm the supplier of archive_replay_authorized; a replay listing
    # shows replays, not their authorization, so the reader reports null (unestablished).
    return dict(bus_rule_arns=bus_rules, rule_targets_by_arn=targets, queue_consumers_by_arn=consumers,
                sns_subscriptions_by_topic_arn=subscriptions, redrive_sources_by_queue_arn=redrive,
                pipe_sources_by_arn=pipe_sources, archive_replay_authorized=None,
                rule_managed_by=managed_by, listing_complete=listing, reader=reader,
                reader_generation=reader_generation)


# 11B B7 | Phase 04: run only under an approved read-only reader identity; confirm the CLI
# response field names (Attributes, Rules, ManagedBy, Targets, EventSourceMappings, queueUrls,
# Subscriptions, Pipes) against the service API before the output is registered as evidence.
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("--reader-id", required=True)
    parser.add_argument("--reader-generation", type=int, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--queue-url", action="append", required=True)
    parser.add_argument("--bus-name", required=True)
    parser.add_argument("--rule-arn", action="append", required=True)
    parser.add_argument("--topic-arn", action="append", required=True)
    parser.add_argument("--archive-name", required=True)
    args = parser.parse_args(argv)
    if READER_ID.fullmatch(args.reader_id) is None:
        parser.error("reader id must match " + READER_ID.pattern)
    if args.reader_generation < 1:
        parser.error("reader generation must be at least 1")
    observed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    output = dict(observed_at=observed_at,
                  queues={queue_arn(u): queue_body(u, args.reader_id, args.reader_generation, observed_at,
                                                   args.source_ref)
                          for u in args.queue_url},
                  transport=transport_body(args.bus_name, args.rule_arn, args.queue_url, args.topic_arn,
                                           args.archive_name, args.reader_id, args.reader_generation))
    json.dump(output, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
