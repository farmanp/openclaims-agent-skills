"""
MCP Tool: get_claim_graph

Build graph representation for visualization (claims + sources + relationships).
"""

from typing import Dict, Any, Optional, List
import sys
from pathlib import Path

# Add path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Handle both relative and absolute imports
try:
    from ..db import get_db
except ImportError:
    from db import get_db


def execute(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute get_claim_graph tool.

    Args:
        params: {
            "root_claim_id": str (optional),  # Start from specific claim
            "max_depth": int (optional, default: 2),  # How many hops to traverse
            "filter_by_subject": list[str] (optional),  # Only include claims with these subjects
        }

    Returns:
        {
            "nodes": list[dict],  # Claim and source nodes
            "edges": list[dict],  # Relationships
            "node_count": int,
            "edge_count": int,
            "root_claim_id": str (if provided)
        }
    """
    # Extract parameters
    root_claim_id = params.get("root_claim_id")
    max_depth = params.get("max_depth", 2)
    filter_by_subject = params.get("filter_by_subject")

    # Validate max_depth
    if not isinstance(max_depth, int) or max_depth < 1:
        max_depth = 2
    max_depth = min(max_depth, 5)  # Cap at 5 to prevent excessive queries

    try:
        db = get_db()

        # Build graph
        graph = db.get_claim_graph(
            root_claim_id=root_claim_id,
            max_depth=max_depth,
            filter_by_subject=filter_by_subject,
        )

        nodes = graph["nodes"]
        edges = graph["edges"]

        return {
            "nodes": nodes,
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "root_claim_id": root_claim_id,
            "max_depth": max_depth,
            "filter_by_subject": filter_by_subject,
            "message": f"Built graph with {len(nodes)} nodes and {len(edges)} edges",
        }

    except Exception as e:
        return {
            "error": str(e),
            "nodes": [],
            "edges": [],
            "node_count": 0,
            "edge_count": 0,
        }


# MCP Tool Schema
TOOL_SCHEMA = {
    "name": "get_claim_graph",
    "description": "Build graph representation for visualization. Use this to see how claims connect to sources and to each other.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "root_claim_id": {
                "type": "string",
                "description": "Optional: Start from a specific claim ID. If omitted, includes all claims.",
            },
            "max_depth": {
                "type": "integer",
                "description": "How many relationship hops to traverse (default: 2, max: 5)",
                "default": 2,
            },
            "filter_by_subject": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional: Only include claims with these subjects",
            },
        },
    },
}
