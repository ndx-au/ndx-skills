# General QA field guide

## Heuristic discovery checklist

When a repository is not normalized to a template, gather context from whichever artifacts exist without fabricating missing structure:

| Signal | Where to look | What to extract |
| --- | --- | --- |
| Trajectory & history | `.progress/milestone/`, `.progress/general/`, `.progress/fixes/`, `git log` | Pivots, resolved vs. open follow-ups, recurring regressions, verification limits |
| Stated mission & contract | `README.md`, `docs/`, `PRD.md`, `SPEC.md`, `CHANGELOG.md`, `LICENSE` | Promises, supported platforms, security/reliability invariants, explicit non-goals |
| Engineering boundaries | `AGENTS.md`, `AGENTS-IMPLEMENT.md`, `docs/decisions/`, `ROADMAP.md` | Build constraints, dependency rules, architecture decisions, planned milestones |
| Executable truth | Build manifests, `cmd/` or entry points, tests, `.github/workflows/` | Real dependencies, toolchains, CI checks, skipped validators, platform targets |
| External context (read-only) | Hosted CI runs, open/closed issues, PRs, releases | Failing checks, reported bugs, deferred work, external blockers |

Always distinguish **declared** requirements (explicitly stated in docs/specs/`.progress/`) from **inferred** expectations (deduced from code/history).

## Read-only hosted collection

Record repository URL, full commit SHA, retrieval UTC, and identity scope. Redact sensitive output and never request secret values.

```sh
gh api --paginate "repos/$repo/commits/$sha/check-runs?filter=all&per_page=100"
gh api --paginate "repos/$repo/actions/runs?head_sha=$sha&per_page=100"
gh run view --repo "$repo" --job "$job" --log-failed
gh issue list --repo "$repo" --state all --limit 50
```

- Match exact head SHAs, workflows, jobs, attempts, and conclusions.
- Flag skipped steps or skipped test suites inside otherwise green jobs.
- A passing local subset cannot overturn a failed required hosted check; report both observations and explain any divergence.

## Safe local execution

1. Inspect test discovery, build scripts, and fixtures before running anything. Exclude tests that mutate host state, require privileged daemons, disable signing, or hit live external services.
2. Run checks in a disposable scratch directory with isolated temporary paths and caches (`TMPDIR`, tool caches) and clean up your own scratch directory on exit.
3. Verify documentation examples and CLI usage strings directly against the compiled binary or library where feasible.
4. Record exact commands, tool versions, exit codes, skipped test IDs, and reasons.

## Negative controls and grading

Distinguish reruns of existing tests from new adverse experiments authored during QA. Every material claim uses one of four evidence grades:

- **Reproduced** — QA executed the check or probe and observed the result directly.
- **Observed upstream** — Verified from hosted CI logs, release artifacts, or documented operator runs at a named SHA.
- **Inferred** — Supported by source inspection under stated conditions; include the shortest confirming experiment.
- **Unverified** — Environment or prerequisite unavailable; name the next admissible check.

Severity definitions:

- **Critical** — Security/trust-boundary breach, data loss/corruption, silent wrongness in core contract, or severe operational failure.
- **Major** — Broken documented feature, violated invariant, failed required check, or unverified decisive claim.
- **Minor** — Limited edge case, misleading diagnostic, doc/flag drift, or low-impact roughness.
- **Improvement** — Optional hardening, simplification, performance, or DX enhancement.

## Report template

Write `docs/qa-report.md` using this structure (use `None` for empty sections; preserve prior QA IDs across reruns):

```markdown
# QA Report — <project>

- **Audited UTC:** <timestamp> · **Revision:** `<full SHA>` (`<branch>`)
- **Scope:** <whole repo or scope:<path>, exclusions, dirty paths if any>
- **Audit coverage:** <complete within declared scope / partial with listed gaps / static-only> · **Prior involvement:** <none or role>
- **QA verdict:** `<PASS | PASS_WITH_RECOMMENDATIONS | BLOCKED_ON_EXTERNAL_ONLY | NEEDS_REMEDIATION>`
- **Open findings:** <Critical / Major / Minor / Improvement counts>

## Executive summary
<Verdict, coverage, top risks, live/environment limits, and recommended next decision.>

## Reconstructed mission and trajectory
- **Mission:** <concise summary with source citations>
- **Supported contract:** <platforms, interfaces, invariants, explicit non-goals — mark inferred items>
- **Trajectory (`.progress/` & git history):** <major milestones, recent pivots, open follow-ups, and whether prior fixes held through HEAD>

## Verification and CI integrity
- **Hosted CI:** <SHA, workflow, job, conclusion, URL, skipped validators, or absent>
- **Local execution:** <tool versions, isolation, exact commands, pass/fail/skip counts>
- **Adverse probes:** <new negative-control experiments run during QA>

## Findings by severity

### Critical
- **QA-01 — <title>** · `<lens>` · `<grade>` (`<layer>`) · Citation: `<path:line / commit / URL>`
  - **Expectation vs. observation:** <contract violated and what was observed>
  - **Reproducer / confirming check:** <self-contained synthetic steps or exact impediment>
  - **Recommended fix & regression check:** <minimal fix and how to verify>

### Major

### Minor

### Improvement

## Trajectory follow-up audit (`.progress/` & open issues)
| Source (`G######` / `M###.###` / issue) | Claimed follow-up or decision | Status at HEAD | Evidence / gap |
| --- | --- | --- | --- |

## Prioritized improvement themes
1. <theme> — <QA IDs, impact vs. effort, verification criterion>

## Finding history
<Prior QA IDs, fixing SHAs, reverification results, or `Initial audit`.>
```
