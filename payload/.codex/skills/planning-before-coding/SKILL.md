---
name: planning-before-coding
description: Use when a coding task will require multiple edits, files, decisions, or verification steps, before changing code for a feature, bug fix, refactor, migration, test update, or integration change.
metadata:
  short-description: Short implementation plan before non-trivial coding
---

# Planning Before Coding

Apply this only for coding work, and only before code changes start.

<HARD-GATE>
- For non-trivial coding tasks, do not edit code until a short implementation plan has been stated.
- The plan must be grounded in the actual local codebase, not generic assumptions.
- Keep the plan short and executable; planning is a gate, not a document-writing exercise.
</HARD-GATE>

## Trigger boundary

Use this skill when the coding task is likely to involve one or more of these:
- more than one file
- more than one meaningful code edit
- design or tradeoff decisions
- new tests or verification steps
- migrations, config changes, or external integrations

Do not use it for:
- casual chat
- pure analysis with no coding
- trivial single-line edits where the path and verification are already obvious

## Planning output

State a short plan before editing. The plan should usually include:
1. what local files or modules you expect to inspect or touch
2. the implementation sequence
3. the validation you expect to run

Keep it compact:
- trivial-but-non-obvious coding: 2-3 steps
- medium coding task: 3-6 steps
- larger coding task: phased plan with checkpoints

## Planning rules

- Inspect the relevant local files first, then write the plan.
- Follow existing project structure and naming patterns.
- Prefer the smallest change set that can solve the task safely.
- Call out any risky assumption before editing.
- If the task depends on current upstream behavior, pair this with `latest-verified-coding`.

## After planning

Once the short plan is stated, move into implementation and verification.
