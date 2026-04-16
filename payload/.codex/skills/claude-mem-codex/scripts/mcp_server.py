#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import traceback
from typing import Any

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

SERVER_NAME = "claude-mem-codex"
SERVER_VERSION = "0.1.0"


TOOLS: dict[str, dict[str, Any]] = {
    "mem_search": {
        "description": "Search saved long-term Codex memories by keyword, project, and kind.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "project": {"type": "string", "description": "Optional project filter"},
                "workspace": {"type": "string", "description": "Current workspace path for auto project detection"},
                "kind": {"type": "string", "description": "Optional kind filter"},
                "limit": {"type": "integer", "description": "Maximum results, default 8"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "handler": lambda args: search_memories(
            query=args.get("query"),
            project=args.get("project"),
            workspace=args.get("workspace"),
            kind=args.get("kind"),
            limit=args.get("limit", 8),
        ),
    },
    "mem_recent": {
        "description": "List the newest saved Codex memories, optionally scoped to one project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string", "description": "Optional project filter"},
                "workspace": {"type": "string", "description": "Current workspace path for auto project detection"},
                "limit": {"type": "integer", "description": "Maximum results, default 8"},
            },
            "additionalProperties": False,
        },
        "handler": lambda args: recent_memories(
            project=args.get("project"),
            workspace=args.get("workspace"),
            limit=args.get("limit", 8),
        ),
    },
    "mem_get": {
        "description": "Fetch full saved memory records for specific ids.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Memory ids to fetch",
                }
            },
            "required": ["ids"],
            "additionalProperties": False,
        },
        "handler": lambda args: get_memories(ids=args.get("ids", [])),
    },
    "mem_projects": {
        "description": "List known memory projects and entry counts.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "handler": lambda args: list_projects(),
    },
    "mem_project_detect": {
        "description": "Resolve the canonical project name from an optional explicit project or workspace path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string", "description": "Optional explicit project name"},
                "workspace": {"type": "string", "description": "Current workspace path"},
            },
            "additionalProperties": False,
        },
        "handler": lambda args: resolve_project(project=args.get("project"), workspace=args.get("workspace")),
    },
    "mem_alias_add": {
        "description": "Add a canonical project alias or workspace mapping for project auto-detection.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "canonical": {"type": "string", "description": "Canonical project name"},
                "alias": {"type": "string", "description": "Alias name to normalize"},
                "workspace": {"type": "string", "description": "Workspace path to pin to the canonical project"},
            },
            "required": ["canonical"],
            "additionalProperties": False,
        },
        "handler": lambda args: add_project_alias(
            canonical=args.get("canonical"),
            alias=args.get("alias"),
            workspace=args.get("workspace"),
        ),
    },
    "mem_alias_list": {
        "description": "List configured project aliases and workspace mappings.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "handler": lambda args: list_project_aliases(),
    },
    "mem_remember": {
        "description": "Store a durable memory note for future Codex sessions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string", "description": "Optional project or codebase name override"},
                "workspace": {"type": "string", "description": "Current workspace path for auto project detection"},
                "kind": {"type": "string", "description": "note, decision, bugfix, deployment, research, ops, ..."},
                "title": {"type": "string", "description": "Short factual memory title"},
                "summary": {"type": "string", "description": "Compact durable summary"},
                "details": {"type": "string", "description": "Optional expanded detail"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional tags",
                },
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional related file paths",
                },
            },
            "required": ["title", "summary"],
            "additionalProperties": False,
        },
        "handler": lambda args: remember_memory(
            project=args.get("project"),
            workspace=args.get("workspace"),
            kind=args.get("kind", "note"),
            title=args.get("title"),
            summary=args.get("summary"),
            details=args.get("details", ""),
            tags=args.get("tags", []),
            files=args.get("files", []),
        ),
    },
}


def _send(message: dict[str, Any]) -> None:
    payload = json.dumps(message, ensure_ascii=False).encode("utf-8")
    header = f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii")
    sys.stdout.buffer.write(header)
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def _read() -> dict[str, Any] | None:
    headers: dict[str, str] = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        key, value = line.decode("ascii").split(":", 1)
        headers[key.lower().strip()] = value.strip()

    length = int(headers.get("content-length", "0"))
    if length <= 0:
        return None
    body = sys.stdin.buffer.read(length)
    return json.loads(body.decode("utf-8"))


def _text_result(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, ensure_ascii=False, indent=2),
            }
        ]
    }


def _handle(request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        requested_version = request.get("params", {}).get("protocolVersion", "2025-03-26")
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": requested_version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": [
                    {
                        "name": name,
                        "description": definition["description"],
                        "inputSchema": definition["inputSchema"],
                    }
                    for name, definition in TOOLS.items()
                ]
            },
        }

    if method == "tools/call":
        params = request.get("params", {})
        tool_name = params.get("name")
        args = params.get("arguments", {}) or {}
        definition = TOOLS.get(tool_name)
        if definition is None:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
            }

        try:
            payload = definition["handler"](args)
            return {"jsonrpc": "2.0", "id": request_id, "result": _text_result(payload)}
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "error": str(exc),
                                    "traceback": traceback.format_exc(),
                                },
                                ensure_ascii=False,
                                indent=2,
                            ),
                        }
                    ],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32601, "message": f"Unsupported method: {method}"},
    }


def main() -> None:
    while True:
        message = _read()
        if message is None:
            break
        response = _handle(message)
        if response is not None:
            _send(response)


if __name__ == "__main__":
    main()
