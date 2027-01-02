# Threat response

How a security signal of the PROD account becomes a decision, a containment and a recovery. The design answers attacks by
autonomous agent frameworks such as ARTEX, but no rule depends on one tool, name, address or detector.

**Status.** Source and offline tests only. No event was received, no target was contained and no notice was sent. Every
part is behind a null input of the `security-baseline` root. Response times, false alarms and volume are not measured.

| Part | Source |
|---|---|
| Rules that select signals | `infra/modules/security_event_rules` |
| Queues, table, roles, functions, alarms | `infra/modules/threat_response` |
| Decision, approval, containment, watch | `ops/lambdas/threat_response` |
| People: investigator, responder | `infra/modules/iam_audit_access` |
| Investigation queries | `infra/modules/security_log_signals/queries` |

## 1. Protection that never waits for this path

Managed web rules, Active Threat Defense, the DNS firewall, the egress allowlist, organization policies, boundaries and
IMDSv2 act immediately at the entrance. The response below starts minutes later, when logs and findings arrive. A delay
or a failure here does not weaken them.

## 2. From signal to decision

1. A rule sends the event to the intake queue. Rules marked `notify` also send identifiers to the people topic, so a
   broken intake cannot hide a signal.
2. The decision function brings the event into one form, stores it under its subject (key, session, instance) and reads
   the current facts of the target. It has no right to change a target.
3. Findings of the same log count once. An attack sequence is not added to the findings that it already combines.

| Evidence for one subject | Result |
|---|---|
| Weak traces, samples, announced administration | Record |
| One medium signal, or only a documented tool name | People are told. A name match is investigated first and never contained by itself |
| One strong signal, also an attack sequence that AWS has already combined | People decide about a prepared operation. The second contact is told after 15 minutes without an answer, again and again. Silence never starts an action |
| Strong evidence of two independent logs, or AWS itself reports an exposed key | Containment within the limits of section 3 |
| The logs agree, but not inside the same hour | People decide |
| A signal that first arrives after its window, for example out of a dead letter queue | People are told, also when a weak trace inside the window exists. Nothing is prepared and nothing is contained |
| Pod, function, bucket, database user, root user, person | People act with section 6 |

## 3. Limits of the automation

A containment runs without a person only when **every** check is true. A fact that could not be read counts as false.

- The control record in the table says `enforce`. With `observe` people decide. `stopped`, any other text and a missing
  record end all operations, also approved ones.
- The action is one of three: switch off one long-term access key, deny the sessions of one instance, isolate one instance.
  Revoking all sessions of a role is always a decision of people, because other workloads may use the role.
- The instance and its scaling group carry the tag `response = isolate`. The role has a project permissions boundary. Without
  a bounded role a person may still approve the isolation of the instance, and the operation names it.
- At least two healthy instances stay in service. No Terraform apply runs. The target is no Kubernetes node, no Karpenter
  node and no instance with a start and stop schedule, because these systems would replace or restart it.
- At most three incidents per hour are contained without a person.

The approval names one operation digest, is valid for 300 seconds (never more than 900) and is used once. The issuing and
the executing function have different roles, and neither can write the records of the other. An expired approval is not
extended: the decision function looks at all facts again, once. After a second expiry a person decides, also about later
signals of the same incident.

**The same checks run again right before the effect.** The world can change between a decision and its effect, so the
executing function

1. reads control record, approval, hourly limit, target, redundancy, running changes and protected paths. A refusal here
   changes nothing and uses up nothing;
2. writes the lock of the target, the used approval, the run and the hold in one transaction. All four are new or none is
   written, so a message that arrives twice or a second operation cannot start an effect;
3. keeps the state before the change in the locked bucket. Without this record nothing is changed;
4. repeats all reads of step 1, and reads the owner of the lock and of the hold, before every single change. A condition
   that is gone stops the remaining changes. What was already done stays, is recorded and goes to a person;
5. reads the end back and keeps it.

A short moment is left between the last read and a call. No other operation can use it, because the lock of the target is
taken. A change by a person in this moment is found by the next read, and at the latest by the last write of a release.

## 4. What a containment does

| Action | Steps | What it does not prove |
|---|---|---|
| Access key | Set to inactive, read back | Sessions that were made with the key live on until they expire |
| Instance session | The decision side creates a policy that denies exactly `role ID:instance ID`. The executing side compares it and attaches it | IAM needs minutes. New sessions are possible until the cause is removed |
| Instance | 1. termination protection 2. standby in the scaling group 3. standby reached 4. volume snapshots 5. empty security group 6. flush of its firewall flows 7. result of the flush | Tracked connections inside the VPC stay until their timeout |
| Role sessions (people only) | Policy that denies sessions issued before a time | Sessions taken after that time work. Close the way in first |

The standby comes before everything that others notice: without a confirmed standby the scaling group could replace the
instance, so the isolation stops. A target group must release an instance within 60 seconds (`ec2_service_fleet` checks
it), because the function waits two minutes. Memory is not recorded; a person who needs it takes it before step 5.

**A setting is not a containment.** The states of an operation and of an incident are different:

| State | Meaning |
|---|---|
| `REFUSED`, `BLOCKED` | Nothing was changed: a check failed, or the state before could not be kept |
| `RECONCILE` | The run stopped after an effect. The end is unknown |
| `UNCONFIRMED` | A setting could not be read back, or the flush was only started, failed or ended with errors |
| `APPLIED` | Every setting was read back. Remaining traffic and the way in are still open questions |
| `CONTAINED` | A person has checked both: no traffic or call of the actor is left, and the way in is closed |

`HOLD` records name every contained target. While one exists, do not apply the Terraform root that owns the target
(`respond.py hold` checks an exported list), pause the Argo CD synchronization of its workload and keep it out of schedules.
Only the release of the same operation, or a person after a reconciliation, ends a hold. An incident with a hold is never
closed.

## 5. Records of people

A responder signs in with the `Portfolio-Responder` profile (one hour, second factor). The user ID of the session is the
key of approvals and statements, so nobody can write for another person. `ops/lambdas/threat_response/respond.py` prepares
the texts from exported records. It calls no AWS API. Every reference is a ticket, a change, a commit or a saved query.

**Approval.** Read the operation, the evidence and the service impact. Write the approval record
`APPROVER#<own user ID>` / `OP#<operation>`, then send `{"operation": "...", "approver": "<own user ID>"}` to the action
queue. An approval covers only the impacts that the operation names. With fewer healthy instances than it shows, or with a
target that is not marked, protected or changed, the operation is refused also with an approval. After fewer healthy
instances the decision side prepares a new operation with the present number, and it needs an approval of its own.

**Notes** are records in the partition `CHANGE`. The next watch, within five minutes, brings them to the decision side.

| Kind | Fields | Effect |
|---|---|---|
| `admin` | principal, actions, from, until, reference | Announced administration is recorded only |
| `apply` | from, until | A Terraform apply runs: nothing is contained |
| `settled` | operation, result `unchanged` or `done`, reference | Ends an unclear result |
| `confirmed` | operation, traffic, way_in | The containment is proven (section 4) |
| `recovery` | operation, by, statement_sha256 | Points to the statement of a person about one containment |
| `recovered` | incident, rights, availability, logs | Ends the incident after all releases |
| `dismissed` | incident, reference | No attack. Possible only while nothing was contained |

**Release.** A release is prepared only from a containment that is `APPLIED` or settled as `done`, and only from the
statement of a person (`respond.py recovery`). The statement names the removed cause, the rotated secrets, the change in the
Source, the compared difference between Source and account, and the end state: security groups, termination protection and
whether the instance returns to service. The state before the attack is evidence and never the default.

The prepared release is no permission. **Another** person approves it. The executing function then checks again that the
target is still contained by this operation, that the groups of the end state belong to the project and the VPC and are not
open to everybody, and that the scaling group has room. It waits until the instance is healthy in service, reads the end
state back and keeps it. An access key is never enabled again. It is replaced.

Three facts are kept apart, and only the third one lets normal work resume:

| Fact | Where |
|---|---|
| The changes were made | `steps` of the run |
| The effect is confirmed | `effect` in `after.json`: every setting of the end state was read back |
| Normal work may resume | `resume` = `permitted` in the run, and the hold is gone |

After a confirmed effect the function reads approval, control record, facts, lock and owner of the hold once more. Then one
transaction writes the end of the run with `resume` = `permitted` and removes the hold. DynamoDB carries out both or
neither. For this final transaction only, use a dedicated client with standard retries and one total SDK attempt.
Check the effective configuration before release and again before the final call. Do not resubmit the transaction.
After an uncertain result, read the exact run document and next version, then check for an absent hold. Both reads
are strongly consistent but do not form a snapshot. On any mismatch or read failure, keep the lock and escalate.
A conditional incident note cannot authorize a restart. A mock call count does not prove a physical delivery count.

| What happens | Run | Hold | Lock | Next |
|---|---|---|---|---|
| The hold has another owner before the start | None | Stays with its owner | None | Refused. Nothing is changed or used up |
| The owner changes before the first change | `REFUSED` | Stays with its owner | Removed | A new look, and a new statement |
| The owner changes between two changes or before the last write | `RECONCILE`, `withheld` | Stays with its owner | Stays | A person |
| The end state is not complete | `UNCONFIRMED`, `withheld` | Stays | Stays | A person |
| `after.json` cannot be kept, or approval or control record ended before the last write | `RECONCILE`, `withheld` | Stays | Stays | A person |
| The run record was changed by somebody else | As that writer left it | Stays | Stays | A person. The watch function reports a run without an end |
| The answer of the last write is lost, and the table shows no end | `RECONCILE`, `withheld` | Stays | Stays | A person |
| The answer is lost, and the table shows the end | `APPLIED`, `permitted` | Gone | Removed | Checks by people (section 8) |
| The answer is lost, and the table cannot be read or the write arrives after the look | Caller returns `RECONCILE`. Storage can show either result above. A committed release may still show `APPLIED` and `permitted` when a new hold appears | Preserve a new hold with its new owner | Stays | A person checks the operation, owner and lock. Never resend or resume while unclear or held |
| The lock cannot be removed after the end | `APPLIED`, `permitted` | Gone | Stays | A person removes the lock. Until then no operation starts on the target |
| The message arrives again | Unchanged | Unchanged | Unchanged | Refused, because the approval is used |

**Unclear result** (`RECONCILE`, `BLOCKED`, `UNCONFIRMED`): nothing is repeated and nothing is rolled back by itself.

1. Look at the target and compare it with `before.json`, `stopped.json` and `after.json` of the operation. `after.json`
   shows the effect. It never permits normal work.
2. Bring it into a known state: finish the containment by hand or take the own change back.
3. Remove the lock `TARGET#...` of this operation. Remove its hold only when nothing of the containment is left.
4. Write the note `settled` with `unchanged` or `done`. The incident then goes on. It cannot be closed or dismissed while a
   hold is left, and the watch function reports it every day until then.
5. For a release after `done`, give the exported note to the helper: `respond.py recovery ... --settled settled.json`. The
   record of the run stays as it is.

## 6. Steps for people

Preserve first, then cut, then change. Write every step with its time into the ticket.

| Subject | First steps |
|---|---|
| Role session of a workload | Close the way in. Check who else uses the role. Then approve `revoke_role_sessions` and restart the legitimate users of the role |
| Person (IAM Identity Center) | Disable the user, revoke the active sessions in Identity Center, check assignments and MFA devices. A role of a permission set cannot be edited in IAM |
| Pod | Preserve evidence. When authorized, apply only `response=quarantine` as the Pod marker, cordon the node, suspend application synchronization and replace the workload from a trusted image. The label alone does not establish network isolation. Keep `app` unchanged. Assume traffic may continue. NP-3 stays off pending the `np2b` readback, compatibility checks and a separate Owner decision. Even with enforcement, other policies can still allow traffic, including egress for `app.kubernetes.io/name=dbt` in `project-data`. Verify Service membership, access restrictions and effective ingress and egress separately. Record any remaining exposure and escalate before declaring containment. The `app` selector affects routing. Avoid unintended changes to Service membership. Assume `project-app` can still receive Service traffic until replacement and endpoint removal are verified. Escalate residual exposure immediately. Admission still allows an `app` change as an outer limit. This procedure does not authorize it. |
| Node | Cordon it. Do not drain before the evidence is taken. Exclude it from node repair and Karpenter disruption, then isolate it by hand like an instance |
| Function | Set the reserved concurrency to 0, compare the code digest with the released artifact, check URL, permissions, layers and environment |
| Bucket or key policy | Take the statement back through Terraform, keep public access blocks, check the data events for reads |
| Database user | Close the sessions, lock the user, check grants and exports |
| CI or OIDC trust | Disable the workflow, remove the trust statement, review every run and artifact since the first trace |
| Root user | Use the recovery procedure of the account owner. Change the password and MFA, delete keys, contact AWS Support |

## 7. Scope of the incident

Use the saved queries `session-timeline`, `created-resources`, `lasting-access`, `secret-reads`, `framework-names` and
`instance-names`, and the Security Lake for older data. Answer in the ticket:

- first and last trace, way in, all sessions, keys and addresses of the actor
- everything the actor created or changed, also with a usual name: users, keys, roles, trust, providers, functions,
  schedules, images, instances, key pairs, security groups, access entries, policies, organization settings
- every secret that the actor **could** read. Reads that a log does not show cannot be excluded
- data that was read or changed, and who shares it
- gaps: missing logs, delays, sources without coverage. A missing trace is no proof of safety

## 8. Recovery

1. Remove the cause in the Source: patch, dependency, permission, exposure. A manual fix alone is undone by the next apply.
2. Remove every way back in from section 7.
3. Rotate all secrets that the actor could read, in the order database, signing keys, vendor tokens, others.
4. Rebuild from a signed image and a reviewed state. Never restore the compromised key, the excessive right or the
   public setting, also when a rollback or a backup contains it.
5. Compare Source and account. Write the statement of section 5 and let another person approve the release: one target,
   observation, the next one.
6. Check rights, availability, log delivery and detectors, then write the note `recovered`. Until then the incident stays
   `RECOVERING`.
7. Resume synchronization, schedules and Terraform last.
8. Watch the same subjects for at least the longest session and key lifetime. Then close the ticket with cause, timeline,
   decisions, approvals, remaining risk and the change that prevents a repetition.

The original evidence stays in the locked bucket. Only a copy without account IDs, names, addresses and tokens may leave it.

## 9. Delivery, time limits and failures of the response itself

The lifetime of a message is never the validity of an approval. The time of the event decides whether a signal may still
lead to a containment, and the approval ends after its own seconds in every queue.

| Path | Retries and lifetime | Delivered twice | Lost or late |
|---|---|---|---|
| Rule to intake queue and to the people topic | Up to 24 hours, 185 attempts, then the rules dead letter queue | One signal has one identity | Alarms on `FailedInvocations`, on the dead letter queue and on `InvocationsFailedToBeSentToDlq` |
| Rule in us-east-1 to the home bus | Defaults of EventBridge, no dead letter queue | The same event matches the home rule once more | The watch function reads `FailedInvocations` there. Look the calls up in CloudTrail |
| Intake queue to the decision function | Four days, five receives, then the intake dead letter queue | Same fingerprint, no second notice | Alarms on age, dead letter queue, function errors and `EventNotProcessed` |
| Action queue to the executing function | 900 seconds, two receives, then the actions dead letter queue | The used approval and the run refuse it | Alarms on age, dead letter queue and `OperationFailed`; the watch function reports a run without an end after 15 minutes, and an automatic operation that has no run although its approval and message have ended. Nothing starts it later: look at the queues and the target, and act with section 6 |
| Notice to people | Every topic is tried by itself. The incident stays marked until all its topics took the notice | A repeated notice names itself | `NotificationFailed`, second topic, reminder every 15 minutes or every day |

A dead letter queue keeps a message for at most 14 days from its first arrival. Remove the cause, then send the messages
back with a message move task. That is safe for every path: an old signal goes to people, an approval that expired starts
nothing, and the decision looks at the facts again. The Lambda metrics for asynchronous calls do not apply to the queues.
They cover only the scheduled watch function, whose missing success is an alarm of its own.

| Failure | What still works |
|---|---|
| Intake, decision function or table | Direct notices of the rules, dead letter queues, alarms to both topics |
| Topic | Alarm on failed notices; the watch function sends open notices again |
| Watch function | Its alarm treats missing data as a failure |
| A false containment | Control record `stopped`, then statement, approval by another person and release |
| Wrong limits | The functions refuse to start and the queue keeps the events for four days |

## 10. What this repository does not show

This portfolio ends before the first step of the order of use in `threat-response.tf`. No exercise in an account belongs to
it. The offline tests show how the code behaves with an account in memory. They do not show that AWS allows or denies a
call, that a detector fires, how long a policy change needs, that a connection ends, or how long a recovery takes. An
operator who wants to use the design needs an own approval, own acceptance tests and the open points of the control record.
