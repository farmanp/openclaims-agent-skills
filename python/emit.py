#!/usr/bin/env python3
"""
Emit OpenClaims events for factual claims.

Usage:
    python emit.py \\
      --claim-text "Lake Powell is at 3,528 feet" \\
      --source-uri "https://www.usbr.gov/..." \\
      --output claims.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import hashlib


def generate_claim_id(claim_text: str, source_uri: str) -> str:
    """Generate unique claim ID from text + source."""
    content = f"{claim_text}::{source_uri}"
    hash_digest = hashlib.sha256(content.encode()).hexdigest()[:12]
    return f"clm_{hash_digest}"


def generate_event_id() -> str:
    """Generate unique event ID."""
    timestamp = datetime.now(timezone.utc).isoformat()
    hash_digest = hashlib.sha256(timestamp.encode()).hexdigest()[:12]
    return f"evt_{hash_digest}"


def generate_source_id(source_uri: str) -> str:
    """Generate source ID from URI."""
    hash_digest = hashlib.sha256(source_uri.encode()).hexdigest()[:12]
    return f"src_{hash_digest}"


def emit_claim(
    claim_text: str,
    source_uri: str,
    claim_type: str = "factual_claim",
    source_type: str = "primary_source",
    confidence: str = "initial",
    extracted_text: Optional[str] = None,
    extracted_value: Optional[str] = None,
    asserted_date: Optional[str] = None,
    subjects: Optional[list[str]] = None,
    output_file: Optional[Path] = None,
) -> dict:
    """
    Emit a claim.emitted OpenClaims event.

    Args:
        claim_text: The factual assertion being made
        source_uri: URL or identifier where claim originated
        claim_type: Type of claim (factual_claim, statistical_claim, event_claim)
        source_type: Type of source (primary_source, news_article, research_paper, dataset)
        confidence: Confidence level (initial, low, medium, high)
        extracted_text: Exact quote from source (if applicable)
        extracted_value: Specific numerical value (if statistical claim)
        asserted_date: Date claim refers to (YYYY-MM-DD format)
        subjects: List of subject tags
        output_file: Path to write JSON output

    Returns:
        OpenClaims event dict
    """

    now = datetime.now(timezone.utc)

    event = {
        "event_type": "claim.emitted",
        "event_id": generate_event_id(),
        "timestamp": now.isoformat(),
        "claim": {
            "claim_id": generate_claim_id(claim_text, source_uri),
            "claim_text": claim_text,
            "claim_type": claim_type,
            "subjects": subjects or [],
            "temporal": {
                "asserted_date": asserted_date,
                "valid_from": asserted_date,
                "valid_until": None
            }
        },
        "source": {
            "source_id": generate_source_id(source_uri),
            "uri": source_uri,
            "source_type": source_type,
            "fetched_at": now.isoformat()
        },
        "verification": {
            "confidence": confidence,
            "method": "manual_extraction",
            "lifecycle_status": "emitted"
        },
        "emitter": {
            "agent_type": "human",
            "agent_id": "openclaims-agent-skills"
        }
    }

    # Add optional fields
    if extracted_text:
        event["source"]["extracted_text"] = extracted_text

    if extracted_value:
        event["claim"]["extracted_value"] = extracted_value

    # Write to file if specified
    if output_file:
        output_file = Path(output_file)

        # Load existing events if file exists
        events = []
        if output_file.exists():
            with open(output_file, 'r') as f:
                existing = json.load(f)
                # Handle both single event and array of events
                if isinstance(existing, list):
                    events = existing
                else:
                    events = [existing]

        # Append new event
        events.append(event)

        # Write back
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(events, f, indent=2)

        print(f"✓ Emitted claim: {event['claim']['claim_id']}")
        print(f"✓ Written to: {output_file}")

    return event


def main():
    parser = argparse.ArgumentParser(
        description="Emit OpenClaims events for factual claims"
    )
    parser.add_argument("--claim-text", required=True, help="The factual assertion")
    parser.add_argument("--source-uri", required=True, help="Source URL or identifier")
    parser.add_argument("--claim-type", default="factual_claim",
                       choices=["factual_claim", "statistical_claim", "event_claim"],
                       help="Type of claim")
    parser.add_argument("--source-type", default="primary_source",
                       choices=["primary_source", "news_article", "research_paper", "dataset"],
                       help="Type of source")
    parser.add_argument("--confidence", default="initial",
                       choices=["initial", "low", "medium", "high"],
                       help="Confidence level")
    parser.add_argument("--extracted-text", help="Exact quote from source")
    parser.add_argument("--extracted-value", help="Specific numerical value")
    parser.add_argument("--asserted-date", help="Date claim refers to (YYYY-MM-DD)")
    parser.add_argument("--subjects", nargs="+", help="Subject tags")
    parser.add_argument("--output", "-o", required=True, help="Output JSON file")
    parser.add_argument("--pretty", action="store_true", help="Pretty print to stdout")

    args = parser.parse_args()

    event = emit_claim(
        claim_text=args.claim_text,
        source_uri=args.source_uri,
        claim_type=args.claim_type,
        source_type=args.source_type,
        confidence=args.confidence,
        extracted_text=args.extracted_text,
        extracted_value=args.extracted_value,
        asserted_date=args.asserted_date,
        subjects=args.subjects,
        output_file=Path(args.output)
    )

    if args.pretty:
        print("\nEvent structure:")
        print(json.dumps(event, indent=2))


if __name__ == "__main__":
    main()
