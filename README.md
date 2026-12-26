# ndx-skills

Agent skills for improving projects, reviewing implementation work and recovering context from Antigravity CLI conversations.

Use your normal planning and implementation workflow, then run a review skill when the result needs a deeper check.

The `ndx-*` and `xqc` skill sources live in [`skills/`](skills/) (`SKILL.md` plus scripts). Cursor keeps symlinks under [`.cursor/skills/`](.cursor/skills/); Codex can link the source folders into its user skill directory. The Drupal `dp-*` skills remain under `.cursor/skills/`.

Private NDX skills (flavored STE, desktop overlay) live in [`ndx-au/ndx-skills-private`](https://github.com/ndx-au/ndx-skills-private).

### Codex user install

Link this repo's `ndx-*` and `xqc` source folders into the Codex user profile. Existing Codex skills are left alone. Start a new Codex chat after installing so skill discovery refreshes.

```bash
REPO="$HOME/code/ndx-skills"
DEST="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$DEST"
for d in "$REPO"/skills/ndx-* "$REPO"/skills/xqc; do
  target="$DEST/$(basename "$d")"
  if [ ! -e "$target" ] && [ ! -L "$target" ]; then
    ln -s "$d" "$target"
  fi
done
```

Install the private repository's skills separately from its trusted checkout; do not copy them into this public repository.

---

## [xqc](skills/xqc)

Use `$xqc` to push an existing task past the first working version. The agent tries the current workflow, challenges the obvious fix, and checks the result against a realistic edge case.

Try `$xqc Make CSV import errors clear enough to fix the file on the first try.`

See the [field notes](skills/xqc/references/field-notes.md) for examples and sources.

## [ndx-astra-chat](skills/ndx-astra-chat)

**Why use it.** Chat or hold multi-round discussions with the Astra LLM through the Codex CLI (`codex exec` / `codex exec resume`), defaulting to `--effort low` and `--sandbox read-only`. Automatically locates the calling harness's active context window file on disk so you can optionally pass a bounded, secret-redacted excerpt to Astra, distinguishes additive (divergent) vs. subtractive (contention-driven) discussion modes, and logs every exchange under `<project-root>/.chat/`.

**When.** Say `ask astra`, `chat with astra`, `discuss with astra`, `brainstorm with astra`, or `debate with astra`. If the desired outcome (additive vs. subtractive) is ambiguous for a multi-round chat, the calling agent asks before invoking Codex.

## [ndx-steal-context-agy](skills/ndx-steal-context-agy)

Read a local Antigravity CLI conversation from any harness with shell access and Python 3. Run `python3 skills/ndx-steal-context-agy/scripts/history.py list` and then replace `list` with `read ID`.

## [ndx-general-qa](skills/ndx-general-qa)

**Why use it.** Runs a heuristic whole-project quality audit on repositories that are not normalized to `ndx-dev-template` (such as public open-source repos, standalone libraries, or legacy codebases). Reconstructs mission, supported contracts, and trajectory from `README.md`, `docs/`, code, `git log`, hosted CI, and `.progress/` entries, then runs independent verification and adverse probes.

**When.** Before a release, milestone cut, or handoff when you want whole-project QA without requiring `full-auto-exit.md`, `ROADMAP.state.json`, or normalized workslice issues.

**What you get.** `docs/qa-report.md` (with evidence-graded findings, reproducers, and a verdict) plus a `.progress/general/G######.qa-audit.md` log when `.progress/` already exists. Stops before editing source code, issues, or roadmaps.

---

## [ndx-gauntlet](skills/ndx-gauntlet)

**Why use it.** Gauntlet reviews completed work through five complementary lenses and merges overlapping findings into one leftover plan. It uses agent delegation when available.

**When.** After implementation, when you want to know how work fell short of a plan or stated requirements. Say `gauntlet`, `review the last plan`, or `harden after implementation`.

**What you get.** `.gauntlet/outbox/superplan.md` (actionable leftovers) and a `ship` / `revise` verdict. Up to three after-passes if you implement the leftovers and run it again.

### Lenses

The review uses these lenses. When delegation is available, separate agents can run them concurrently.

| Lens | Goal |
|------|------|
| **security** | Find trust-boundary mistakes the implementation left open: missing or broken authorization, injection, leaked secrets, sandbox escapes, confused deputies. |
| **correctness** | Catch silent wrongness versus the plan or spec: off-by-ones, inverted conditions, lost updates, wrong defaults, gaps the code never implemented. |
| **failure** | Ask what happens when something goes wrong: partial writes, crash/recovery, missing rollback, timeout holes, poison state, cleanup that never runs. |
| **concurrency** | Surface races and ordering bugs: shared mutable state, TOCTOU, lock inversion, stale caches across tasks. |
| **tests** | Check that coverage can actually fail: untested paths, assertions that cannot fail, missing adversarial cases, tests that only exercise the mock. |

The judge merges the same location+bug from multiple lenses into one leftover task tagged with every lens that reported it.

---

## [ndx-ui-clickthrough](skills/ndx-ui-clickthrough)

**Why use it.** Gauntlet reads the diff. It does not click the screen. If the plan shipped pages, buttons, forms, or nav, you still need to know whether those controls work live — and whether accessibility, empty/error states, and the UI contract match what the plan promised. Clickthrough walks the confirmed origin with Playwright (or browser-use), reviews the UI with five quality lenses, and records click-ops evidence from the live session.

**When.** After an implemented plan that touched user-visible UI. Say `clickthrough`, `visual check the plan`, or `UI walk the last plan`. It asks before inventing a tour the plan never touched, and it will not walk a host you did not confirm.

**What you get.** `.clickthrough/outbox/superplan.md` plus a UI-contract draft (`ui-contract.md`). It will not overwrite a product contract under `docs/`. Prefer Playwright when the surface touches tokens or PII; it will not fall back to browser-use in that case.

Tool setup details are in the skill's [reference.md](skills/ndx-ui-clickthrough/reference.md).

### Lenses

| Lens | Goal |
|------|------|
| **a11y** | Make sure people can actually use the controls: accessible names, roles, keyboard paths, focus order, contrast, unlabeled buttons, missing live regions. |
| **states** | Check loading, empty, error, disabled, and offline against what the plan shipped — including dishonest status copy that pretends success. |
| **contract** | Diff routes, labels, and information architecture against the product UI contract, or against the pre-walk stub if none existed. Flag invented screens. |
| **visual** | Catch layout, overflow, stacking, and responsive breakpoints on surfaces the plan actually touched. |
| **security** | Look at the UI surface: client-side authorization theatre, XSS, secrets in the DOM, CSRF-ish clicks, open redirects. |
| **clickops** | Walk the live app (Playwright or browser-use) and record failed or blocked steps the plan called done. Written by the parent agent from the walk, not by a separate critic task. |

Five code-review lenses run alongside the live walk when concurrency is available. The judge merges overlapping findings the same way gauntlet does.

---

## Drupal skills (`dp-*`)

Drupal 11-oriented skills for custom modules and admin UX. Prefixes:

| Prefix | Use when |
|--------|----------|
| `dp-` | Foundations that apply regardless of admin theme |
| `dp-gin-` | Admin UX when **Gin + core Navigation** are enabled |
| `dp-adm-` | Classic admin Toolbar / `system.admin_*` menu tree |

**Chain.** Scaffold with `dp-module-basics` → routes/forms with `dp-routing-forms` → entities with `dp-content-entity` / config with `dp-config-sync`. If the site uses Gin Navigation and you need a sidebar entry, also read `dp-gin-admin-ui` (and usually dual-write via `dp-adm-menu`).

| Skill | Role |
|-------|------|
| [dp-module-basics](.cursor/skills/dp-module-basics) | Custom module skeleton, enable, cache rebuild |
| [dp-routing-forms](.cursor/skills/dp-routing-forms) | Routing, Form API, permissions |
| [dp-config-sync](.cursor/skills/dp-config-sync) | Config sync vs state vs settings overrides |
| [dp-content-entity](.cursor/skills/dp-content-entity) | Custom content entities (D11 attributes) |
| [dp-gin-admin-ui](.cursor/skills/dp-gin-admin-ui) | Gin + Navigation sidebar, libraries, admin CSS |
| [dp-adm-menu](.cursor/skills/dp-adm-menu) | Classic admin menu parents / Toolbar |

**Deferred (not written yet):** `dp-gin-top-bar`, `dp-mail-transport`, `dp-hooks-events`, `dp-migrate`, `dp-tests-kernel`.

