# Claude Mem Codex Usage

## Storage

- Database path: `~/.codex/memories/claude-mem-codex/memory.db`
- Alias config path: `~/.codex/memories/claude-mem-codex/project_aliases.json`
- Transport: local MCP over stdio
- Encoding: UTF-8 throughout

## Project Auto-Detection

If `project` is omitted, the system resolves the project automatically:

1. Look at the provided `workspace` path
2. If that path is inside a Git repo, use the repo root name
3. Otherwise use the workspace directory name
4. Normalize variants such as `alpha_engine`, `AlphaEngine`, and `alpha-engine`
5. Apply any explicit alias or workspace mapping from `project_aliases.json`

When using MCP tools, pass the active workspace path so detection can follow the current project instead of the MCP server's own install directory.

## Memory Shape

Each memory stores:

- `id`
- `created_at`
- `project`
- `workspace`
- `kind`
- `title`
- `summary`
- `details`
- `tags`
- `files`
- `source`

Suggested `kind` values:

- `note`
- `decision`
- `bugfix`
- `deployment`
- `research`
- `ops`

## CLI Examples

```powershell
python ~/.codex/skills/claude-mem-codex/scripts/cli.py projects
python ~/.codex/skills/claude-mem-codex/scripts/cli.py project-detect --workspace C:/work/alpha-engine
python ~/.codex/skills/claude-mem-codex/scripts/cli.py recent --project my-project --limit 5
python ~/.codex/skills/claude-mem-codex/scripts/cli.py search --query "factor model" --workspace C:/work/quant-research
python ~/.codex/skills/claude-mem-codex/scripts/cli.py get --ids 12 15
python ~/.codex/skills/claude-mem-codex/scripts/cli.py remember --workspace C:/work/quant-research --kind decision --title "Use parquet snapshots" --summary "Nightly factor cache now writes parquet snapshots for reproducible backtests."
python ~/.codex/skills/claude-mem-codex/scripts/cli.py alias-add --canonical alpha-engine --alias AlphaEngine
python ~/.codex/skills/claude-mem-codex/scripts/cli.py alias-add --canonical alpha-engine --workspace C:/work/old-alpha-dir
python ~/.codex/skills/claude-mem-codex/scripts/cli.py alias-list
```

## Troubleshooting

- If search returns nothing, verify the same `project` name is being reused.
- If search lands in the wrong project, run `project-detect` first, then add an alias or workspace mapping.
- If the MCP server fails to start, run `python scripts/self_check.py` first.
- If Codex does not see the server yet, restart Codex after config changes.
