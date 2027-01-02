"""Read-only facts about a target, taken before a decision and again right before every effect.

Every function returns plain values. A read that fails raises, and the caller treats a missing fact as a failed check.
"""
import re

CLUSTER_TAGS = ("eks:", "kubernetes.io/cluster/", "karpenter.sh/", "k8s.io/")
POLICIES_PER_ROLE = 10  # default quota of managed policies per role


def tags(row, key="Tags"):
    return {tag["Key"]: tag["Value"] for tag in row.get(key) or []}


def access_key(clients, config, key_id):
    iam = clients["iam"]
    user = iam.get_access_key_last_used(AccessKeyId=key_id).get("UserName")
    if not user:
        return {"exists": False}
    rows = [row for page in iam.get_paginator("list_access_keys").paginate(UserName=user) for row in page["AccessKeyMetadata"]]
    status = {row["AccessKeyId"]: row["Status"] for row in rows}.get(key_id)
    return {"exists": status is not None, "active": status == "Active", "user_name": user, "protected": user in config["protected_users"],
            "known_use": user in config["known_users"]}


def role(clients, config, name):
    """Role with its boundary and the room for one more policy."""
    iam = clients["iam"]
    row = iam.get_role(RoleName=name)["Role"]
    attached = [p["PolicyArn"] for page in iam.get_paginator("list_attached_role_policies").paginate(RoleName=name) for p in page["AttachedPolicies"]]
    return {"role_name": row["RoleName"], "role_id": row["RoleId"], "attached": attached,
            "role_bounded": (row.get("PermissionsBoundary") or {}).get("PermissionsBoundaryArn") in config["boundary_arns"],
            "policy_slot_free": len(attached) < POLICIES_PER_ROLE,
            "role_protected": row["RoleName"].startswith(config["prefix"] + "-role-sec-") or row["RoleName"] in config["protected_roles"]}


def scaling_group(clients, instance_id):
    client = clients["autoscaling"]
    found = client.describe_auto_scaling_instances(InstanceIds=[instance_id])["AutoScalingInstances"]
    if not found:
        return None
    name = found[0]["AutoScalingGroupName"]
    group = client.describe_auto_scaling_groups(AutoScalingGroupNames=[name])["AutoScalingGroups"][0]
    healthy = [row["InstanceId"] for row in group["Instances"] if row["LifecycleState"] == "InService" and row["HealthStatus"] == "Healthy"
               and row["InstanceId"] != instance_id]
    stopped = {row["ProcessName"] for row in group.get("SuspendedProcesses", [])}
    allowed = tags(group).get("response") == "isolate"
    marked = allowed and not stopped & {"Launch", "AddToLoadBalancer"}
    return {"name": name, "allowed": allowed, "state": found[0]["LifecycleState"], "health": found[0]["HealthStatus"].lower(), "healthy_peers": len(healthy),
            "marked": marked, "separable": marked and found[0]["LifecycleState"] in ("InService", "Standby"),
            "room": group["MaxSize"] - group["DesiredCapacity"]}


def instance(clients, config, instance_id):
    rows = [row for page in clients["ec2"].describe_instances(InstanceIds=[instance_id])["Reservations"] for row in page["Instances"]]
    if len(rows) != 1 or rows[0]["State"]["Name"] in ("terminated", "shutting-down"):
        return {"exists": False}
    row, group = rows[0], scaling_group(clients, instance_id)
    mark = tags(row)
    profile = (row.get("IamInstanceProfile") or {}).get("Arn", "").rsplit("/", 1)[-1]
    roles = clients["iam"].get_instance_profile(InstanceProfileName=profile)["InstanceProfile"]["Roles"] if profile else []
    owner = role(clients, config, roles[0]["RoleName"]) if roles else {}
    return {"exists": True, "state": row["State"]["Name"], "allowed": mark.get("response") == "isolate" and (group is None or group["allowed"]),
            "protected": mark.get("response") == "never" or instance_id in config["protected_instances"] or owner.get("role_protected", False),
            "cluster_node": any(key.startswith(CLUSTER_TAGS) for key in mark), "scheduled": instance_id in config["scheduled_instances"],
            "healthy_peers": group["healthy_peers"] if group else 0, "separable": group is None or group["separable"],
            "scaling_group": group and group["name"], "scaling_state": group and group["state"], "scaling_health": group and group["health"],
            "scaling_marked": group is None or group["marked"], "scaling_room": group["room"] if group else 1, "vpc_id": row.get("VpcId"),
            "single_interface": len(row.get("NetworkInterfaces", [])) == 1,
            "security_groups": sorted(item["GroupId"] for item in row.get("SecurityGroups", [])),
            "private_ip": row.get("PrivateIpAddress"), "availability_zone": row["Placement"]["AvailabilityZone"],
            "volumes": sorted(item["Ebs"]["VolumeId"] for item in row.get("BlockDeviceMappings", []) if "Ebs" in item),
            **{name: owner[name] for name in ("role_name", "role_id", "role_bounded", "policy_slot_free") if name in owner}}


def open_to_the_internet(group):
    ranges = [item for rule in group.get("IpPermissions", []) for item in rule.get("IpRanges", []) + rule.get("Ipv6Ranges", [])]
    return any(item.get("CidrIp") == "0.0.0.0/0" or item.get("CidrIpv6") == "::/0" for item in ranges)


def restorable(clients, config, group_ids, vpc_id):
    """True when an instance may get these groups: of the project, in the same VPC, not the isolation group and without a rule for everybody."""
    rows = clients["ec2"].describe_security_groups(GroupIds=group_ids)["SecurityGroups"]
    return (sorted(row["GroupId"] for row in rows) == sorted(group_ids) and config["isolation_group"] not in group_ids
            and all(row["VpcId"] == vpc_id and tags(row).get("project") == config["project"] and not open_to_the_internet(row) for row in rows))


def for_action(clients, config, action, target, role_name=None):
    """Facts for one action. A role is found by its name, and its ID must be the one of the signal."""
    if action == "disable_access_key":
        return access_key(clients, config, target)
    if action in ("deny_instance_session", "isolate_instance"):
        return instance(clients, config, target)
    if not role_name or not re.fullmatch(r"[\w+=,.@-]{1,64}", role_name):
        return {"exists": False}
    row = role(clients, config, role_name)
    return dict(row, exists=row["role_id"] == target, protected=row["role_protected"])
