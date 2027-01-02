"""Watches the response itself, every five minutes, on a path of its own.

- a heartbeat goes through the intake queue and must come back in the table
- a notice that did not reach the topic is sent again
- an answer that is late goes to the second contact, again and again. It never becomes an automatic action.
- a run that did not end is reported until a person has looked up its result and recorded it as settled
- an automatic operation that never started is reported as well: its approval and its message have ended by then
- a note of a person (settled, confirmed, recovery, recovered, dismissed) or the end of a hold leads to a new look at its incident
- an incident is reported once a day until its recovery is complete
- failed forwarding of the us-east-1 rules is visible only in that Region, so its metric is read here
The success metric at the end is the sign of life: its alarm treats missing data as a failure.
"""
from datetime import timedelta

import decide
import operations
import runtime
from store import Table

CLIENTS = runtime.Clients()
LEASE = timedelta(minutes=15)
BEAT_LIMIT = timedelta(minutes=15)
REMINDER = timedelta(hours=24)


def check_beat(clients, config, table, now):
    beat, _ = table.get("BEAT", "INTAKE")
    first = table.save("BEAT", "FIRST", lambda old: {"sent": now.isoformat()} if old is None else None)
    last = (beat or first)["sent"]
    late = now - decide.moment(last) > BEAT_LIMIT
    if late:
        runtime.metric(clients, config, "IntakeSilent")
        runtime.tell(clients, config, "Security intake is silent", {"last_heartbeat": last, "runbook": "docs/threat-response.md"}, True)
    runtime.send(clients, config["intake_queue"], {"source": "response", "kind": "heartbeat", "sent": now.isoformat()})
    return not late


def check_forwarding(clients, config, now):
    """Rules of us-east-1 send IAM, sign-in and organization events home. A metric that cannot be read counts as a failure."""
    names = [f"{config['prefix']}-rule-sec-{rule}" for rule in config["forward_rules"]]
    if not names:
        return True
    queries = [{"Id": f"r{number}", "ReturnData": True, "MetricStat": {"Period": 300, "Stat": "Sum", "Metric": {
        "Namespace": "AWS/Events", "MetricName": "FailedInvocations", "Dimensions": [{"Name": "RuleName", "Value": name}]}}} for number, name in enumerate(names)]
    try:
        answer = clients["cloudwatch-us-east-1"].get_metric_data(StartTime=now - timedelta(minutes=15), EndTime=now, MetricDataQueries=queries)
        failed = sorted(names[int(row["Id"][1:])] for row in answer["MetricDataResults"] if sum(row["Values"]) > 0)
    except Exception as error:  # noqa: BLE001 - people hear about it, and the missing success metric raises the alarm as well
        failed = ["not_readable:" + type(error).__name__]
    if failed:
        runtime.metric(clients, config, "ForwardingFailed")
        runtime.tell(clients, config, "Security events of us-east-1 did not arrive", {"rules": failed, "runbook": "docs/threat-response.md"}, True)
    return not failed


def never_started(table, name, now):
    """No run exists, although the longest approval and the message of the action queue have both ended (900 seconds, LEASE)."""
    plan, _ = table.get("OP#" + name, "PLAN")
    return now - decide.moment(plan["created_at"]) > LEASE and table.get("RUN#" + name, "STATE")[0] is None


def check_incident(clients, config, table, place, now, records, holds):
    incident, _ = table.get(place, "STATE")
    if operations.notes_about(incident, records, holds) != incident["noted"] and incident["status"] not in operations.CLOSED:
        runtime.send(clients, config["intake_queue"], {"source": "response", "kind": "continue", "incident": incident["id"]})
        return False
    news = {}
    reminded = incident.get("reminded_at")
    quiet = reminded is not None and now - decide.moment(reminded) < timedelta(seconds=config["policy"]["answer_seconds"])
    for name in incident["operations"]:
        run, _ = table.get("RUN#" + name, "STATE")
        if run and run["status"] == "EXECUTING" and now - decide.moment(run["started_at"]) > LEASE and not quiet:
            news["unfinished_operation"] = name
    if incident["status"] == "CONTAINING" and not quiet and never_started(table, incident["notice"]["operation"], now):
        news["operation_not_started"] = incident["notice"]["operation"]
    if incident["notice_open"]:
        news["repeated_notice"] = incident["notice"]
    if incident["status"] in ("AWAITING_APPROVAL", "AWAITING_PEOPLE") and incident["answer_by"] and now > decide.moment(incident["answer_by"]):
        news["no_answer_since"] = incident["answer_by"]
    held = operations.held(incident, holds)
    lasting = held or incident["status"] in ("APPLIED", "CONTAINED", "RECONCILE", "RECOVERING")
    if lasting and now - decide.moment(incident.get("reminded_at") or incident["opened_at"]) > REMINDER:
        news["still_open_since"] = incident["opened_at"]
    settled = incident["status"] in {"NOTIFIED", *operations.CLOSED} and not incident["notice_open"] and not held
    if not news:
        return settled
    # A repeated notice is as urgent as the first one was: an incident that waits for people tells both contacts.
    waiting = incident["notice_open"] and incident["answer_by"] is not None
    urgent = waiting or bool({"unfinished_operation", "operation_not_started", "no_answer_since"} & set(news))
    if runtime.tell(clients, config, f"Security incident needs attention: {incident['id']}", {"incident": incident["id"], "status": incident["status"], **news}, urgent):
        def change(old):
            if old["last"] != incident["last"]:
                return None
            later = {"answer_by": (now + timedelta(seconds=config["policy"]["answer_seconds"])).isoformat()} if "no_answer_since" in news else {}
            return dict(old, notice_open=False, reminded_at=now.isoformat(), **later)
        table.save(place, "STATE", change)
    if {"unfinished_operation", "operation_not_started"} & set(news):
        runtime.metric(clients, config, "OperationUnfinished")
    return False


def watch(clients, config, table, clock=runtime.now):
    now = clock()
    healthy = check_beat(clients, config, table, now)
    records, holds = [change for _, change in table.rows("CHANGE")], operations.holding(table)
    for place, _ in table.rows("OPEN"):
        text, version = table.read("OPEN", place)  # read before the incident, so a mark that is written anew meanwhile stays
        if text is not None and check_incident(clients, config, table, place, now, records, holds):
            table.remove("OPEN", place, text, version)
    healthy = check_forwarding(clients, config, now) and healthy
    if healthy:
        runtime.metric(clients, config, "WatchCompleted")
    return healthy


def handler(event, context):
    config = runtime.load()
    watch(CLIENTS, config, Table(CLIENTS["dynamodb"], config["table"]))
