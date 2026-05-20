"""
MCP Tool: get_stats

Get aggregation statistics for claims.
"""

from typing import Dict, Any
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
    Execute get_stats tool.

    Args:
        params: {
            "group_by": str (optional, default: claim_type)
                Options: claim_type | source_type | confidence | lifecycle_status
        }

    Returns:
        {
            "group_by": str,
            "stats": list[dict],  # {group_key, count, pct_high_confidence}
            "total_claims": int
        }
    """
    # Extract parameters
    group_by = params.get("group_by", "claim_type")

    # Validate group_by
    valid_group_by = ["claim_type", "source_type", "confidence", "lifecycle_status"]
    if group_by not in valid_group_by:
        return {
            "error": f"Invalid group_by: {group_by}. Must be one of {valid_group_by}",
        }

    try:
        db = get_db()

        # Get stats
        stats = db.get_stats(group_by=group_by)

        # Calculate total claims
        total_claims = sum(row["count"] for row in stats)

        # Add percentage of total to each group
        for row in stats:
            row["pct_of_total"] = (row["count"] / total_claims * 100) if total_claims > 0 else 0

        return {
            "group_by": group_by,
            "stats": stats,
            "total_claims": total_claims,
            "message": f"Retrieved statistics grouped by {group_by}",
        }

    except Exception as e:
        return {
            "error": str(e),
            "stats": [],
            "total_claims": 0,
        }


# MCP Tool Schema
TOOL_SCHEMA = {
    "name": "get_stats",
    "description": "Get aggregation statistics for claims. Use this to see distributions by type, source, confidence, or lifecycle status.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "group_by": {
                "type": "string",
                "enum": ["claim_type", "source_type", "confidence", "lifecycle_status"],
                "description": "How to group statistics: by claim type, source type, confidence level, or lifecycle status",
                "default": "claim_type",
            },
        },
    },
}
