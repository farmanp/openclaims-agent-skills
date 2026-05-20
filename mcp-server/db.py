"""
OpenClaims MCP Server - Database Layer

Provides SQLite persistence for claims, sources, and events.
Supports analysts, journalists, scientists, and anyone verifying information with LLMs.
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from contextlib import contextmanager
import os


class Database:
    """SQLite database wrapper for OpenClaims events."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file. If None, uses default location.
        """
        if db_path is None:
            # Default to mcp-server/openclaims.db
            db_path = Path(__file__).parent / "openclaims.db"
        else:
            db_path = Path(db_path)

        self.db_path = db_path
        self.schema_path = Path(__file__).parent / "schema.sql"
        self._connection = None

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Return rows as dicts
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def init(self):
        """Initialize database with schema if it doesn't exist."""
        if not self.schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {self.schema_path}")

        with open(self.schema_path) as f:
            schema_sql = f.read()

        with self.get_connection() as conn:
            conn.executescript(schema_sql)

        print(f"✓ Database initialized: {self.db_path}")

    # ============================================================
    # CLAIMS
    # ============================================================

    def insert_claim(
        self,
        claim_id: str,
        claim_text: str,
        claim_type: str,
        extracted_value: Optional[str] = None,
        asserted_date: Optional[str] = None,
        subjects: Optional[List[str]] = None,
    ) -> str:
        """
        Insert or update a claim.

        Args:
            claim_id: Unique claim identifier (clm_*)
            claim_text: Full text of the claim
            claim_type: factual_claim | statistical_claim | event_claim
            extracted_value: Extracted numerical value (for statistical claims)
            asserted_date: Date claim is about (YYYY-MM-DD)
            subjects: List of subject tags

        Returns:
            claim_id
        """
        subjects_json = json.dumps(subjects) if subjects else None

        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO claims
                (claim_id, claim_text, claim_type, extracted_value, asserted_date, subjects)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (claim_id, claim_text, claim_type, extracted_value, asserted_date, subjects_json),
            )

        return claim_id

    def get_claim(self, claim_id: str) -> Optional[Dict[str, Any]]:
        """Get claim by ID."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM claims WHERE claim_id = ?",
                (claim_id,),
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    # ============================================================
    # SOURCES
    # ============================================================

    def insert_source(
        self,
        source_id: str,
        uri: str,
        source_type: str,
        fetched_at: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Insert or update a source.

        Args:
            source_id: Unique source identifier (src_*)
            uri: Source URI/URL
            source_type: primary_source | news_article | research_paper | dataset
            fetched_at: ISO 8601 timestamp when source was accessed
            metadata: Additional source metadata

        Returns:
            source_id
        """
        metadata_json = json.dumps(metadata) if metadata else None

        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO sources
                (source_id, uri, source_type, fetched_at, metadata)
                VALUES (?, ?, ?, ?, ?)
                """,
                (source_id, uri, source_type, fetched_at, metadata_json),
            )

        return source_id

    def get_source(self, source_id: str) -> Optional[Dict[str, Any]]:
        """Get source by ID."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM sources WHERE source_id = ?",
                (source_id,),
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    def get_source_by_uri(self, uri: str) -> Optional[Dict[str, Any]]:
        """Get source by URI."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM sources WHERE uri = ?",
                (uri,),
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None

    # ============================================================
    # EVENTS
    # ============================================================

    def insert_event(
        self,
        event_id: str,
        event_type: str,
        claim_id: str,
        source_id: Optional[str],
        timestamp: str,
        confidence: Optional[str] = None,
        lifecycle_status: Optional[str] = None,
        method: Optional[str] = None,
        emitter_type: Optional[str] = None,
        emitter_id: Optional[str] = None,
        event_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Insert an event (always creates new row - events are immutable).

        Args:
            event_id: Unique event identifier (evt_*)
            event_type: claim.emitted | claim.verified | claim.disputed | claim.retracted
            claim_id: Related claim ID
            source_id: Related source ID (if applicable)
            timestamp: ISO 8601 timestamp
            confidence: initial | low | medium | high
            lifecycle_status: emitted | verified | disputed | retracted
            method: manual_extraction | automated | cross_check
            emitter_type: human | agent | system
            emitter_id: Identifier for emitter
            event_data: Full OpenClaims event JSON

        Returns:
            event_id
        """
        event_data_json = json.dumps(event_data) if event_data else None

        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO events
                (event_id, event_type, claim_id, source_id, timestamp,
                 confidence, lifecycle_status, method, emitter_type, emitter_id, event_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    event_type,
                    claim_id,
                    source_id,
                    timestamp,
                    confidence,
                    lifecycle_status,
                    method,
                    emitter_type,
                    emitter_id,
                    event_data_json,
                ),
            )

        return event_id

    def get_events_for_claim(self, claim_id: str) -> List[Dict[str, Any]]:
        """Get all events for a claim, ordered chronologically."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT e.*, s.uri as source_uri, s.source_type
                FROM events e
                LEFT JOIN sources s ON e.source_id = s.source_id
                WHERE e.claim_id = ?
                ORDER BY e.timestamp ASC
                """,
                (claim_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    # ============================================================
    # QUERIES
    # ============================================================

    def query_claims(
        self,
        claim_type: Optional[str] = None,
        subjects: Optional[List[str]] = None,
        confidence: Optional[str] = None,
        source_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lifecycle_status: Optional[str] = None,
        search_text: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Query claims with filters.

        Returns:
            (results, total_count) tuple
        """
        conditions = []
        params = []

        # Build WHERE clause
        if claim_type:
            conditions.append("c.claim_type = ?")
            params.append(claim_type)

        if subjects:
            # Match any of the provided subjects
            subject_conditions = []
            for subject in subjects:
                subject_conditions.append("c.subjects LIKE ?")
                params.append(f'%"{subject}"%')
            conditions.append(f"({' OR '.join(subject_conditions)})")

        if confidence:
            conditions.append("cs.current_confidence = ?")
            params.append(confidence)

        if source_type:
            conditions.append("cs.primary_source_type = ?")
            params.append(source_type)

        if date_from:
            conditions.append("c.asserted_date >= ?")
            params.append(date_from)

        if date_to:
            conditions.append("c.asserted_date <= ?")
            params.append(date_to)

        if lifecycle_status:
            conditions.append("cs.current_status = ?")
            params.append(lifecycle_status)

        if search_text:
            conditions.append("c.claim_id IN (SELECT claim_id FROM claims_fts WHERE claims_fts MATCH ?)")
            params.append(search_text)

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        # Get total count
        count_query = f"""
            SELECT COUNT(*)
            FROM claims c
            LEFT JOIN claim_current_status cs ON c.claim_id = cs.claim_id
            WHERE {where_clause}
        """

        with self.get_connection() as conn:
            cursor = conn.execute(count_query, params)
            total_count = cursor.fetchone()[0]

            # Get results
            query = f"""
                SELECT
                    c.claim_id,
                    c.claim_text,
                    c.claim_type,
                    c.extracted_value,
                    c.asserted_date,
                    c.subjects,
                    cs.current_confidence as confidence,
                    cs.current_status as lifecycle_status,
                    cs.primary_source_uri as source_uri,
                    cs.primary_source_type as source_type
                FROM claims c
                LEFT JOIN claim_current_status cs ON c.claim_id = cs.claim_id
                WHERE {where_clause}
                ORDER BY c.asserted_date DESC, c.created_at DESC
                LIMIT ? OFFSET ?
            """

            cursor = conn.execute(query, params + [limit, offset])
            results = [dict(row) for row in cursor.fetchall()]

            # Parse subjects JSON
            for result in results:
                if result.get("subjects"):
                    result["subjects"] = json.loads(result["subjects"])

        return results, total_count

    def get_claim_graph(
        self,
        root_claim_id: Optional[str] = None,
        max_depth: int = 2,
        filter_by_subject: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Build graph representation for visualization.

        Returns:
            {"nodes": [...], "edges": [...]}
        """
        nodes = []
        edges = []
        seen_claims = set()
        seen_sources = set()

        with self.get_connection() as conn:
            # If root_claim_id specified, start from there
            if root_claim_id:
                queue = [(root_claim_id, 0)]
            else:
                # Start from all claims
                cursor = conn.execute("SELECT claim_id FROM claims")
                queue = [(row["claim_id"], 0) for row in cursor.fetchall()]

            while queue:
                current_claim_id, depth = queue.pop(0)

                if depth > max_depth:
                    continue

                if current_claim_id in seen_claims:
                    continue

                # Get claim details
                cursor = conn.execute(
                    """
                    SELECT c.*, cs.current_confidence, cs.current_status
                    FROM claims c
                    LEFT JOIN claim_current_status cs ON c.claim_id = cs.claim_id
                    WHERE c.claim_id = ?
                    """,
                    (current_claim_id,),
                )
                claim_row = cursor.fetchone()

                if not claim_row:
                    continue

                claim = dict(claim_row)

                # Filter by subject if requested
                if filter_by_subject:
                    subjects = json.loads(claim.get("subjects", "[]"))
                    if not any(s in filter_by_subject for s in subjects):
                        continue

                # Add claim node
                nodes.append({
                    "id": claim["claim_id"],
                    "type": "claim",
                    "label": claim["claim_text"][:100] + ("..." if len(claim["claim_text"]) > 100 else ""),
                    "claim_type": claim["claim_type"],
                    "confidence": claim.get("current_confidence"),
                    "lifecycle_status": claim.get("current_status"),
                })
                seen_claims.add(current_claim_id)

                # Get sources for this claim
                cursor = conn.execute(
                    """
                    SELECT DISTINCT source_id
                    FROM events
                    WHERE claim_id = ? AND source_id IS NOT NULL
                    """,
                    (current_claim_id,),
                )
                source_ids = [row["source_id"] for row in cursor.fetchall()]

                for source_id in source_ids:
                    if source_id not in seen_sources:
                        # Get source details
                        cursor = conn.execute(
                            "SELECT * FROM sources WHERE source_id = ?",
                            (source_id,),
                        )
                        source_row = cursor.fetchone()
                        if source_row:
                            source = dict(source_row)
                            nodes.append({
                                "id": source["source_id"],
                                "type": "source",
                                "label": source["uri"],
                                "source_type": source["source_type"],
                            })
                            seen_sources.add(source_id)

                    # Add edge: claim -> source
                    edges.append({
                        "source": current_claim_id,
                        "target": source_id,
                        "relationship": "sourced_from",
                    })

                    # Find other claims using this source (for next depth)
                    if depth < max_depth:
                        cursor = conn.execute(
                            """
                            SELECT DISTINCT claim_id
                            FROM events
                            WHERE source_id = ? AND claim_id != ?
                            """,
                            (source_id, current_claim_id),
                        )
                        related_claims = [row["claim_id"] for row in cursor.fetchall()]
                        for related_claim_id in related_claims:
                            if related_claim_id not in seen_claims:
                                queue.append((related_claim_id, depth + 1))

        return {"nodes": nodes, "edges": edges}

    def get_stats(self, group_by: str = "claim_type") -> List[Dict[str, Any]]:
        """
        Get aggregation statistics.

        Args:
            group_by: claim_type | source_type | confidence | lifecycle_status

        Returns:
            List of {group_key, count, pct_high_confidence}
        """
        valid_group_by = ["claim_type", "source_type", "confidence", "lifecycle_status"]
        if group_by not in valid_group_by:
            raise ValueError(f"Invalid group_by: {group_by}. Must be one of {valid_group_by}")

        # Map group_by to actual column
        column_map = {
            "claim_type": "c.claim_type",
            "source_type": "cs.primary_source_type",
            "confidence": "cs.current_confidence",
            "lifecycle_status": "cs.current_status",
        }
        column = column_map[group_by]

        query = f"""
            SELECT
                {column} as group_key,
                COUNT(*) as count,
                AVG(CASE WHEN cs.current_confidence = 'high' THEN 1.0 ELSE 0.0 END) * 100 as pct_high_confidence
            FROM claims c
            LEFT JOIN claim_current_status cs ON c.claim_id = cs.claim_id
            WHERE {column} IS NOT NULL
            GROUP BY {column}
            ORDER BY count DESC
        """

        with self.get_connection() as conn:
            cursor = conn.execute(query)
            return [dict(row) for row in cursor.fetchall()]


# Global database instance
_db_instance: Optional[Database] = None


def get_db() -> Database:
    """Get or create global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
        _db_instance.init()
    return _db_instance


def init_db(db_path: Optional[str] = None):
    """Initialize database (call once at startup)."""
    global _db_instance
    _db_instance = Database(db_path)
    _db_instance.init()
    return _db_instance
