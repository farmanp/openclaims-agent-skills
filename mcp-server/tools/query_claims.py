"""
MCP Tool: query_claims

Search and filter claims with various criteria.
"""

from typing import Dict, Any, Optional, List
import json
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
    Execute query_claims tool.

    Args:
        params: {
            "claim_type": str (optional),
            "subjects": list[str] (optional),
            "confidence": str (optional),
            "source_type": str (optional),
            "date_from": str (optional, YYYY-MM-DD),
            "date_to": str (optional, YYYY-MM-DD),
            "lifecycle_status": str (optional),
            "search_text": str (optional, full-text search),
            "limit": int (optional, default: 50),
            "offset": int (optional, default: 0),
        }

    Returns:
        {
            "results": list[dict],
            "total": int,
            "limit": int,
            "offset": int,
            "filters_applied": dict
        }
    """
    # Extract parameters
    claim_type = params.get("claim_type")
    subjects = params.get("subjects")
    confidence = params.get("confidence")
    source_type = params.get("source_type")
    date_from = params.get("date_from")
    date_to = params.get("date_to")
    lifecycle_status = params.get("lifecycle_status")
    search_text = params.get("search_text")
    limit = params.get("limit", 50)
    offset = params.get("offset", 0)

    # Validate limit and offset
    if not isinstance(limit, int) or limit < 1:
        limit = 50
    if not isinstance(offset, int) or offset < 0:
        offset = 0

    # Enforce reasonable limits
    limit = min(limit, 1000)

    try:
        db = get_db()

        # Query database
        results, total_count = db.query_claims(
            claim_type=claim_type,
            subjects=subjects,
            confidence=confidence,
            source_type=source_type,
            date_from=date_from,
            date_to=date_to,
            lifecycle_status=lifecycle_status,
            search_text=search_text,
            limit=limit,
            offset=offset,
        )

        # Build filters summary
        filters_applied = {}
        if claim_type:
            filters_applied["claim_type"] = claim_type
        if subjects:
            filters_applied["subjects"] = subjects
        if confidence:
            filters_applied["confidence"] = confidence
        if source_type:
            filters_applied["source_type"] = source_type
        if date_from:
            filters_applied["date_from"] = date_from
        if date_to:
            filters_applied["date_to"] = date_to
        if lifecycle_status:
            filters_applied["lifecycle_status"] = lifecycle_status
        if search_text:
            filters_applied["search_text"] = search_text

        return {
            "results": results,
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "filters_applied": filters_applied,
            "message": f"Found {total_count} claims matching filters",
        }

    except Exception as e:
        return {
            "error": str(e),
            "results": [],
            "total": 0,
        }


# MCP Tool Schema
TOOL_SCHEMA = {
    "name": "query_claims",
    "description": "Search and filter claims. Use this to find claims by type, subject, confidence level, source type, date range, or full-text search.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "claim_type": {
                "type": "string",
                "enum": ["factual_claim", "statistical_claim", "event_claim"],
                "description": "Filter by claim type",
            },
            "subjects": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Filter by subjects (matches any of the provided subjects)",
            },
            "confidence": {
                "type": "string",
                "enum": ["initial", "low", "medium", "high"],
                "description": "Filter by confidence level",
            },
            "source_type": {
                "type": "string",
                "enum": ["primary_source", "news_article", "research_paper", "dataset"],
                "description": "Filter by source type",
            },
            "date_from": {
                "type": "string",
                "description": "Filter claims asserted on or after this date (YYYY-MM-DD)",
            },
            "date_to": {
                "type": "string",
                "description": "Filter claims asserted on or before this date (YYYY-MM-DD)",
            },
            "lifecycle_status": {
                "type": "string",
                "enum": ["emitted", "verified", "disputed", "retracted"],
                "description": "Filter by current lifecycle status",
            },
            "search_text": {
                "type": "string",
                "description": "Full-text search across claim text and subjects",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return (default: 50, max: 1000)",
                "default": 50,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination (default: 0)",
                "default": 0,
            },
        },
    },
}
