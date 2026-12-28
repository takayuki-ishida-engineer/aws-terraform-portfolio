# Approved operations

How two people run one reviewed operation, and what happens to signals, reports and exports. The contract of every
runbook is in `infra/catalog/runbooks.json`, the limits are in `infra/catalog/operations-policy.json`. This is a Source
design. Nothing here is an execution approval, and every runbook starts disabled.

## One operation

| Step | Who | Result |
|---|---|---|
| Request | First person, `prepare.py request` | Item `APPROVER#<own user ID>` / `REQUEST#<operation>`: runbook, exact target, parameters, scope, digests of policy and catalog |
| Approval | Second person, `prepare.py approve` | Item `APPROVER#<own user ID>` / `OP#<operation>`: digest of the request, at most 900 seconds |
| Start | One of them | Workflow `<project>-<env>-sfn-operations` with operation, requester and approver |
| Claim | Function without any right on a target | One transaction uses the approval, locks the target with a new fence and checks that the stop flag did not change |
| Execution | One document or one function with its own role | Started once with a fixed token and an exact document version |
| Check | Function that only reads | Compares the live state with the wanted state and writes one evidence object |
| End | Claim function | `VERIFIED`, `FAILED` or `RECONCILE`, one unchangeable event per transition, a notice |

IAM binds the partition key of an item to the user ID of the session, so nobody can write a request or an approval in
the name of another person.

## Results

- `VERIFIED`: the service itself shows the wanted state. The success message of an automation is not enough.
- `FAILED`: nothing was changed, for example because the approval ended before the start.
- `RECONCILE`: the effect is unclear. The target stays locked. Two people read the live state and settle the operation
  with the runbook `RECONCILE`. A step is never repeated on a guess.

Two failures of one runbook within an hour close it for this hour.

## Stop and limits

- Emergency stop: a responder writes the item `CONTROL` / `operations` with `{"mode": "stopped"}`. Nothing new starts,
  finished changes stay. Without the item the operations are stopped.
- The baseline policy changes only by pull request. Two validators check it before AppConfig deploys it. A version that
  was rolled back is refused later.
- `POLICY-OVERRIDE` changes one limit of one runbook for at most 24 hours, inside the range of the catalog.
- `RUNTIME-EXCEPTION` notes an accepted deviation for at most 30 days. It has no connection to release checks: these read
  only the exceptions in Git.
- `EXPOSURE-CLOSURE` stays impossible until the Owner decision D-10 has an ID. Its role can never touch a security group
  that Terraform manages.
- Nobody can disable or delete an encryption key. `key_retirement.py` refuses a retirement while any dependency exists or
  is unknown; the change itself is a pull request.

## Signals, reports and exports

- Alarms, failed backups, configuration drift, AWS Health events and expiring certificates become one record each in
  `ops-findings`. An alarm opens a record only when a fresh read still shows the alarm and nothing suppresses it.
  Suppressed, stale and replayed signals are recorded and start nothing.
- `EVENT-REPLAY` sends archived events to the recording rule only. No other role may start a replay.
- Once a month the unused permissions are written to the evidence bucket. A person decides per role, and the change is a
  pull request.
- Every night the changes of `ops-operations` and `ops-findings` are exported. A window starts exactly where the last
  completed one ended. After a failure the window stays open. A window longer than 24 hours needs one run per day with
  `window_end` set by a person.

## Tests

`ops/lambdas/approved_operations/test_approved_operations.py` runs the committed workflows with the committed functions
and judges every call by the committed role policies. It covers the regular path, both people, changed requests, expired
and repeated approvals, the stop flag during the claim, limits, unclear and failed results, the circuit breaker, message
redrive, signals, reports, exports, documents and key retirement. The execution belongs to the verification phase.

## Independent origin certificate check

The PROD approved_operations_design.origin_target must match the security baseline origin_revocation.target.
Both designs remain gated. Null omits the additional permissions and prevents verification.
For origin-client CERT-SWITCH (including rollback), ops-verify checks the live SSM value and version and the
expected ACM states. It gets the referenced issued certificate in us-east-1, hashes its DER bytes and reads
the control state, ledger head and leaf retirement marker together. Only matching admission yields VERIFIED.
Uncertain or failed reads yield RECONCILE. No switch-supplied digest, proof or cached decision is trusted.
