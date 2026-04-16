---
name: latest-verified-coding
description: Use when writing or modifying code for features, bug fixes, refactors, tests, migrations, or integration changes, especially when the change depends on external libraries, frameworks, CLIs, APIs, repositories, or docs that may have changed recently.
metadata:
  short-description: Coding workflow with fresh-source checks
---

# Latest-Verified Coding

Apply this only after the task has crossed into real coding work: creating files, editing code, updating config, writing tests, or changing behavior.

<HARD-GATE>
- Do not edit code before inspecting the relevant local files, config, and tests.
- Do not rely on memory for external tools or APIs when the coding task depends on current upstream behavior.
- Do not finish coding work without at least one verification attempt, or a clear note explaining why verification could not run.
</HARD-GATE>

## Trigger boundary

Use this skill only when the task requires actual code changes:
- implementing features
- fixing bugs
- refactoring existing code
- adding or updating tests
- changing build scripts, config, migrations, or integrations

Do not use it for:
- casual chat
- translation or rewriting
- pure brainstorming with no code changes yet
- summaries of user-provided text

## Workflow

1. Inspect local context first: touched files, config, tests, and nearby patterns.
2. For non-trivial work, use `planning-before-coding` to state a short execution plan before making edits.
3. If the change depends on external libraries, frameworks, CLIs, APIs, public repos, or docs that may be stale, fetch current primary sources before editing.
4. Make the smallest reversible change that fits the project's existing style.
5. Validate with the narrowest meaningful check: targeted tests, lint, build, repro step, or manual verification.
6. Report only outcome, verification, and any remaining risk or next step.

## Freshness signals

Check current primary sources when the coding task touches:
- versions, release behavior, flags, config keys, or CLI syntax
- SDK or API names, parameters, or model options
- public repository code or documentation URLs
- fast-changing tools or platform behavior

Prefer official docs, upstream repositories, release notes, and source code.

## Guardrails

- Preserve user edits and local data.
- Prefer additive changes over rewrites.
- Ask before destructive actions, history rewrites, pushes, or deploys.
