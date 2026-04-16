#!/usr/bin/env python3
from __future__ import annotations

import shutil
from pathlib import Path

from memory_lib import (
    _alias_path,
    add_project_alias,
    delete_memories,
    get_memories,
    list_project_aliases,
    list_projects,
    remember_memory,
    resolve_project,
    search_memories,
)


def main() -> None:
    alias_path = _alias_path()
    backup_path = alias_path.with_suffix(".selfcheck.bak")
    if alias_path.exists():
        shutil.copyfile(alias_path, backup_path)

    workspace = str(Path.cwd())
    try:
        resolved = resolve_project(workspace=workspace)
        assert resolved["project"], "auto project detection should produce a project name"

        alias_result = add_project_alias(canonical="self-check-project", alias="SelfCheckProject")
        aliases = list_project_aliases()
        assert alias_result["canonical"] == "self-check-project", "alias should normalize canonical name"
        assert aliases["aliases"].get("self-check-project") == "self-check-project", "alias should be stored"

        entry = remember_memory(
            workspace=workspace,
            kind="note",
            title="Self-check memory",
            summary="Claude Mem Codex self-check entry.",
            details="Created by self_check.py",
            tags=["self-check"],
        )
        found = search_memories(query="self-check", workspace=workspace, limit=5)
        fetched = get_memories(ids=[entry["id"]])

        assert found["count"] >= 1, "search should find the inserted entry"
        assert fetched["count"] == 1, "get should return the inserted entry"
        assert list_projects()["count"] >= 1, "projects should be queryable"

        deleted = delete_memories(ids=[entry["id"]])
        assert deleted == 1, "self-check entry should be deleted"
        print("self-check-ok")
    finally:
        if backup_path.exists():
            shutil.move(str(backup_path), str(alias_path))
        elif alias_path.exists():
            alias_path.unlink()


if __name__ == "__main__":
    main()
