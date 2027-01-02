# Emulator run evidence ledger tooling

`harvest.py` maintains the evidence ledger in
[`docs/evidence/emulator-runs/`](../../docs/evidence/emulator-runs/index.md). The controlling MASTER_POLICY §13.4 (first set in v14.4)
requires one sanitized entry per run and attempt for every formal run of
[`aws-emulator-rehearsal.yml`](../../.github/workflows/aws-emulator-rehearsal.yml) and
[`aws-emulator-verification.yml`](../../.github/workflows/aws-emulator-verification.yml), whether the run
passed, failed or stopped early. The rules are in
[AGENTS.md](../../AGENTS.md#emulator-verification-workflow-and-evidence).

GitHub deletes run logs and job summaries after its retention period (at most 90 days on a public
repository). The ledger keeps the structured, sanitized result for longer. It is not a copy of the full log.

The tool reads local files only. It makes no network call, starts no emulator, needs no credential and
never writes to GitHub. Changing it or the ledger starts no Emulator run.

## Files

| File | Role |
| --- | --- |
| `harvest.py` | `build` turns one run's metadata and job log into an entry. `index` regenerates `index.md`. `check` validates every entry, the index and the comparison with the run list snapshot. `KNOWN_HARNESSES` pins the harness versions whose runs can be PASS |
| `test_harvest.py` | Offline negative, mutation and tamper tests. The `AWS Emulator offline contracts` workflow runs them, and `harvest.py check`, on every pull request and `main` push |
| [`../ci/ledger_run_list.py`](../ci/ledger_run_list.py) | `entry` builds the entry of a run from saved API answers through `harvest.py`. `write` writes the run list snapshot, and `verify` lets a reviewer reproduce it. `expect` compares one registration with the runs that its decision names. PR Safety uses the same file to accept only a ledger that grew |
| `docs/evidence/emulator-runs/<run_id>-attempt-<n>.json` | One entry per run and attempt |
| `docs/evidence/emulator-runs/actions-runs.json` | Static snapshot of the Actions run list of both workflows, written by `ledger_run_list.py` from the answers that the operator saved at the time in its `retrieved_at` field, and committed with the entries |
| `docs/evidence/emulator-runs/index.md` | Generated table of every entry, with the result of comparing the ledger with that snapshot |

## What an entry holds

| Field | Content | Source |
| --- | --- | --- |
| `workflow`, `run`, `job` | Workflow file, run ID, attempt, number, event, branch, head SHA, conclusion, timestamps, whether the Owner was the actor and the triggering actor, runner label, job steps and their conclusions, run and job URLs | GitHub Actions run and job metadata. Step names are checked against the workflow file at the head SHA |
| `source` | Whether the full log, a verbatim excerpt or no log was harvested; log line count; structured rows found; whether a `summary-record` row exists | The job log |
| `tested` | Tested SHA, harness path and SHA-256, whether the harness was read from git at that SHA (and, for Step 2, equals the run's recorded hash), the harness's required lifecycle operations (its `OPERATIONS` list at that SHA), tool versions, scenario | Structured rows, and git at the tested SHA |
| `controls` | Each of the 14 controls | Structured rows only. NOT_TESTED when the run recorded nothing |
| `roots` | Each rehearsed root (or the representative disposable adapter): result, Terraform resource addresses and where they come from, per-operation results, independent API IDs, resource cleanup. `evidence` holds the plan gate status, the resource count the plan gate recorded, the counts of owned resources the independent API identity checks recorded after create and update, and the SHA-256 of the sorted address list | Structured rows. Addresses come from the reviewed inventory in the harness (or the adapter's resource blocks) at the tested SHA, which the run's plan gate enforces |
| `out_of_scope_roots` | Every other DEV root, as NOT_TESTED or EMULATOR_COMPATIBILITY_BLOCKED | Fixed. Never PASS |
| `cleanup` | Resource, material, process and host cleanup receipts | Structured rows |
| `result` | PASS, FAIL, BLOCKED or INSUFFICIENT_EVIDENCE; the basis (summary record, gate rows or run metadata); the failing step, stage, diagnostic code and cause | Structured rows, otherwise job metadata and fixed log patterns of the run gate |
| `observations`, `untested`, `residual_risk`, `evidence_gaps` | Sanitized probe results, untested scope, residual risk, and what evidence is missing | Derived from the above; gaps are explicit |
| `harvest` | Harvest time and whether the entry is the initial backfill or a regular registration | The operator |

## Safety and honesty rules (enforced by `validate`)

- **Allowlist.** Only allowlisted keys at every level, and only allowlisted fields of the harness's
  `summary-record` and gate rows. An unknown key rejects the entry.
- **Size limits.** At most 64 KiB per entry, 4 MiB and 20,000 lines per log, 64 KiB per row, 400 characters
  per string and 64 items per list.
- **Rejected content.** Strings must be one line of a safe character set. The tool rejects:
  - AWS access key IDs, private keys, AWS secret fields, authorization headers, GitHub tokens and JWTs;
  - email addresses;
  - Terraform State or plan forms;
  - secret-like fields;
  - real 12-digit account IDs (only `000000000000` passes);
  - opaque high-entropy tokens.
- **Identity.**
  - The record's run ID, attempt, repository, workflow, event, URL and tested SHA must match the run metadata.
  - The harness hash must equal the harness file at the tested SHA.
  - The plan and API resource counts must match the reviewed inventory.
  - A DEV root's path must match its name.
- **No inferred success.** PASS needs all of the following, for every rehearsed root:
  - a successful run and job, and the full log;
  - all 14 controls and every cleanup receipt PASS;
  - a harness verified against git, whose version is pinned in `KNOWN_HARNESSES` for that workflow;
  - the required operation list of that harness version, recorded and equal to the pinned list, and every one
    of those operations present and PASS. A missing operation key is never PASS;
  - a scenario pinned for that harness version, whose resource count and address digest equal the pinned
    inventory;
  - plan evidence: the plan gate PASS and, where the harness records counts (Step 2), a plan resource count
    equal to the inventory;
  - independent API evidence: the resource ID (`vpc_id`) and, where the harness records counts (Step 2), the
    owned-resource counts after create and update equal to the inventory;
  - for Step 2, the `summary-record`.

  At harvest time, measured PASS results with any of this missing become INSUFFICIENT_EVIDENCE, with each
  missing item listed in `evidence_gaps`. A run without a structured record keeps all 14 controls NOT_TESTED and
  is BLOCKED, FAIL or INSUFFICIENT_EVIDENCE. Every entry's address digest must match its address list, so a
  changed count, address list or digest is rejected.
- **Comparison with the run list snapshot.** `check` compares the ledger with `actions-runs.json`. That file is
  a static snapshot: the comparison makes no network call, and passing it shows only that the ledger matches
  the run list as it was at the snapshot's `retrieved_at` time, not the live GitHub run list. `check` reports:
  - unregistered runs and missing earlier attempts;
  - entries that are not in the run list, or that disagree with it;
  - runs still in progress;
  - runs whose log could not be retrieved.

  It fails unless the ledger matches the snapshot (unavailable logs are only reported). It also fails if
  `index.md` differs from the regenerated index.
- **Append-only.** `build` refuses to overwrite an existing entry, `write` refuses a list in which an earlier run is
  missing or changed, and PR Safety refuses a pull request that changes or removes an entry, adds a file under another
  path or name, or holds a list or index that the tools do not write. A correction never rewrites an entry: a reviewed
  pull request adds the reason and the history to the [Step 2 record](../../docs/step2-emulator-rehearsals.md).

## Registering a run

Use a separate reviewed pull request for each run ID. Include all its outstanding attempts, in order. Do not mix
different runs. If this would leave an incomplete snapshot, stop and preserve the inputs for a separate decision.
No standing exception exists. Review each entry. Merge before the next `main` change or within 7 days of the earliest run,
whichever comes first. Anything late or unrecoverable is recorded as EVIDENCE_GAP.

1. Wait until the run has completed.
2. Save the answers of the GitHub API in a new directory outside the repository (`ANSWERS` below). They hold names and
   e-mail addresses, so they are never committed or attached. `API` is `repos/<owner>/<repository>/actions`:

   | Answer | File |
   | --- | --- |
   | `API/runs/<run id>/attempts/<attempt>` | `ANSWERS/RUN.json` |
   | `API/runs/<run id>/attempts/<attempt>/jobs?per_page=100` | `ANSWERS/JOBS.json` |
   | `API/jobs/<job id>/logs`, only for a job that has steps | `ANSWERS/JOB.log` |
   | `API/workflows/<file>/runs?per_page=100&page=<n>`, every page, for both workflow files | `ANSWERS/PAGES/<file>.<n>.json` |

   Record UTC after all attempt reads and after the last inventory page. For an unexpected attempt or run,
   preserve received answers, partial bytes and outstanding requests privately. Stop registration and never rerun.
   Do not expand the authorized scope. The Owner must first freeze the ledger base, the previously approved run,
   all outstanding IDs for preservation, the one run and its missing attempts for registration, their original commit IDs, workflow paths, branches and events,
   and the read and registration scope. Do not proceed if another run remains outstanding. Retrieve every named attempt
   independently in fresh directories. Read all pages of both workflows twice, check their latest state, preserve
   every prior entry, and cover every missing intermediate attempt through the latest one. Use one subdirectory
   per RUN-attempt-N for RUN.json, JOBS.json, the log or its documented absence and latest reads. Keep one PAGES
   directory for the entire batch. A mismatch or incomplete capture stops the batch. Keep missing evidence as
   EVIDENCE_GAP when it cannot be recovered within the applicable deadline. Do not fill gaps by hand.
3. Copy `docs/evidence/emulator-runs` of the base commit into a new directory outside the repository (`COPY` below) and
   build each approved entry there exactly once. In the example, ANSWERS is the attempt subdirectory for entry
   and the batch directory for write. Use the same frozen pair of times throughout the batch:

   ```bash
   python3 scripts/ci/ledger_run_list.py entry --run ANSWERS/RUN.json --jobs ANSWERS/JOBS.json --log ANSWERS/JOB.log --repo . --harvested-at YYYY-MM-DDTHH:MM:SSZ --ledger COPY
   ```

   A cancelled run can have no job, or a job without a step. Then no log exists, and `--without-log no-job` or
   `--without-log no-step` takes the place of `--log`. Use `--without-log gone` only when GitHub answers 404 or 410 for
   the log of a job that has steps. The tool compares the reason with the answers, and the entry says what is not known.
4. Write the run list and regenerate the index:

   ```bash
   python3 scripts/ci/ledger_run_list.py write --pages ANSWERS/PAGES --retrieved-at YYYY-MM-DDTHH:MM:SSZ --ledger COPY
   ```

   ```bash
   python3 scripts/emulator-evidence/harvest.py index COPY
   ```

5. The reviewer fetches every answer again, without the files of the operator, repeats steps 3 and 4 with the same two
   times on another copy, and compares all N entries, the list and index byte for byte. `EARLIER.json` is `actions-runs.json` of the base
   commit. This compares the run list alone:

   ```bash
   python3 scripts/ci/ledger_run_list.py verify --pages PAGES_OF_THE_REVIEWER --earlier EARLIER.json --ledger COPY
   ```

6. After the decision, run the commands of steps 3 and 4 again with `--ledger docs/evidence/emulator-runs` and the same
   answers and times. They write the reviewed bytes. Do not copy the files and do not edit them.
7. In the authorized verification, check the ledger and that the commit adds exactly the named entries (comma-separated, without spaces):

   ```bash
   python3 scripts/emulator-evidence/harvest.py check docs/evidence/emulator-runs
   ```

   ```bash
   python3 scripts/ci/ledger_run_list.py expect --base BASE --head HEAD --entries "$ENTRIES"
   ```

8. Open the pull request. It needs its required CI (PR Safety CI, under the Owner
   decision of 2026-11-23), independent review and Owner merge approval.

A run that failed, was cancelled or stopped at its gate is registered in the same way. The tools stop when a run is still
in progress, when a previous run disappears, a stable field changes, or a later attempt is outside the frozen set. Then change nothing by hand and start nothing
again: keep the answers, record the EVIDENCE_GAP and ask the Owner.

The workflows never write the ledger: they keep `contents: read` and push nothing.

## Multi-root summary records (consolidated harness)

The consolidated Step 2 harness (`step2-multi-root-v2`) rehearses every root in `all` (`network`, then `api`)
in one run. Its single `summary-record` has `roots` (per root: status, operations, per-root controls 9 to 13,
resource cleanup, failure) and `known_gaps`, and no top-level `operations` or `resource_cleanup`. `harvest.py`
turns it into one entry with one `roots[]` item per rehearsed root:

- **Scope.** The rehearsed roots must equal the harness's `ALL` (or the dispatched root), read from git at the
  tested SHA. Every other DEV root is listed out of scope. Its reason is the `known_gaps` text where the harness
  reports one. The scenario `network-full` is recorded as the root `network` and is never PASS, because it is not
  pinned. Only a record whose own failure is in the operation `setup` may have no root: the run then ended before
  the first one and the entry is BLOCKED.
- **Inventory and operations.** Each root's addresses come from `SCENARIOS[<root>]['expected']`, and its
  required operations from `OPERATIONS`, with `teardown_plan` and `teardown` added for a root that has a
  teardown switch (`api`). Both are evaluated from literals, never by running the harness. The root records its
  own `required_operations`.
- **Per-root evidence.** Gate rows are attributed to a root by their `root` field or, if they have none, by the
  latest `root-start` before the next `root-result`. That gives each root its plan count, its independent API
  identity counts after create and update, and its IDs: `vpc_id` for `network`; `user_pool_id` and
  `rest_api_id` for `api`. Each ID is format-checked and must not change between create and update.
- **PASS.** PASS needs every root in the pinned scenario with every required operation, controls 9 to 13, the
  pinned inventory, plan count, API counts, required IDs and resource cleanup PASS, plus the run-level controls,
  material, process and host cleanup.
- **Failures.** A measured root failure keeps the harness status: FAIL, BLOCKED or PARTIAL-SKIP. A root that did not
  start because of it is NOT_TESTED. Missing evidence makes the entry INSUFFICIENT_EVIDENCE. So does a log that ends
  without the `summary-record`, and the entry then names the operations that have a row.

`test_harvest.py` checks that the current `scripts/emulator-rehearsal/rehearse.py` is pinned with matching
inventories and operation lists. Changing the harness therefore requires reviewing and pinning the new version
in `KNOWN_HARNESSES`.

The ID patterns follow the AWS formats, and the emulator's IDs observed in the local preliminary run match them.
If a later emulator release uses another format, `build` fails closed (`summary-api-id`) until a reviewed
change updates the pattern.

## Limitations

- The metadata and the run list snapshot are copied by a tool from API answers that the operator saved. The
  following checks catch inconsistencies but cannot prove the answers:
  - the run identity recorded inside the log;
  - step names against the workflow file;
  - timestamp order;
  - comparison with the run list snapshot.

  Reviewers can compare any entry with the run page while GitHub keeps the run.
- Where only part of a log was harvested (`source.log` = `excerpt`), the lines are copied verbatim from the
  API response, and the entry lists this as an evidence gap. Such an entry can never be PASS.
- The ledger records what the harness measured. Emulator results are never evidence of real AWS
  deployment, IAM enforcement, networking, cost or availability.
