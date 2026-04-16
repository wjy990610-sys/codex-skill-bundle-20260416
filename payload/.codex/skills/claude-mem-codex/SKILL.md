---
name: claude-mem-codex
description: Persist and retrieve durable project memory for Codex across sessions. Use when the user asks what happened in earlier sessions, how a bug was fixed before, why a decision was made, which deployment or research result is already known, or explicitly asks Codex to remember something for later. Trigger on requests like "how did we do this last time", "remember this", "did we already fix this", or any task where long-lived project context should be saved or recalled.
---

# Claude Mem Codex

Local durable memory for Codex. It stores compact notes in a local SQLite database and exposes MCP tools for save/search/get flows without depending on the upstream Claude plugin stack.

## Workflow

1. Search before assuming.
   Use `mem_search`, `mem_recent`, or `mem_projects` to locate relevant prior context.
2. Fetch only what you need.
   Use `mem_get` for the specific ids that matter.
3. Persist durable context.
   Use `mem_remember` when the user explicitly asks to remember something, or when an important fix, decision, deployment, or research result should survive future sessions.
4. Pass the current workspace.
   When the user does not explicitly provide `project`, pass the current workspace path in the `workspace` argument so project auto-detection can use the active repo or folder.

## Tool Guide

- `mem_search`
  Search stored memories by keyword, project, and kind.
- `mem_recent`
  List the newest memories for a project.
- `mem_get`
  Fetch full records for specific ids.
- `mem_projects`
  Show known projects and entry counts.
- `mem_project_detect`
  Show how the current workspace resolves to a canonical project.
- `mem_alias_add`
  Add a manual alias or workspace mapping when auto-detection needs help.
- `mem_alias_list`
  List configured aliases and workspace mappings.
- `mem_remember`
  Store a durable note for future sessions.

## What To Store

Store information that will still matter later:

- bug fixes and root causes
- deployment outcomes and rollback notes
- strategy or research conclusions
- data source quirks and operational gotchas
- team decisions and why they were made

Do not store:

- raw secrets, tokens, passwords, or private keys
- noisy transient logs
- trivial one-off chatter with no future value

## Writing Good Memories

- Keep `title` short and factual.
- Keep `summary` to the essential result.
- Put extra detail in `details`, not in the title.
- Reuse the same `project` name consistently for the same codebase or workflow.
- If the same project has multiple names, add a canonical alias with `mem_alias_add`.
- Add `tags` and `files` when they improve recall.

## Manual Fallback

If MCP tools are unavailable, use the bundled CLI:

```powershell
python ~/.codex/skills/claude-mem-codex/scripts/cli.py search --query "authentication"
python ~/.codex/skills/claude-mem-codex/scripts/cli.py remember --project my-project --kind bugfix --title "Fixed auth expiry" --summary "Refresh token middleware now renews expired sessions."
```

## References

Read `references/usage.md` for schema notes, CLI examples, and troubleshooting.
