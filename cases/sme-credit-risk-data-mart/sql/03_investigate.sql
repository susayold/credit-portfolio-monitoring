-- Run with sqlite3 against a database produced by build.py --database.
-- Original and reissued are distinct, additive across facilities only.

SELECT snapshot_on, edition, cutoff_at, release_status, held_facilities,
       reported_balance_vnd, reported_utilization, reported_par30, confirmed_breaches
FROM close_summary ORDER BY snapshot_on, edition;

SELECT f.facility_id, f.edition, f.decision_ref, f.limit_effective_on, f.limit_vnd,
       r.opening_vnd, r.drawn_vnd, r.repaid_vnd, r.adjusted_vnd, f.balance_vnd,
       f.control_vnd, r.bridge_diff_vnd, f.variance_vnd, f.excess_vnd, f.dpd, f.alert
FROM facility_position f JOIN monthly_reconciliation r USING(snapshot_key)
WHERE f.snapshot_on='2026-11-30' AND f.facility_id IN ('F001','F002','F003','F004')
ORDER BY f.facility_id, f.edition;

SELECT facility_id, edition, event_id, source_row, version, draw_id, posted_on,
       ingested_at, principal_vnd, evidence_status
FROM case_evidence
WHERE snapshot_on='2026-11-30' AND facility_id IN ('F001','F002')
ORDER BY facility_id, edition, posted_on, source_row;

SELECT group_id, COUNT(DISTINCT obligor_id) AS obligors,
       COUNT(*) AS facilities, SUM(balance_vnd) AS reconciled_balance_vnd
FROM facility_position
WHERE snapshot_on='2026-11-30' AND edition='RESTATED' AND quality_status='KHOP'
GROUP BY group_id ORDER BY reconciled_balance_vnd DESC, group_id;
