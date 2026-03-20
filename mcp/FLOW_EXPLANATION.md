# MCP Tools vs Resources: Complete Flow

## What Gets Exposed to Claude?

### 🔧 TOOLS - Exposed Information

When Claude calls `list_tools()`, it receives:

```json
{
  "name": "read_doc_contents",
  "description": "Read the contents of a document and return it as a string",
  "inputSchema": {
    "properties": {
      "doc_id": {
        "description": "ID of the document to read",
        "type": "string"
      }
    },
    "required": ["doc_id"]
  }
}
```

**What Claude Knows:**
- ✅ Tool name: `read_doc_contents`
- ✅ What it does: "Read the contents of a document"
- ✅ What parameters it needs: `doc_id` (string)
- ❌ Which doc_ids exist (Claude doesn't know!)

---

### 📦 RESOURCES - Exposed Information

When Claude calls `list_resources()`, it receives:

```json
{
  "uri": "docs://documents",
  "name": "docs://documents",
  "mimeType": "application/json"
}
```

**What Claude Knows:**
- ✅ Resource URI: `docs://documents`
- ✅ Content type: `application/json`
- ✅ Can read this resource to discover available documents

---

## Complete Flow Comparison

### 🔧 TOOL FLOW

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. DISCOVERY PHASE                                              │
│    Claude: "What tools are available?"                          │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ MCP Server Response (from list_tools):                          │
│                                                                  │
│ Tool: "read_doc_contents"                                        │
│   - Description: "Read the contents of a document..."           │
│   - Parameters: {doc_id: string}                                │
│                                                                  │
│ Tool: "edit_document"                                            │
│   - Description: "Edit a document by replacing..."              │
│   - Parameters: {doc_id: string, old_str: string, new_str: ...} │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Claude's Problem:                                                │
│ "I know I can read documents, but WHICH documents exist?"       │
│                                                                  │
│ Solution: Need ANOTHER tool to list available documents         │
│ (Or Claude has to guess/ask the user)                           │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. EXECUTION PHASE                                               │
│    Claude: call_tool("read_doc_contents", {"doc_id": "..."})   │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Server executes: read_documents(doc_id="report.pdf")           │
│ Returns: "The report details the state of..."                   │
└─────────────────────────────────────────────────────────────────┘
```

---

### 📦 RESOURCE FLOW

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. DISCOVERY PHASE                                              │
│    Claude: "What resources are available?"                      │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ MCP Server Response (from list_resources):                      │
│                                                                  │
│ Resource: "docs://documents"                                     │
│   - MIME Type: application/json                                 │
│   - Can list all documents                                      │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Claude: "Let me read this resource to see what's available"     │
│                                                                  │
│ read_resource("docs://documents")                                │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Server executes: list_docs()                                    │
│ Returns: ["deposition.md", "report.pdf", "financials.docx", ...] │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Claude now knows:                                                │
│ "These documents exist! I can read any of them."                │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. EXECUTION PHASE                                               │
│    Claude: read_resource("docs://documents/report.pdf")         │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Server matches URI pattern: docs://documents/{doc_id}           │
│ Extracts: doc_id = "report.pdf"                                 │
│ Executes: fetch_doc(doc_id="report.pdf")                        │
│ Returns: "The report details the state of..."                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Summary Table

| Aspect | Tools | Resources |
|--------|-------|-----------|
| **What's exposed** | name, description, inputSchema | uri, name, mimeType |
| **Discovery API** | `list_tools()` | `list_resources()` |
| **Execution API** | `call_tool(name, arguments)` | `read_resource(uri)` |
| **Claude sees** | Available functions and their parameters | Available data URIs |
| **To find content** | Must call additional tools OR guess | URIs reveal what exists |
| **Use case** | Actions (read, edit, compute) | Data (browse, access) |
| **Discoverability** | Low (names don't reveal what data exists) | High (URIs show available content) |

---

## Key Insight

**Tools:** Claude sees "I have a function called `read_doc_contents`"
- Doesn't know what documents exist
- Needs to call another tool to discover content

**Resources:** Claude sees "I have data at `docs://documents`"
- Can read that resource to discover what documents exist
- URIs are self-documenting (`docs://documents/report.pdf` clearly shows a document exists)

**That's the main advantage of resources!**
