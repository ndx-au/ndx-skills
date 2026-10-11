---
name: ndx-gauntlet
description: >-
  After implementation, compare the result with its plan or stated requirements through five critic
  lenses (security, correctness, failure, concurrency, tests) into one leftover
  plan. Use when the user says gauntlet, review the last plan, harden after
  implementation, or asks how execution fell short of a plan file.
---

# Gauntlet Harden

Review completed implementation against its plan or stated requirements and write a composite leftover plan. Use the current project's code and history as evidence.

Skill root: the directory that contains this `SKILL.md`. Inbox/outbox live in the **current project**: `.gauntlet/`.

Judge: `node <skill-root>/scripts/judge.mjs`

## Resolve the plan

1. Use a plan or requirements document explicitly named or attached by the user.
2. Otherwise use the implementation plan or requirements already in this conversation, including a Codex plan that has no saved file.
3. If neither exists, ask for the intended requirements. Do not glob the disk for plans.

## Loop (max 3 rounds)

1. Gather **execution**: relevant uncommitted diff and/or committed diff, changed-file list, tests, and plan todo statuses if present. If there is no git repo, record that explicitly and include a file listing. Do not treat a clean working tree as proof that no work happened.
2. Write `.gauntlet/inbox/review.md` (must start with a `#` heading): original plan, then execution.
3. Clear stale `$PWD/.gauntlet/inbox/critics/*.json` before starting. Run all five lenses. When agent delegation is available, use `personaPrompt(persona, 'compose', artifact)` from `scripts/personas.mjs` for each lens, with the relevant source files, and run as many concurrently as the environment supports. Otherwise apply each lens sequentially. Write each result as raw JSON to the absolute path `$PWD/.gauntlet/inbox/critics/<id>.json`; use `FINDING_SCHEMA`, the matching `persona`, and `findings: []` only after actually reviewing that lens. Optional `plan_hash` must equal the sha256 of `review.md`.
4. Confirm all five JSON files exist and parse. Then run `node <skill-root>/scripts/judge.mjs compose .gauntlet/inbox/review.md` (optional `--max-rounds 1..3`). Do not clear critics during compose. If it exits non-zero, stop and fix the missing or invalid input. Do not pass `--stub` or `--allow-empty` on a live run.
5. Present `.gauntlet/outbox/superplan.md` and its `ship` or `revise` verdict. The user can use the leftovers for another implementation round.
6. Read `.gauntlet/outbox/verdict.json` for `verdict` / `round` / coverage totals only (no critic strings):
   - `ship` → stop. Summarize residual risks.
   - `revise` and `round` < 3 → another after-pass after the next impl (max 3).
   - `round` == 3 → stop even if revise. Show residuals.

## Lenses

| id | lens |
|---|---|
| security | authz, injection, secrets, trust boundaries |
| correctness | silent wrongness, spec gaps, off-by-ones |
| failure | partial writes, crash/recovery, missing rollback |
| concurrency | races, ordering, shared mutable state |
| tests | untested paths, assertions that cannot fail |

The judge **merges** overlapping findings (same location+bug) into one task tagged with contributing lenses. Coverage scores are telemetry, not a championship.

## Do not

- Skip the judge because the review looks fine
- Treat missing or empty critic JSON as `ship`
- Replace the user's existing planning workflow
- Fix skill bugs in this skill directory, not by patching a one-off copy in a product repo
