# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MCP Chat is a CLI application that demonstrates the Model Control Protocol (MCP) architecture. It connects Claude AI to custom tools, resources, and prompts via MCP servers running as subprocesses, enabling Claude to interact with documents and execute commands.

## Running the Application

```bash
# Recommended: using uv
uv run main.py

# Alternative: direct Python
python main.py

# Optional: specify additional MCP server scripts as arguments
uv run main.py custom_server.py
```

**Important**: The command is `uv run main.py`, NOT `mcp uv run main.py`.

## Environment Setup

Create a `.env` file with:
```
ANTHROPIC_API_KEY="your-key-here"
CLAUDE_MODEL="claude-sonnet-4-5-20250929"  # or your preferred model
USE_UV="1"  # optional: uses uv to run mcp_server.py if set
```

## Architecture

### Three-Layer Flow

1. **CLI Layer** (`core/cli.py`, `core/cli_chat.py`)
   - Handles user input/output via prompt-toolkit
   - Processes @ mentions for document references (e.g., `@report.pdf`)
   - Processes / commands for prompts (e.g., `/summarize deposition.md`)

2. **Orchestration Layer** (`main.py`, `core/chat.py`, `core/tools.py`)
   - Coordinates between Claude API and MCP clients
   - Manages message flow and tool execution
   - `ToolManager.get_all_tools()` collects tools from all MCP clients
   - `ToolManager.execute_tool_requests()` routes tool calls to appropriate clients

3. **MCP Layer** (`mcp_client.py`, `mcp_server.py`)
   - `MCPClient`: Wrapper around MCP SDK's ClientSession
   - Spawns `mcp_server.py` as subprocess with stdio transport
   - FastMCP server defines tools, resources, and prompts via decorators

### Key Flow Pattern

User input → CLI processes @ and / syntax → Chat sends to Claude API with tool schemas → Claude returns tool_use blocks → ToolManager routes calls to MCP clients → MCP client sends via stdio to server subprocess → Server executes Python function → Result flows back to Claude → Claude generates final response

### MCP Concepts

**Tools** (`@mcp.tool()`): Actions Claude can invoke (e.g., `read_doc_contents`, `edit_document`)
- Claude sees: name, description, input schema
- Claude does NOT automatically know what data exists (e.g., which doc_ids are available)

**Resources** (`@mcp.resource()`): Data endpoints Claude can read
- URIs like `docs://documents` return list of available docs
- URIs like `docs://documents/{doc_id}` return specific document content
- Resources provide discoverability - Claude can browse what data exists

**Prompts** (`@mcp.prompt()`): Predefined prompt templates
- Invoked via `/command` syntax in CLI
- Return message arrays that get appended to conversation

See `FLOW_EXPLANATION.md` for detailed comparison of tools vs resources.

## File Structure

- `main.py`: Entry point, creates Claude service and MCP clients
- `mcp_client.py`: MCP client wrapper with async context manager
- `mcp_server.py`: FastMCP server with tool/resource/prompt definitions
- `core/cli.py`: Terminal UI using prompt-toolkit
- `core/cli_chat.py`: CLI-specific chat logic (@ mentions, / commands)
- `core/chat.py`: Base chat class handling Claude API interactions
- `core/claude.py`: Anthropic API wrapper
- `core/tools.py`: Tool aggregation and execution across MCP clients

## Common Development Tasks

### Testing MCP Server Independently

```bash
uv run mcp_server.py
# Or for debugging:
python mcp_server.py
```

The server runs FastMCP in stdio mode, so you won't see output unless connected by a client.

### Testing MCP Client Connection

```bash
python mcp_client.py
```

This runs the test `main()` function that connects to `mcp_server.py` and lists tools.

### Adding Documents to MCP Server

Edit the `docs` dictionary in `mcp_server.py`:

```python
docs = {
    "your_doc.md": "Content here...",
}
```

## Important Implementation Notes

### Import Paths for FastMCP

- Correct: `from mcp.server.fastmcp import FastMCP`
- Correct: `from mcp.server.fastmcp.prompts import base`
- The prompts base module provides `UserMessage`, `AssistantMessage` for prompt returns

### Pydantic v2 Type Hints

Use Python 3.10+ built-in generics, not Pydantic imports:
- ✅ `list[str]`, `dict[str, int]`
- ❌ `from pydantic import List` (not available in Pydantic v2)

### MCP Client Lifecycle

MCPClient uses AsyncExitStack and implements `__aenter__`/`__aexit__`:
1. `connect()` spawns subprocess and initializes session
2. Use as async context manager: `async with MCPClient(...) as client:`
3. `cleanup()` closes session and subprocess

### Multiple MCP Servers

`main.py` supports multiple MCP servers via command-line arguments. Each gets a unique client ID and is added to the `clients` dict. ToolManager automatically aggregates tools from all clients.

## Known Issues

- No linting or type checking configured
- Line 52 in `mcp_server.py`: URI template should have `/` before `{doc_id}` (currently `docs://documents{doc_id}`)
- Error handling in `core/tools.py:102` references undefined `tool_output` variable in exception block
