import asyncio
import sys
import os
from dotenv import load_dotenv
from contextlib import AsyncExitStack

from mcp_client import MCPClient
from core.claude import Claude

from core.cli_chat import CliChat
from core.cli import CliApp

load_dotenv()

# Anthropic Config
claude_model = os.getenv("CLAUDE_MODEL", "")
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")


assert claude_model, "Error: CLAUDE_MODEL cannot be empty. Update .env"
assert anthropic_api_key, (
    "Error: ANTHROPIC_API_KEY cannot be empty. Update .env"
)


async def main():
    claude_service = Claude(model=claude_model)

    server_scripts = sys.argv[1:]
    clients = {}

    command, args = (
        ("uv", ["run", "mcp_server.py"])
        if os.getenv("USE_UV", "0") == "1"
        else ("python", ["mcp_server.py"])
    )

    async with AsyncExitStack() as stack:
        doc_client = await stack.enter_async_context(
            MCPClient(command=command, args=args)
        )
        clients["doc_client"] = doc_client

        for i, server_script in enumerate(server_scripts):
            client_id = f"client_{i}_{server_script}"
            client = await stack.enter_async_context(
                MCPClient(command="uv", args=["run", server_script])
            )
            clients[client_id] = client

        chat = CliChat(
            doc_client=doc_client,
            clients=clients,
            claude_service=claude_service,
        )

        cli = CliApp(chat)
        await cli.initialize()
        await cli.run()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())




########################################################
########################################################
#########################ENTIRE FLOW####################
##Phase 1: Startup (happens once when main.py runs)
# Step 1: App (main.py)
# ────────────────────
# Creates Claude service and MCP client:
#   claude_service = Claude(model=claude_model)
#   doc_client = MCPClient(command="python", args=["mcp_server.py"])

# Step 2: Client (mcp_client.py) → Server (mcp_server.py)
# ────────────────────────────────────────────────────────
# MCPClient.__aenter__() calls self.connect()
#   → Creates StdioServerParameters
#   → Spawns mcp_server.py as a subprocess
#   → Establishes stdio connection
#   → self._session.initialize()  (MCP handshake)

# Step 3: App (main.py)
# ────────────────────
# Passes both into CliChat:
#   chat = CliChat(
#       doc_client=doc_client,
#       clients=clients,
#       claude_service=claude_service,
#   )

# Step 4: App (CliChat) → Client → Server
# ────────────────────────────────────────
# CliChat.initialize() (or similar) collects tool schemas:

#   Client: doc_client.list_tools()
#     → session.list_tools()
#     → sends: {"method": "tools/list"}

#   Server: FastMCP scans all @mcp.tool() decorators
#     → finds: read_doc_contents, edit_document
#     → returns their schemas (name, description, input_schema)

#   Client receives:
#     [
#       {name: "read_doc_contents", description: "...", input_schema: {doc_id: str}},
#       {name: "edit_document", description: "...", input_schema: {doc_id, old_str, new_str}}
#     ]

#   App stores these schemas for use with Claude.

##Phase 2: User asks "What's in report.pdf?"

# Step 5: User → App (CliApp/CliChat)
# ───────────────────────────────────
# User types: "What's in report.pdf?"
# CliApp.run() reads input, passes to CliChat

# Step 6: App (CliChat) → Claude API
# ───────────────────────────────────
# CliChat calls claude_service (which wraps the Anthropic API):

#   client.messages.create(
#       model="claude-sonnet-4-5",
#       tools=[
#           {"name": "read_doc_contents", "description": "...", "input_schema": {...}},
#           {"name": "edit_document", "description": "...", "input_schema": {...}}
#       ],
#       messages=[
#           {"role": "user", "content": "What's in report.pdf?"}
#       ]
#   )

# Step 7: Claude (Anthropic API)
# ──────────────────────────────
# Claude sees:
#   - 2 available tools with their schemas
#   - User asking about report.pdf

# Claude decides: "I need to read this document"
# Claude returns to App:
#   {
#       "stop_reason": "tool_use",
#       "content": [
#           {"type": "text", "text": "I'll look up that document for you."},
#           {
#               "type": "tool_use",
#               "id": "toolu_abc123",
#               "name": "read_doc_contents",
#               "input": {"doc_id": "report.pdf"}
#           }
#       ]
#   }

#   NOTE: Claude did NOTHING except return this JSON.
#         No function was called. No server was contacted.

# Step 8: App (CliChat) receives Claude's response
# ─────────────────────────────────────────────────
# CliChat checks: stop_reason == "tool_use"
# Extracts:
#   tool_name = "read_doc_contents"
#   tool_input = {"doc_id": "report.pdf"}
#   tool_use_id = "toolu_abc123"

# Step 9: App (CliChat) → Client (mcp_client.py)
# ───────────────────────────────────────────────
# CliChat calls:
#   result = await doc_client.call_tool("read_doc_contents", {"doc_id": "report.pdf"})

# Step 10: Client (mcp_client.py) → Server (mcp_server.py)
# ─────────────────────────────────────────────────────────
# MCPClient.call_tool() calls:
#   self.session().call_tool("read_doc_contents", {"doc_id": "report.pdf"})
#     → sends via stdio: {"method": "tools/call", 
#                          "params": {"name": "read_doc_contents", 
#                                     "arguments": {"doc_id": "report.pdf"}}}

# Step 11: Server (mcp_server.py)
# ───────────────────────────────
# FastMCP receives the message.
# Matches tool name "read_doc_contents" → read_documents() function.
# Calls:
#   read_documents(doc_id="report.pdf")
#     → looks up docs["report.pdf"]
#     → returns "The report details the state of a 20m condenser tower."

# Sends response back via stdio.

# Step 12: Client (mcp_client.py) receives result
# ────────────────────────────────────────────────
# call_tool() returns CallToolResult containing:
#   "The report details the state of a 20m condenser tower."

# Returns this to App (CliChat).

# Step 13: App (CliChat) → Claude API
# ────────────────────────────────────
# CliChat sends the tool result back to Claude:

#   client.messages.create(
#       model="claude-sonnet-4-5",
#       tools=[...same tools...],
#       messages=[
#           {"role": "user", "content": "What's in report.pdf?"},
#           {"role": "assistant", "content": [
#               {"type": "text", "text": "I'll look up that document for you."},
#               {"type": "tool_use", "id": "toolu_abc123", 
#                "name": "read_doc_contents", "input": {"doc_id": "report.pdf"}}
#           ]},
#           {"role": "user", "content": [
#               {"type": "tool_result", 
#                "tool_use_id": "toolu_abc123",
#                "content": "The report details the state of a 20m condenser tower."}
#           ]}
#       ]
#   )

# Step 14: Claude (Anthropic API)
# ───────────────────────────────
# Claude now has the tool result in context.
# Generates final response:

#   {
#       "stop_reason": "end_turn",
#       "content": [
#           {"type": "text", 
#            "text": "The report.pdf contains details about the state 
#                     of a 20-meter condenser tower."}
#       ]
#   }

# Step 15: App (CliChat) → User
# ─────────────────────────────
# CliChat receives the final response.
# Displays to user:
#   "The report.pdf contains details about the state of a 20-meter condenser tower."

