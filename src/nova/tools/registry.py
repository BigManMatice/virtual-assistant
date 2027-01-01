"""Sandboxed tool registry — tools NOVA agents may call.

All tools run in-process for Phase 1 but are auditable and least-privilege:
file operations are confined to NOVA_WORKSPACE_ROOT.
"""

from __future__ import annotations

import html
import logging
import os
import re
import urllib.parse
import urllib.request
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
            with open(path, encoding="utf-8") as fh:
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


class WebSearchTool(Tool):
    """Searches the web via DuckDuckGo (no API key, zero spend).

    Returns result titles and links so NOVA can answer questions about
    current events ("what's going on today") and other topics beyond
    her training cutoff.
    """

    name = "web_search"
    description = "Search the web for current information. Returns result titles and links."
    input_schema = {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    }

    def call(self, arguments: dict[str, Any]) -> ToolResult:
        try:
            query = arguments["query"]
            url = (
                "https://lite.duckduckgo.com/lite/?"
                + urllib.parse.urlencode({"q": query})
            )
            req = urllib.request.Request(  # noqa: S310
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
                html_text = resp.read().decode("utf-8", errors="replace")

            results = []
            # DuckDuckGo lite encodes result links as //duckduckgo.com/l/?uddg=<urlencoded>
            for m in re.finditer(
                r'<a[^>]+href="([^"]+)"[^>]*>([^<]+)</a>', html_text
            ):
                raw_link = html.unescape(m.group(1))
                title = html.unescape(m.group(2)).strip()
                # Skip nav/utility links
                if not title or title.lower() in {
                    "all", "images", "videos", "news", "shopping", "maps", "more",
                    "settings", "help", "about", "privacy", "terms",
                }:
                    continue
                # Decode DuckDuckGo redirect: //duckduckgo.com/l/?uddg=<url>
                if raw_link.startswith("//duckduckgo.com/l/?"):
                    qs = urllib.parse.urlparse("https:" + raw_link).query
                    params = urllib.parse.parse_qs(qs)
                    link = params.get("uddg", [raw_link])[0]
                else:
                    link = raw_link
                results.append((title, link))

            if not results:
                return ToolResult(ok=True, output="No web results found.")

            lines = []
            for i, (title, link) in enumerate(results[:5]):
                lines.append(f"- {title} ({link})")
            return ToolResult(ok=True, output="\n".join(lines))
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
register(WebSearchTool())
