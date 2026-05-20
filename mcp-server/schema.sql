-- OpenClaims MCP Server Database Schema
-- SQLite schema for claims, sources, and events

-- Claims: The factual assertions
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,              -- clm_abc123 (deterministic hash)
    claim_text TEXT NOT NULL,               -- Full claim text
    claim_type TEXT NOT NULL,               -- factual_claim, statistical_claim, event_claim
    extracted_value TEXT,                   -- For statistical claims (e.g., "3527.99")
    asserted_date DATE,                     -- Date the claim is about (YYYY-MM-DD)
    subjects TEXT,                          -- JSON array of subjects ["Lake Powell", "reservoir levels"]
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_claims_type ON claims(claim_type);
CREATE INDEX IF NOT EXISTS idx_claims_date ON claims(asserted_date);

-- Full-text search on claim text and subjects
CREATE VIRTUAL TABLE IF NOT EXISTS claims_fts USING fts5(
    claim_id UNINDEXED,
    claim_text,
    subjects,
    content=claims,
    content_rowid=rowid
);

-- Triggers to keep FTS index in sync
CREATE TRIGGER IF NOT EXISTS claims_fts_insert AFTER INSERT ON claims BEGIN
    INSERT INTO claims_fts(rowid, claim_id, claim_text, subjects)
    VALUES (new.rowid, new.claim_id, new.claim_text, new.subjects);
END;

CREATE TRIGGER IF NOT EXISTS claims_fts_delete AFTER DELETE ON claims BEGIN
    DELETE FROM claims_fts WHERE rowid = old.rowid;
END;

CREATE TRIGGER IF NOT EXISTS claims_fts_update AFTER UPDATE ON claims BEGIN
    DELETE FROM claims_fts WHERE rowid = old.rowid;
    INSERT INTO claims_fts(rowid, claim_id, claim_text, subjects)
    VALUES (new.rowid, new.claim_id, new.claim_text, new.subjects);
END;

-- Sources: Where information comes from
CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,             -- src_abc123 (deterministic hash of URI)
    uri TEXT NOT NULL UNIQUE,               -- Full URL or document identifier
    source_type TEXT NOT NULL,              -- primary_source, news_article, research_paper, dataset
    fetched_at TIMESTAMP,                   -- When source was first accessed
    metadata TEXT,                          -- JSON object for additional source info
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for source queries
CREATE INDEX IF NOT EXISTS idx_sources_type ON sources(source_type);
CREATE INDEX IF NOT EXISTS idx_sources_uri ON sources(uri);

-- Events: Immutable provenance log
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,              -- evt_abc123 (timestamp-based)
    event_type TEXT NOT NULL,               -- claim.emitted, claim.verified, claim.disputed, claim.retracted
    claim_id TEXT NOT NULL,                 -- Which claim this event is about
    source_id TEXT,                         -- Which source (if applicable)
    timestamp TIMESTAMP NOT NULL,           -- When the event occurred (ISO 8601)
    confidence TEXT,                        -- initial, low, medium, high
    lifecycle_status TEXT,                  -- emitted, verified, disputed, retracted
    method TEXT,                            -- manual_extraction, automated, cross_check
    emitter_type TEXT,                      -- human, agent, system
    emitter_id TEXT,                        -- Identifier for who/what emitted
    event_data TEXT,                        -- Full OpenClaims event JSON (for provenance)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (claim_id) REFERENCES claims(claim_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(source_id) ON DELETE SET NULL
);

-- Indexes for event queries
CREATE INDEX IF NOT EXISTS idx_events_claim ON events(claim_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);
CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
CREATE INDEX IF NOT EXISTS idx_events_lifecycle ON events(lifecycle_status);

-- View: Latest status for each claim (useful for queries)
CREATE VIEW IF NOT EXISTS claim_current_status AS
SELECT
    c.claim_id,
    c.claim_text,
    c.claim_type,
    c.extracted_value,
    c.asserted_date,
    c.subjects,
    c.created_at,
    e.event_type as latest_event_type,
    e.confidence as current_confidence,
    e.lifecycle_status as current_status,
    e.timestamp as last_updated,
    s.uri as primary_source_uri,
    s.source_type as primary_source_type
FROM claims c
LEFT JOIN events e ON c.claim_id = e.claim_id
LEFT JOIN sources s ON e.source_id = s.source_id
WHERE e.event_id = (
    SELECT event_id
    FROM events
    WHERE claim_id = c.claim_id
    ORDER BY timestamp DESC
    LIMIT 1
)
OR e.event_id IS NULL;

-- View: Claim-Source relationships for graph queries
CREATE VIEW IF NOT EXISTS claim_source_graph AS
SELECT DISTINCT
    e.claim_id,
    e.source_id,
    c.claim_text,
    c.claim_type,
    s.uri,
    s.source_type,
    e.confidence,
    e.lifecycle_status
FROM events e
JOIN claims c ON e.claim_id = c.claim_id
LEFT JOIN sources s ON e.source_id = s.source_id
WHERE e.source_id IS NOT NULL;
