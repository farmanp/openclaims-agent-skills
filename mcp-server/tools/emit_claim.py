"""
MCP Tool: emit_claim

Create and persist a claim.emitted event.
Wraps the existing python/emit.py utility and adds database persistence.
"""

import sys
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "python"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from emit import emit_claim as create_event

# Handle both relative and absolute imports
try:
    from ..db import get_db
except ImportError:
    from db import get_db


def execute(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute emit_claim tool.

    Args:
        params: {
            "claim_text": str,
            "source_uri": str,
            "claim_type": str (optional, default: factual_claim),
            "source_type": str (optional, default: primary_source),
            "confidence": str (optional, default: initial),
            "extracted_text": str (optional),
            "extracted_value": str (optional),
            "asserted_date": str (optional, YYYY-MM-DD),
            "subjects": list[str] (optional),
        }

    Returns:
        {
            "claim_id": str,
            "event_id": str,
            "status": str,
            "persisted": bool
        }
    """
    # Validate required params
    if "claim_text" not in params:
        return {"error": "Missing required parameter: claim_text"}
    if "source_uri" not in params:
        return {"error": "Missing required parameter: source_uri"}

    # Extract parameters
    claim_text = params["claim_text"]
    source_uri = params["source_uri"]
    claim_type = params.get("claim_type", "factual_claim")
    source_type = params.get("source_type", "primary_source")
    confidence = params.get("confidence", "initial")
    extracted_text = params.get("extracted_text")
    extracted_value = params.get("extracted_value")
    asserted_date = params.get("asserted_date")
    subjects = params.get("subjects", [])

    try:
        # 1. Generate OpenClaims event using existing emit.py
        event = create_event(
            claim_text=claim_text,
            source_uri=source_uri,
            claim_type=claim_type,
            source_type=source_type,
            confidence=confidence,
            extracted_text=extracted_text,
            extracted_value=extracted_value,
            asserted_date=asserted_date,
            subjects=subjects,
            output_file=None,  # Don't write to file, we'll persist to DB
        )

        # 2. Extract data from event
        claim_data = event["claim"]
        source_data = event["source"]
        verification_data = event["verification"]
        emitter_data = event["emitter"]

        claim_id = claim_data["claim_id"]
        event_id = event["event_id"]
        source_id = source_data["source_id"]
        timestamp = event["timestamp"]

        # 3. Persist to database
        db = get_db()

        # Insert/update claim
        db.insert_claim(
            claim_id=claim_id,
            claim_text=claim_data["claim_text"],
            claim_type=claim_data["claim_type"],
            extracted_value=claim_data.get("extracted_value"),
            asserted_date=claim_data["temporal"].get("asserted_date"),
            subjects=claim_data["subjects"],
        )

        # Insert/update source
        db.insert_source(
            source_id=source_id,
            uri=source_data["uri"],
            source_type=source_data["source_type"],
            fetched_at=source_data["fetched_at"],
            metadata={"extracted_text": source_data.get("extracted_text")} if source_data.get("extracted_text") else None,
        )

        # Insert event (always new)
        db.insert_event(
            event_id=event_id,
            event_type=event["event_type"],
            claim_id=claim_id,
            source_id=source_id,
            timestamp=timestamp,
            confidence=verification_data["confidence"],
            lifecycle_status=verification_data["lifecycle_status"],
            method=verification_data["method"],
            emitter_type=emitter_data["agent_type"],
            emitter_id=emitter_data["agent_id"],
            event_data=event,  # Store full event for provenance
        )

        # 4. Return success
        return {
            "claim_id": claim_id,
            "event_id": event_id,
            "status": "emitted",
            "persisted": True,
            "message": f"✓ Claim emitted and persisted: {claim_id}",
        }

    except Exception as e:
        return {
            "error": str(e),
            "persisted": False,
        }


# MCP Tool Schema
TOOL_SCHEMA = {
    "name": "emit_claim",
    "description": "Create and persist a claim.emitted event. Use this when you've identified a factual claim that needs to be tracked and verified.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "claim_text": {
                "type": "string",
                "description": "The factual assertion being made (e.g., 'Lake Powell elevation measured at 3,527.99 feet on May 17, 2026')",
            },
            "source_uri": {
                "type": "string",
                "description": "URL or identifier where claim originated (e.g., 'https://www.usbr.gov/...')",
            },
            "claim_type": {
                "type": "string",
                "enum": ["factual_claim", "statistical_claim", "event_claim"],
                "description": "Type of claim: factual (general assertion), statistical (numerical data), or event (time-bound occurrence)",
                "default": "factual_claim",
            },
            "source_type": {
                "type": "string",
                "enum": ["primary_source", "news_article", "research_paper", "dataset"],
                "description": "Type of source: primary (official/government), news article, research paper, or dataset",
                "default": "primary_source",
            },
            "confidence": {
                "type": "string",
                "enum": ["initial", "low", "medium", "high"],
                "description": "Confidence level in this claim: initial (just emitted), low, medium, or high (verified)",
                "default": "initial",
            },
            "extracted_text": {
                "type": "string",
                "description": "Exact quote from source (if applicable)",
            },
            "extracted_value": {
                "type": "string",
                "description": "Specific numerical value (for statistical claims, e.g., '3527.99')",
            },
            "asserted_date": {
                "type": "string",
                "description": "Date the claim refers to in YYYY-MM-DD format (e.g., '2026-05-17')",
            },
            "subjects": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of subject tags for categorization (e.g., ['Lake Powell', 'reservoir levels', 'USBR'])",
            },
        },
        "required": ["claim_text", "source_uri"],
    },
}
