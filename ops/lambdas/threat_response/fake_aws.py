"""A small AWS account in memory for the tests of the threat response. Not part of the function artifact.

Every call is first judged by the committed role policy (infra/modules/threat_response/policies), so a test fails when the
code needs a right that its role does not have. The fake shows how the code behaves. It is no proof of an AWS decision.
"""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cicd/contracts"))
import iam_policy  # noqa: E402

ACCOUNT, REGION, PREFIX, VPC = "000000000000", "ca-central-1", "project-prod", "vpc-0123456789abcdef0"
BOUNDARY = f"arn:aws:iam::{ACCOUNT}:policy/{PREFIX}-policy-boundary-workload"
TABLE = f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/{PREFIX}-ddb-response"
TOPICS = [f"arn:aws:sns:{REGION}:{ACCOUNT}:{PREFIX}-sns-security", f"arn:aws:sns:{REGION}:{ACCOUNT}:{PREFIX}-sns-security-escalation"]
QUEUES = {"intake": f"arn:aws:sqs:{REGION}:{ACCOUNT}:{PREFIX}-sqs-response", "actions": f"arn:aws:sqs:{REGION}:{ACCOUNT}:{PREFIX}-sqs-response-actions"}
FIREWALL = f"arn:aws:network-firewall:{REGION}:{ACCOUNT}:firewall/{PREFIX}-nfw"
VALUES = {"account": ACCOUNT, "region": REGION, "project": "project", "prefix": PREFIX, "namespace": PREFIX + "/response", "policy_path": "/response/",
          "vpc_id": VPC, "intake_queue": QUEUES["intake"], "action_queue": QUEUES["actions"], "topics": TOPICS, "table": TABLE,
          "evidence_bucket": PREFIX + "-s3-evidence", "keys": ["*"], "boundaries": [BOUNDARY],
          "protected_role_arns": [f"arn:aws:iam::{ACCOUNT}:role/{PREFIX}-role-sec-*", f"arn:aws:iam::{ACCOUNT}:role/{PREFIX}-role-deploy"]}
POLICIES = {name: iam_policy.render((ROOT / f"infra/modules/threat_response/policies/{name}.json.tftpl").read_text(encoding="utf-8"), VALUES)
            for name in ("decide", "contain", "watch")}


class AwsError(Exception):
    def __init__(self, code, **more):
        super().__init__(code)
        self.response = {"Error": {"Code": code}, **more}


class World:
    """State of the account. `fail` maps "service:Action" to the error code that the next calls raise. `after` maps an
    action to a change that somebody else makes right after its next call, so that a test can move the world between two steps."""

    def __init__(self):
        self.items, self.queues, self.notes, self.metrics, self.objects = {}, {"intake": [], "actions": []}, [], [], {}
        self.instances, self.groups, self.roles, self.users, self.policies, self.profiles = {}, {}, {}, {}, {}, {}
        self.snapshots, self.flushed, self.fail, self.denied, self.naps = [], [], {}, [], 0
        self.after, self.calls, self.flush_states, self.security_groups, self.forward_failures = {}, [], ["IN_PROGRESS", "COMPLETED"], {}, {}
        # Breaks the connection of a transaction that deletes: "before" it is carried out, "after" it, when only the answer is
        # missing, or "late", when it is carried out right before the next write.
        self.lost = None
        self.finish_calls = 0

    def targets(self):
        """Everything that a containment may change, to prove that a refusal changed nothing."""
        return copy.deepcopy((self.instances, self.groups, self.roles, self.users, self.snapshots, self.flushed))


class Fake:
    def __init__(self, world, role):
        self.world, self.role = world, role

    def call(self, action, resource="*", **context):
        if action in self.world.fail:
            raise AwsError(self.world.fail[action])
        if iam_policy.decide(POLICIES[self.role], action, resource, **context) != "allow":
            self.world.denied.append((self.role, action, resource))
            raise AwsError("AccessDenied")
        self.world.calls.append(action)
        change = self.world.after.pop(action, None)
        if change:
            change()


class Dynamo(Fake):
    @property
    def meta(self):
        return SimpleNamespace(config=SimpleNamespace(retries={"mode": "standard", "total_max_attempts": 1}))

    def _key(self, row):
        return row["PK"]["S"], row["SK"]["S"]

    def _check(self, held, condition, values):
        if condition is None:
            fits = True
        elif condition == "attribute_not_exists(PK)":
            fits = held is None
        elif condition in ("#v = :v", "#v = :v AND #d = :d"):
            fits = held is not None and held["version"] == values[":v"] and held["doc"] == values.get(":d", held["doc"])
        else:
            raise AssertionError("condition")
        if not fits:
            raise AwsError("ConditionalCheckFailedException")

    def put_item(self, TableName, Item, ConditionExpression, ExpressionAttributeNames=None, ExpressionAttributeValues=None):
        self.call("dynamodb:PutItem", TABLE, dynamodb__LeadingKeys=[Item["PK"]["S"]])
        self._check(self.world.items.get(self._key(Item)), ConditionExpression, ExpressionAttributeValues)
        self.world.items[self._key(Item)] = copy.deepcopy(Item)

    def transact_write_items(self, TransactItems):
        """All writes or none. The rights are those of the single writes."""
        if any("Delete" in row for row in TransactItems):
            self.world.finish_calls += 1
        rows = [(kind, part, part["Item"] if kind == "Put" else part["Key"]) for row in TransactItems for kind, part in row.items()]
        for kind, _, place in rows:
            self.call({"Put": "dynamodb:PutItem", "Delete": "dynamodb:DeleteItem"}[kind], TABLE, dynamodb__LeadingKeys=[place["PK"]["S"]])
        codes = []
        for _, part, place in rows:
            try:
                self._check(self.world.items.get(self._key(place)), part.get("ConditionExpression"), part.get("ExpressionAttributeValues", {}))
                codes.append("None")
            except AwsError:
                codes.append("ConditionalCheckFailed")
        if set(codes) != {"None"}:
            raise AwsError("TransactionCanceledException", CancellationReasons=[{"Code": code} for code in codes])
        lost = self.world.lost if "Delete" in [kind for kind, _, _ in rows] else None
        if lost == "late":
            self.world.after["dynamodb:PutItem"] = lambda: self._carry_out(rows)
        if lost in ("before", "late"):
            raise TimeoutError
        self._carry_out(rows)
        if lost == "after":
            raise TimeoutError

    def _carry_out(self, rows):
        for kind, _, place in rows:
            if kind == "Put":
                self.world.items[self._key(place)] = copy.deepcopy(place)
            else:
                del self.world.items[self._key(place)]

    def delete_item(self, TableName, Key, ConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues):
        self.call("dynamodb:DeleteItem", TABLE, dynamodb__LeadingKeys=[Key["PK"]["S"]])
        self._check(self.world.items.get(self._key(Key)), ConditionExpression, ExpressionAttributeValues)
        del self.world.items[self._key(Key)]

    def get_item(self, TableName, Key, ConsistentRead):
        self.call("dynamodb:GetItem", TABLE)
        row = self.world.items.get(self._key(Key))
        return {"Item": copy.deepcopy(row)} if row else {}

    def query(self, TableName, KeyConditionExpression, ExpressionAttributeValues, ConsistentRead, ExclusiveStartKey=None):
        """Two items per page, so that the paging of the store is used."""
        self.call("dynamodb:Query", TABLE)
        rows = sorted(key for key in self.world.items if key[0] == ExpressionAttributeValues[":p"]["S"])
        start = rows.index(self._key(ExclusiveStartKey)) + 1 if ExclusiveStartKey else 0
        page = rows[start:start + 2]
        more = {"LastEvaluatedKey": {"PK": {"S": page[-1][0]}, "SK": {"S": page[-1][1]}}} if start + 2 < len(rows) else {}
        return {"Items": [copy.deepcopy(self.world.items[key]) for key in page], **more}


class Queue(Fake):
    def send_message(self, QueueUrl, MessageBody):
        self.call("sqs:SendMessage", QUEUES[QueueUrl])
        self.world.queues[QueueUrl].append(json.loads(MessageBody))


class Topic(Fake):
    def publish(self, TopicArn, Subject, Message):
        if TopicArn in self.world.fail:  # only this topic is out of order
            raise AwsError(self.world.fail[TopicArn])
        self.call("sns:Publish", TopicArn)
        self.world.notes.append((TopicArn.rsplit("-", 1)[-1], Subject, json.loads(Message)))


class Metrics(Fake):
    def put_metric_data(self, Namespace, MetricData):
        self.call("cloudwatch:PutMetricData", cloudwatch__namespace=Namespace)
        self.world.metrics += [row["MetricName"] for row in MetricData]

    def get_metric_data(self, StartTime, EndTime, MetricDataQueries):
        self.call("cloudwatch:GetMetricData")
        names = {query["Id"]: query["MetricStat"]["Metric"]["Dimensions"][0]["Value"] for query in MetricDataQueries}
        return {"MetricDataResults": [{"Id": key, "Values": [self.world.forward_failures.get(name, 0)]} for key, name in names.items()]}


class Storage(Fake):
    def put_object(self, Bucket, Key, IfNoneMatch, ContentType, Body):
        self.call("s3:PutObject", f"arn:aws:s3:::{Bucket}/{Key}", **{"s3__if-none-match": IfNoneMatch})
        if Key in self.world.objects:
            raise AwsError("PreconditionFailed")
        self.world.objects[Key] = json.loads(Body)


class Pages:
    def __init__(self, page):
        self.page = page

    def paginate(self, **arguments):
        return [self.page(**arguments)]


class Iam(Fake):
    def get_access_key_last_used(self, AccessKeyId):
        self.call("iam:GetAccessKeyLastUsed")
        owner = next((user for user, keys in self.world.users.items() if AccessKeyId in keys), None)
        return {"UserName": owner} if owner else {}

    def get_paginator(self, name):
        if name == "list_access_keys":
            def page(UserName):
                self.call("iam:ListAccessKeys")
                return {"AccessKeyMetadata": [{"AccessKeyId": key, "Status": status} for key, status in self.world.users[UserName].items()]}
        else:
            def page(RoleName):
                self.call("iam:ListAttachedRolePolicies")
                return {"AttachedPolicies": [{"PolicyArn": arn} for arn in self.world.roles[RoleName]["attached"]]}
        return Pages(page)

    def update_access_key(self, UserName, AccessKeyId, Status):
        self.call("iam:UpdateAccessKey", f"arn:aws:iam::{ACCOUNT}:user/{UserName}")
        self.world.users[UserName][AccessKeyId] = Status

    def get_role(self, RoleName):
        self.call("iam:GetRole")
        row = self.world.roles.get(RoleName)
        if row is None:
            raise AwsError("NoSuchEntity")
        return {"Role": {"RoleName": RoleName, "RoleId": row["id"], **({"PermissionsBoundary": {"PermissionsBoundaryArn": row["boundary"]}} if row["boundary"] else {})}}

    def get_instance_profile(self, InstanceProfileName):
        self.call("iam:GetInstanceProfile")
        return {"InstanceProfile": {"Roles": [{"RoleName": self.world.profiles[InstanceProfileName]}]}}

    def create_policy(self, PolicyName, Path, PolicyDocument, Description, Tags):
        arn = f"arn:aws:iam::{ACCOUNT}:policy{Path}{PolicyName}"
        self.call("iam:CreatePolicy", arn)
        self.call("iam:TagPolicy", arn)
        if arn in self.world.policies:
            raise AwsError("EntityAlreadyExists")
        self.world.policies[arn] = json.loads(PolicyDocument)

    def get_policy(self, PolicyArn):
        self.call("iam:GetPolicy")
        return {"Policy": {"DefaultVersionId": "v1"}}

    def get_policy_version(self, PolicyArn, VersionId):
        self.call("iam:GetPolicyVersion")
        return {"PolicyVersion": {"Document": copy.deepcopy(self.world.policies[PolicyArn])}}

    def _change(self, action, role, arn):
        row = self.world.roles[role]
        self.call(action, f"arn:aws:iam::{ACCOUNT}:role/{role}", iam__PolicyARN=arn, **({"iam__PermissionsBoundary": row["boundary"]} if row["boundary"] else {}))
        return row["attached"]

    def attach_role_policy(self, RoleName, PolicyArn):
        attached = self._change("iam:AttachRolePolicy", RoleName, PolicyArn)
        attached += [PolicyArn] if PolicyArn not in attached else []

    def detach_role_policy(self, RoleName, PolicyArn):
        self._change("iam:DetachRolePolicy", RoleName, PolicyArn).remove(PolicyArn)


class Compute(Fake):
    def _instance(self, action, target):
        row = self.world.instances[target]
        marks = {"aws__ResourceTag/" + key: value for key, value in row["tags"].items()}
        self.call(action, f"arn:aws:ec2:{REGION}:{ACCOUNT}:instance/{target}", **marks)
        return row

    def describe_instances(self, InstanceIds):
        self.call("ec2:DescribeInstances")
        found = [(name, self.world.instances[name]) for name in InstanceIds if name in self.world.instances]
        return {"Reservations": [{"Instances": [{
            "InstanceId": name, "State": {"Name": row["state"]}, "Tags": [{"Key": k, "Value": v} for k, v in row["tags"].items()],
            "IamInstanceProfile": {"Arn": f"arn:aws:iam::{ACCOUNT}:instance-profile/{row['profile']}"}, "PrivateIpAddress": row["ip"],
            "NetworkInterfaces": [{}] * row["interfaces"], "SecurityGroups": [{"GroupId": g} for g in row["groups"]], "VpcId": VPC,
            "Placement": {"AvailabilityZone": REGION + "a"}, "BlockDeviceMappings": [{"Ebs": {"VolumeId": "vol-1"}}]}]} for name, row in found]}

    def describe_security_groups(self, GroupIds):
        self.call("ec2:DescribeSecurityGroups")
        return {"SecurityGroups": [{"GroupId": name, "VpcId": row["vpc"], "Tags": [{"Key": "project", "Value": row["project"]}],
                                    "IpPermissions": [{"IpRanges": [{"CidrIp": c} for c in row["open_to"]], "Ipv6Ranges": []}]}
                                   for name, row in self.world.security_groups.items() if name in GroupIds]}

    def describe_instance_attribute(self, InstanceId, Attribute):
        self.call("ec2:DescribeInstanceAttribute")
        return {"DisableApiTermination": {"Value": self.world.instances[InstanceId]["kept"]}}

    def modify_instance_attribute(self, InstanceId, Groups=None, DisableApiTermination=None):
        row = self._instance("ec2:ModifyInstanceAttribute", InstanceId)
        for group in Groups or []:
            self.call("ec2:ModifyInstanceAttribute", f"arn:aws:ec2:{REGION}:{ACCOUNT}:security-group/{group}",
                      **{"aws__ResourceTag/project": "project", "ec2__Vpc": f"arn:aws:ec2:{REGION}:{ACCOUNT}:vpc/{VPC}"})
        if Groups:
            row["groups"] = list(Groups)
        if DisableApiTermination:
            row["kept"] = DisableApiTermination["Value"]

    def create_snapshots(self, InstanceSpecification, Description, TagSpecifications):
        self._instance("ec2:CreateSnapshots", InstanceSpecification["InstanceId"])
        self.call("ec2:CreateSnapshots", f"arn:aws:ec2:{REGION}:{ACCOUNT}:volume/vol-1", **{"aws__ResourceTag/project": "project"})
        mark = {tag["Key"]: tag["Value"] for tag in TagSpecifications[0]["Tags"]}
        place = f"arn:aws:ec2:{REGION}::snapshot/*"
        self.call("ec2:CreateSnapshots", place, **{"aws__RequestTag/response": mark["response"]})
        self.call("ec2:CreateTags", place, ec2__CreateAction="CreateSnapshots")
        self.world.snapshots.append("snap-1")
        return {"Snapshots": [{"SnapshotId": "snap-1"}]}


class Scaling(Fake):
    def _group_of(self, target):
        return next(((name, row) for name, row in self.world.groups.items() if target in row["members"]), (None, None))

    def describe_auto_scaling_instances(self, InstanceIds):
        self.call("autoscaling:DescribeAutoScalingInstances")
        name, row = self._group_of(InstanceIds[0])
        return {"AutoScalingInstances": [{"AutoScalingGroupName": name, "LifecycleState": row["members"][InstanceIds[0]],
                                          "HealthStatus": "UNHEALTHY" if "sick" in self.world.fail else "HEALTHY"}] if row else []}

    def describe_auto_scaling_groups(self, AutoScalingGroupNames):
        self.call("autoscaling:DescribeAutoScalingGroups")
        row = self.world.groups[AutoScalingGroupNames[0]]
        return {"AutoScalingGroups": [{"MaxSize": row["max"], "DesiredCapacity": len([s for s in row["members"].values() if s == "InService"]),
                                       "Tags": [{"Key": k, "Value": v} for k, v in row["tags"].items()], "SuspendedProcesses": [{"ProcessName": p} for p in row["suspended"]],
                                       "Instances": [{"InstanceId": i, "LifecycleState": s, "HealthStatus": "Healthy"} for i, s in row["members"].items()]}]}

    def _move(self, action, target, group, state):
        row = self.world.groups[group]
        self.call(action, f"arn:aws:autoscaling:{REGION}:{ACCOUNT}:autoScalingGroup:x:autoScalingGroupName/{group}",
                  **{"aws__ResourceTag/" + k: v for k, v in row["tags"].items()})
        row["members"][target] = state

    def enter_standby(self, InstanceIds, AutoScalingGroupName, ShouldDecrementDesiredCapacity):
        assert ShouldDecrementDesiredCapacity is False
        self._move("autoscaling:EnterStandby", InstanceIds[0], AutoScalingGroupName, "Standby" if "stuck" not in self.world.fail else "EnteringStandby")

    def exit_standby(self, InstanceIds, AutoScalingGroupName):
        self._move("autoscaling:ExitStandby", InstanceIds[0], AutoScalingGroupName, "InService")


class Firewall(Fake):
    def start_flow_flush(self, FirewallArn, AvailabilityZone, FlowFilters):
        assert FirewallArn == FIREWALL
        self.call("network-firewall:StartFlowFlush")  # no resource types: the policy must name every resource
        self.world.flushed.append(FlowFilters[0]["SourceAddress"]["AddressDefinition"])
        return {"FlowOperationId": "00000000-0000-0000-0000-000000000001", "FlowOperationStatus": "IN_PROGRESS"}

    def describe_flow_operation(self, FirewallArn, AvailabilityZone, FlowOperationId):
        """The states of `flush_states` one after the other; the last one stays."""
        self.call("network-firewall:DescribeFlowOperation")
        states = self.world.flush_states
        return {"FlowOperationStatus": states.pop(0) if len(states) > 1 else states[0]}


def clients(world, role):
    def nap(seconds):
        world.naps += 1
    kinds = {"dynamodb": Dynamo, "dynamodb-finish": Dynamo, "sns": Topic, "sqs": Queue, "ec2": Compute, "iam": Iam, "autoscaling": Scaling, "s3": Storage,
             "cloudwatch": Metrics, "cloudwatch-us-east-1": Metrics, "network-firewall": Firewall}
    return {**{name: kind(world, role) for name, kind in kinds.items()}, "sleep": nap}
