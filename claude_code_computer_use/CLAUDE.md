# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Setup
uv venv && source .venv/bin/activate
uv pip install -e .

# Run MCP server
uv run main.py

# Run all tests
uv run pytest

# Run a single test
uv run pytest tests/test_document.py::TestBinaryDocumentToMarkdown::test_binary_document_to_markdown_with_docx
```

## Architecture

This is a **FastMCP server** (`FastMCP("docs")`) that exposes Python functions as MCP tools for AI assistant integration.

**Entry point:** `main.py` — creates a `FastMCP` instance, registers tools via `mcp.tool()(fn)`, and runs the server.

**Tool modules** (`tools/`): Plain Python functions that implement tool logic. Currently:
- `tools/math.py` — `add`: arithmetic tool, registered in `main.py`
- `tools/document.py` — `binary_document_to_markdown`: converts binary PDF/DOCX bytes to markdown via `markitdown`. **Not yet registered in `main.py`.**

To register a tool: import the function in `main.py` and call `mcp.tool()(fn)`.

**Tool authoring conventions:**
- Use `pydantic.Field` for parameter descriptions
- Docstrings must include: one-line summary, detailed explanation, when to use/not use, and examples
- Return types must be explicit

**`binary_document_to_markdown` notes:** accepts raw `bytes` and a `file_type` string that is the file extension without a dot (e.g., `"pdf"`, `"docx"`). It uses `markitdown.StreamInfo(extension=file_type)` internally.

**Tests** (`tests/`): pytest-based. Fixtures (sample PDF/DOCX files) live in `tests/fixtures/`.
