# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Structure

This repo is a collection of Claude API learning projects:

- **`mcp/`** — MCP Chat CLI: a full-featured terminal chat app connecting Claude to document tools via MCP servers. Has its own `CLAUDE.md`.
- **`claude_code_computer_use/`** — FastMCP server exposing document conversion tools (PDF/DOCX → markdown). Has its own `CLAUDE.md`.
- **`001_*.ipynb` – `006_*.ipynb`** — Jupyter notebooks exploring Claude API features: prompting, chunking, thinking mode, tool use, caching, images, vector DBs, code execution, web search, citations.

## Environment

Both subprojects use `uv` for dependency management and require Python ≥ 3.10. A root `.env` file holds `ANTHROPIC_API_KEY` used across notebooks and projects.

## Subproject Commands

### mcp/
```bash
cd mcp
uv run main.py                  # run the chat CLI
uv run mcp_server.py            # run MCP server standalone (stdio mode, no visible output)
python mcp_client.py            # test MCP client connection and list tools
```

### claude_code_computer_use/
```bash
cd claude_code_computer_use
uv run main.py                  # start the FastMCP server
uv run pytest                   # run all tests
uv run pytest tests/test_document.py::TestBinaryDocumentToMarkdown::test_binary_document_to_markdown_with_docx  # single test
```

## Key Architecture Notes

Both subprojects use **FastMCP** (`from mcp.server.fastmcp import FastMCP`) with the MCP SDK.

**MCP primitives:**
- `@mcp.tool()` — callable actions; Claude sees name, description, input schema but not what data exists
- `@mcp.resource()` — browsable data URIs (e.g., `docs://documents/{doc_id}`); self-documenting
- `@mcp.prompt()` — predefined prompt templates invoked via `/command` syntax in the CLI

**MCP client transport:** clients spawn server scripts as subprocesses using stdio transport (`StdioServerParameters`), managed via `AsyncExitStack` and `async with` context managers.

**Tool authoring conventions (both projects):**
- Use `pydantic.Field` for parameter descriptions
- Use Python 3.10+ built-in generics (`list[str]`, `dict[str, int]`) — not `from pydantic import List`
- Return types must be explicit

## Known Issues

- `mcp/mcp_server.py:52` — URI template missing `/` before `{doc_id}`: should be `docs://documents/{doc_id}`
- `mcp/core/tools.py:102` — exception block references undefined `tool_output` variable
- `claude_code_computer_use/tools/document.py:binary_document_to_markdown` — not yet registered in `main.py`
