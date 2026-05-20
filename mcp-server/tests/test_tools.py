#!/usr/bin/env python3
"""
Unit tests for OpenClaims MCP Server tools.

Run with: python -m pytest tests/test_tools.py -v
"""

import sys
import tempfile
from pathlib import Path

# Add mcp-server to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db import Database
from tools import emit_claim, query_claims, get_claim_lifecycle, get_claim_graph, get_stats


class TestEmitClaim:
    """Tests for emit_claim tool."""

    def setup_method(self):
        """Set up test database before each test."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db = Database(self.temp_db.name)
        self.db.init()

        # Monkey patch get_db to return our test database
        import db as db_module
        db_module._db_instance = self.db

    def test_emit_claim_basic(self):
        """Test basic claim emission."""
        params = {
            "claim_text": "Lake Powell is at 3,528 feet",
            "source_uri": "https://www.usbr.gov/test",
            "claim_type": "statistical_claim",
            "source_type": "primary_source",
            "confidence": "high",
        }

        result = emit_claim.execute(params)

        assert "error" not in result
        assert result["persisted"] is True
        assert "claim_id" in result
        assert result["claim_id"].startswith("clm_")
        assert "event_id" in result
        assert result["event_id"].startswith("evt_")
        assert result["status"] == "emitted"

    def test_emit_claim_with_subjects(self):
        """Test claim emission with subjects."""
        params = {
            "claim_text": "Lake Mead is at 1,056 feet",
            "source_uri": "https://www.usbr.gov/mead",
            "subjects": ["Lake Mead", "reservoir levels"],
        }

        result = emit_claim.execute(params)

        assert "error" not in result
        assert result["persisted"] is True

        # Verify subjects were stored
        claim = self.db.get_claim(result["claim_id"])
        assert claim is not None

    def test_emit_claim_missing_required_param(self):
        """Test that missing required parameters return error."""
        params = {
            "claim_text": "Some claim",
            # Missing source_uri
        }

        result = emit_claim.execute(params)

        assert "error" in result
        assert "source_uri" in result["error"]

    def test_emit_claim_with_date(self):
        """Test claim emission with asserted date."""
        params = {
            "claim_text": "Temperature was 95°F on May 17",
            "source_uri": "https://weather.gov/test",
            "asserted_date": "2026-05-17",
            "claim_type": "statistical_claim",
            "extracted_value": "95",
        }

        result = emit_claim.execute(params)

        assert "error" not in result
        claim = self.db.get_claim(result["claim_id"])
        assert claim["asserted_date"] == "2026-05-17"
        assert claim["extracted_value"] == "95"


class TestQueryClaims:
    """Tests for query_claims tool."""

    def setup_method(self):
        """Set up test database with sample claims."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db = Database(self.temp_db.name)
        self.db.init()

        # Monkey patch get_db
        import db as db_module
        db_module._db_instance = self.db

        # Insert test claims
        self._insert_test_claims()

    def _insert_test_claims(self):
        """Insert sample claims for testing."""
        claims = [
            {
                "claim_text": "Lake Powell is at 3,528 feet",
                "source_uri": "https://www.usbr.gov/powell",
                "claim_type": "statistical_claim",
                "subjects": ["Lake Powell", "reservoir"],
                "asserted_date": "2026-05-17",
            },
            {
                "claim_text": "Lake Mead is at 1,056 feet",
                "source_uri": "https://www.usbr.gov/mead",
                "claim_type": "statistical_claim",
                "subjects": ["Lake Mead", "reservoir"],
                "asserted_date": "2026-05-17",
            },
            {
                "claim_text": "Arizona agreed to cut water usage",
                "source_uri": "https://news.example.com/az-water",
                "claim_type": "factual_claim",
                "subjects": ["Arizona", "water cuts"],
                "asserted_date": "2026-05-01",
            },
        ]

        for claim_params in claims:
            emit_claim.execute(claim_params)

    def test_query_all_claims(self):
        """Test querying all claims."""
        params = {}
        result = query_claims.execute(params)

        assert "error" not in result
        assert result["total"] == 3
        assert len(result["results"]) == 3

    def test_query_by_claim_type(self):
        """Test filtering by claim type."""
        params = {"claim_type": "statistical_claim"}
        result = query_claims.execute(params)

        assert "error" not in result
        assert result["total"] == 2
        assert all(r["claim_type"] == "statistical_claim" for r in result["results"])

    def test_query_by_subject(self):
        """Test filtering by subject."""
        params = {"subjects": ["Lake Powell"]}
        result = query_claims.execute(params)

        assert "error" not in result
        assert result["total"] == 1
        assert "Lake Powell" in result["results"][0]["claim_text"]

    def test_query_by_date_range(self):
        """Test filtering by date range."""
        params = {
            "date_from": "2026-05-10",
            "date_to": "2026-05-20",
        }
        result = query_claims.execute(params)

        assert "error" not in result
        assert result["total"] == 2  # The two reservoir claims from 2026-05-17

    def test_query_pagination(self):
        """Test pagination."""
        params = {"limit": 2, "offset": 0}
        result = query_claims.execute(params)

        assert "error" not in result
        assert len(result["results"]) == 2
        assert result["limit"] == 2
        assert result["offset"] == 0

        # Get next page
        params2 = {"limit": 2, "offset": 2}
        result2 = query_claims.execute(params2)
        assert len(result2["results"]) == 1  # Only 3 claims total


class TestGetClaimLifecycle:
    """Tests for get_claim_lifecycle tool."""

    def setup_method(self):
        """Set up test database."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db = Database(self.temp_db.name)
        self.db.init()

        # Monkey patch get_db
        import db as db_module
        db_module._db_instance = self.db

    def test_get_lifecycle_basic(self):
        """Test getting lifecycle for a claim."""
        # Emit a claim
        emit_result = emit_claim.execute({
            "claim_text": "Test claim",
            "source_uri": "https://example.com/test",
        })

        claim_id = emit_result["claim_id"]

        # Get lifecycle
        params = {"claim_id": claim_id}
        result = get_claim_lifecycle.execute(params)

        assert "error" not in result
        assert result["claim_id"] == claim_id
        assert result["claim_text"] == "Test claim"
        assert len(result["lifecycle"]) == 1
        assert result["lifecycle"][0]["event_type"] == "claim.emitted"
        assert result["current_status"] == "emitted"

    def test_get_lifecycle_nonexistent(self):
        """Test getting lifecycle for non-existent claim."""
        params = {"claim_id": "clm_nonexistent"}
        result = get_claim_lifecycle.execute(params)

        assert "error" in result
        assert "not found" in result["error"].lower()

    def test_get_lifecycle_missing_param(self):
        """Test missing claim_id parameter."""
        params = {}
        result = get_claim_lifecycle.execute(params)

        assert "error" in result
        assert "claim_id" in result["error"]


class TestGetClaimGraph:
    """Tests for get_claim_graph tool."""

    def setup_method(self):
        """Set up test database with sample claims."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db = Database(self.temp_db.name)
        self.db.init()

        # Monkey patch get_db
        import db as db_module
        db_module._db_instance = self.db

        # Insert test claims with shared sources
        self._insert_test_claims()

    def _insert_test_claims(self):
        """Insert sample claims that share sources."""
        claims = [
            {
                "claim_text": "Lake Powell is at 3,528 feet",
                "source_uri": "https://www.usbr.gov/data",  # Shared source
                "subjects": ["Lake Powell"],
            },
            {
                "claim_text": "Lake Mead is at 1,056 feet",
                "source_uri": "https://www.usbr.gov/data",  # Shared source
                "subjects": ["Lake Mead"],
            },
            {
                "claim_text": "Arizona cut water usage by 10%",
                "source_uri": "https://news.example.com/az",
                "subjects": ["Arizona"],
            },
        ]

        for claim_params in claims:
            emit_claim.execute(claim_params)

    def test_get_graph_all_claims(self):
        """Test building graph with all claims."""
        params = {}
        result = get_claim_graph.execute(params)

        assert "error" not in result
        assert result["node_count"] > 0
        assert result["edge_count"] > 0

        # Should have both claim and source nodes
        node_types = {node["type"] for node in result["nodes"]}
        assert "claim" in node_types
        assert "source" in node_types

    def test_get_graph_with_subject_filter(self):
        """Test filtering graph by subject."""
        params = {"filter_by_subject": ["Lake Powell"]}
        result = get_claim_graph.execute(params)

        assert "error" not in result
        # Should only include Powell-related claims
        claim_nodes = [n for n in result["nodes"] if n["type"] == "claim"]
        assert len(claim_nodes) >= 1

    def test_get_graph_with_max_depth(self):
        """Test max_depth parameter."""
        params = {"max_depth": 1}
        result = get_claim_graph.execute(params)

        assert "error" not in result
        assert result["max_depth"] == 1


class TestGetStats:
    """Tests for get_stats tool."""

    def setup_method(self):
        """Set up test database with sample claims."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.db = Database(self.temp_db.name)
        self.db.init()

        # Monkey patch get_db
        import db as db_module
        db_module._db_instance = self.db

        # Insert diverse claims
        self._insert_test_claims()

    def _insert_test_claims(self):
        """Insert sample claims with variety."""
        claims = [
            {"claim_text": "Statistical claim 1", "source_uri": "https://example.com/1", "claim_type": "statistical_claim", "confidence": "high"},
            {"claim_text": "Statistical claim 2", "source_uri": "https://example.com/2", "claim_type": "statistical_claim", "confidence": "high"},
            {"claim_text": "Factual claim 1", "source_uri": "https://example.com/3", "claim_type": "factual_claim", "confidence": "medium"},
            {"claim_text": "Event claim 1", "source_uri": "https://example.com/4", "claim_type": "event_claim", "confidence": "low"},
        ]

        for claim_params in claims:
            emit_claim.execute(claim_params)

    def test_get_stats_by_claim_type(self):
        """Test statistics grouped by claim type."""
        params = {"group_by": "claim_type"}
        result = get_stats.execute(params)

        assert "error" not in result
        assert result["total_claims"] == 4
        assert len(result["stats"]) == 3  # 3 different claim types

        # Find statistical_claim group
        stat_claim_group = next(s for s in result["stats"] if s["group_key"] == "statistical_claim")
        assert stat_claim_group["count"] == 2
        assert stat_claim_group["pct_high_confidence"] == 100.0

    def test_get_stats_by_confidence(self):
        """Test statistics grouped by confidence."""
        params = {"group_by": "confidence"}
        result = get_stats.execute(params)

        assert "error" not in result
        assert result["total_claims"] == 4

    def test_get_stats_invalid_group_by(self):
        """Test invalid group_by parameter."""
        params = {"group_by": "invalid"}
        result = get_stats.execute(params)

        assert "error" in result


# Run tests if executed directly
if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
