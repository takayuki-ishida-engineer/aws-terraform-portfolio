"""The effects. Each action reads the live state, compares it with the approved operation, changes one thing and reads it back.

live(...)    facts of the target right now, for decide.open_reasons. Raises Refused when it is no longer the target that was
             decided. `done` names the own steps that already changed it.
before(...)  the record of the state before the first effect
steps(...)   ordered (name, call) pairs. live() is asked again before each of them, and each is recorded before and after it runs.
after(...)   {"applied": all settings were read back, "checks": one result per question, "limits": what no API shows}. An attached
             policy needs minutes to work everywhere, a security group change leaves tracked connections open, and a flush that
             has only started has cut nothing yet.
"""
from collections import namedtuple
import json
import time

import facts
from operations import deny_document
from signals import Refused, digest

Action = namedtuple("Action", "live before steps after")
STANDBY_POLLS, STANDBY_WAIT = 24, 5  # two minutes
FLUSH_POLLS, FLUSH_WAIT = 12, 5  # one minute


def wait(clients, polls, seconds, ready):
    """True as soon as ready() is true; False after the last look."""
    for number in range(polls):
        if ready():
            return True
        if number + 1 < polls:
            clients.get("sleep", time.sleep)(seconds)
    return False


# --- access key -------------------------------------------------------------------------------------------------------

def key_live(clients, config, p, done):
    now = facts.access_key(clients, config, p["access_key_id"])
    if now["exists"] and now["user_name"] != p["user_name"]:
        raise Refused("target_changed")
    return now


def key_before(clients, config, p):
    return {"active": facts.access_key(clients, config, p["access_key_id"])["active"]}


def key_steps(clients, config, p, before):
    return [("disable", lambda: clients["iam"].update_access_key(UserName=p["user_name"], AccessKeyId=p["access_key_id"], Status="Inactive"))]


def key_after(clients, config, p, before):
    inactive = facts.access_key(clients, config, p["access_key_id"]).get("active") is False
    return {"applied": inactive, "checks": {"key": "inactive" if inactive else "active", "sessions_made_with_the_key": "unverified"},
            "limits": ["sessions_made_with_the_key_stay_until_they_expire"]}


# --- sessions of a role -----------------------------------------------------------------------------------------------

def policy_arn(config, name):
    return f"arn:aws:iam::{config['account']}:policy/{config['policy_path'].strip('/')}/{name}"


def prepared_policy(clients, config, p):
    """The deny that the decision side prepared must still be exactly the approved one."""
    arn = policy_arn(config, p["policy_name"])
    version = clients["iam"].get_policy(PolicyArn=arn)["Policy"]["DefaultVersionId"]
    document = clients["iam"].get_policy_version(PolicyArn=arn, VersionId=version)["PolicyVersion"]["Document"]
    expected = deny_document("instance", p["role_id"], p["instance_id"]) if "instance_id" in p else deny_document("before", p["role_id"], p["before"])
    if version != "v1" or document != expected or digest(document) != p["policy_sha256"]:
        raise Refused("policy_changed")


def session_live(clients, config, p, done):
    row = facts.role(clients, config, p["role_name"])
    if row["role_id"] != p["role_id"]:
        raise Refused("target_changed")
    prepared_policy(clients, config, p)
    now = facts.instance(clients, config, p["instance_id"]) if "instance_id" in p else {"exists": True, "protected": row["role_protected"]}
    if now.get("role_id", p["role_id"]) != p["role_id"]:
        raise Refused("target_changed")
    attached = policy_arn(config, p["policy_name"]) in row["attached"]
    return dict(now, role_bounded=row["role_bounded"], policy_slot_free=row["policy_slot_free"] or attached)


def session_before(clients, config, p):
    return {"attached": policy_arn(config, p["policy_name"]) in facts.role(clients, config, p["role_name"])["attached"]}


def session_steps(clients, config, p, before):
    return [("attach_deny", lambda: clients["iam"].attach_role_policy(RoleName=p["role_name"], PolicyArn=policy_arn(config, p["policy_name"])))]


def session_after(clients, config, p, before):
    attached = policy_arn(config, p["policy_name"]) in facts.role(clients, config, p["role_name"])["attached"]
    return {"applied": attached, "checks": {"policy": "attached" if attached else "not_attached", "calls_of_the_session": "unverified", "way_in": "unverified"},
            "limits": ["policy_change_needs_minutes", "new_sessions_possible_until_the_cause_is_removed"]}


def session_release_live(clients, config, p, done):
    row = facts.role(clients, config, p["role_name"])
    if row["role_id"] != p["role_id"]:
        raise Refused("target_changed")
    return {"exists": True, "protected": row["role_protected"], "restore_is_safe": True,
            "still_contained": policy_arn(config, p["policy_name"]) in row["attached"] or "detach_deny" in done}


def session_release_steps(clients, config, p, before):
    return [("detach_deny", lambda: clients["iam"].detach_role_policy(RoleName=p["role_name"], PolicyArn=policy_arn(config, p["policy_name"])))]


def session_release_after(clients, config, p, before):
    free = policy_arn(config, p["policy_name"]) not in facts.role(clients, config, p["role_name"])["attached"]
    return {"applied": free, "checks": {"policy": "detached" if free else "attached", "service_and_logs": "unverified"}, "limits": ["policy_change_needs_minutes"]}


# --- instance ---------------------------------------------------------------------------------------------------------

FIXED = ("private_ip", "availability_zone", "scaling_group", "volumes")


def protected_from_termination(clients, instance_id):
    return clients["ec2"].describe_instance_attribute(InstanceId=instance_id, Attribute="disableApiTermination")["DisableApiTermination"]["Value"]


def instance_live(clients, config, p, done):
    now = facts.instance(clients, config, p["instance_id"])
    if not now["exists"]:
        return now
    wanted = [config["isolation_group"]] if "isolate" in done else p["security_groups"]
    if now["security_groups"] != wanted or any(now[name] != p[name] for name in FIXED):
        raise Refused("target_changed")
    if "standby_reached" in done and now["scaling_state"] != "Standby":
        raise Refused("standby_lost")
    if "standby" in done and now["scaling_state"] == "EnteringStandby":
        now = dict(now, separable=now["scaling_marked"])  # the own step is on its way
    return now


def instance_before(clients, config, p):
    now = facts.instance(clients, config, p["instance_id"])
    return {**{name: now[name] for name in ("security_groups", "scaling_state", "scaling_health", "state", "role_name", *FIXED) if name in now},
            "termination_protection": protected_from_termination(clients, p["instance_id"])}


def standby_reached(clients, p):
    """Without a confirmed standby the group could replace the instance, so nothing may follow."""
    if not wait(clients, STANDBY_POLLS, STANDBY_WAIT, lambda: facts.scaling_group(clients, p["instance_id"])["state"] == "Standby"):
        raise Refused("standby_not_reached")


def flush_state(clients, config, p, operation_id):
    return clients["network-firewall"].describe_flow_operation(FirewallArn=config["firewall_arn"], AvailabilityZone=p["availability_zone"],
                                                               FlowOperationId=operation_id)["FlowOperationStatus"]


def flush_completed(clients, config, p, operation_id):
    """The last state that could be read. Only COMPLETED cuts the flows; the caller never treats the start as the end."""
    seen = []

    def ready():
        seen[:] = [flush_state(clients, config, p, operation_id)]
        return seen[0] != "IN_PROGRESS"
    wait(clients, FLUSH_POLLS, FLUSH_WAIT, ready)
    return {"flow_flush": seen[0]}


def instance_steps(clients, config, p, before):
    """No replacement first, then the evidence of the disks, then the isolation (docs/threat-response.md, section 4)."""
    ec2, target, started = clients["ec2"], p["instance_id"], {}
    mark = [{"ResourceType": "snapshot", "Tags": [{"Key": "project", "Value": config["project"]}, {"Key": "env", "Value": config["environment"]},
                                                   {"Key": "response", "Value": "evidence"}, {"Key": "source-instance", "Value": target}]}]

    def flush():
        address = {"AddressDefinition": p["private_ip"] + "/32"}
        started["id"] = clients["network-firewall"].start_flow_flush(FirewallArn=config["firewall_arn"], AvailabilityZone=p["availability_zone"], FlowFilters=[
            {"SourceAddress": address}, {"DestinationAddress": address}])["FlowOperationId"]
        return {"flow_operation": started["id"]}
    steps = [("keep", lambda: ec2.modify_instance_attribute(InstanceId=target, DisableApiTermination={"Value": True}) and None)]
    if p["scaling_group"]:
        if before["scaling_state"] != "Standby":
            steps.append(("standby", lambda: clients["autoscaling"].enter_standby(InstanceIds=[target], AutoScalingGroupName=p["scaling_group"],
                                                                                  ShouldDecrementDesiredCapacity=False) and None))
        steps.append(("standby_reached", lambda: standby_reached(clients, p)))
    steps += [("snapshot", lambda: {"snapshots": sorted(row["SnapshotId"] for row in ec2.create_snapshots(
                  InstanceSpecification={"InstanceId": target}, Description="Incident evidence", TagSpecifications=mark)["Snapshots"])}),
              ("isolate", lambda: ec2.modify_instance_attribute(InstanceId=target, Groups=[config["isolation_group"]]) and None)]
    if config.get("firewall_arn"):
        steps += [("flush_firewall_flows", flush), ("read_flush", lambda: flush_completed(clients, config, p, started["id"]))]
    return steps


def instance_after(clients, config, p, before, details=None):
    now = facts.instance(clients, config, p["instance_id"])
    settings = (now["exists"] and now["security_groups"] == [config["isolation_group"]] and (not p["scaling_group"] or now["scaling_state"] == "Standby")
                and protected_from_termination(clients, p["instance_id"]))
    flows = (details or {}).get("flow_flush", "UNKNOWN") if config.get("firewall_arn") else "NO_FIREWALL"
    return {"applied": bool(settings) and flows in ("COMPLETED", "NO_FIREWALL"),
            "checks": {"settings": "applied" if settings else "not_applied", "firewall_flows": flows.lower(), "connections_inside_the_vpc": "unverified",
                       "way_in": "unverified"},
            "limits": ["tracked_connections_inside_the_vpc_stay_until_timeout", "traffic_needs_a_flow_log_check"]}


def instance_release_live(clients, config, p, done):
    now = facts.instance(clients, config, p["instance_id"])
    if not now["exists"]:
        return now
    wanted = p["restore"]["security_groups"] if "restore_groups" in done else [config["isolation_group"]]
    if any(now[name] != p[name] for name in FIXED):
        raise Refused("target_changed")
    returns = p["scaling_group"] and p["restore"]["in_service"] and "leave_standby" not in done
    return dict(now, still_contained=now["security_groups"] == wanted,
                restore_is_safe=facts.restorable(clients, config, p["restore"]["security_groups"], now["vpc_id"]) and (not returns or now["scaling_room"] >= 1))


def back_in_service(clients, p):
    def ready():
        now = facts.scaling_group(clients, p["instance_id"])
        return now is not None and (now["state"], now["health"]) == ("InService", "healthy")
    if not wait(clients, STANDBY_POLLS, STANDBY_WAIT, ready):
        raise Refused("service_not_restored")


def instance_release_steps(clients, config, p, before):
    """The end state comes from the statement of a person, never from the time before the attack."""
    ec2, target, wanted = clients["ec2"], p["instance_id"], p["restore"]
    steps = [("restore_groups", lambda: ec2.modify_instance_attribute(InstanceId=target, Groups=wanted["security_groups"]) and None)]
    if p["scaling_group"] and wanted["in_service"]:
        steps += [("leave_standby", lambda: clients["autoscaling"].exit_standby(InstanceIds=[target], AutoScalingGroupName=p["scaling_group"]) and None),
                  ("in_service", lambda: back_in_service(clients, p))]
    steps.append(("restore_protection", lambda: ec2.modify_instance_attribute(InstanceId=target, DisableApiTermination={"Value": wanted["termination_protection"]}) and None))
    return steps


def instance_release_after(clients, config, p, before, details=None):
    now, wanted = facts.instance(clients, config, p["instance_id"]), p["restore"]
    settings = (now["exists"] and now["security_groups"] == wanted["security_groups"]
                and protected_from_termination(clients, p["instance_id"]) == wanted["termination_protection"])
    scaling = "no_group" if not p["scaling_group"] else f"{now.get('scaling_state')}/{now.get('scaling_health')}"
    serving = not p["scaling_group"] or (scaling == "InService/healthy" if wanted["in_service"] else now.get("scaling_state") == "Standby")
    return {"applied": bool(settings and serving), "checks": {"settings": "applied" if settings else "not_applied", "scaling": scaling, "service_and_logs": "unverified"},
            "limits": ["application_and_log_delivery_need_a_check_by_a_person"]}


TABLE = {"disable_access_key": Action(key_live, key_before, key_steps, key_after),
         "deny_instance_session": Action(session_live, session_before, session_steps, session_after),
         "revoke_role_sessions": Action(session_live, session_before, session_steps, session_after),
         "release_instance_session": Action(session_release_live, session_before, session_release_steps, session_release_after),
         "release_role_sessions": Action(session_release_live, session_before, session_release_steps, session_release_after),
         "isolate_instance": Action(instance_live, instance_before, instance_steps, instance_after),
         "release_instance": Action(instance_release_live, instance_before, instance_release_steps, instance_release_after)}
WITH_DETAILS = {"isolate_instance", "release_instance"}  # their after() also gets what the steps returned


def lock_name(action, parameters):
    """Two operations on the same instance, key or role never overlap."""
    return parameters.get("instance_id") or parameters.get("access_key_id") or parameters["role_name"]


def keep(clients, config, path, document):
    """Write one evidence object. An existing object is never replaced."""
    clients["s3"].put_object(Bucket=config["evidence_bucket"], Key=path, IfNoneMatch="*", ContentType="application/json",
                             Body=json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return digest(document)
