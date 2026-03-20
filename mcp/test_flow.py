"""
This script demonstrates what gets exposed to Claude
and how tools vs resources are used in the complete flow.
"""
import asyncio
from mcp_client import MCPClient
import json


async def main():
    print("=" * 70)
    print("DEMONSTRATING TOOLS vs RESOURCES FLOW")
    print("=" * 70)

    async with MCPClient(
        command="uv",
        args=["run", "mcp_server.py"],
    ) as client:

        # ================================================================
        # STEP 1: What gets EXPOSED to Claude?
        # ================================================================

        print("\n📋 STEP 1: DISCOVERY - What does Claude see?\n")

        # --- TOOLS ---
        print("🔧 TOOLS - Claude calls list_tools():")
        print("-" * 70)
        tools_result = await client.session().list_tools()
        tools = tools_result.tools

        for tool in tools:
            print(f"\nTool Name: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Input Schema: {json.dumps(tool.inputSchema, indent=2)}")

        print("\n" + "=" * 70)

        # --- RESOURCES ---
        print("\n📦 RESOURCES - Claude calls list_resources():")
        print("-" * 70)
        resources_result = await client.session().list_resources()
        resources = resources_result.resources

        for resource in resources:
            print(f"\nURI: {resource.uri}")
            print(f"Name: {resource.name}")
            print(f"Description: {resource.description if hasattr(resource, 'description') else 'N/A'}")
            print(f"MIME Type: {resource.mimeType}")

        print("\n" + "=" * 70)

        # ================================================================
        # STEP 2: How does Claude USE them?
        # ================================================================

        print("\n🤖 STEP 2: USAGE - How does Claude use them?\n")

        # --- USING A TOOL ---
        print("🔧 USING A TOOL:")
        print("-" * 70)
        print("Claude wants to read 'report.pdf'")
        print("\n1. Claude calls: call_tool('read_doc_contents', {'doc_id': 'report.pdf'})")

        tool_result = await client.session().call_tool(
            name="read_doc_contents",
            arguments={"doc_id": "report.pdf"}
        )

        print(f"2. Server executes: read_documents(doc_id='report.pdf')")
        print(f"3. Result returned: {tool_result.content[0].text}\n")

        print("=" * 70)

        # --- USING A RESOURCE ---
        print("\n📦 USING A RESOURCE:")
        print("-" * 70)
        print("Claude wants to read 'report.pdf'")
        print("\n1. Claude calls: read_resource('docs://documents/report.pdf')")

        resource_result = await client.session().read_resource(
            uri="docs://documents/report.pdf"
        )

        print(f"2. Server matches URI pattern and executes: fetch_doc(doc_id='report.pdf')")
        print(f"3. Result returned: {resource_result.contents[0].text}\n")

        print("=" * 70)

        # ================================================================
        # STEP 3: THE KEY DIFFERENCE
        # ================================================================

        print("\n💡 STEP 3: THE KEY DIFFERENCE\n")
        print("-" * 70)

        print("🔧 TOOL APPROACH:")
        print("  Discovery: Claude sees 'read_doc_contents' tool exists")
        print("             but doesn't know WHICH documents exist")
        print("  Problem:   How does Claude know 'report.pdf' exists?")
        print("  Solution:  Need ANOTHER tool to list documents")
        print("             (You'd need to create a 'list_docs' TOOL)")

        print("\n📦 RESOURCE APPROACH:")
        print("  Discovery: Claude sees ALL URIs upfront:")
        print("             - docs://documents/report.pdf")
        print("             - docs://documents/deposition.md")
        print("             - docs://documents/financials.docx")
        print("             - etc.")
        print("  Advantage: Claude KNOWS what documents exist without extra calls")

        print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
