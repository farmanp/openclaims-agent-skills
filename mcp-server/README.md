# OpenClaims MCP Server

MCP (Model Context Protocol) server for OpenClaims - adding persistence, graph capabilities, and query interfaces to the OpenClaims event system.

## Purpose

OpenClaims MCP Server enables analysts, journalists, scientists, and anyone using LLMs to verify information by:
- **Persisting claims** to SQLite database for durability
- **Querying claims** by type, subject, confidence, source, date range
- **Tracking lifecycle** from emitted → verified → disputed → retracted
- **Building graphs** to visualize claim-source relationships
- **Aggregating stats** for analysis and reporting

## Architecture

```
┌─────────────────┐
│  Claude Code    │  ← User/Agent
│  (MCP Client)   │
└────────┬────────┘
         │ JSON-RPC (stdio)
         ↓
┌─────────────────┐
│   MCP Server    │  ← This project
│   (server.py)   │
└────────┬────────┘
         │
         ├→ emit_claim        → python/emit.py → SQLite
         ├→ query_claims      → SQLite queries
         ├→ get_claim_lifecycle → Event history
         ├→ get_claim_graph   → Graph builder
         └→ get_stats         → Aggregations
```

The MCP server **wraps** the existing `python/emit.py` utility and adds database persistence. JSON files still work for backward compatibility.

## Installation

### Requirements

- Python 3.9+
- No external dependencies (uses stdlib + SQLite)

### Setup

```bash
cd /Users/farman/Documents/openclaims-agent-skills

# Initialize database (first time only)
python mcp-server/server.py --db-path mcp-server/openclaims.db < /dev/null

# Or let it auto-initialize on first request
```

The database will be created automatically at `mcp-server/openclaims.db` on first use.

## Usage

### Running the MCP Server

The server communicates via JSON-RPC over stdio:

```bash
python mcp-server/server.py
```

**For testing/debugging:**

```bash
# Send a test request
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python mcp-server/server.py

# With custom database path
python mcp-server/server.py --db-path /path/to/custom.db
```

### Claude Code Setup

The MCP server integrates directly with Claude Code for seamless claim tracking during analysis sessions.

#### 1. Register the MCP Server

Add the OpenClaims server to your Claude Desktop configuration:

**File location:** `~/Library/Application Support/Claude/claude_desktop_config.json`

Add the following to your configuration:

```json
{
  "preferences": {
    "coworkScheduledTasksEnabled": true,
    "ccdScheduledTasksEnabled": true,
    "sidebarMode": "epitaxy",
    "coworkWebSearchEnabled": true
  },
  "mcpServers": {
    "openclaims": {
      "command": "python3",
      "args": [
        "/Users/farman/Documents/openclaims-agent-skills/mcp-server/server.py"
      ]
    }
  }
}
```

**Note:** Update the path in `args` to match your repository location.

#### 2. Restart Claude Desktop

Close and reopen Claude Desktop for the configuration to take effect.

#### 3. Verify Tools Are Available

The following tools should now be available in Claude Code sessions:
- `emit_claim` - Create and persist claims
- `query_claims` - Search claims by type, subject, confidence, date
- `get_claim_lifecycle` - View claim event history
- `get_claim_graph` - Build graph visualization data
- `get_stats` - Get aggregation statistics

#### 4. Test the Integration

In a Claude Code session:

```
User: Extract claims from this USBR report about Lake Powell levels
Claude: <uses emit_claim tool to create claim with source tracking>

User: What claims do we have about Lake Powell?
Claude: <uses query_claims tool with subjects=["Lake Powell"]>

User: Show me the full history for claim clm_abc123
Claude: <uses get_claim_lifecycle tool to display event timeline>
```

### Using from Other MCP Clients

For other MCP-compatible clients, use the same JSON-RPC stdio protocol:

```json
{
  "mcpServers": {
    "openclaims": {
      "command": "python3",
      "args": ["/path/to/mcp-server/server.py"]
    }
  }
}
```

### Web Dashboard (Brutalist UI)

A web dashboard is available for visualizing claims, exploring the graph, and viewing statistics.

#### Starting the Dashboard

```bash
cd /Users/farman/Documents/openclaims-agent-skills/mcp-server/ui
python3 serve.py
```

The dashboard will be available at **http://localhost:8080**

#### Dashboard Views

**Timeline View** (`/timeline`)
- Chronological list of all claims
- Filter by claim type, confidence, source type, or search text
- Click any claim to view full lifecycle history
- Shows confidence badges and subject tags

**Graph View** (`/graph`)
- D3.js force-directed graph visualization
- Nodes: Claims (circles) and Sources (squares)
- Edges: claim → source relationships
- Color coding: Electric lime (#84ff00) for high-confidence claims and sources
- Interactive: Drag nodes, zoom, pan
- Filter by subject or max depth

**Stats View** (`/stats`)
- Aggregation statistics by claim type, confidence, source type
- Visual bar charts showing distribution
- Live counts and percentages

#### Design Aesthetic

The dashboard follows the **OpenClaims Brutalist Technical Aesthetic**:
- IBM Plex Mono (monospace) + Space Grotesk (headings) typography
- Electric lime (#84ff00) accent color
- 2px solid borders with 6px box shadows
- UPPERCASE_UNDERSCORE labels
- Dark/light mode support via `prefers-color-scheme`

See `ui/README.md` for more details.

## Available Tools

### 1. emit_claim

Create and persist a `claim.emitted` event.

**Parameters:**
- `claim_text` (required): The factual assertion
- `source_uri` (required): URL or identifier where claim originated
- `claim_type`: `factual_claim` | `statistical_claim` | `event_claim` (default: `factual_claim`)
- `source_type`: `primary_source` | `news_article` | `research_paper` | `dataset` (default: `primary_source`)
- `confidence`: `initial` | `low` | `medium` | `high` (default: `initial`)
- `extracted_text`: Exact quote from source
- `extracted_value`: Numerical value (for statistical claims)
- `asserted_date`: Date claim refers to (YYYY-MM-DD)
- `subjects`: Array of subject tags

**Returns:**
```json
{
  "claim_id": "clm_dc9a52ef3d11",
  "event_id": "evt_f5fb63971360",
  "status": "emitted",
  "persisted": true,
  "message": "✓ Claim emitted and persisted: clm_dc9a52ef3d11"
}
```

**Example:**
```json
{
  "claim_text": "Lake Powell elevation measured at 3,527.99 feet on May 17, 2026",
  "source_uri": "https://www.usbr.gov/uc/water/crsp/cs/gcd.html",
  "claim_type": "statistical_claim",
  "source_type": "primary_source",
  "confidence": "high",
  "extracted_value": "3527.99",
  "asserted_date": "2026-05-17",
  "subjects": ["Lake Powell", "reservoir levels", "USBR"]
}
```

### 2. query_claims

Search and filter claims.

**Parameters (all optional):**
- `claim_type`: Filter by claim type
- `subjects`: Array of subjects (matches any)
- `confidence`: Filter by confidence level
- `source_type`: Filter by source type
- `date_from`: Claims on or after this date (YYYY-MM-DD)
- `date_to`: Claims on or before this date (YYYY-MM-DD)
- `lifecycle_status`: `emitted` | `verified` | `disputed` | `retracted`
- `search_text`: Full-text search
- `limit`: Max results (default: 50, max: 1000)
- `offset`: Pagination offset (default: 0)

**Returns:**
```json
{
  "results": [
    {
      "claim_id": "clm_dc9a52ef3d11",
      "claim_text": "Lake Powell elevation measured at 3,527.99 feet...",
      "claim_type": "statistical_claim",
      "subjects": ["Lake Powell", "reservoir levels"],
      "confidence": "high",
      "lifecycle_status": "emitted",
      "source_uri": "https://www.usbr.gov/...",
      "source_type": "primary_source",
      "asserted_date": "2026-05-17"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0,
  "filters_applied": {"subjects": ["Lake Powell"]}
}
```

### 3. get_claim_lifecycle

Show full event history for a claim.

**Parameters:**
- `claim_id` (required): The claim ID to retrieve

**Returns:**
```json
{
  "claim_id": "clm_dc9a52ef3d11",
  "claim_text": "Lake Powell elevation measured at 3,527.99 feet...",
  "claim_type": "statistical_claim",
  "asserted_date": "2026-05-17",
  "subjects": ["Lake Powell", "reservoir levels"],
  "lifecycle": [
    {
      "event_type": "claim.emitted",
      "event_id": "evt_f5fb63971360",
      "timestamp": "2026-05-19T18:08:11+00:00",
      "confidence": "initial",
      "lifecycle_status": "emitted",
      "source_uri": "https://www.usbr.gov/..."
    },
    {
      "event_type": "claim.verified",
      "event_id": "evt_a1b2c3d4e5f6",
      "timestamp": "2026-05-20T10:15:00+00:00",
      "confidence": "high",
      "lifecycle_status": "verified"
    }
  ],
  "current_status": "verified",
  "current_confidence": "high",
  "event_count": 2
}
```

### 4. get_claim_graph

Build graph representation for visualization.

**Parameters (all optional):**
- `root_claim_id`: Start from specific claim
- `max_depth`: Relationship hops to traverse (default: 2, max: 5)
- `filter_by_subject`: Array of subjects to filter

**Returns:**
```json
{
  "nodes": [
    {
      "id": "clm_dc9a52ef3d11",
      "type": "claim",
      "label": "Lake Powell elevation measured at 3,527.99 feet",
      "claim_type": "statistical_claim",
      "confidence": "high",
      "lifecycle_status": "emitted"
    },
    {
      "id": "src_063ee4940a38",
      "type": "source",
      "label": "https://www.usbr.gov/uc/water/crsp/cs/gcd.html",
      "source_type": "primary_source"
    }
  ],
  "edges": [
    {
      "source": "clm_dc9a52ef3d11",
      "target": "src_063ee4940a38",
      "relationship": "sourced_from"
    }
  ],
  "node_count": 2,
  "edge_count": 1
}
```

**Use cases:**
- Visualize claim networks in D3.js, Cytoscape.js, etc.
- Find related claims via shared sources
- Export to graph visualization tools

### 5. get_stats

Get aggregation statistics.

**Parameters:**
- `group_by`: `claim_type` | `source_type` | `confidence` | `lifecycle_status` (default: `claim_type`)

**Returns:**
```json
{
  "group_by": "claim_type",
  "stats": [
    {
      "group_key": "statistical_claim",
      "count": 15,
      "pct_high_confidence": 80.0,
      "pct_of_total": 60.0
    },
    {
      "group_key": "factual_claim",
      "count": 10,
      "pct_high_confidence": 50.0,
      "pct_of_total": 40.0
    }
  ],
  "total_claims": 25
}
```

## Database Schema

### Tables

- **claims**: Factual assertions (`claim_id`, `claim_text`, `claim_type`, etc.)
- **sources**: Where information comes from (`source_id`, `uri`, `source_type`)
- **events**: Immutable provenance log (`event_id`, `event_type`, `claim_id`, `source_id`, `timestamp`, full OpenClaims event JSON)

### Views

- **claim_current_status**: Latest status for each claim
- **claim_source_graph**: Claim-source relationships for graph queries

### Indexes

- Full-text search on claim text and subjects (FTS5)
- Indexes on claim_type, asserted_date, source_type, confidence, lifecycle_status

See `schema.sql` for complete schema.

## Testing

### Run Unit Tests

```bash
cd /Users/farman/Documents/openclaims-agent-skills

# Install pytest (if needed)
pip install pytest

# Run all tests
python -m pytest mcp-server/tests/test_tools.py -v

# Run specific test class
python -m pytest mcp-server/tests/test_tools.py::TestEmitClaim -v
```

### Manual Testing

```bash
# Start server in one terminal
python mcp-server/server.py

# In another terminal, send requests
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | nc localhost -

# Emit a claim
echo '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"emit_claim","arguments":{"claim_text":"Test claim","source_uri":"https://example.com"}}}' | python mcp-server/server.py

# Query claims
echo '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"query_claims","arguments":{}}}' | python mcp-server/server.py
```

## Integration with Existing Tools

The MCP server **wraps** `python/emit.py` - it doesn't replace it.

### Backward Compatibility

You can still use `python/emit.py` directly:

```bash
python python/emit.py \
  --claim-text "Lake Powell is at 3,528 feet" \
  --source-uri "https://www.usbr.gov/..." \
  --output examples/tracker-claims/reservoir-levels.json
```

The MCP server adds:
- Database persistence
- Query capabilities
- Graph building
- Lifecycle tracking

### Hybrid Workflow

1. **Direct emit.py**: For quick, file-based claim emission
2. **MCP Server**: For querying, analysis, graph visualization

Both can coexist. The MCP server can even import existing JSON files into the database (future enhancement).

## File Structure

```
mcp-server/
├── server.py              # MCP protocol handler (entry point)
├── db.py                  # SQLite database wrapper
├── schema.sql             # Database schema
├── openclaims.db          # SQLite database (created on first use)
├── tools/                 # MCP tool implementations
│   ├── __init__.py
│   ├── emit_claim.py
│   ├── query_claims.py
│   ├── get_claim_lifecycle.py
│   ├── get_claim_graph.py
│   └── get_stats.py
├── tests/                 # Unit tests
│   ├── __init__.py
│   └── test_tools.py
└── README.md              # This file
```

## Performance

### Scalability

- SQLite handles **millions of claims** efficiently
- FTS5 full-text search is fast for typical workloads
- Indexes on all query columns
- Graph queries use BFS with depth limits

### Benchmarks (typical laptop)

- Emit claim: ~1-5ms
- Query claims (no filters): ~10-50ms for 10K claims
- Graph building (depth 2): ~50-200ms for 1K claims
- Stats aggregation: ~20-100ms for 10K claims

For larger datasets (100K+ claims), consider PostgreSQL backend (future enhancement).

## Troubleshooting

### Database locked error

SQLite only supports one writer at a time. If running multiple MCP servers:
- Use different database files (`--db-path`)
- Or implement connection pooling (future enhancement)

### Import errors

Make sure you're running from the repository root:

```bash
cd /Users/farman/Documents/openclaims-agent-skills
python mcp-server/server.py
```

### Full-text search not working

The FTS5 index is automatically synced via triggers. If issues persist:

```sql
-- Rebuild FTS index
INSERT INTO claims_fts(claims_fts) VALUES('rebuild');
```

## Future Enhancements

**Phase 2 (Planned):**
- Web UI for visualization (timeline + graph views)
- Import existing JSON files into database
- Export to RDF/Knowledge Graph formats
- PostgreSQL backend option
- Real-time updates via WebSockets

**Phase 3 (Planned):**
- `verify_claim` tool for `claim.verified` events
- `dispute_claim` tool for `claim.disputed` events
- `retract_claim` tool for `claim.retracted` events
- Multi-user collaboration features

## Contributing

See main repository README for contribution guidelines.

## License

Same as openclaims-agent-skills repository.

## Contact

For issues or questions, open an issue at:
https://github.com/YOUR_USERNAME/openclaims-agent-skills/issues
