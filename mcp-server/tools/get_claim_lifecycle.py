"""
MCP Tool: get_claim_lifecycle

Show full event history for a claim (emitted → verified → disputed → retracted).
"""

from typing import Dict, Any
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
    Execute get_claim_lifecycle tool.

    Args:
        params: {
            "claim_id": str (required)
        }

    Returns:
        {
            "claim_id": str,
            "claim_text": str,
            "lifecycle": list[dict],  # Chronological event history
            "current_status": str,
            "current_confidence": str
        }
    """
    # Validate required params
    if "claim_id" not in params:
        return {"error": "Missing required parameter: claim_id"}

    claim_id = params["claim_id"]

    try:
        db = get_db()

        # Get claim details
        claim = db.get_claim(claim_id)
        if not claim:
            return {
                "error": f"Claim not found: {claim_id}",
                "claim_id": claim_id,
            }

        # Get all events for this claim
        events = db.get_events_for_claim(claim_id)

        if not events:
            return {
                "error": f"No events found for claim: {claim_id}",
                "claim_id": claim_id,
                "claim_text": claim["claim_text"],
            }

        # Build lifecycle timeline
        lifecycle = []
        for event in events:
            # Parse event_data if available
            event_data = None
            if event.get("event_data"):
                try:
                    event_data = json.loads(event["event_data"])
                except:
                    pass

            lifecycle_item = {
                "event_type": event["event_type"],
                "event_id": event["event_id"],
                "timestamp": event["timestamp"],
                "confidence": event.get("confidence"),
                "lifecycle_status": event.get("lifecycle_status"),
                "method": event.get("method"),
                "emitter_type": event.get("emitter_type"),
                "emitter_id": event.get("emitter_id"),
                "source_uri": event.get("source_uri"),
                "source_type": event.get("source_type"),
            }

            # Include full event data if requested
            if event_data:
                lifecycle_item["event_data"] = event_data

            lifecycle.append(lifecycle_item)

        # Get current status from most recent event
        latest_event = events[-1]
        current_status = latest_event.get("lifecycle_status", "unknown")
        current_confidence = latest_event.get("confidence", "unknown")

        return {
            "claim_id": claim_id,
            "claim_text": claim["claim_text"],
            "claim_type": claim["claim_type"],
            "asserted_date": claim.get("asserted_date"),
            "subjects": json.loads(claim["subjects"]) if claim.get("subjects") else [],
            "lifecycle": lifecycle,
            "current_status": current_status,
            "current_confidence": current_confidence,
            "event_count": len(lifecycle),
            "message": f"Retrieved {len(lifecycle)} events for claim {claim_id}",
        }

    except Exception as e:
        return {
            "error": str(e),
            "claim_id": claim_id,
        }


# MCP Tool Schema
TOOL_SCHEMA = {
    "name": "get_claim_lifecycle",
    "description": "Show full event history for a claim. Use this to see how a claim has evolved from emitted → verified → disputed → retracted.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "claim_id": {
                "type": "string",
                "description": "The claim ID to retrieve lifecycle for (e.g., 'clm_dc9a52ef3d11')",
            },
        },
        "required": ["claim_id"],
    },
}
