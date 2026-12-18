-- Select versions as known at each system cutoff BEFORE applying the economic date.
-- An exact replay of a version is harmless. The build rejects conflicting same-version payloads.
CREATE TABLE known_events AS
WITH ranked AS (
    SELECT c.snapshot_on, c.edition, c.cutoff_at, e.*,
           row_number() OVER (
               PARTITION BY c.snapshot_on, c.edition, e.event_id
               ORDER BY e.version DESC, e.ingested_at, e.source_row
           ) AS selection_order
    FROM calendar c JOIN event_feed e ON e.ingested_at <= c.cutoff_at
)
SELECT snapshot_on, edition, cutoff_at, source_row, event_id, version,
       draw_id, posted_on, ingested_at, kind, principal_vnd
FROM ranked WHERE selection_order = 1 AND posted_on <= snapshot_on;

CREATE INDEX known_draw ON known_events(snapshot_on, edition, draw_id);
CREATE INDEX known_event ON known_events(snapshot_on, edition, event_id);

CREATE TABLE draw_position AS
SELECT e.snapshot_on, e.edition, d.facility_id, e.draw_id, d.due_on,
       SUM(e.principal_vnd) AS balance_vnd
FROM known_events e JOIN draw d USING(draw_id)
GROUP BY e.snapshot_on, e.edition, d.facility_id, e.draw_id, d.due_on;

CREATE INDEX draw_position_facility ON draw_position(snapshot_on, edition, facility_id);

CREATE TABLE facility_position AS
WITH limits AS (
    SELECT c.snapshot_on, c.edition, l.facility_id, l.limit_vnd, l.effective_on, l.decision_ref,
           row_number() OVER (
               PARTITION BY c.snapshot_on, c.edition, l.facility_id
               ORDER BY l.effective_on DESC, l.known_at DESC
           ) AS selection_order
    FROM calendar c
    JOIN limit_history l ON l.effective_on <= c.snapshot_on AND l.known_at <= c.cutoff_at
), balances AS (
    SELECT snapshot_on, edition, facility_id, SUM(balance_vnd) AS balance_vnd,
           MAX(CASE WHEN balance_vnd > 0
                   THEN MAX(0, CAST(julianday(snapshot_on) - julianday(due_on) AS INTEGER))
                   ELSE 0 END) AS dpd
    FROM draw_position GROUP BY snapshot_on, edition, facility_id
), balances_and_limits AS (
    SELECT c.snapshot_on || '|' || c.edition || '|' || f.facility_id AS snapshot_key,
           c.snapshot_on, c.edition, c.cutoff_at, c.is_close, f.facility_id,
           o.obligor_id, o.obligor_name, o.group_id, o.industry, f.branch,
           COALESCE(b.balance_vnd, 0) AS balance_vnd, COALESCE(b.dpd, 0) AS dpd,
           l.limit_vnd, l.effective_on AS limit_effective_on, l.decision_ref,
           fc.control_vnd, col.allocated_eligible_vnd
    FROM calendar c JOIN facility f ON f.opened_on <= c.snapshot_on
    JOIN obligor o USING(obligor_id)
    LEFT JOIN balances b USING(snapshot_on, edition, facility_id)
    LEFT JOIN limits l ON l.snapshot_on=c.snapshot_on AND l.edition=c.edition
                      AND l.facility_id=f.facility_id AND l.selection_order=1
    LEFT JOIN finance_control fc ON fc.snapshot_on=c.snapshot_on AND fc.facility_id=f.facility_id
                                AND fc.available_at <= c.cutoff_at
    LEFT JOIN collateral_snapshot col ON col.snapshot_on=c.snapshot_on AND col.facility_id=f.facility_id
), quality AS (
    SELECT *,
           CASE WHEN limit_vnd IS NULL THEN 'THIEU_HAN_MUC'
                WHEN is_close=0 THEN 'TAM_TINH'
                WHEN control_vnd IS NULL THEN 'THIEU_SO_DOI_SOAT'
                WHEN balance_vnd <> control_vnd THEN 'LECH_SO_DU'
                ELSE 'KHOP' END AS quality_status,
           balance_vnd - control_vnd AS variance_vnd,
           CASE WHEN limit_vnd IS NOT NULL THEN MAX(0, balance_vnd - limit_vnd) END AS excess_vnd,
           CASE WHEN limit_vnd > 0 THEN CAST(balance_vnd AS REAL)/limit_vnd END AS utilization,
           CASE WHEN dpd >= 30 THEN balance_vnd ELSE 0 END AS dpd30_vnd
    FROM balances_and_limits
)
SELECT *,
       CASE WHEN quality_status IN ('THIEU_HAN_MUC', 'THIEU_SO_DOI_SOAT', 'LECH_SO_DU') THEN 'DATA_HOLD'
            WHEN quality_status='TAM_TINH' THEN 'PROVISIONAL'
            WHEN excess_vnd > 0 THEN 'LIMIT_BREACH'
            WHEN dpd >= 30 THEN 'DPD30'
            WHEN utilization >= 0.85 THEN 'WATCH'
            ELSE 'OK' END AS alert
FROM quality;

CREATE UNIQUE INDEX facility_snapshot ON facility_position(snapshot_on, edition, facility_id);
CREATE UNIQUE INDEX facility_snapshot_key ON facility_position(snapshot_key);

-- Independently bridge the calendar month using the same information cutoff.
-- Opening is a sum of events before this month, not a prior report from another cutoff.
CREATE VIEW monthly_reconciliation AS
WITH movements AS (
    SELECT e.snapshot_on, e.edition, d.facility_id,
           SUM(CASE WHEN e.posted_on < date(e.snapshot_on,'start of month') THEN e.principal_vnd ELSE 0 END) AS opening_vnd,
           SUM(CASE WHEN e.posted_on >= date(e.snapshot_on,'start of month') AND e.kind='DRAW' THEN e.principal_vnd ELSE 0 END) AS drawn_vnd,
           SUM(CASE WHEN e.posted_on >= date(e.snapshot_on,'start of month') AND e.kind='REPAY' THEN -e.principal_vnd ELSE 0 END) AS repaid_vnd,
           SUM(CASE WHEN e.posted_on >= date(e.snapshot_on,'start of month') AND e.kind='ADJUST' THEN e.principal_vnd ELSE 0 END) AS adjusted_vnd
    FROM known_events e JOIN draw d USING(draw_id)
    JOIN calendar c USING(snapshot_on, edition)
    WHERE c.is_close=1
    GROUP BY e.snapshot_on, e.edition, d.facility_id
)
SELECT f.snapshot_key, f.snapshot_on, f.edition, f.facility_id,
       COALESCE(m.opening_vnd,0) AS opening_vnd,
       COALESCE(m.drawn_vnd,0) AS drawn_vnd,
       COALESCE(m.repaid_vnd,0) AS repaid_vnd,
       COALESCE(m.adjusted_vnd,0) AS adjusted_vnd,
       f.balance_vnd, f.control_vnd, f.variance_vnd,
       COALESCE(m.opening_vnd,0)+COALESCE(m.drawn_vnd,0)
       -COALESCE(m.repaid_vnd,0)+COALESCE(m.adjusted_vnd,0)-f.balance_vnd AS bridge_diff_vnd,
       f.quality_status
FROM facility_position f
LEFT JOIN movements m USING(snapshot_on, edition, facility_id)
WHERE f.is_close=1;

-- Headline ratios remain blank for any edition that has an unreconciled facility.
CREATE VIEW close_summary AS
WITH totals AS (
    SELECT snapshot_on, edition, cutoff_at,
           count(*) AS facilities,
           SUM(CASE WHEN quality_status <> 'KHOP' THEN 1 ELSE 0 END) AS held_facilities,
           SUM(balance_vnd) AS working_balance_vnd, SUM(limit_vnd) AS working_limit_vnd,
           SUM(dpd30_vnd) AS working_dpd30_vnd,
           SUM(CASE WHEN alert='LIMIT_BREACH' THEN 1 ELSE 0 END) AS confirmed_breaches,
           SUM(CASE WHEN alert='LIMIT_BREACH' THEN excess_vnd ELSE 0 END) AS confirmed_excess_vnd
    FROM facility_position WHERE is_close=1 GROUP BY snapshot_on, edition, cutoff_at
)
SELECT *,
       CASE WHEN held_facilities > 0 THEN 'HOLD' ELSE 'READY' END AS release_status,
       CASE WHEN held_facilities = 0 THEN working_balance_vnd END AS reported_balance_vnd,
       CASE WHEN held_facilities = 0 AND working_limit_vnd > 0
            THEN CAST(working_balance_vnd AS REAL)/working_limit_vnd END AS reported_utilization,
       CASE WHEN held_facilities = 0 AND working_balance_vnd > 0
            THEN CAST(working_dpd30_vnd AS REAL)/working_balance_vnd END AS reported_par30
FROM totals;

CREATE VIEW case_evidence AS
WITH historical_evidence AS (
    SELECT f.snapshot_key, f.snapshot_on, f.edition, f.facility_id, e.source_row,
           e.event_id, e.version, e.draw_id, e.posted_on, e.ingested_at, e.kind, e.principal_vnd,
           CASE WHEN a.event_id IS NOT NULL THEN 'INCLUDED'
                WHEN e.ingested_at > f.cutoff_at THEN 'AFTER_CUTOFF'
                WHEN EXISTS (
                    SELECT 1 FROM event_feed v WHERE v.event_id=e.event_id
                        AND v.ingested_at <= f.cutoff_at AND v.version > e.version
                ) THEN 'SUPERSEDED'
                ELSE 'DUPLICATE_REPLAY' END AS evidence_status
    FROM facility_position f
    JOIN draw d ON d.facility_id=f.facility_id
    JOIN event_feed e ON e.draw_id=d.draw_id AND e.posted_on <= f.snapshot_on
    LEFT JOIN known_events a ON a.snapshot_on=f.snapshot_on AND a.edition=f.edition
                            AND a.source_row=e.source_row
    WHERE f.is_close=1
      AND (e.posted_on >= date(f.snapshot_on,'start of month') OR f.facility_id IN ('F001','F002','F003'))
), superseded_context AS (
    SELECT DISTINCT snapshot_key, event_id, draw_id FROM historical_evidence
    WHERE evidence_status='SUPERSEDED'
)
SELECT * FROM historical_evidence
UNION ALL
-- Only explain an already displayed older row, with the one version the
-- balance mart would select at this cutoff before testing the posting date.
SELECT f.snapshot_key, f.snapshot_on, f.edition, f.facility_id, e.source_row,
       e.event_id, e.version, e.draw_id, e.posted_on, e.ingested_at, e.kind, e.principal_vnd,
       'SUPERSEDING_VERSION_POSTED_AFTER_SNAPSHOT' AS evidence_status
FROM superseded_context h
JOIN facility_position f USING(snapshot_key)
JOIN event_feed e ON e.source_row = (
    SELECT v.source_row FROM event_feed v
    WHERE v.event_id=h.event_id AND v.ingested_at <= f.cutoff_at
    ORDER BY v.version DESC, v.ingested_at, v.source_row
    LIMIT 1
)
WHERE e.posted_on > f.snapshot_on AND e.draw_id=h.draw_id;
