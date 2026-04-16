#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys

from memory_lib import (
    add_project_alias,
    get_memories,
    list_project_aliases,
    list_projects,
    recent_memories,
    remember_memory,
    resolve_project,
    search_memories,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def _print(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Claude Mem Codex CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    remember = subparsers.add_parser("remember", help="Store a durable memory")
    remember.add_argument("--project")
    remember.add_argument("--workspace", default="")
    remember.add_argument("--kind", default="note")
    remember.add_argument("--title", required=True)
    remember.add_argument("--summary", required=True)
    remember.add_argument("--details", default="")
    remember.add_argument("--tags", nargs="*", default=[])
    remember.add_argument("--files", nargs="*", default=[])

    search = subparsers.add_parser("search", help="Search memory")
    search.add_argument("--query", required=True)
    search.add_argument("--project")
    search.add_argument("--workspace", default="")
    search.add_argument("--kind")
    search.add_argument("--limit", type=int, default=8)

    recent = subparsers.add_parser("recent", help="List recent memories")
    recent.add_argument("--project")
    recent.add_argument("--workspace", default="")
    recent.add_argument("--limit", type=int, default=8)

    get_cmd = subparsers.add_parser("get", help="Fetch memories by id")
    get_cmd.add_argument("--ids", nargs="+", required=True, type=int)

    subparsers.add_parser("projects", help="List known projects")
    alias_add = subparsers.add_parser("alias-add", help="Add a project alias or workspace mapping")
    alias_add.add_argument("--canonical", required=True)
    alias_add.add_argument("--alias")
    alias_add.add_argument("--workspace")

    subparsers.add_parser("alias-list", help="List project aliases")

    project_detect = subparsers.add_parser("project-detect", help="Resolve the current project")
    project_detect.add_argument("--project")
    project_detect.add_argument("--workspace", default="")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "remember":
        _print(
            remember_memory(
                project=args.project,
                workspace=args.workspace,
                kind=args.kind,
                title=args.title,
                summary=args.summary,
                details=args.details,
                tags=args.tags,
                files=args.files,
            )
        )
    elif args.command == "search":
        _print(
            search_memories(
                query=args.query,
                project=args.project,
                workspace=args.workspace,
                kind=args.kind,
                limit=args.limit,
            )
        )
    elif args.command == "recent":
        _print(recent_memories(project=args.project, workspace=args.workspace, limit=args.limit))
    elif args.command == "get":
        _print(get_memories(ids=args.ids))
    elif args.command == "projects":
        _print(list_projects())
    elif args.command == "alias-add":
        _print(add_project_alias(canonical=args.canonical, alias=args.alias, workspace=args.workspace))
    elif args.command == "alias-list":
        _print(list_project_aliases())
    elif args.command == "project-detect":
        _print(resolve_project(project=args.project, workspace=args.workspace))


if __name__ == "__main__":
    main()
