PRAGMA foreign_keys = ON;

CREATE TABLE obligor (
    obligor_id TEXT PRIMARY KEY,
    obligor_name TEXT NOT NULL,
    group_id TEXT NOT NULL,
    industry TEXT NOT NULL
) STRICT;
CREATE TABLE facility (
    facility_id TEXT PRIMARY KEY,
    obligor_id TEXT NOT NULL REFERENCES obligor,
    branch TEXT NOT NULL,
    opened_on TEXT NOT NULL
) STRICT;
CREATE TABLE limit_history (
    facility_id TEXT NOT NULL REFERENCES facility,
    effective_on TEXT NOT NULL,
    known_at TEXT NOT NULL,
    limit_vnd INTEGER NOT NULL CHECK (limit_vnd >= 0),
    decision_ref TEXT NOT NULL,
    PRIMARY KEY (facility_id, effective_on, known_at)
) STRICT;
CREATE TABLE draw (
    draw_id TEXT PRIMARY KEY,
    facility_id TEXT NOT NULL REFERENCES facility,
    opened_on TEXT NOT NULL,
    due_on TEXT NOT NULL CHECK (due_on >= opened_on)
) STRICT;
CREATE TABLE event_feed (
    source_row TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    draw_id TEXT NOT NULL REFERENCES draw,
    posted_on TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('DRAW', 'REPAY', 'ADJUST')),
    principal_vnd INTEGER NOT NULL,
    CHECK ((kind = 'DRAW' AND principal_vnd > 0)
        OR (kind = 'REPAY' AND principal_vnd < 0)
        OR (kind = 'ADJUST' AND principal_vnd <> 0))
) STRICT;
CREATE TABLE calendar (
    snapshot_on TEXT NOT NULL,
    edition TEXT NOT NULL CHECK (edition IN ('ORIGINAL', 'RESTATED')),
    cutoff_at TEXT NOT NULL,
    is_close INTEGER NOT NULL CHECK (is_close IN (0, 1)),
    PRIMARY KEY (snapshot_on, edition)
) STRICT;
CREATE TABLE finance_control (
    snapshot_on TEXT NOT NULL,
    facility_id TEXT NOT NULL REFERENCES facility,
    available_at TEXT NOT NULL,
    control_vnd INTEGER NOT NULL CHECK (control_vnd >= 0),
    PRIMARY KEY (snapshot_on, facility_id)
) STRICT;
CREATE TABLE collateral_snapshot (
    snapshot_on TEXT NOT NULL,
    facility_id TEXT NOT NULL REFERENCES facility,
    allocated_eligible_vnd INTEGER NOT NULL CHECK (allocated_eligible_vnd >= 0),
    PRIMARY KEY (snapshot_on, facility_id)
) STRICT;

CREATE INDEX event_ingest ON event_feed(ingested_at, event_id, version);
CREATE INDEX draw_facility ON draw(facility_id, opened_on);
CREATE INDEX limit_effective ON limit_history(facility_id, effective_on, known_at);
