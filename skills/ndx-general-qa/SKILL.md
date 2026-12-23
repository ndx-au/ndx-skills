---
name: ndx-general-qa
description: Heuristic whole-project quality audit for repositories that are not normalized to ndx-dev-template (such as public open-source repos, standalone libraries, or legacy codebases). Infers mission, intent, and trajectory from README, docs, code, git history, CI, and .progress/ entries, runs independent verification and adverse checks, writes docs/qa-report.md (and dotProgress when .progress/ exists), and stops for owner direction. Use instead of ndx-dev-qa when a repo has no full-auto-exit.md, ROADMAP.state.json, or normalized phase workslice issues.
---

# Heuristic whole-project QA audit

Run an independent, evidence-backed quality audit on any Git repository without requiring `ndx-dev-template` normalization, `full-auto-exit.md`, `ROADMAP.state.json`, or `Pnn-Snn` workslice issues.

Accept one optional standalone `scope:<path>` argument to restrict the audit to a subdirectory or workspace inside a monorepo (valid path components `[A-Za-z0-9_-][A-Za-z0-9_.-]*`, no symlinks or parent escapes). Resolve Git state, remote, and paths from the **target repository**, even when this skill is installed globally.

## 1. Reconstruct mission, intent, and trajectory

Never block because a repo lacks `PRD.md`, `ROADMAP.md`, `ROADMAP.state.json`, or `full-auto-exit.md`. Instead, reconstruct the project's actual contract and direction from primary evidence in priority order:

1. **Pin repository state.** Record remote URL (if any), branch, full `HEAD` SHA, and dirty/untracked paths. Exclude uncommitted local edits from claims about `HEAD` unless the user explicitly asks to audit working-tree changes.
2. **Read `.progress/` trajectory first (when present).** Scan `.progress/README.md`, `.progress/milestone/`, `.progress/general/`, and `.progress/fixes/` chronologically. Extract stated goals, architecture decisions, bug fixes, known limitations, verified claims, and open follow-ups. Note whether claimed follow-ups were later closed, superseded, or abandoned.
3. **Read author-declared intent.** Read `README.md`, `AGENTS.md`, `AGENTS-IMPLEMENT.md`, `docs/` (manuals, architecture/security docs, ADRs under `docs/decisions/`), and optional `PRD.md`, `SPEC.md`, `ROADMAP.md`, `CHANGELOG.md`, or `LICENSE`.
4. **Cross-check with actual code and history.** Inspect package manifests (`go.mod`, `Cargo.toml`, `pyproject.toml`, `package.json`, etc.), entry points, `.github/workflows/` (or other CI configs), recent `git log` history, and tags/releases. When read-only remote access is available, inspect recent open/closed issues and PRs for known defects or deferred items.
5. **Synthesize the audit baseline.** Summarize the reconstructed **Mission**, **Supported Contract** (platforms, interfaces, security/reliability invariants, non-goals), and **Trajectory** (where the project came from and where `.progress/` + recent commits indicate it is heading). Mark inferred expectations explicitly as **Inferred** so the owner can correct any misunderstanding.

If the repository has almost no documentation and no `.progress/`, proceed from code, tests, manifests, and `git log`, and explicitly note the reduced intent confidence in the report's coverage section.

## 2. Collect evidence and run independent checks

Read the [field guide](references/field-guide.md) for read-only collection, isolation, negative controls, and report formatting. Keep read-only API collection separate from credential-free local execution. Never modify production systems, host settings, source code, issues, or Git history during QA.

1. **Check hosted CI first (when available).** Match the audited full SHA, workflows, jobs, attempts, and failed or skipped steps. Separate skipped validators inside green jobs from real executions. Record absent CI explicitly.
2. **Preflight before execution.** Inspect build scripts, test hooks, fixtures, and helpers for signing overrides, host writes, privileged operations, or external network calls before running discovery. Exclude unsafe tests by ID and reason; skip execution if discovery itself is unsafe.
3. **Independently execute safe checks.** Run format, lint/vet, build, cross-platform compilation (where claimed), doc/snippet verification, and test suites through real entry points in disposable scratch isolation. Record exact commands, tool versions, environment boundaries, warnings, skips, and exit codes. Compare hosted CI vs. local results.
4. **Author targeted adverse probes.** Do not rely solely on rerunning the existing test suite. Design small, inert negative-control checks (run in disposable temp dirs) targeting the project's highest-value invariants — error paths, invalid/malformed inputs, permission/boundary checks, stale state, concurrency races, or doc examples that drift from the actual API.

## 3. Challenge the project across seven lenses

Disclose any prior involvement in the repository. Grade every material claim as **Reproduced**, **Observed upstream**, **Inferred**, or **Unverified**, naming the tested layer, revision, entry point, and observer. Cite exact `path:line`, commit SHA, command, or CI URL for every finding.

1. **Mission & contract fidelity.** Compare actual behavior against README, docs, public APIs, CLI flags, platform support claims, and security promises. Where does a passing test suite still fail a real user?
2. **Trajectory & `.progress/` continuity.** Trace decisions, known gaps, regressions, and follow-ups from `.progress/` and `git log` through to `HEAD`. Flag stalled follow-ups, half-finished seams, contradictory entries, or silent regressions of previously fixed bugs.
3. **Engineering judgment & architecture.** Challenge unnecessary layers, brittle scripts, duplicated logic, leaky defaults, tight coupling, portability assumptions (OS/arch/umask/symlinks), and unpinned or risky dependencies. Show the simplest viable fix.
4. **Verification & test integrity.** Inspect assertions and fixtures for tautologies, over-mocking, silent skips, missing negative controls, environment-dependent flakes, and uncompiled tutorial/README code snippets.
5. **Integration, reliability & security.** Check error propagation, timeouts, resource/connection cleanup, idempotency, rollback/recovery, concurrency races, TOCTOU/file permissions, secret handling, least privilege, and public-repo hygiene (no internal hostnames, private wiring, or credentials in public repos).
6. **Operability & DX/UX.** Walk getting-started commands, flags, config schemas, error diagnostics, and release/build instructions against real observed behavior.
7. **High-return improvements.** Rank concrete simplifications, hardening wins, and ergonomic upgrades by impact versus effort, with a clear verification criterion for each.

## 4. Write the report (and log dotProgress if present)

Reconcile coverage before choosing a verdict. Report **audit coverage** (`complete within declared scope`, `partial with listed gaps`, or `static-only`) independently of the product verdict. Every Critical or Major finding must include a self-contained reproducer (or name the exact impediment and confirming check). Redact any sensitive material.

Apply the first matching verdict:

| Condition | Verdict |
| --- | --- |
| Failed required check at audited SHA, Critical/Major defect, unsafe default/workaround, or material internal verification gap | `NEEDS_REMEDIATION` |
| All feasible internal checks pass and only evidenced external prerequisites prevent live qualification | `BLOCKED_ON_EXTERNAL_ONLY` |
| Verified scope with only Minor defects or improvements | `PASS_WITH_RECOMMENDATIONS` |
| Verified scope with no outstanding findings | `PASS` |

Recheck `HEAD` and dirty paths before writing. Write only:

1. **`docs/qa-report.md`** (or `<scope>/docs/qa-report.md` when `scope:<path>` is set) using the [report template](references/field-guide.md#report-template). Preserve prior QA IDs and resolution history if a previous report exists; never recycle IDs.
2. **`.progress/general/G######.qa-audit.md`** **only if `.progress/` already exists** in the repository (using the next General counter and `.progress/README.md` conventions). Do not scaffold or install `.progress/` in repositories that do not use dotProgress.

Leave generated files local unless the user explicitly requested commit or push.

## 5. Stop for the owner's decision

**Do not modify source code, CI workflows, roadmaps, or GitHub issues during the audit.** Lead your summary with:

- Verdict and audit coverage status.
- Reconstructed mission and `.progress/` trajectory highlights (flagging any inferred assumptions for confirmation).
- Link to `docs/qa-report.md`, top Critical/Major QA IDs, and highest-return improvements.

Ask how the owner wants to proceed:

1. Fix all Critical/Major findings (or selected QA IDs).
2. Add selected items to `ROADMAP.md` (if present) or open GitHub issues.
3. Keep `docs/qa-report.md` standalone.
