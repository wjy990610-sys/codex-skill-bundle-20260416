#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable

APP_NAME = "claude-mem-codex"
DEFAULT_KIND = "note"
DEFAULT_PROJECT = "default"
MAX_LIMIT = 50
DEFAULT_LIMIT = 8


def _db_path() -> Path:
    override = os.environ.get("CLAUDE_MEM_CODEX_DB_PATH")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".codex" / "memories" / APP_NAME / "memory.db"


def _alias_path() -> Path:
    return _db_path().with_name("project_aliases.json")


def _utc_now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_kind(value: Any) -> str:
    kind = _normalize_text(value).lower().replace("_", "-")
    return kind or DEFAULT_KIND


def _normalize_list(values: Any) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        raw_items = re.split(r"[,\n]", values)
    elif isinstance(values, Iterable):
        raw_items = [str(item) for item in values]
    else:
        raw_items = [str(values)]

    seen: set[str] = set()
    normalized: list[str] = []
    for item in raw_items:
        cleaned = item.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized


def _normalize_workspace(value: Any) -> str:
    raw = _normalize_text(value)
    if not raw:
        return ""
    try:
        return str(Path(raw).expanduser().resolve())
    except OSError:
        return str(Path(raw).expanduser())


def _normalize_project_key(value: Any) -> str:
    raw = _normalize_text(value)
    if not raw:
        return ""

    last_segment = raw.replace("\\", "/").rstrip("/").split("/")[-1]
    camel_split = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", last_segment)
    collapsed = camel_split.replace("_", "-").replace(" ", "-")
    normalized = re.sub(r"[^A-Za-z0-9-]+", "-", collapsed)
    normalized = re.sub(r"-{2,}", "-", normalized).strip("-").lower()
    return normalized or DEFAULT_PROJECT


def _connect() -> sqlite3.Connection:
    db_path = _db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            project TEXT NOT NULL,
            workspace TEXT NOT NULL DEFAULT '',
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            tags_json TEXT NOT NULL DEFAULT '[]',
            files_json TEXT NOT NULL DEFAULT '[]',
            source TEXT NOT NULL DEFAULT 'codex'
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
        USING fts5(title, summary, details, tags, project);
        """
    )


def _default_alias_config() -> dict[str, dict[str, str]]:
    return {"aliases": {}, "workspace_roots": {}}


def _load_alias_config() -> dict[str, dict[str, str]]:
    path = _alias_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return _default_alias_config()

    data = json.loads(path.read_text(encoding="utf-8"))
    aliases = data.get("aliases") or {}
    workspace_roots = data.get("workspace_roots") or {}
    return {
        "aliases": {str(k): str(v) for k, v in aliases.items()},
        "workspace_roots": {str(k): str(v) for k, v in workspace_roots.items()},
    }


def _save_alias_config(config: dict[str, dict[str, str]]) -> None:
    path = _alias_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _find_git_root(workspace: str) -> str:
    if not workspace:
        return ""

    current = Path(workspace)
    if current.is_file():
        current = current.parent

    for candidate in [current, *current.parents]:
        git_marker = candidate / ".git"
        if git_marker.exists():
            return str(candidate.resolve())
    return ""


def _resolve_alias_candidate(raw_value: str, aliases: dict[str, str]) -> tuple[str, str | None]:
    raw = _normalize_text(raw_value)
    if not raw:
        return DEFAULT_PROJECT, None

    normalized = _normalize_project_key(raw)
    for key in [raw, raw.lower(), normalized]:
        if key in aliases:
            return aliases[key], key
    return normalized or DEFAULT_PROJECT, None


def resolve_project(*, project: Any = None, workspace: Any = None) -> dict[str, Any]:
    config = _load_alias_config()
    aliases = config["aliases"]
    workspace_roots = config["workspace_roots"]

    explicit_project = _normalize_text(project)
    workspace_path = _normalize_workspace(workspace) or _normalize_workspace(os.getcwd())

    if explicit_project:
        canonical, alias_hit = _resolve_alias_candidate(explicit_project, aliases)
        root_workspace = _find_git_root(workspace_path) or workspace_path
        return {
            "project": canonical,
            "workspace": workspace_path,
            "root_workspace": root_workspace,
            "raw_candidate": explicit_project,
            "normalized_candidate": _normalize_project_key(explicit_project),
            "source": "explicit-project",
            "alias_hit": alias_hit,
        }

    root_workspace = _find_git_root(workspace_path) or workspace_path
    if root_workspace in workspace_roots:
        canonical = workspace_roots[root_workspace]
        return {
            "project": canonical,
            "workspace": workspace_path,
            "root_workspace": root_workspace,
            "raw_candidate": Path(root_workspace).name if root_workspace else DEFAULT_PROJECT,
            "normalized_candidate": _normalize_project_key(Path(root_workspace).name if root_workspace else DEFAULT_PROJECT),
            "source": "workspace-alias",
            "alias_hit": root_workspace,
        }

    raw_candidate = Path(root_workspace).name if root_workspace else DEFAULT_PROJECT
    canonical, alias_hit = _resolve_alias_candidate(raw_candidate, aliases)
    return {
        "project": canonical,
        "workspace": workspace_path,
        "root_workspace": root_workspace,
        "raw_candidate": raw_candidate,
        "normalized_candidate": _normalize_project_key(raw_candidate),
        "source": "git-root" if _find_git_root(workspace_path) else "workspace-dir",
        "alias_hit": alias_hit,
    }


def add_project_alias(*, canonical: Any, alias: Any = None, workspace: Any = None) -> dict[str, Any]:
    canonical_key = _normalize_project_key(canonical)
    if not canonical_key:
        raise ValueError("canonical is required")

    alias_value = _normalize_text(alias)
    workspace_value = _normalize_workspace(workspace)
    if not alias_value and not workspace_value:
        raise ValueError("provide alias or workspace")

    config = _load_alias_config()
    if alias_value:
        config["aliases"][_normalize_project_key(alias_value)] = canonical_key

    if workspace_value:
        root_workspace = _find_git_root(workspace_value) or workspace_value
        config["workspace_roots"][root_workspace] = canonical_key

    _save_alias_config(config)
    return {
        "canonical": canonical_key,
        "alias": _normalize_project_key(alias_value) if alias_value else None,
        "workspace": (_find_git_root(workspace_value) or workspace_value) if workspace_value else None,
        "config": config,
    }


def list_project_aliases() -> dict[str, Any]:
    config = _load_alias_config()
    return {
        "aliases": dict(sorted(config["aliases"].items())),
        "workspace_roots": dict(sorted(config["workspace_roots"].items())),
    }


def _row_to_memory(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "project": row["project"],
        "workspace": row["workspace"],
        "kind": row["kind"],
        "title": row["title"],
        "summary": row["summary"],
        "details": row["details"],
        "tags": json.loads(row["tags_json"]),
        "files": json.loads(row["files_json"]),
        "source": row["source"],
    }


def remember_memory(
    *,
    title: Any,
    summary: Any,
    details: Any = "",
    project: Any = None,
    workspace: Any = None,
    kind: Any = DEFAULT_KIND,
    tags: Any = None,
    files: Any = None,
    source: Any = "codex",
) -> dict[str, Any]:
    title_text = _normalize_text(title)
    summary_text = _normalize_text(summary)
    if not title_text:
        raise ValueError("title is required")
    if not summary_text:
        raise ValueError("summary is required")

    resolution = resolve_project(project=project, workspace=workspace)
    details_text = _normalize_text(details)
    project_text = resolution["project"]
    workspace_text = resolution["root_workspace"] or resolution["workspace"]
    kind_text = _normalize_kind(kind)
    source_text = _normalize_text(source) or "codex"
    tags_list = _normalize_list(tags)
    files_list = _normalize_list(files)
    now = _utc_now()

    with _connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO memories (
                created_at, updated_at, project, workspace, kind, title, summary, details,
                tags_json, files_json, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                now,
                project_text,
                workspace_text,
                kind_text,
                title_text,
                summary_text,
                details_text,
                json.dumps(tags_list, ensure_ascii=False),
                json.dumps(files_list, ensure_ascii=False),
                source_text,
            ),
        )
        memory_id = int(cursor.lastrowid)
        conn.execute(
            """
            INSERT INTO memories_fts (rowid, title, summary, details, tags, project)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                memory_id,
                title_text,
                summary_text,
                details_text,
                " ".join(tags_list),
                project_text,
            ),
        )
        row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()

    payload = _row_to_memory(row)
    payload["project_resolution"] = resolution
    return payload


def _clamp_limit(limit: Any) -> int:
    try:
        parsed = int(limit)
    except (TypeError, ValueError):
        parsed = DEFAULT_LIMIT
    return max(1, min(parsed, MAX_LIMIT))


def _match_expression(query: str) -> str:
    tokens = re.findall(r"[\w-]+", query, flags=re.UNICODE)
    if not tokens:
        return ""
    return " AND ".join(f'"{token}"' for token in tokens)


def search_memories(
    *,
    query: Any,
    project: Any = None,
    workspace: Any = None,
    kind: Any = None,
    limit: Any = DEFAULT_LIMIT,
) -> dict[str, Any]:
    query_text = _normalize_text(query)
    if not query_text:
        raise ValueError("query is required")

    resolution = resolve_project(project=project, workspace=workspace)
    project_text = resolution["project"]
    kind_text = _normalize_text(kind)
    limited = _clamp_limit(limit)
    match = _match_expression(query_text)

    with _connect() as conn:
        if match:
            sql = """
                SELECT
                    m.*,
                    bm25(memories_fts) AS score
                FROM memories_fts
                JOIN memories AS m
                    ON m.id = memories_fts.rowid
                WHERE memories_fts MATCH ?
            """
            params: list[Any] = [match]
            if project_text:
                sql += " AND m.project = ?"
                params.append(project_text)
            if kind_text:
                sql += " AND m.kind = ?"
                params.append(kind_text)
            sql += " ORDER BY score, m.created_at DESC LIMIT ?"
            params.append(limited)
            rows = conn.execute(sql, params).fetchall()
        else:
            like = f"%{query_text.lower()}%"
            sql = """
                SELECT
                    m.*,
                    NULL AS score
                FROM memories AS m
                WHERE (
                    lower(m.title) LIKE ?
                    OR lower(m.summary) LIKE ?
                    OR lower(m.details) LIKE ?
                )
            """
            params = [like, like, like]
            if project_text:
                sql += " AND m.project = ?"
                params.append(project_text)
            if kind_text:
                sql += " AND m.kind = ?"
                params.append(kind_text)
            sql += " ORDER BY m.created_at DESC LIMIT ?"
            params.append(limited)
            rows = conn.execute(sql, params).fetchall()

    results = []
    for row in rows:
        item = _row_to_memory(row)
        item["score"] = None if row["score"] is None else round(float(row["score"]), 4)
        results.append(item)

    return {
        "query": query_text,
        "project": project_text or None,
        "kind": kind_text or None,
        "count": len(results),
        "project_resolution": resolution,
        "results": results,
    }


def recent_memories(*, project: Any = None, workspace: Any = None, limit: Any = DEFAULT_LIMIT) -> dict[str, Any]:
    resolution = resolve_project(project=project, workspace=workspace)
    project_text = resolution["project"]
    limited = _clamp_limit(limit)

    with _connect() as conn:
        if project_text:
            rows = conn.execute(
                "SELECT * FROM memories WHERE project = ? ORDER BY created_at DESC LIMIT ?",
                (project_text, limited),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM memories ORDER BY created_at DESC LIMIT ?",
                (limited,),
            ).fetchall()

    results = [_row_to_memory(row) for row in rows]
    return {
        "project": project_text or None,
        "count": len(results),
        "project_resolution": resolution,
        "results": results,
    }


def get_memories(*, ids: Iterable[Any]) -> dict[str, Any]:
    normalized_ids = []
    for item in ids:
        try:
            normalized_ids.append(int(item))
        except (TypeError, ValueError):
            continue
    if not normalized_ids:
        raise ValueError("ids must contain at least one integer")

    placeholders = ",".join("?" for _ in normalized_ids)
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM memories WHERE id IN ({placeholders}) ORDER BY created_at DESC",
            normalized_ids,
        ).fetchall()

    return {
        "ids": normalized_ids,
        "count": len(rows),
        "results": [_row_to_memory(row) for row in rows],
    }


def list_projects() -> dict[str, Any]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT project, COUNT(*) AS entry_count, MAX(created_at) AS last_used_at
            FROM memories
            GROUP BY project
            ORDER BY last_used_at DESC, project ASC
            """
        ).fetchall()

    return {
        "count": len(rows),
        "projects": [
            {
                "project": row["project"],
                "entry_count": row["entry_count"],
                "last_used_at": row["last_used_at"],
            }
            for row in rows
        ],
        "aliases": list_project_aliases(),
    }


def delete_memories(*, ids: Iterable[int]) -> int:
    normalized_ids = [int(item) for item in ids]
    if not normalized_ids:
        return 0

    placeholders = ",".join("?" for _ in normalized_ids)
    with _connect() as conn:
        conn.execute(f"DELETE FROM memories_fts WHERE rowid IN ({placeholders})", normalized_ids)
        cursor = conn.execute(f"DELETE FROM memories WHERE id IN ({placeholders})", normalized_ids)
        return int(cursor.rowcount)
