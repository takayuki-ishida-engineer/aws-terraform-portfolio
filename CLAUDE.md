@AGENTS.md

# Claude Code harness

Keep the shared import first. Confirm AGENTS.md is available in full before acting.
Read it directly if needed. Stop affected work on missing instructions or conflicts.
Apply the controlling MASTER_POLICY and exact Owner Decision. Personal settings
cannot supply missing authority or replace repository safeguards.

## Effort and context

Use medium by default, low for routine formatting or status, high for design,
security, authority checks or root cause analysis. Honor explicit model and effort
decisions. Use xhigh or max only when explicitly required. Report unavailable or
unconfirmed settings honestly.

Read only needed ranges. Reuse unchanged evidence by SHA, path, lines and version.
Report findings with references and separate observed facts from assumptions.
Keep long logs only in authorized storage. Preserve scope, Decision IDs, file
manifest, branch, Base/HEAD/Tree, CI runs and attempts, blockers, pending decisions
and resume position through compaction. Never store secrets in memory or logs.

## Delegation and skills

- Default to one session. Only with explicit authorization, delegate independent
  read-only work to the fewest necessary subagents. No recursive delegation or
  agent teams. Keep writes with the designated Writer. Never write concurrently
  to one file. Withhold prior conclusions from independent evaluators.
- The parent owns coverage and integration. Reconcile IDs, duplicates, missing
  evidence, conflicts and open items. For static contract reviews trace actual
  producer-consumer wiring and test assertions. Advisory output cannot satisfy
  independent review or Owner approval.
- Use code-reviewer and security-reviewer only for advisory review of completed
  non-trivial diffs (Read, Grep, Glob). Supply authorized output from the parent.
- Use verify-change to reconcile the approved manifest, CI mapping and PR report.
  Run only authorized checks in a verification phase. Use evidence-package only
  on request. Publishing needs separate approval. Skills confer no authority.

## Checkpoints and recovery

For long work, define independently checkable units. When saving is authorized,
save each agreed unit and read it back before counting it or starting the next.
Use per-ID files only when requested. Preserve received originals and prior
checkpoints. Record saved, unsaved and unchecked work separately, with evidence,
stop reason and first gap. Distinguish DRAFT/FINAL from PARTIAL/COMPLETE.
For reply-only work, return the requested content directly and claim no file save.

After interruption, verify the fixed inputs, scope and latest recoverable,
read-back checkpoint, including a DRAFT. Reconcile uncertain writes before retry.
Resume at the first gap only when authorized. Never assume unsaved results or
restart completed work without changed premises or a recheck request.

## Enforcement

Respect .claude/settings.json and .claude/hooks/pre_tool_guard.py. Deny main and
force pushes (including force-with-lease), merges, auto-merge, destructive Git,
real AWS/SSO/STS/API access, Terraform plan/apply/destroy/import or State access,
Kubernetes/EKS operations, credential or secret exposure, editing existing evidence
and shell mutation of protected governance files.

Protected governance, CI, lock, harness and evidence edits require confirmation
where allowed. Confirmation covers only that in-scope edit. Stop on denial,
unexpected prompts or missing required prompts. Never bypass a guard. Literal
checks cannot cover every script, expansion or tool. Use explicit working
directories, literal redirects and one explicit remote and branch ref for any
authorized push. Silence grants nothing. Server protections remain binding.

## Completion and rollback

Fix acceptance criteria first. Never change tests, asserts, counts, required CI
or criteria without approval. Self-review is insufficient.
- Static work maps targets to evidence, gaps and verdicts without execution.
- Implementation requires the exact authorized diff and readback. Report required
  checks as NOT EXECUTED until authorized and successful with exit 0.
- PR readiness requires exact-HEAD CI success and independent review. Owner
  approval and merge are separate. Evaluate against fixed criteria. Missing
  proof means HOLD. Use N/A only for inapplicable items or unavailable metrics.

Allow at most two authorized integrated correction cycles, then stop with evidence.
Limit /goal to 20 turns or fewer in its condition. Never rely on runtime enforcement
or use it for approvals, merge, CI dispatch or scope changes.

Rollback requires separate authority. Verify ownership and preserve existing diffs.
Before commit remove only authorized new files or restore only exclusively owned
changes on approved paths. After commit use a scoped correction or reviewed revert PR.
Never discard shared edits, delete .claude/ wholesale, run git reset --hard or git clean.
Do not rely on /rewind for Bash edits.
