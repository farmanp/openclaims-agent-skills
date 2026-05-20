# OpenClaims Web Dashboard

Interactive web dashboard for visualizing and exploring OpenClaims data.

## Features

**Timeline View**
- List all claims chronologically
- Filter by type, confidence, source type
- Full-text search across claim text and subjects
- Click any claim to see full lifecycle history

**Graph View**
- Interactive force-directed graph (D3.js)
- Claims (blue circles) and sources (green circles) as nodes
- Edges show claim → source relationships
- Color-coded by confidence level (green=high, yellow=medium, red=low)
- Drag nodes to reposition
- Zoom and pan
- Filter by subject

**Statistics View**
- Total claim count
- Breakdown by claim type
- Breakdown by confidence level
- Interactive bar charts

## Quick Start

### 1. Start the Server

```bash
cd /Users/farman/Documents/openclaims-agent-skills

# Start dashboard server (default port 8080)
python3 mcp-server/ui/serve.py
```

**Custom port:**
```bash
python3 mcp-server/ui/serve.py --port 8081
```

### 2. Open in Browser

```
http://localhost:8080
```

The dashboard will load automatically and display your claims.

## Requirements

- **Python 3.9+** (no external dependencies, uses stdlib only)
- **Modern browser** with JavaScript enabled
- **OpenClaims database** at `mcp-server/openclaims.db`

If database doesn't exist:
```bash
python3 mcp-server/server.py  # Initialize database
```

## API Endpoints

The server provides REST API endpoints:

### GET /api/claims
Query claims with filters.

**Query parameters:**
- `claim_type` - Filter by type (factual_claim, statistical_claim, event_claim)
- `confidence` - Filter by confidence (initial, low, medium, high)
- `source_type` - Filter by source (primary_source, news_article, etc.)
- `search_text` - Full-text search
- `limit` - Max results (default: 50)
- `offset` - Pagination offset (default: 0)

**Example:**
```bash
curl "http://localhost:8080/api/claims?confidence=high&limit=10"
```

**Response:**
```json
{
  "results": [...],
  "total": 3,
  "limit": 50,
  "offset": 0
}
```

### GET /api/claims/:id/lifecycle
Get full lifecycle history for a claim.

**Example:**
```bash
curl "http://localhost:8080/api/claims/clm_dc9a52ef3d11/lifecycle"
```

**Response:**
```json
{
  "claim_id": "clm_dc9a52ef3d11",
  "claim_text": "...",
  "lifecycle": [
    {
      "event_type": "claim.emitted",
      "timestamp": "2026-05-19T19:03:24+00:00",
      "confidence": "high",
      ...
    }
  ],
  "current_status": "emitted",
  "current_confidence": "high",
  "event_count": 1
}
```

### GET /api/graph
Get graph data for visualization.

**Query parameters:**
- `max_depth` - Relationship hops (default: 2, max: 5)
- `filter_by_subject` - Only include claims with this subject

**Example:**
```bash
curl "http://localhost:8080/api/graph?max_depth=2"
```

**Response:**
```json
{
  "nodes": [
    {
      "id": "clm_...",
      "type": "claim",
      "label": "...",
      "claim_type": "statistical_claim",
      "confidence": "high"
    },
    {
      "id": "src_...",
      "type": "source",
      "label": "https://...",
      "source_type": "primary_source"
    }
  ],
  "edges": [
    {
      "source": "clm_...",
      "target": "src_...",
      "relationship": "sourced_from"
    }
  ],
  "node_count": 6,
  "edge_count": 3
}
```

### GET /api/stats
Get aggregation statistics.

**Query parameters:**
- `group_by` - Group by field (claim_type, source_type, confidence, lifecycle_status)

**Example:**
```bash
curl "http://localhost:8080/api/stats?group_by=claim_type"
```

**Response:**
```json
{
  "group_by": "claim_type",
  "stats": [
    {
      "group_key": "statistical_claim",
      "count": 2,
      "pct_high_confidence": 100.0,
      "pct_of_total": 66.67
    }
  ],
  "total_claims": 3
}
```

## Architecture

```
┌─────────────┐
│   Browser   │  ← User
└──────┬──────┘
       │ HTTP
       ↓
┌─────────────┐
│  serve.py   │  ← Python HTTP server
│  (Port 8080)│
└──────┬──────┘
       │
       ├─→ Static files (index.html, *.js)
       └─→ API endpoints (/api/*)
           │
           ↓
    ┌──────────────┐
    │ openclaims.db│  ← SQLite database
    └──────────────┘
```

## Files

```
ui/
├── serve.py           # HTTP server with API endpoints
├── index.html         # Main dashboard page
├── timeline.js        # Timeline view logic
├── graph.js           # Graph visualization (D3.js)
└── README.md          # This file
```

## Troubleshooting

### Port already in use
```bash
# Try a different port
python3 serve.py --port 8081
```

### Database not found
```bash
# Initialize database
cd /Users/farman/Documents/openclaims-agent-skills
python3 mcp-server/server.py
```

### No claims showing
```bash
# Emit some claims first
cd /Users/farman/Documents/openclaims-agent-skills
python3 python/emit.py \
  --claim-text "Test claim" \
  --source-uri "https://example.com" \
  --output test.json

# Or use MCP server to emit claims
```

### CORS errors
The API includes `Access-Control-Allow-Origin: *` headers, so CORS should work. If you still see CORS errors, make sure you're accessing via `http://localhost:8080` and not opening `index.html` directly as a file.

## Development

### Modify the UI

Edit the files directly:
- `index.html` - Structure and styling
- `timeline.js` - Timeline view logic
- `graph.js` - Graph visualization

Refresh browser to see changes (no build step needed).

### Add new API endpoints

Edit `serve.py` and add a new handler method:

```python
def handle_custom_endpoint(self, query_params):
    """GET /api/custom - Custom endpoint."""
    data = self.db.query_something()
    self.send_json_response(data)
```

Then add to routing in `handle_api()`.

### Customize graph visualization

Edit `graph.js`:
- Change node colors in `getNodeColor()`
- Adjust force simulation parameters in `renderGraph()`
- Add node shapes/icons
- Modify tooltip content in `getNodeTooltip()`

## Browser Compatibility

Tested on:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

Requires JavaScript and modern CSS support.

## Performance

The dashboard is designed for datasets up to **10,000 claims**:
- Timeline: Renders ~1000 claims efficiently
- Graph: Best with <500 nodes (use filters for larger datasets)
- Stats: Fast for any dataset size

For larger datasets:
- Use filters to narrow results
- Implement pagination in timeline view
- Consider server-side graph clustering

## Future Enhancements

**Planned:**
- Export graph as PNG/SVG
- Timeline date range picker
- Claim comparison view
- Bulk claim operations
- Real-time updates via WebSockets
- Dark/light theme toggle

## License

Same as openclaims-agent-skills repository.
