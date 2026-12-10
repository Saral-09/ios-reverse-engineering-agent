"""Async, read-only client for the local GhidrAssistMCP server."""

from __future__ import annotations

import os
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any, AsyncIterator

from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client


READ_ONLY_TOOL_ALLOWLIST = {
    "get_program_info", "list_open_programs", "list_project_files",
    "list_functions", "search_functions", "get_function_info",
    "get_pseudocode", "get_pseudocode_batch", "get_disassembly",
    "get_pcode", "get_control_flow_graph", "list_imports", "list_exports",
    "list_strings", "list_memory_blocks", "list_entry_points",
    "get_xrefs_to", "get_xrefs_from", "get_callers", "get_callees",
    "get_call_graph", "list_function_variables", "list_data_types",
    "get_data_type", "get_hexdump", "list_classes", "get_class_info",
    "get_function_prototype", "get_function_hash", "get_function_byte_pattern",
}


class GhidraMCPError(RuntimeError):
    """A Ghidra MCP transport or tool error."""


def _describe_exception(exc: BaseException) -> str:
    if isinstance(exc, BaseExceptionGroup):
        nested = "; ".join(_describe_exception(item) for item in exc.exceptions)
        return f"{type(exc).__name__}: {nested}"
    detail = str(exc).strip() or repr(exc)
    return f"{type(exc).__name__}: {detail}"


def _field(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _is_read_only(tool: Any) -> bool:
    annotations = _field(tool, "annotations")
    read_only_hint = _field(annotations, "read_only_hint", _field(annotations, "readOnlyHint"))
    if read_only_hint is False:
        return False
    return _field(tool, "name", "") in READ_ONLY_TOOL_ALLOWLIST


def _tool_schema(tool: Any) -> dict[str, Any]:
    schema = _field(tool, "inputSchema") or _field(tool, "input_schema") or {
        "type": "object", "properties": {},
    }
    return {
        "name": _field(tool, "name"),
        "description": _field(tool, "description") or "Read-only Ghidra analysis operation.",
        "input_schema": schema,
    }


def render_tool_result(result: Any) -> str:
    if _field(result, "is_error", _field(result, "isError", False)):
        is_error = True
    else:
        is_error = False

    structured = _field(result, "structured_content") or _field(result, "structuredContent")
    parts: list[str] = []
    for block in (_field(result, "content", []) or []):
        if _field(block, "type") == "text":
            parts.append(str(_field(block, "text", "")))
    if structured is not None:
        import json
        rendered = json.dumps(structured, ensure_ascii=False, indent=2, default=str)
        if rendered not in parts:
            parts.append(rendered)
    if not parts:
        parts.append(str(result))
    output = "\n\n".join(part for part in parts if part).strip()
    if is_error:
        raise GhidraMCPError(output or "Ghidra MCP returned an error.")
    return output


class GhidraMCPClient:
    def __init__(self, url: str | None = None) -> None:
        self.url = (url or os.getenv("GHIDRA_MCP_URL", "http://127.0.0.1:8080/sse")).strip()

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[ClientSession]:
        """Open a session. Do not relabel exceptions raised by code using the session."""
        if self.url.rstrip("/").endswith("/sse"):
            transport = sse_client(self.url, timeout=15.0, sse_read_timeout=300.0)
        else:
            transport = streamable_http_client(self.url)

        stack = AsyncExitStack()
        try:
            try:
                read_stream, write_stream = await stack.enter_async_context(transport)
                session = ClientSession(read_stream, write_stream)
                await stack.enter_async_context(session)
                await session.initialize()
            except Exception as exc:
                detail = _describe_exception(exc)
                raise GhidraMCPError(
                    f"Could not establish GhidrAssistMCP session at {self.url}: {detail}. "
                    "Check that Ghidra is open, the extension server is enabled, and the URL is correct."
                ) from exc

            # Deliberately outside the setup try/except: Foundry/model errors raised
            # while the agent uses this session must not be misreported as Ghidra errors.
            yield session
        finally:
            await stack.aclose()

    async def diagnostics(self) -> dict[str, Any]:
        async with self.connect() as session:
            tools_result = await session.list_tools()
            names = [tool.name for tool in tools_result.tools]
            open_programs = None
            if "list_open_programs" in names:
                try:
                    result = await session.call_tool("list_open_programs", arguments={})
                    open_programs = render_tool_result(result)
                except Exception as exc:
                    open_programs = f"Could not list programs: {type(exc).__name__}: {exc}"
            readonly = [tool.name for tool in tools_result.tools if _is_read_only(tool)]
            return {
                "tool_count": len(names),
                "read_only_tool_count": len(readonly),
                "read_only_tools": readonly,
                "open_programs": open_programs,
            }
