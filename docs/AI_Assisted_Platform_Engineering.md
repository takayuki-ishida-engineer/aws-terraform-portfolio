# AI-assisted platform engineering

A Python guard blocked a legitimate update to the AWS Emulator evidence ledger. It stopped a proposed edit to the generated run snapshot (`actions-runs.json`) before anything was written. How could the guard let a reviewer approve a valid update while keeping the original run records intact?

[Guard change](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/138) · [Regression cases](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/a796f8205b35dc94e1b31091d250c438b5d4fd25/scripts/ci/test_ci.py#L2210-L2299) · [Run ledger](evidence/emulator-runs/index.md)

## What changed after the guard stopped the write?

1. [PR #138](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/138) changed the guard separately from the ledger. For the two generated files, `actions-runs.json` and `index.md`, only an exact match to a validated update could trigger `ask`. The guard could request human approval but could never grant it. Direct edits to existing run records stayed blocked.
2. [PR #139](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/139) recovered four missing entries from existing logs. Each run passed its technical checks. The recovery recorded an `EVIDENCE_GAP` for each missed registration deadline.
3. [PR #143](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/143) registered rehearsal #11 from one subsequent push to `main`. That exhausted the W0-G3-20 exception. Later registrations must stop until separately authorized and supported by the applicable controls.

The trade-off is maintenance. A narrowly scoped exception protects history, but a new registration can require another change to the guard.

## What the agentic harness controls

I define the scope, risk limits and acceptance criteria and make the merge decision. AI assistants can trace dependencies, propose changes, implement authorized edits and review work they did not author. For a Terraform task, the brief identifies the source revision, allowed paths, state owner, expected outputs and failure cases.

The harness combines [repository rules](../AGENTS.md), tool permissions and feedback from checks. The diagram shows how I decide whether an operation can proceed. The [Claude Code hook](../.claude/settings.json) applies to configured tools. Other clients, including Codex Web, must establish their own controls.

```mermaid
flowchart TD
    A{"Claude Code?"} -->|Yes| B{"Required hook active and working?"}
    A -->|No| C{"Client controls confirmed?"}
    B -->|No or unknown| S["Stop"]
    B -->|Yes| D{"Guard result"}
    D -->|Deny or error| S
    D -->|Ask| E{"Human approves this operation?"}
    D -->|No override| F{"Native and task permissions valid?"}
    E -->|No or pending| S
    E -->|Yes| F
    C -->|No or unknown| S
    C -->|Yes| F
    F -->|No or unknown| S
    F -->|Yes| G["Perform this operation only"]
```

The [Python guard](../.claude/hooks/pre_tool_guard.py) checks shell text conservatively. It cannot isolate a process or interpret every shell expression. [PR #108](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/108) reports a blocked push to `main` and a denied `local.auto.tfvars` write in a fresh Claude Code web session. The fixture runner passed 71/71 cases in each mode (normal Python and `-O`) at `d1777b777f3c4d7528ee50d587f6607ccca86a32`. The final PR head differed, so those counts apply only to the reported revision. The live session did not exercise a hook crash.

## How a change reaches main

Under the current process, editing, verification, commit, push and PR creation each need authorization. Verification starts from a frozen candidate. The [impact map](../scripts/ci/impact_map.json) selects checks for the [PR workflow](../.github/workflows/pr-safety-ci.yml). Changes to the Claude Code harness require Full CI.

```mermaid
flowchart TD
    A["Pin the base, HEAD and diff"] --> B{"All required checks passed?"}
    B -->|Yes| C{"Independent non-author review passed?"}
    B -->|No or pending| S["Stop"]
    C -->|No or pending| S
    C -->|Yes| D{"Same base, HEAD and diff?"}
    D -->|No| S
    D -->|Yes| E{"Owner approves this HEAD?"}
    E -->|No or pending| S
    E -->|Yes| F["Owner performs squash merge"]
    F --> G["Check sole parent, tested tree and push CI"]
```

Both CI and review must cover the same HEAD and diff against the same base. Missing results or a changed revision stop the merge. Post-merge checks confirm that the reviewed base is the only parent, the tree matches the CI record and the required push workflows pass. An AI assessment carries no human signature or GitHub approval. The [historical record](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/a796f8205b35dc94e1b31091d250c438b5d4fd25/docs/portfolio-verification-policy.md#L239-L279) distinguishes PRs #49–#52, which merged without independent pre-merge code review, from the later AI evidence review and my acceptance of one Emulator scenario.

## When a Terraform check and its test shared the same mistake

In [PR #46](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/46), both the refresh check and its test fixture expected a VPC in `planned_values`. In [run 43786507720](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/actions/runs/43786507720), Terraform reported no drift, yet the check rejected the plan. The fixture had copied the assumption it was supposed to test.

[PR #52](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/52), marked as generated with Claude Code, documented the observed Terraform 1.17.0 refresh-only output. The [corrected check](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/a796f8205b35dc94e1b31091d250c438b5d4fd25/scripts/emulator-verification/gates.py#L159-L172) reads the VPC from `prior_state.values.root_module`, requires `planned_values` to equal `{"root_module": {}}` and rejects resource changes. The [regression test](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/a796f8205b35dc94e1b31091d250c438b5d4fd25/scripts/emulator-verification/tests/test_lifecycle_audit.py#L263-L278) covers nine rejection cases, including the old input shape.

[PR #53](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/53) records a successful lifecycle and cleanup for one disposable VPC in the Emulator. The original error's authorship is unconfirmed. This exercise used no live AWS infrastructure.

**What I pass to the next agent.** My approach is to record the failure conditions and mistaken assumption once in the existing finding, alongside the pinned version, independent evidence, a sanitized rejection example and the regression test. I revisit the finding when the version, schema or assumption changes. The handoff needs only approved references to sanitized evidence, the corrective diff and the test. Raw prompts, logs, state and secrets stay out.

## How a team could extend the design

For tasks like these, I can coordinate handoffs manually. These options would require separate implementation and validation.

| Area | Design option |
|---|---|
| Team ownership | Isolate runners, scope roles by repository and require a separate approver for changes to enforcement. |
| Context engineering | Retrieve only authorized contracts and prior findings for the pinned revision. Reject stale inputs. |
| Multi-agent coordination | Route bounded tasks to separate writers and reviewers. Serialize conflicting writes and bind review to the diff. |
| Error detection | Compare outputs with independent fixtures, replay known failures and require evidence before attributing a defect to an agent. |

## Delivery time in three related PRs

| PR | Opened (UTC) | Merged (UTC) | Elapsed |
|---|---|---|---|
| [#46](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/46) · Lifecycle audit | 2026-11-15 11:40:44 | 2026-11-15 12:16:16 | 35m 32s |
| [#52](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/52) · Refresh correction | 2026-11-16 01:38:09 | 2026-11-16 02:02:19 | 24m 10s |
| [#53](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pull/53) · Evidence only | 2026-11-16 02:36:00 | 2026-11-16 03:24:53 | 48m 53s |

The median was **35m 32s**. All three timestamp pairs were available. The intervals include waiting, CI and review. These PRs differ in scope and cannot establish engineering effort or a productivity gain from AI.

## What I will measure at project closeout

I will summarize existing records once at closeout. The public table will state its UTC cutoff before the final edit. The completion record will capture the actual finish after the final merge. For each measure, I will report sources, coverage, eligible counts, exclusions, missing records and reasons, plus numerators and denominators where applicable. I will mark unsupported results and ratios with a zero denominator as unavailable. Missing values stay missing.

| Measure | Calculation |
|---|---|
| Delivery | Report elapsed days from documented development start to completion in UTC. Label any proxy start date. For merged PRs, compare median open-to-merge times by type and size across equal time halves, grouping by opening date. Report unmerged PRs separately. Relative reduction is (early median − late median) / early median. |
| First-pass CI | Divide PRs passing every required check on attempt 1 of the first evaluated head by PRs with a known first outcome. Separate cancelled, unstarted and unknown cases. |
| Review returns | Divide revisions returned for correction by revisions with a decision. Count each revision once across reviewers. |
| Agent contributions | Compare counts of distinct accepted tasks, duration and rework by agent within the same role and work type. Separate shared and unattributed work. |
| Defects | Divide accepted AI-generated changes with a confirmed defect attributable to that code by traceable accepted AI-generated changes over equal observation windows. Separate pre-acceptance findings and synthetic failures. |
| Usage and cost | Report recorded input and output tokens and actual allocated cost per comparable accepted task. Explain the allocation. A flat fee cannot establish token usage. |
| ROI | Use (monetary benefit against a comparable non-AI baseline − incremental AI costs) / incremental AI costs. Count human review and rework once. |

A comparable non-AI baseline and complete usage records are unavailable here. A team could capture the same events before and after adoption and compare similar workloads. Shorter delivery times alone cannot establish an AI effect.
