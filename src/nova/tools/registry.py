"""Sandboxed tool registry — tools NOVA agents may call.

All tools run in-process for Phase 1 but are auditable and least-privilege:
file operations are confined to NOVA_WORKSPACE_ROOT.
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from nova.config import settings

logger = logging.getLogger("nova.tools")


@dataclass
class ToolResult:
    ok: bool
    output: Any = None
    error: str | None = None


class Tool(ABC):
    """A single callable tool with a name, description, and input schema."""

    name: str
    description: str
    input_schema: dict[str, Any]

    @abstractmethod
    def call(self, arguments: dict[str, Any]) -> ToolResult:
        ...


class EchoTool(Tool):
    """Echoes back its input — useful for smoke tests."""

    name = "echo"
    description = "Echoes the given message back."
    input_schema = {
        "type": "object",
        "properties": {"message": {"type": "string"}},
        "required": ["message"],
    }

    def call(self, arguments: dict[str, Any]) -> ToolResult:
        return ToolResult(ok=True, output=arguments.get("message", ""))


class ReadFileTool(Tool):
    """Reads a file inside NOVA_WORKSPACE_ROOT (sandboxed)."""

    name = "read_file"
    description = "Read a text file within the workspace root."
    input_schema = {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    }

    def _resolve(self, path: str) -> str:
        root = os.path.abspath(settings.nova_workspace_root)
        target = os.path.abspath(os.path.join(root, path))
        if not target.startswith(root + os.sep) and target != root:
            raise ValueError(f"Path escapes workspace root: {path}")
        return target

    def call(self, arguments: dict[str, Any]) -> ToolResult:
        try:
            path = self._resolve(arguments["path"])
            with open(path, "r", encoding="utf-8") as fh:
                return ToolResult(ok=True, output=fh.read())
        except FileNotFoundError:
            return ToolResult(ok=False, error="file not found")
        except Exception as exc:  # noqa: BLE001
            return ToolResult(ok=False, error=str(exc))


class WriteFileTool(Tool):
    """Writes a file inside NOVA_WORKSPACE_ROOT (sandboxed)."""

    name = "write_file"
    description = "Write a text file within the workspace root."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
        },
        "required": ["path", "content"],
    }

    def _resolve(self, path: str) -> str:
        root = os.path.abspath(settings.nova_workspace_root)
        target = os.path.abspath(os.path.join(root, path))
        if not target.startswith(root + os.sep) and target != root:
            raise ValueError(f"Path escapes workspace root: {path}")
        return target

    def call(self, arguments: dict[str, Any]) -> ToolResult:
        try:
            path = self._resolve(arguments["path"])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(arguments["content"])
            return ToolResult(ok=True, output=f"wrote {len(arguments['content'])} bytes")
        except Exception as exc:  # noqa: BLE001
            return ToolResult(ok=False, error=str(exc))


# Global registry
_REGISTRY: dict[str, Tool] = {}


def register(tool: Tool) -> None:
    _REGISTRY[tool.name] = tool
    logger.info("Registered tool: %s", tool.name)


def get(name: str) -> Tool | None:
    return _REGISTRY.get(name)


def list_tools() -> list[str]:
    return sorted(_REGISTRY)


# Register built-in tools
register(EchoTool())
register(ReadFileTool())
register(WriteFileTool())
