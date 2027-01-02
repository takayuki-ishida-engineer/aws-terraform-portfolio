"""Synthetic events through all three functions, with their real role policies and an account in memory (fake_aws).

The cases follow policy 06B "試験と判定": regular path, correlation, legitimate administration, false alarm, a name match
alone, duplicate and late events, missing data, missing right, expired approval, target outside the list, conflicts with
Terraform, Auto Scaling, EKS, Karpenter and a schedule, partial failure, notification failure, release. A refusal must
leave every target unchanged. Every condition is also changed after the decision and between two steps, because the
state of the decision is never the state of the effect. The results show the code, never a detection or a containment.
"""
from datetime import datetime, timedelta, timezone
import json
from types import SimpleNamespace
import unittest
from unittest import mock

import contain
import decide
import fake_aws as fake
import intake
import operations
import respond
import runtime
import signals
from store import Table
import watch

INSTANCE, PEERS = "i-0123456789abcdef0", ("i-0123456789abcdef1", "i-0123456789abcdef2")
ROLE, ROLE_ID = fake.PREFIX + "-role-web", "AROAWEBWEBWEBWEB"
GROUP, OPEN_GROUP, ISOLATED = fake.PREFIX + "-asg-web", "sg-0000000000000000a", "sg-0000000000000000f"
CLEAN, PUBLIC, FOREIGN = "sg-0000000000000000b", "sg-0000000000000000c", "sg-0000000000000000d"
KEY, USER = "AKIASYNTHETICKEY01", "legacy"
RESPONDER, PERSON, AUTHOR = "AROAEXAMPLERESPONDER", "AROAEXAMPLERESPONDER:person-1", "AROAEXAMPLERESPONDER:person-2"
START = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)
DEPLOY = f"arn:aws:iam::{fake.ACCOUNT}:role/{fake.PREFIX}-role-deploy"
SETTINGS = {
    "ACCOUNT": fake.ACCOUNT, "REGION": fake.REGION, "PROJECT": "project", "ENVIRONMENT": "prod", "TABLE": "table", "TOPIC": fake.TOPICS[0],
    "ESCALATION_TOPIC": fake.TOPICS[1], "INTAKE_QUEUE": "intake", "ACTION_QUEUE": "actions", "EVIDENCE_BUCKET": fake.PREFIX + "-s3-evidence",
    "ISOLATION_GROUP": ISOLATED, "FIREWALL_ARN": fake.FIREWALL, "POLICY_PATH": "/response/", "METRIC_NAMESPACE": fake.PREFIX + "/response",
    "BOUNDARY_ARNS": json.dumps([fake.BOUNDARY]), "APPROVER_ROLE_IDS": json.dumps([RESPONDER]), "PROTECTED_USERS": "[]", "KNOWN_USERS": '["batch"]',
    "PROTECTED_ROLES": json.dumps([fake.PREFIX + "-role-deploy"]), "PROTECTED_INSTANCES": "[]", "SCHEDULED_INSTANCES": "[]",
    "FRAMEWORK_NAMES": '["artex", "artx"]', "OWN_NAMES": '["artex-lab"]', "FORWARD_RULES": '["guardduty", "identity-change"]',
    "RESPONSE_POLICY": json.dumps({"version": "test", "automatic_actions": ["deny_instance_session", "disable_access_key", "isolate_instance"],
                                   "window_seconds": 3600, "clock_skew_seconds": 120, "minimum_healthy_peers": 2, "approval_seconds": 300,
                                   "automatic_per_hour": 3, "answer_seconds": 900, "rounds": 2}),
}
ISOLATION_STEPS = ["keep", "standby", "standby_reached", "snapshot", "isolate", "flush_firewall_flows", "read_flush"]
STATEMENT = {"cause_removed": "CHG-11", "secrets_rotated": "CHG-12", "source_updated": "commit:0123abc", "difference_checked": "CHG-13", "reference": "INC-1"}


def envelope(source, kind, detail, name="event"):
    return {"id": name, "source": source, "detail-type": kind, "account": fake.ACCOUNT, "region": fake.REGION, "time": START.isoformat(), "detail": detail}


def finding(kind, score, resource, uid, updated=START, info=None):
    return envelope("aws.guardduty", "GuardDuty Finding", {
        "id": uid, "type": kind, "severity": score, "accountId": fake.ACCOUNT, "region": fake.REGION, "updatedAt": updated.isoformat(),
        "resource": resource, "service": {"archived": False, "additionalInfo": info or {}}}, uid)


def stolen_session(score=8, uid="gd-1", updated=START):
    return finding("UnauthorizedAccess:IAMUser/InstanceCredentialExfiltration.OutsideAWS", score,
                   {"accessKeyDetails": {"accessKeyId": "ASIASYNTHETIC00001", "principalId": f"{ROLE_ID}:{INSTANCE}", "userName": ROLE}}, uid, updated)


def strange_process(uid="gd-2", updated=START, score=8):
    return finding("Execution:Runtime/NewBinaryExecuted", score, {"instanceDetails": {"instanceId": INSTANCE}}, uid, updated)


def api(name, *, source="iam", agent="aws-cli/2", session=f"{ROLE_ID}:session", issuer=DEPLOY, uid="ct-1", parameters=None):
    return envelope("aws." + source, "AWS API Call via CloudTrail", {
        "eventSource": source + ".amazonaws.com", "eventName": name, "eventID": uid, "eventTime": START.isoformat(), "awsRegion": fake.REGION,
        "userAgent": agent, "requestParameters": parameters or {},
        "userIdentity": {"type": "AssumedRole", "principalId": session, "accessKeyId": "ASIASYNTHETIC00001",
                         "sessionContext": {"sessionIssuer": {"arn": issuer, "userName": issuer.rsplit("/", 1)[-1]}}}}, uid)


def exposed_key(key=KEY):
    return envelope("aws.health", "AWS Health Event", {"service": "RISK", "eventTypeCode": "AWS_RISK_CREDENTIALS_EXPOSED", "eventArn": "arn:health:1",
                                                       "affectedEntities": [{"entityValue": key}]})


class ResponseTests(unittest.TestCase):
    def setUp(self):
        self.world, self.time = fake.World(), START
        w = self.world
        for name in (INSTANCE, *PEERS):
            w.instances[name] = {"state": "running", "tags": {"project": "project", "response": "isolate"}, "profile": "web", "ip": "10.90.1.10",
                                 "interfaces": 1, "groups": [OPEN_GROUP], "kept": False}
        w.groups[GROUP] = {"tags": {"project": "project", "response": "isolate"}, "suspended": [], "max": 6, "members": dict.fromkeys((INSTANCE, *PEERS), "InService")}
        w.roles[ROLE] = {"id": ROLE_ID, "boundary": fake.BOUNDARY, "attached": []}
        w.profiles["web"] = ROLE
        w.users.update({USER: {KEY: "Active"}, "batch": {"AKIASYNTHETICKEY02": "Active"}})
        w.security_groups.update({
            OPEN_GROUP: {"vpc": fake.VPC, "project": "project", "open_to": []}, CLEAN: {"vpc": fake.VPC, "project": "project", "open_to": ["10.90.0.0/16"]},
            PUBLIC: {"vpc": fake.VPC, "project": "project", "open_to": ["0.0.0.0/0"]}, FOREIGN: {"vpc": "vpc-0ffffffffffffffff", "project": "project", "open_to": []},
            ISOLATED: {"vpc": fake.VPC, "project": "project", "open_to": []}})
        self.config = runtime.load(SETTINGS)
        self.person("CONTROL", "automation", {"mode": "enforce"})

    # --- helpers ---------------------------------------------------------------------------------------------------
    def person(self, pk, sk, document):
        """A record that only the responder permission set can write."""
        self.world.items[pk, sk] = {"PK": {"S": pk}, "SK": {"S": sk}, "version": {"N": "1"}, "doc": {"S": json.dumps(document)}}

    def side(self, role):
        clients = fake.clients(self.world, role)
        return clients, self.config, Table(clients["dynamodb"], "table")

    def signal(self, body):
        return intake.handle(*self.side("decide"), body, clock=lambda: self.time)

    def execute(self, message):
        return contain.run(*self.side("contain"), message, clock=lambda: self.time)

    def settle(self):
        """Deliver all queued messages until nothing is left. Returns the results of the executing side."""
        results = []
        for _ in range(30):
            if self.world.queues["actions"]:
                results.append(self.execute(self.world.queues["actions"].pop(0)))
            elif self.world.queues["intake"]:
                self.signal(self.world.queues["intake"].pop(0))
            else:
                return results
        self.fail("the queues never became empty")

    def look(self):
        return watch.watch(*self.side("watch"), clock=lambda: self.time)

    def document(self, pk, sk):
        row = self.world.items.get((pk, sk))
        return row and json.loads(row["doc"]["S"])

    def plans(self):
        return [json.loads(row["doc"]["S"]) for (pk, _), row in self.world.items.items() if pk.startswith("OP#")]

    def plan(self, action, requires):
        return next(row for row in self.plans() if (row["action"], row["requires"]) == (action, requires))

    def state_of(self, plan):
        return self.document("RUN#" + plan["id"], "STATE")

    def incident(self):
        return next(json.loads(row["doc"]["S"]) for (pk, sk), row in self.world.items.items() if pk.startswith("INC#") and sk == "STATE")

    def holds(self):
        return {sk: self.document(pk, sk)["operation"] for pk, sk in self.world.items if pk == "HOLD"}

    def locks(self):
        return [pk for pk, _ in self.world.items if pk.startswith("TARGET#")]

    def approve(self, plan, person=PERSON, seconds=300, **changes):
        given = dict(operations.approval(plan, person, self.time, seconds, "ticket-1"), **changes)
        self.person("APPROVER#" + person, "OP#" + plan["id"], given)
        return self.execute({"operation": plan["id"], "approver": person})

    def unchanged(self, act):
        before = self.world.targets()
        result = act()
        self.assertEqual(self.world.targets(), before)
        return result

    def attack(self):
        """Two independent logs report the same instance."""
        self.signal(stolen_session())
        self.signal(strange_process())

    def message_for(self, action):
        """Deliver messages until the next one starts this action. Returns that message without delivering it."""
        for _ in range(30):
            for message in self.world.queues["actions"]:
                if self.document("OP#" + message["operation"], "PLAN")["action"] == action:
                    self.world.queues["actions"].remove(message)
                    return message
            if self.world.queues["actions"]:
                self.execute(self.world.queues["actions"].pop(0))
            else:
                self.signal(self.world.queues["intake"].pop(0))
        self.fail("no such operation")

    def note(self, name, document):
        """A person writes a note, and the watch function brings it to the decision side."""
        self.person("CHANGE", name, document)
        self.look()
        self.settle()

    def state(self, action, end_state=None, settled=None, **changes):
        """The recovery statement of a person about one containment, made with the helper. `changes` spoil it afterwards."""
        plan = self.plan(action, "machine")
        wanted = {"security_groups": [CLEAN], "termination_protection": False, "in_service": True} if action == "isolate_instance" else {}
        records = respond.recovery(plan, self.state_of(plan), AUTHOR, {**STATEMENT, "restore": wanted if end_state is None else end_state}, self.time,
                                   settled)["items"]
        statement = {**json.loads(records[0]["doc"]["S"]), **changes}
        records[0]["doc"]["S"] = json.dumps(statement)
        records[1]["doc"]["S"] = json.dumps({**json.loads(records[1]["doc"]["S"]), "statement_sha256": signals.digest(statement)})
        for item in records:
            self.world.items[item["PK"]["S"], item["SK"]["S"]] = item
        self.look()
        self.settle()

    # --- regular path and release ----------------------------------------------------------------------------------
    def test_two_independent_signals_contain_step_by_step(self):
        first = self.signal(stolen_session())[0]
        self.assertEqual((first["outcome"], first["reasons"]), (decide.APPROVAL, ["single_high_signal"]))
        self.assertEqual(self.settle(), [])
        self.signal(strange_process())
        self.assertEqual([row["status"] for row in self.settle()], ["APPLIED", "APPLIED"])
        w = self.world
        self.assertEqual(w.instances[INSTANCE]["groups"], [ISOLATED])
        self.assertTrue(w.instances[INSTANCE]["kept"])
        self.assertEqual((w.groups[GROUP]["members"][INSTANCE], w.snapshots, w.flushed), ("Standby", ["snap-1"], ["10.90.1.10/32"]))
        document = w.policies[w.roles[ROLE]["attached"][0]]
        self.assertEqual(document["Statement"][0]["Condition"], {"StringEquals": {"aws:userid": f"{ROLE_ID}:{INSTANCE}"}})
        self.assertTrue(all(w.instances[peer]["groups"] == [OPEN_GROUP] for peer in PEERS))
        self.assertEqual(set(self.holds()), {INSTANCE + "/deny_instance_session", INSTANCE + "/isolate_instance"})
        self.assertEqual((self.locks(), w.denied), ([], []))

    def test_the_isolation_keeps_its_order(self):
        self.attack()
        self.settle()
        run = self.state_of(self.plan("isolate_instance", "machine"))
        self.assertEqual([(step["step"], step["state"]) for step in run["steps"]], [(name, "done") for name in ISOLATION_STEPS])
        effects = [call for call in self.world.calls if call in ("s3:PutObject", "autoscaling:EnterStandby", "network-firewall:StartFlowFlush")]
        self.assertEqual(effects[-4:], ["s3:PutObject", "autoscaling:EnterStandby", "network-firewall:StartFlowFlush", "s3:PutObject"])
        folder = f"incidents/{run['incident']}/{run['operation']}/"
        self.assertEqual(self.world.objects[folder + "before.json"]["before"]["security_groups"], [OPEN_GROUP])
        self.assertEqual(self.world.objects[folder + "after.json"]["after"]["checks"]["firewall_flows"], "completed")

    def test_settings_alone_are_no_containment(self):
        self.attack()
        self.settle()
        incident = self.incident()
        self.assertEqual(incident["status"], "APPLIED")
        for question in ("deny_instance_session:way_in=unverified", "isolate_instance:connections_inside_the_vpc=unverified"):
            self.assertIn(question, incident["notice"]["unproven"])
        first, second = (self.plan(name, "machine")["id"] for name in ("deny_instance_session", "isolate_instance"))
        self.note("c-1", {"kind": "confirmed", "operation": first, "traffic": "query-1", "way_in": "CHG-1"})
        self.note("c-2", {"kind": "confirmed", "operation": second, "traffic": "query-2"})  # nothing about the way in
        self.assertEqual(self.incident()["status"], "APPLIED")
        self.note("c-2", {"kind": "confirmed", "operation": second, "traffic": "query-2", "way_in": "CHG-1"})
        self.assertEqual((self.incident()["status"], self.incident()["notice"]["unproven"]), ("CONTAINED", []))
        self.assertEqual(len(self.holds()), 2)

    def test_recovery_needs_a_statement_another_person_and_a_last_check(self):
        self.attack()
        self.settle()
        self.assertEqual(self.incident()["notice"]["releases_for_people"], {})
        self.assertEqual(self.incident()["notice"]["release_waits_for"]["release_instance"], ["no_statement"])
        self.time += timedelta(hours=3)
        for action, release in operations.RELEASES.items():
            if action == "revoke_role_sessions":
                continue
            self.state(action)
            self.assertEqual(self.unchanged(lambda release=release: self.approve(self.plan(release, "human"), AUTHOR))["reason"], "approval_by_the_author_of_the_statement")
            self.assertEqual(self.approve(self.plan(release, "human"))["status"], "APPLIED")
            self.settle()
        w = self.world
        self.assertEqual((w.instances[INSTANCE]["groups"], w.instances[INSTANCE]["kept"]), ([CLEAN], False))  # not the group of the time before
        self.assertEqual((w.groups[GROUP]["members"][INSTANCE], w.roles[ROLE]["attached"], self.holds()), ("InService", [], {}))
        self.assertEqual(self.incident()["status"], "RECOVERING")
        self.note("r-1", {"kind": "recovered", "incident": self.incident()["id"], "rights": "CHG-20", "availability": "CHG-21"})  # nothing about the logs
        self.assertEqual(self.incident()["status"], "RECOVERING")
        self.note("r-1", {"kind": "recovered", "incident": self.incident()["id"], "rights": "CHG-20", "availability": "CHG-21", "logs": "query-9"})
        self.assertEqual(self.incident()["status"], "RELEASED")
        self.assertEqual(sum(key.endswith("after.json") for key in w.objects), 4)
        # A later signal of the same target opens a new incident instead of being hidden by the old one.
        self.time += timedelta(minutes=30)
        self.signal(stolen_session(uid="gd-9", updated=self.time))
        self.assertTrue(self.incident()["id"].endswith("-2"))

    def test_exposed_key_is_switched_off_and_never_back_on(self):
        self.signal(exposed_key())
        self.assertEqual(self.settle()[0]["status"], "APPLIED")
        self.assertEqual(self.world.users[USER][KEY], "Inactive")
        self.assertFalse([row for row in self.plans() if row["action"].startswith("release_")])
        self.assertIn("disable_access_key:sessions_made_with_the_key=unverified", self.incident()["notice"]["unproven"])
        self.note("r-1", {"kind": "recovered", "incident": self.incident()["id"], "rights": "CHG-1", "availability": "CHG-1", "logs": "CHG-1"})
        self.assertEqual((self.incident()["status"], self.world.users[USER][KEY]), ("RELEASED", "Inactive"))

    # --- the state changes after the decision ----------------------------------------------------------------------
    def changes(self):
        """What can happen between the decision and the effect, and the reason that must stop it."""
        w = self.world
        late = {"kind": "apply", "from": START.isoformat(), "until": (START + timedelta(hours=1)).isoformat()}
        return {
            "automation_stopped": lambda: self.person("CONTROL", "automation", {"mode": "stopped"}),
            "automation_not_enforced": lambda: self.person("CONTROL", "automation", {"mode": "observe"}),
            "control_record_missing": lambda: self.person("CONTROL", "automation", {"mode": "test"}),
            "service_would_stop": lambda: w.groups[GROUP]["members"].pop(PEERS[0]),
            "configuration_change_running": lambda: self.person("CHANGE", "apply-1", late),
            "target_changed": lambda: w.instances[INSTANCE].update(groups=[CLEAN]),
            "target_not_pre_approved": lambda: w.instances[INSTANCE]["tags"].pop("response"),
            "protected_target": lambda: self.config.update(protected_instances=[INSTANCE]),
            "kubernetes_or_karpenter_would_replace_it": lambda: w.instances[INSTANCE]["tags"].update({"karpenter.sh/nodepool": "default"}),
            "a_schedule_would_change_it": lambda: self.config.update(scheduled_instances=[INSTANCE]),
            "scaling_group_not_separable": lambda: w.groups[GROUP].update(suspended=["Launch"]),
            "instance_role_not_bounded": lambda: w.roles[ROLE].update(boundary=None),
            "target_not_found": lambda: w.instances[INSTANCE].update(state="terminated"),
        }

    def test_a_change_after_the_decision_stops_before_the_effect(self):
        for reason in self.changes():
            with self.subTest(reason):
                self.setUp()
                self.attack()
                message = self.message_for("isolate_instance")
                self.changes()[reason]()
                items = set(self.world.items)
                result = self.unchanged(lambda message=message: self.execute(message))
                self.assertEqual(result["status"], "REFUSED")
                self.assertIn(reason, result["reason"].split(","))
                self.assertEqual(set(self.world.items), items)  # nothing is used up, no lock and no hold

    def test_a_missing_control_record_stops_everything(self):
        self.signal(exposed_key())
        del self.world.items["CONTROL", "automation"]
        self.assertEqual(self.unchanged(self.settle)[0]["reason"], "control_record_missing")

    def test_a_change_between_two_steps_stops_the_rest(self):
        for reason in ("automation_stopped", "control_record_missing", "service_would_stop", "configuration_change_running", "target_changed",
                       "kubernetes_or_karpenter_would_replace_it"):
            with self.subTest(reason):
                self.setUp()
                self.attack()
                message = self.message_for("isolate_instance")
                self.world.after["autoscaling:EnterStandby"] = self.changes()[reason]
                result = self.execute(message)
                self.assertEqual(result["status"], "RECONCILE")
                self.assertIn(reason, result["reason"].split(","))
                run = self.state_of(self.plan("isolate_instance", "machine"))
                self.assertEqual([step["step"] for step in run["steps"]], ISOLATION_STEPS[:2])  # what was done stays in the record
                self.assertNotEqual(self.world.instances[INSTANCE]["groups"], [ISOLATED])
                self.assertEqual((self.world.snapshots, len(self.locks()), INSTANCE + "/isolate_instance" in self.holds()), ([], 1, True))
                self.assertTrue(any(key.endswith("stopped.json") for key in self.world.objects))
                self.settle()
                self.assertEqual(self.incident()["status"], "RECONCILE")

    def test_an_approval_that_ends_between_two_steps_stops_the_rest(self):
        self.attack()
        message = self.message_for("isolate_instance")

        def later():
            self.time += timedelta(seconds=301)
        self.world.after["autoscaling:EnterStandby"] = later
        self.assertEqual(self.execute(message), {"operation": message["operation"], "status": "RECONCILE", "reason": "approval_expired"})
        self.assertEqual(self.world.instances[INSTANCE]["groups"], [OPEN_GROUP])

    def test_a_read_that_fails_between_two_steps_stops_the_rest(self):
        self.attack()
        message = self.message_for("isolate_instance")
        self.world.after["autoscaling:EnterStandby"] = lambda: self.world.fail.update({"ec2:DescribeInstances": "RequestLimitExceeded"})
        self.assertEqual(self.execute(message)["status"], "RECONCILE")
        self.assertEqual(self.world.instances[INSTANCE]["groups"], [OPEN_GROUP])

    def test_a_refused_operation_is_decided_again_with_the_new_facts(self):
        self.attack()
        message = self.message_for("isolate_instance")
        self.world.after["dynamodb:PutItem"] = lambda: self.world.groups[GROUP]["members"].pop(PEERS[0])  # right after the lock was taken
        result = self.unchanged_but_group(lambda: self.execute(message))
        self.assertEqual((result["status"], result["reason"]), ("REFUSED", "service_would_stop"))
        self.assertEqual((self.locks(), INSTANCE + "/isolate_instance" in self.holds()), ([], False))
        self.settle()
        plan = self.plan("isolate_instance", "human")
        self.assertEqual((plan["parameters"]["accepted"], plan["parameters"]["healthy_peers"]), (["service_would_stop"], 1))
        # The person has accepted one healthy instance. With none left the approval does not hold.
        self.world.groups[GROUP]["members"].pop(PEERS[1])
        self.assertEqual(self.approve(plan)["reason"], "service_impact_grew")

    def unchanged_but_group(self, act):
        before = self.world.targets()
        result = act()
        after = self.world.targets()
        self.assertEqual((after[0], after[2:]), (before[0], before[2:]))
        return result

    def test_a_withdrawn_approval_of_a_person(self):
        self.signal(stolen_session())
        plan = self.plan("deny_instance_session", "human")
        self.person("APPROVER#" + PERSON, "OP#" + plan["id"], {"schema": "withdrawn"})
        self.assertEqual(self.unchanged(lambda: self.execute({"operation": plan["id"], "approver": PERSON}))["reason"], "approval_missing")

    # --- one transition, and only the own records --------------------------------------------------------------------
    def test_records_of_another_operation_are_never_touched(self):
        for name, place in {"target_is_busy": ("TARGET#" + INSTANCE, "LOCK"), "target_is_held_by_another_operation": ("HOLD", INSTANCE + "/isolate_instance"),
                            "operation_already_ran": ("RUN#", "STATE"), "approval_already_used": ("USED#", "APPROVAL")}.items():
            with self.subTest(name):
                self.setUp()
                self.attack()
                message = self.message_for("isolate_instance")
                pk = place[0] + message["operation"] if place[0].endswith("#") and "TARGET" not in place[0] else place[0]
                other = {"operation": "op-other"}
                self.person(pk, place[1], other)
                items = set(self.world.items)
                self.assertEqual(self.unchanged(lambda message=message: self.execute(message))["reason"], name)
                self.assertEqual((self.document(pk, place[1]), set(self.world.items)), (other, items))

    def test_an_approval_works_once(self):
        self.signal(exposed_key())
        message = self.world.queues["actions"][0]
        self.settle()
        self.world.users[USER][KEY] = "Active"
        self.assertEqual(self.unchanged(lambda: self.execute(message))["reason"], "approval_already_used")
        self.time += timedelta(hours=1)  # also when the queue delivers it again much later
        self.assertEqual(self.unchanged(lambda: self.execute(message))["reason"], "approval_already_used")

    def test_no_evidence_no_effect(self):
        self.world.fail["s3:PutObject"] = "InternalError"
        self.attack()
        self.assertEqual(self.unchanged(self.settle)[0]["status"], "BLOCKED")
        self.assertEqual((self.locks(), self.holds(), self.incident()["status"]), ([], {}, "RECONCILE"))

    # --- decisions without a containment ---------------------------------------------------------------------------
    def test_strength_of_a_single_signal(self):
        """Weak, certain, already combined by AWS, reported by AWS itself: only the last one can start an action alone."""
        sequence = finding("AttackSequence:IAM/CompromisedCredentials", 9.5, {"accessKeyDetails": {
            "accessKeyId": "ASIASYNTHETIC00001", "principalId": f"{ROLE_ID}:{INSTANCE}", "userName": ROLE}}, "gd-3")
        cases = {"weak": (stolen_session(score=2), decide.RECORD), "medium": (stolen_session(score=5), decide.NOTIFY), "high": (stolen_session(), decide.APPROVAL),
                 "sequence": (sequence, decide.APPROVAL), "reported": (exposed_key(), decide.CONTAIN)}
        for name, (body, outcome) in cases.items():
            with self.subTest(name):
                self.setUp()
                self.assertEqual(self.signal(body)[0]["outcome"], outcome)
                self.assertEqual(bool(self.world.queues["actions"]), outcome == decide.CONTAIN)

    def test_an_attack_sequence_is_not_added_to_its_parts(self):
        def act():
            self.signal(stolen_session())
            result = self.signal(finding("AttackSequence:IAM/CompromisedCredentials", 9.5, {"accessKeyDetails": {
                "accessKeyId": "ASIASYNTHETIC00001", "principalId": f"{ROLE_ID}:{INSTANCE}", "userName": ROLE}}, "gd-3"))[0]
            self.settle()
            return result
        result = self.unchanged(act)
        self.assertEqual((result["groups"], result["outcome"]), ({"sequence": "high"}, decide.APPROVAL))

    def test_announced_administration_is_recorded_only(self):
        change = {"kind": "admin", "principal": DEPLOY, "actions": ["UpdateAssumeRolePolicy"], "reference": "CHG-1",
                  "from": (START - timedelta(minutes=5)).isoformat(), "until": (START + timedelta(minutes=5)).isoformat()}
        self.person("CHANGE", "CHG-1", change)
        self.assertEqual(self.signal(api("UpdateAssumeRolePolicy"))[0]["reasons"], ["approved_change"])
        self.assertEqual(self.signal(api("CreateUser", uid="ct-2"))[0]["outcome"], decide.NOTIFY)
        self.assertEqual(self.world.queues["actions"], [])

    def test_weak_and_sample_findings_stay_records(self):
        for body in (finding("Recon:EC2/Portscan", 2, {"instanceDetails": {"instanceId": INSTANCE}}, "gd-4"),
                     finding("Execution:Runtime/NewBinaryExecuted", 8, {"instanceDetails": {"instanceId": PEERS[0]}}, "gd-5", info={"sample": True})):
            self.assertEqual(self.unchanged(lambda body=body: self.signal(body))[0]["outcome"], decide.RECORD)
        self.assertEqual(self.world.notes, [])

    def test_a_name_alone_is_investigated_first(self):
        alarm = envelope("aws.cloudwatch", "CloudWatch Alarm State Change", {"alarmName": fake.PREFIX + "-alarm-sec-framework-name",
                                                                             "state": {"value": "ALARM", "timestamp": START.isoformat()}})
        result = self.unchanged(lambda: self.signal(alarm))[0]
        self.assertEqual((result["outcome"], result["reasons"]), (decide.NOTIFY, ["name_match_investigate_first"]))
        self.assertEqual(self.plans(), [])
        detail = api("CreateUser", parameters={"userName": "artex-i1-verify"})["detail"]
        self.assertTrue(signals.framework_name(["artex"], [], detail))
        self.assertFalse(signals.framework_name(["artex"], ["artex-i1-verify"], detail))
        self.assertFalse(signals.framework_name(["artex"], [], api("CreateUser", parameters={"userName": "vertex-1"})["detail"]))

    def test_duplicate_and_late_events_change_nothing(self):
        newer = stolen_session(updated=START + timedelta(minutes=1))
        self.time = START + timedelta(minutes=2)
        self.signal(newer)
        notes, plans = len(self.world.notes), len(self.plans())
        self.signal(newer)
        self.signal(stolen_session())
        self.assertEqual((len(self.world.notes), len(self.plans())), (notes, plans))

    def test_a_signal_out_of_the_dead_letter_queue_goes_to_people(self):
        """Five hours later the facts are old. People hear about it, and nothing is prepared or contained."""
        self.time = START + timedelta(hours=5)

        def act():
            self.signal(stolen_session())
            return self.signal(strange_process())[0]
        result = self.unchanged(act)
        self.assertEqual((result["outcome"], result["reasons"]), (decide.NOTIFY, ["signal_outside_its_window"]))
        self.assertEqual((self.plans(), self.world.queues["actions"], bool(self.world.notes)), ([], [], True))
        # A weak trace inside the window does not hide the late signal, whatever arrives first.
        late, weak = stolen_session(), strange_process(updated=self.time, score=2)
        for first, second in ((late, weak), (weak, late)):
            with self.subTest(first["id"]):
                self.setUp()
                self.time = START + timedelta(hours=5)
                self.signal(first)
                result = self.signal(second)[0]
                self.assertEqual((result["outcome"], result["reasons"]), (decide.NOTIFY, ["signal_outside_its_window"]))
                self.assertEqual((self.plans(), len([note for note in self.world.notes if "incident" in note[2]])), ([], 1))

    def test_the_evidence_of_a_waiting_incident_stays(self):
        self.signal(stolen_session())
        self.time = START + timedelta(hours=2)
        self.signal(strange_process(uid="gd-6", updated=self.time, score=2))
        self.assertEqual(self.incident()["status"], "AWAITING_APPROVAL")  # a weak signal does not end the wait
        result = self.unchanged(lambda: self.signal(strange_process(uid="gd-7", updated=self.time)))[0]
        self.assertIn("evidence_older_than_the_window", result["reasons"])  # both logs agree, but not at the same time: people decide
        self.assertEqual(self.world.queues["actions"], [])

    def test_a_person_dismisses_a_false_alarm(self):
        self.signal(stolen_session())
        self.time += timedelta(hours=2)
        self.unchanged(lambda: self.note("d-1", {"kind": "dismissed", "incident": self.incident()["id"], "reference": "INC-7"}))
        self.assertEqual(self.incident()["status"], "DISMISSED")
        notes = sum("incident" in note[2] for note in self.world.notes)
        self.time += timedelta(hours=2)
        self.look()
        self.assertEqual(sum("incident" in note[2] for note in self.world.notes), notes)

    def test_a_dismissed_incident_with_a_hold_stays_open(self):
        """A person settles the isolation as unchanged and dismisses the incident, but forgets the hold."""
        self.world.fail["stuck"] = "x"
        self.signal(strange_process())
        self.approve(self.plan("isolate_instance", "human"))
        self.settle()
        plan, hold, incident = self.plan("isolate_instance", "human"), INSTANCE + "/isolate_instance", self.incident()["id"]
        self.assertEqual((self.incident()["status"], self.holds()), ("RECONCILE", {hold: plan["id"]}))
        self.time += timedelta(hours=2)
        del self.world.items["TARGET#" + INSTANCE, "LOCK"]
        self.note("s-1", {"kind": "settled", "operation": plan["id"], "result": "unchanged", "reference": "INC-1"})
        self.note("d-1", {"kind": "dismissed", "incident": incident, "reference": "INC-1"})
        self.assertEqual((self.incident()["status"], self.incident()["notice"]["reasons"]), ("NOTIFIED", ["hold_without_a_containment"]))
        self.look()
        self.assertTrue([key for key in self.world.items if key[0] == "OPEN"])  # the watch does not forget it
        self.time += timedelta(hours=25)
        self.look()
        self.assertIn("still_open_since", self.world.notes[-1][2])
        del self.world.items["HOLD", hold]
        self.look()
        self.settle()
        self.assertEqual(self.incident()["status"], "DISMISSED")

    def test_missing_facts_block_the_automation(self):
        self.world.fail["ec2:DescribeInstances"] = "UnauthorizedOperation"

        def act():
            self.attack()
            return self.settle()
        self.assertEqual(self.unchanged(act), [])
        self.assertIn("operation_cannot_be_prepared", self.incident()["notice"]["reasons"])
        self.assertEqual(self.incident()["status"], "AWAITING_PEOPLE")
        with self.assertRaises(signals.Refused):
            self.signal(envelope("aws.guardduty", "GuardDuty Finding", {"id": "x"}))
        with self.assertRaises(signals.Refused):
            self.signal(dict(stolen_session(), account="111111111111"))

    def blocked(self, reason):
        """Both signals are there, but one check fails: a person decides and nothing changes."""
        def act():
            self.signal(stolen_session())
            result = self.signal(strange_process())[0]
            self.assertEqual(self.settle(), [])
            return result
        result = self.unchanged(act)
        self.assertEqual(result["outcome"], decide.APPROVAL)
        self.assertIn(reason, result["reasons"])

    def test_target_that_was_not_approved_before(self):
        del self.world.instances[INSTANCE]["tags"]["response"]
        self.blocked("target_not_pre_approved")
        self.assertEqual(self.plans(), [])  # no approval could cover it, so none is offered
        # Not even an approval by a person changes an instance without the mark.
        plan = operations.operation("inc-x-1", "isolate_instance", INSTANCE, {
            "instance_id": INSTANCE, "security_groups": [OPEN_GROUP], "private_ip": "10.90.1.10", "availability_zone": fake.REGION + "a",
            "scaling_group": GROUP, "volumes": ["vol-1"], "accepted": ["target_not_pre_approved"], "healthy_peers": 2}, "human", self.time)
        self.person("OP#" + plan["id"], "PLAN", plan)
        self.assertEqual(self.unchanged(lambda: self.approve(plan))["reason"], "target_not_pre_approved")

    def test_cluster_node_is_left_to_people(self):
        self.world.instances[INSTANCE]["tags"]["karpenter.sh/nodepool"] = "default"
        self.blocked("kubernetes_or_karpenter_would_replace_it")

    def test_running_terraform_apply(self):
        self.person("CHANGE", "apply-1", {"kind": "apply", "from": START.isoformat(), "until": (START + timedelta(hours=1)).isoformat()})
        self.blocked("configuration_change_running")

    def test_scheduled_instance(self):
        self.config["scheduled_instances"] = [INSTANCE]
        self.blocked("a_schedule_would_change_it")

    def test_last_healthy_instance(self):
        self.world.groups[GROUP]["members"] = {INSTANCE: "InService", PEERS[0]: "InService"}
        self.blocked("service_would_stop")

    def test_scaling_group_that_was_not_approved_before(self):
        """The mark of the group is needed for every action on its instance, also for the sessions."""
        self.world.groups[GROUP]["tags"].pop("response")
        result = self.unchanged(lambda: self.signal(stolen_session()))[0]
        self.assertEqual([row["name"] for row in result["actions"]], ["deny_instance_session"])
        self.assertIn("target_not_pre_approved", result["reasons"])
        self.assertEqual((self.plans(), self.incident()["status"]), ([], "AWAITING_PEOPLE"))

    def test_role_without_boundary(self):
        self.world.roles[ROLE]["boundary"] = None
        self.blocked("role_without_boundary")

    def test_isolation_without_a_bounded_role_needs_a_person(self):
        for name, boundary, profile in (("role without a boundary", None, "web"), ("no role", fake.BOUNDARY, "")):
            with self.subTest(name):
                self.setUp()
                self.world.roles[ROLE]["boundary"], self.world.instances[INSTANCE]["profile"] = boundary, profile
                self.signal(strange_process())
                result = self.unchanged(lambda: self.signal(finding("UnauthorizedAccess:EC2/MaliciousIPCaller.Custom", 8, {"instanceDetails": {
                    "instanceId": INSTANCE}}, "gd-8")))[0]
                self.assertIn("instance_role_not_bounded", result["reasons"])
                self.assertEqual(self.settle(), [])
                plan = self.plan("isolate_instance", "human")
                self.assertEqual(plan["parameters"]["accepted"], ["instance_role_not_bounded"])
                self.assertEqual(self.approve(plan)["status"], "APPLIED")  # the approval names it, so a person may isolate the instance

    def test_observing_leaves_every_action_to_people(self):
        self.person("CONTROL", "automation", {"mode": "observe"})
        self.blocked("automation_not_enforced")
        self.assertEqual(self.approve(self.plan("deny_instance_session", "human"))["status"], "APPLIED")

    def test_a_key_of_a_known_process_waits_for_a_person(self):
        result = self.unchanged(lambda: self.signal(exposed_key("AKIASYNTHETICKEY02")))[0]
        self.assertIn("key_belongs_to_a_known_process", result["reasons"])
        self.assertEqual(self.approve(self.plan("disable_access_key", "human"))["status"], "APPLIED")

    def test_hourly_limit(self):
        self.config["policy"]["automatic_per_hour"] = 0
        self.unchanged(lambda: (self.signal(exposed_key()), self.settle()))
        self.assertEqual(self.incident()["notice"]["reasons"], ["hourly_limit_reached"])

    def test_an_approval_without_a_reserved_place_in_the_hour(self):
        self.signal(exposed_key())
        for key in [key for key in self.world.items if key[0].startswith("LIMIT#")]:
            del self.world.items[key]
        self.assertEqual(self.unchanged(self.settle)[0]["reason"], "limit_not_reserved")

    # --- approvals -------------------------------------------------------------------------------------------------
    def test_expired_approval_is_reviewed_again_once(self):
        self.signal(exposed_key())
        for expected in ("machine", "human"):
            message = self.world.queues["actions"].pop(0)
            self.time += timedelta(seconds=301)
            self.assertEqual(self.unchanged(lambda message=message: self.execute(message))["reason"], "approval_expired")
            self.signal(self.world.queues["intake"].pop(0))
            self.assertEqual(self.incident()["notice"]["approval"], expected)
        self.assertEqual(self.world.queues["actions"], [])
        self.assertEqual(self.incident()["notice"]["reasons"], ["automatic_attempts_used_up"])
        later = exposed_key()
        later["detail"].update(eventArn="arn:health:2")
        later["time"] = self.time.isoformat()
        self.assertEqual(self.unchanged(lambda: self.signal(later))[0]["outcome"], decide.CONTAIN)  # fresh proof, but no new attempts
        self.assertEqual((self.world.queues["actions"], self.incident()["notice"]["approval"]), ([], "human"))

    def test_an_old_message_starts_no_new_round(self):
        self.signal(exposed_key())
        message = self.world.queues["actions"].pop(0)
        self.time += timedelta(seconds=301)
        self.execute(message)
        self.signal(self.world.queues["intake"].pop(0))
        self.execute(message)  # delivered again out of the dead letter queue
        plans = len(self.plans())
        self.signal(self.world.queues["intake"].pop(0))
        self.assertEqual((len(self.plans()), self.incident()["round"]), (plans, 2))

    def test_wrong_approvals(self):
        self.person("CONTROL", "automation", {"mode": "observe"})
        self.signal(exposed_key())
        plan = self.plan("disable_access_key", "human")
        cases = {
            "approval_needs_an_authorized_person": lambda: self.approve(plan, "AROAANOTHERROLEXXX:person-2"),
            "approval_for_another_operation": lambda: self.approve(plan, digest="0" * 64),
            "approval_seconds": lambda: self.approve_long(plan),
            "approval_missing": lambda: self.execute({"operation": plan["id"], "approver": "AROAEXAMPLERESPONDER:nobody"}),
            "approval_identity": lambda: self.approve(plan, approver="AROAEXAMPLERESPONDER:someone-else"),
            "operation_unknown_or_changed": lambda: self.execute({"operation": "op-unknown"}),
            "message_form": lambda: self.execute({"operation": plan["id"], "target": "other"}),
        }
        for reason, act in cases.items():
            with self.subTest(reason):
                self.assertEqual(self.unchanged(act)["reason"], reason)
        self.assertEqual(self.approve(plan)["status"], "APPLIED")

    def approve_long(self, plan):
        given = dict(operations.approval(plan, PERSON, self.time, 300, "ticket-1"), seconds=901)
        self.person("APPROVER#" + PERSON, "OP#" + plan["id"], given)
        return self.execute({"operation": plan["id"], "approver": PERSON})

    def test_the_helper_prepares_a_valid_approval(self):
        self.signal(stolen_session())
        plan = self.plan("deny_instance_session", "human")
        text = respond.approval(plan, PERSON, 300, "ticket-1", self.time)
        self.world.items[text["item"]["PK"]["S"], text["item"]["SK"]["S"]] = text["item"]
        self.assertEqual(self.execute(text["message"])["status"], "APPLIED")
        for wrong in ({"plan": dict(plan, target="other")}, {"user_id": "someone"}, {"seconds": 901}, {"ticket": " "}):
            values = {"plan": plan, "user_id": PERSON, "seconds": 300, "ticket": "t", "now": self.time, **wrong}
            with self.subTest(str(wrong)[:40]), self.assertRaises(signals.Refused):
                respond.approval(**values)
        self.assertEqual((respond.held(self.holds(), [INSTANCE]), respond.held(self.holds(), PEERS)), ([INSTANCE + "/deny_instance_session"], []))

    def test_an_approval_covers_no_larger_impact(self):
        """Enough healthy instances are left, but fewer than the person has seen. A new operation shows the present number."""
        for action, body in (("deny_instance_session", stolen_session()), ("isolate_instance", strange_process())):
            with self.subTest(action):
                self.setUp()
                members = self.world.groups[GROUP]["members"]
                members["i-0123456789abcdef3"] = "InService"
                self.signal(body)
                plan = self.plan(action, "human")
                self.assertEqual((plan["parameters"]["accepted"], plan["parameters"]["healthy_peers"]), ([], 3))
                del members["i-0123456789abcdef3"]
                self.assertEqual(self.unchanged(lambda plan=plan: self.approve(plan))["reason"], "service_impact_grew")
                self.assertEqual(self.settle(), [])
                later = [row for row in self.plans() if row["action"] == action][-1]
                self.assertEqual((later["requires"], later["parameters"]["healthy_peers"]), ("human", 2))
                self.assertEqual(self.approve(later)["status"], "APPLIED")

    def test_changed_operation_or_policy_is_refused(self):
        self.signal(stolen_session())
        plan = self.plan("deny_instance_session", "human")
        name = next(iter(self.world.policies))
        self.world.policies[name]["Statement"][0]["Effect"] = "Allow"
        self.assertEqual(self.unchanged(lambda: self.approve(plan))["reason"], "policy_changed")
        self.person("OP#" + plan["id"], "PLAN", dict(plan, target=PEERS[0]))
        self.assertEqual(self.unchanged(lambda: self.approve(plan))["reason"], "operation_unknown_or_changed")

    # --- failures --------------------------------------------------------------------------------------------------
    def test_missing_right_ends_in_reconciliation(self):
        self.world.fail["iam:UpdateAccessKey"] = "AccessDenied"
        self.signal(exposed_key())
        result = self.unchanged(self.settle)
        self.assertEqual([row["status"] for row in result], ["RECONCILE"])
        self.assertIn("escalation", {note[0] for note in self.world.notes})
        del self.world.fail["iam:UpdateAccessKey"]
        self.signal(exposed_key())
        self.assertEqual(self.settle(), [])  # nothing repeats an operation with an unknown state
        self.assertEqual(self.incident()["status"], "RECONCILE")

    def test_a_person_settles_an_unknown_result(self):
        self.world.fail["iam:UpdateAccessKey"] = "AccessDenied"
        self.signal(exposed_key())
        self.settle()
        del self.world.fail["iam:UpdateAccessKey"]
        first = self.plan("disable_access_key", "machine")
        self.person("CHANGE", "settled-1", {"kind": "settled", "operation": first["id"], "result": "unchanged", "reference": "ticket-2"})
        del self.world.items["TARGET#" + KEY, "LOCK"]
        self.time += timedelta(minutes=5)
        self.look()
        self.assertEqual([row["status"] for row in self.settle()], ["APPLIED"])
        self.assertEqual((self.world.users[USER][KEY], self.incident()["status"]), ("Inactive", "APPLIED"))

    def test_standby_that_is_not_reached_stops_the_isolation(self):
        self.world.fail["stuck"] = "x"
        self.attack()
        results = self.settle()
        self.assertEqual([row["status"] for row in results], ["APPLIED", "RECONCILE"])
        self.assertEqual((self.world.instances[INSTANCE]["groups"], self.world.snapshots), ([OPEN_GROUP], []))
        self.assertGreater(self.world.naps, 0)

    def test_partial_failure_is_kept_and_not_rolled_back(self):
        self.world.fail["network-firewall:StartFlowFlush"] = "ThrottlingException"
        self.attack()
        self.assertEqual(self.settle()[-1]["status"], "RECONCILE")
        self.assertEqual(self.world.instances[INSTANCE]["groups"], [ISOLATED])
        run = self.state_of(self.plan("isolate_instance", "machine"))
        self.assertEqual((run["steps"][-1]["step"], run["steps"][-1]["state"]), ("flush_firewall_flows", "started"))
        self.assertIn(INSTANCE + "/isolate_instance", self.holds())
        # A person ends the flows by hand and settles the run as done. The release then follows its regular path.
        plan = self.plan("isolate_instance", "machine")
        settled = {"kind": "settled", "operation": plan["id"], "result": "done", "reference": "INC-1"}
        for wrong in (None, {**settled, "result": "unchanged"}, {**settled, "operation": "op-other"}, {**settled, "reference": ""}):
            with self.subTest(str(wrong)), self.assertRaisesRegex(signals.Refused, "reconcile_first"):
                self.state("isolate_instance", settled=wrong)
        del self.world.fail["network-firewall:StartFlowFlush"], self.world.items["TARGET#" + INSTANCE, "LOCK"]
        self.note("s-1", settled)
        self.state("isolate_instance", settled=settled)
        self.assertEqual(self.approve(self.plan("release_instance", "human"))["status"], "APPLIED")
        self.assertEqual((self.state_of(plan)["status"], self.world.instances[INSTANCE]["groups"]), ("RECONCILE", [CLEAN]))  # the run is not rewritten

    def test_a_settled_run_without_an_end_can_be_released(self):
        self.attack()
        self.settle()
        plan = self.plan("isolate_instance", "machine")
        run = {name: value for name, value in self.state_of(plan).items() if name not in ("finished_at", "after")}
        settled = {"kind": "settled", "operation": plan["id"], "result": "done", "reference": "INC-1"}
        wanted = {"security_groups": [CLEAN], "termination_protection": False, "in_service": True}
        with self.assertRaisesRegex(signals.Refused, "reconcile_first"):
            respond.recovery(plan, dict(run, status="EXECUTING"), AUTHOR, {**STATEMENT, "restore": wanted}, self.time)
        self.assertEqual(len(respond.recovery(plan, dict(run, status="EXECUTING"), AUTHOR, {**STATEMENT, "restore": wanted}, self.time, settled)["items"]), 2)

    def test_a_flush_without_a_good_end_is_no_containment(self):
        for state in ("IN_PROGRESS", "FAILED", "COMPLETED_WITH_ERRORS"):
            with self.subTest(state):
                self.setUp()
                self.world.flush_states = [state]
                self.attack()
                self.assertEqual(self.settle()[-1]["status"], "UNCONFIRMED")
                self.assertEqual(self.world.instances[INSTANCE]["groups"], [ISOLATED])  # the setting is there, the effect is not proven
                self.assertEqual(self.incident()["status"], "RECONCILE")
                self.assertIn(INSTANCE + "/isolate_instance", self.holds())
                with self.assertRaisesRegex(signals.Refused, "reconcile_first"):
                    self.state("isolate_instance")
                self.assertFalse([row for row in self.plans() if row["action"].startswith("release_")])

    def test_lost_notice_is_sent_again(self):
        self.world.fail["sns:Publish"] = "InternalError"
        self.signal(api("CreateUser"))
        self.assertEqual((self.world.notes, self.world.metrics), ([], ["NotificationFailed"]))
        del self.world.fail["sns:Publish"]
        self.look()
        self.assertIn("repeated_notice", self.world.notes[-1][2])
        notes = len(self.world.notes)
        self.look()
        self.assertEqual(len(self.world.notes), notes)

    def test_one_topic_out_of_order_does_not_silence_the_other(self):
        for broken, heard in ((fake.TOPICS[0], "escalation"), (fake.TOPICS[1], "security")):
            with self.subTest(heard):
                self.setUp()
                self.world.fail[broken] = "InternalError"
                self.signal(stolen_session())
                self.assertEqual(([note[0] for note in self.world.notes], self.world.metrics), ([heard], ["NotificationFailed"]))
                self.assertTrue(self.incident()["notice_open"])  # the watch repeats it to both
                del self.world.fail[broken]
                self.look()
                self.assertIn("repeated_notice", self.world.notes[-1][2])
                self.assertFalse(self.incident()["notice_open"])

    # --- recovery that must not happen -----------------------------------------------------------------------------
    def test_an_incomplete_statement_prepares_no_release(self):
        self.attack()
        self.settle()
        other = self.plan("deny_instance_session", "machine")
        cases = {
            "statement_without_cause_removed": {"cause_removed": ""}, "statement_without_secrets_rotated": {"secrets_rotated": "?"},
            "statement_without_source_updated": {"source_updated": None}, "statement_without_difference_checked": {"difference_checked": ""},
            "statement_for_another_operation": {"digest": other["digest"]}, "statement_by_an_unknown_person": {"by": "AROAANOTHERROLEXXX:person-9"},
            "statement_older_than_the_containment": {"written_at": (START - timedelta(minutes=1)).isoformat()}, "statement_restore": {"restore": {}},
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.unchanged(lambda change=change: self.state("isolate_instance", **change))
                self.assertIn(reason, self.incident()["notice"]["release_waits_for"]["release_instance"])
                self.assertFalse([row for row in self.plans() if row["action"] == "release_instance"])
        plan = self.plan("isolate_instance", "machine")
        self.unchanged(lambda: self.state("isolate_instance"))  # a complete one is offered
        release = self.plan("release_instance", "human")
        self.assertEqual((release["parameters"]["contained_by"], release["parameters"]["stated_by"]), (plan["id"], AUTHOR))

    def test_an_unsafe_end_state_is_never_restored(self):
        for group in (PUBLIC, FOREIGN, ISOLATED, "sg-0000000000000000e"):
            with self.subTest(group):
                self.setUp()
                self.attack()
                self.settle()
                self.state("isolate_instance", end_state={"security_groups": [group], "termination_protection": False, "in_service": True})
                self.assertEqual(self.unchanged(lambda: self.approve(self.plan("release_instance", "human")))["reason"], "restore_state_not_safe")
                self.assertIn(INSTANCE + "/isolate_instance", self.holds())

    def test_a_full_group_takes_no_instance_back(self):
        self.attack()
        self.settle()
        self.state("isolate_instance")
        self.world.groups[GROUP]["max"] = 2
        self.assertEqual(self.unchanged(lambda: self.approve(self.plan("release_instance", "human")))["reason"], "restore_state_not_safe")

    def test_a_release_ends_only_its_own_hold(self):
        self.attack()
        self.settle()
        self.state("isolate_instance")
        self.person("HOLD", INSTANCE + "/isolate_instance", {"operation": "op-other"})
        self.assertEqual(self.unchanged(lambda: self.approve(self.plan("release_instance", "human")))["reason"], "hold_of_another_operation")
        self.assertEqual(self.holds()[INSTANCE + "/isolate_instance"], "op-other")

    def test_a_target_that_does_not_come_back_stays_on_hold(self):
        self.attack()
        self.settle()
        self.state("isolate_instance")
        self.world.fail["sick"] = "x"
        self.assertEqual(self.approve(self.plan("release_instance", "human"))["reason"], "service_not_restored")
        self.assertIn(INSTANCE + "/isolate_instance", self.holds())
        self.settle()
        self.assertEqual(self.incident()["status"], "RECONCILE")

    def test_the_hold_outlives_a_lost_record_of_the_end(self):
        self.attack()
        self.settle()
        self.state("isolate_instance")
        self.world.after["s3:PutObject"] = lambda: self.world.fail.update({"s3:PutObject": "InternalError"})  # before.json works, after.json fails
        self.assertEqual(self.approve(self.plan("release_instance", "human"))["status"], "RECONCILE")
        self.assertIn(INSTANCE + "/isolate_instance", self.holds())

    def test_a_recovery_runs_once(self):
        self.attack()
        self.settle()
        self.state("isolate_instance")
        release = self.plan("release_instance", "human")
        self.assertEqual(self.approve(release)["status"], "APPLIED")
        self.world.instances[INSTANCE]["groups"] = [ISOLATED]
        record = self.state_of(release)
        self.assertEqual(self.unchanged(lambda: self.approve(release))["reason"], "approval_already_used")
        self.assertEqual((self.state_of(release), INSTANCE + "/isolate_instance" in self.holds()), (record, False))  # a second delivery ends nothing and holds nothing

    # --- the end of a release: effect done, effect confirmed, normal work permitted --------------------------------
    def release(self):
        """A containment with a complete statement, right before its release. Returns the plan and the place of the hold."""
        self.setUp()
        self.attack()
        self.settle()
        self.state("isolate_instance")
        return self.plan("release_instance", "human"), INSTANCE + "/isolate_instance"

    def withheld(self, plan, hold, status, owner=None):
        """Normal work stays stopped: the hold exists, its owner is the expected one, and no record says permitted."""
        state = self.state_of(plan)
        self.assertEqual((state["status"], state["resume"]), (status, "withheld"))
        self.assertEqual(self.holds()[hold], owner or plan["parameters"]["contained_by"])
        self.assertEqual(respond.held(self.holds(), [INSTANCE]), sorted(place for place in self.holds() if place.startswith(INSTANCE)))
        self.settle()
        self.assertNotEqual(self.incident()["status"], "RELEASED")

    def test_the_end_of_a_release_and_the_end_of_its_hold_are_one_write(self):
        plan, hold = self.release()
        self.assertNotIn("resume", self.state_of(self.plan("isolate_instance", "machine")))  # a containment permits no normal work
        self.assertEqual(self.approve(plan)["status"], "APPLIED")
        state = self.state_of(plan)
        self.assertEqual((state["status"], state["resume"], hold in self.holds(), self.locks()), ("APPLIED", "permitted", False, []))
        kept = self.world.objects[f"incidents/{state['incident']}/{state['operation']}/after.json"]
        self.assertEqual((kept["effect"], kept["resume"], kept["status"]), ("confirmed", "withheld", "EXECUTING"))  # the evidence permits nothing

    def test_a_hold_that_changes_during_a_release_stops_it(self):
        """The owner is read before the first change, between two changes and in the condition of the last write."""
        cases = {"s3:PutObject": ("REFUSED", [ISOLATED]), "ec2:ModifyInstanceAttribute": ("RECONCILE", [CLEAN]), "dynamodb:DeleteItem": ("RECONCILE", [CLEAN])}
        for moment, (status, groups) in cases.items():
            with self.subTest(moment):
                plan, hold = self.release()
                self.world.after[moment] = lambda hold=hold: self.person("HOLD", hold, {"operation": "op-other"})
                self.assertEqual(self.approve(plan)["status"], status)
                self.assertEqual(self.world.instances[INSTANCE]["groups"], groups)
                self.assertEqual(self.locks(), [] if status == "REFUSED" else ["TARGET#" + INSTANCE])
                self.withheld(plan, hold, status, "op-other")

    def test_a_condition_that_ends_before_the_last_write_keeps_the_hold(self):
        def late():
            self.time += timedelta(seconds=301)
        changes = {"approval_expired": late, "automation_stopped": lambda: self.person("CONTROL", "automation", {"mode": "stopped"})}
        for reason, change in changes.items():
            with self.subTest(reason):
                plan, hold = self.release()
                self.world.after["autoscaling:ExitStandby"] = lambda change=change: self.world.after.update({"ec2:ModifyInstanceAttribute": change})  # the last step
                self.assertEqual(self.approve(plan)["reason"], reason)
                self.assertEqual(self.world.instances[INSTANCE]["groups"], [CLEAN])
                self.withheld(plan, hold, "RECONCILE")

    def test_a_lost_answer_of_the_last_write_is_looked_up(self):
        def factory(service, config):
            self.assertEqual(service, "dynamodb")
            self.assertEqual(config.retries, {"mode": "standard", "total_max_attempts": 1})
            return SimpleNamespace(meta=SimpleNamespace(config=config))

        plan, hold = self.release()
        clients, config, table = self.side("contain")
        clients["dynamodb-finish"] = object()
        given = operations.approval(plan, PERSON, self.time, 300, "ticket-1")
        self.person("APPROVER#" + PERSON, "OP#" + plan["id"], given)
        result = self.unchanged(lambda: contain.run(clients, config, table, {"operation": plan["id"], "approver": PERSON}, clock=lambda: self.time))
        self.assertEqual((result["reason"], self.world.finish_calls), ("release_writer_unavailable", 0))
        self.assertIsNone(table.get("USED#" + plan["id"], "APPROVAL")[0])
        self.assertIn(hold, self.holds())
        writer = runtime.final_writer(factory, SimpleNamespace)
        for bad in ({}, {"mode": "standard", "max_attempts": 1}, {"mode": "standard", "total_max_attempts": 2},
                    {"mode": "adaptive", "total_max_attempts": 1}, {"mode": "standard", "total_max_attempts": True}):
            with self.subTest(retries=bad), self.assertRaisesRegex(ValueError, "release_retry_policy"):
                writer.meta.config.retries = bad
                runtime.checked_writer(writer)
        # The first budget check passes. Change the same writer after the release action.
        plan, hold = self.release()
        clients, config, table = self.side("contain")
        final = clients["dynamodb-finish"]
        writer = SimpleNamespace(meta=final.meta, transact_write_items=final.transact_write_items)
        clients["dynamodb-finish"] = writer
        self.person("APPROVER#" + PERSON, "OP#" + plan["id"], operations.approval(plan, PERSON, self.time, 300, "ticket-1"))
        self.world.after["ec2:ModifyInstanceAttribute"] = lambda: writer.meta.config.retries.update(total_max_attempts=2)
        result = contain.run(clients, config, table, {"operation": plan["id"], "approver": PERSON}, clock=lambda: self.time)
        self.assertEqual((result["status"], result["reason"], self.world.finish_calls), ("RECONCILE", "release_retry_policy_changed", 0))
        self.assertEqual(self.state_of(plan)["error"], "release_retry_policy_changed")
        self.assertEqual(self.world.instances[INSTANCE]["groups"], [CLEAN])
        self.assertEqual((writer.meta.config.retries["total_max_attempts"], self.locks()), (2, ["TARGET#" + INSTANCE]))
        self.withheld(plan, hold, "RECONCILE")

        plan, hold = self.release()
        self.world.lost = "after"
        self.world.after["dynamodb:DeleteItem"] = lambda: self.world.after.update({
            "dynamodb:GetItem": lambda: self.person("HOLD", hold, {"operation": "op-other"})})
        self.assertEqual(self.approve(plan)["status"], "RECONCILE")
        self.assertEqual(self.world.finish_calls, 1)
        self.assertEqual(self.locks(), ["TARGET#" + INSTANCE])
        self.assertEqual(self.holds()[hold], "op-other")
        saved = self.state_of(plan)
        self.assertEqual((saved["status"], saved["resume"]), ("APPLIED", "permitted"))
        plan, hold = self.release()
        self.world.lost = "before"  # nothing was written
        self.assertEqual(self.approve(plan)["reason"], "end_of_the_release_not_recorded")
        self.assertEqual(self.world.finish_calls, 1)
        self.withheld(plan, hold, "RECONCILE")
        plan, hold = self.release()
        self.world.lost = "after"  # both were written
        self.assertEqual(self.approve(plan)["status"], "APPLIED")
        self.assertEqual(self.world.finish_calls, 1)
        self.assertEqual((self.state_of(plan)["resume"], hold in self.holds()), ("permitted", False))
        for lost in ("after", "late"):  # both were written, but the look fails or comes too early: people hear about it, and nothing is repeated
            with self.subTest(lost):
                plan, hold = self.release()
                self.world.lost = lost
                if lost == "after":
                    self.world.after["dynamodb:DeleteItem"] = lambda: self.world.fail.update({"dynamodb:GetItem": "InternalServerError"})
                self.assertEqual(self.approve(plan)["status"], "RECONCILE")
                self.assertEqual(self.world.finish_calls, 1)
                self.world.fail.clear()
                self.assertEqual((self.state_of(plan)["status"], self.state_of(plan)["resume"], hold in self.holds()), ("APPLIED", "permitted", False))
                self.assertEqual(self.locks(), ["TARGET#" + INSTANCE])
                self.assertIn("escalation", {note[0] for note in self.world.notes})

    def test_a_changed_run_record_keeps_the_hold(self):
        plan, hold = self.release()

        def other():
            place = ("RUN#" + plan["id"], "STATE")
            self.world.items[place] = {**self.world.items[place], "version": {"N": "99"}}
        self.world.after["dynamodb:DeleteItem"] = other
        self.assertEqual(self.approve(plan)["reason"], "end_of_the_release_not_recorded")
        self.withheld(plan, hold, "EXECUTING")  # the record of the other writer is not overwritten, and the watch reports the run

    def test_a_release_without_a_confirmed_effect_keeps_lock_and_hold(self):
        plan, hold = self.release()
        self.world.after["autoscaling:ExitStandby"] = lambda: self.world.after.update(
            {"ec2:ModifyInstanceAttribute": lambda: self.world.after.update({"ec2:DescribeInstanceAttribute": lambda: self.world.instances[INSTANCE].update(kept=True)})})
        self.assertEqual(self.approve(plan)["status"], "UNCONFIRMED")
        self.assertEqual(self.locks(), ["TARGET#" + INSTANCE])
        self.withheld(plan, hold, "UNCONFIRMED")

    def test_a_lock_that_stays_changes_no_result(self):
        plan, hold = self.release()
        self.world.after["dynamodb:DeleteItem"] = lambda: self.world.fail.update({"dynamodb:DeleteItem": "InternalServerError"})  # after the transaction
        self.assertEqual(self.approve(plan)["status"], "APPLIED")
        self.assertEqual((self.state_of(plan)["resume"], hold in self.holds(), self.locks()), ("permitted", False, ["TARGET#" + INSTANCE]))
        self.assertEqual((self.world.notes[-1][0], self.world.notes[-1][2]["lock"]), ("escalation", "kept"))

    def test_an_incident_with_a_hold_is_never_closed(self):
        """A person settles a release whose end is unknown, but forgets the hold."""
        plan, hold = self.release()
        self.world.lost = "before"
        self.approve(plan)
        self.settle()
        incident = self.incident()["id"]
        self.note("s-1", {"kind": "settled", "operation": plan["id"], "result": "done", "reference": "INC-1"})
        other = self.plan("deny_instance_session", "machine")
        self.state("deny_instance_session")
        del self.world.items["TARGET#" + INSTANCE, "LOCK"]
        self.world.lost = None
        self.assertEqual(self.approve(self.plan("release_instance_session", "human"))["status"], "APPLIED")
        self.settle()
        self.note("r-1", {"kind": "recovered", "incident": incident, "rights": "CHG-20", "availability": "CHG-21", "logs": "query-9"})
        self.assertEqual((self.incident()["status"], self.holds()), ("RECOVERING", {hold: plan["parameters"]["contained_by"]}))
        self.assertNotIn(other["id"], self.holds().values())
        del self.world.items["HOLD", hold]
        self.look()  # the end of the hold leads to a new look
        self.settle()
        self.assertEqual(self.incident()["status"], "RELEASED")

    # --- watch -----------------------------------------------------------------------------------------------------
    def test_no_answer_goes_to_the_second_contact_and_never_acts(self):
        self.signal(stolen_session())

        def act():
            for minutes in (16, 32):
                self.time = START + timedelta(minutes=minutes)
                self.look()
        self.unchanged(act)
        late = [note for note in self.world.notes if note[0] == "escalation" and "no_answer_since" in note[2]]
        self.assertEqual(len(late), 2)
        self.assertEqual(self.world.queues["actions"], [])

    def test_silent_intake_is_noticed(self):
        self.assertTrue(self.look())
        self.time += timedelta(minutes=20)
        self.assertFalse(self.look())  # the first heartbeat is still in the queue
        self.assertIn("IntakeSilent", self.world.metrics)
        self.settle()
        self.assertTrue(self.look())

    def test_failed_forwarding_from_the_other_region_is_noticed(self):
        self.world.forward_failures[fake.PREFIX + "-rule-sec-identity-change"] = 1
        self.assertFalse(self.look())
        self.assertIn("ForwardingFailed", self.world.metrics)
        self.assertEqual(self.world.notes[-1][2]["rules"], [fake.PREFIX + "-rule-sec-identity-change"])
        self.world.forward_failures.clear()
        self.world.fail["cloudwatch:GetMetricData"] = "AccessDenied"  # an answer that is missing is no good news
        self.assertFalse(self.look())

    def test_unfinished_operation_is_reported(self):
        self.signal(exposed_key())
        plan = self.plan("disable_access_key", "machine")
        self.person("RUN#" + plan["id"], "STATE", {"status": "EXECUTING", "started_at": START.isoformat(), "action": "disable_access_key"})
        self.time += timedelta(minutes=20)
        self.look()
        self.assertIn("OperationUnfinished", self.world.metrics)
        self.assertEqual(self.world.notes[-1][2]["unfinished_operation"], plan["id"])

    def test_an_operation_that_never_started_is_reported(self):
        """The incident is stored, but the approval or its message is lost. Nothing starts later by itself, and people hear about it."""
        for name, place in (("approval", operations), ("send", runtime)):
            with self.subTest(name):
                self.setUp()
                with mock.patch.object(place, name, side_effect=fake.AwsError("InternalError")), self.assertRaises(fake.AwsError):
                    self.signal(exposed_key())
                plan = self.plan("disable_access_key", "machine")
                self.assertEqual((self.incident()["status"], self.document("OPEN", self.incident()["place"])["since"]), ("CONTAINING", START.isoformat()))
                self.look()
                self.assertIn("repeated_notice", self.world.notes[-1][2])
                self.signal(exposed_key())  # delivered again: the same fingerprint issues no second approval
                self.time += timedelta(minutes=17)
                self.unchanged(self.look)
                self.assertEqual((self.world.notes[-1][0], self.world.notes[-1][2]["operation_not_started"]), ("escalation", plan["id"]))
                self.assertIn("OperationUnfinished", self.world.metrics)
                self.assertEqual(self.world.queues["actions"], [])

    def test_a_mark_that_is_written_anew_is_not_removed(self):
        """The watch reads a settled incident while another event opens it again."""
        self.signal(api("CreateUser"))
        place = self.incident()["place"]
        text, version = self.side("watch")[2].read("OPEN", place)
        self.signal(api("DeleteTrail", source="cloudtrail", uid="ct-9"))
        self.assertEqual(self.side("watch")[2].remove("OPEN", place, text, version), False)
        self.assertIsNotNone(self.document("OPEN", place))
        _, _, table = self.side("decide")
        incident, version = table.get(place, "STATE")
        mark = self.document("OPEN", place)
        self.assertFalse(table.save_open(place, dict(incident, status="OTHER"), version - 1, {"since": "x"}))  # both or neither
        self.assertEqual((self.document(place, "STATE"), self.document("OPEN", place)), (incident, mark))

    # --- roles and limits ------------------------------------------------------------------------------------------
    def test_the_sides_cannot_do_each_others_work(self):
        clients, _, table = self.side("contain")
        for action in (lambda: table.create("APPROVAL#x", "MACHINE", {}), lambda: table.create("OP#x", "PLAN", {}), lambda: table.create("CONTROL", "automation", {}),
                       lambda: table.create_all([("RUN#x", "STATE", {}), ("CHANGE", "x", {})]), lambda: table.remove("USED#x", "APPROVAL", "{}", 1),
                       lambda: clients["iam"].create_policy(PolicyName=fake.PREFIX + "-deny-x", Path="/response/", PolicyDocument="{}", Description="", Tags=[])):
            with self.assertRaises(fake.AwsError):
                action()
        clients, _, table = self.side("decide")
        for action in (lambda: table.create("USED#x", "APPROVAL", {}), lambda: table.create("APPROVER#x", "OP#x", {}), lambda: table.create("CONTROL", "automation", {}),
                       lambda: table.create("CHANGE", "x", {}), lambda: clients["iam"].update_access_key(UserName=USER, AccessKeyId=KEY, Status="Inactive"),
                       lambda: clients["ec2"].modify_instance_attribute(InstanceId=INSTANCE, Groups=[ISOLATED])):
            with self.assertRaises(fake.AwsError):
                action()

    def test_response_and_deployment_roles_are_never_a_target(self):
        clients, _, _ = self.side("contain")
        arn = f"arn:aws:iam::{fake.ACCOUNT}:policy/response/{fake.PREFIX}-deny-x"
        for name in (fake.PREFIX + "-role-sec-contain", fake.PREFIX + "-role-deploy"):
            self.world.roles[name] = {"id": "AROAXXXXXXXXXXXXX", "boundary": fake.BOUNDARY, "attached": []}
            with self.assertRaises(fake.AwsError):
                clients["iam"].attach_role_policy(RoleName=name, PolicyArn=arn)
        with self.assertRaises(fake.AwsError):
            clients["iam"].attach_role_policy(RoleName=ROLE, PolicyArn="arn:aws:iam::aws:policy/AdministratorAccess")

    def test_wrong_limits_stop_the_function(self):
        for change in ({"approval_seconds": 901}, {"automatic_actions": ["revoke_role_sessions"]}, {"minimum_healthy_peers": 0}, {"extra": 1}, {"rounds": "2"}):
            with self.subTest(str(change)), self.assertRaises(ValueError):
                runtime.load(dict(SETTINGS, RESPONSE_POLICY=json.dumps(dict(json.loads(SETTINGS["RESPONSE_POLICY"]), **change))))

    def test_a_containment_policy_can_only_deny(self):
        document = operations.deny_document("before", ROLE_ID, START.isoformat())
        self.assertEqual(document["Statement"][0]["Condition"], {"DateLessThan": {"aws:TokenIssueTime": "2027-01-04T09:00:00Z"}})
        for kind, role, value in (("instance", ROLE_ID, "*"), ("instance", "*", INSTANCE), ("all", ROLE_ID, INSTANCE)):
            with self.subTest(kind + value), self.assertRaises(signals.Refused):
                operations.deny_document(kind, role, value)


if __name__ == "__main__":
    unittest.main()
