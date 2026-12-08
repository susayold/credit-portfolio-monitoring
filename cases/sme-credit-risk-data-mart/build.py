"""Build and verify the SME mart and the native Power BI project."""
from __future__ import annotations

import argparse
import csv
import filecmp
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from generate_data import HEADERS, generate, write_csv
from powerbi_project import build_project

ROOT = Path(__file__).resolve().parent
EXPORTS = {
    "snapshots": """SELECT f.*, r.opening_vnd, r.drawn_vnd, r.repaid_vnd, r.adjusted_vnd, r.bridge_diff_vnd
        FROM facility_position f JOIN monthly_reconciliation r USING(snapshot_key)
        ORDER BY f.snapshot_on, f.edition, f.facility_id""",
    "close_summary": "SELECT * FROM close_summary ORDER BY snapshot_on, edition",
    "evidence": "SELECT * FROM case_evidence ORDER BY snapshot_on, edition, facility_id, posted_on, source_row",
    "group_exposure": """SELECT snapshot_on, edition, group_id, COUNT(DISTINCT obligor_id) AS obligors,
           COUNT(*) AS facilities, SUM(balance_vnd) AS working_balance_vnd,
           SUM(CASE WHEN quality_status <> 'KHOP' THEN 1 ELSE 0 END) AS held_facilities,
           CASE WHEN MIN(quality_status='KHOP')=1 THEN SUM(balance_vnd) END AS reconciled_balance_vnd
        FROM facility_position WHERE is_close=1 GROUP BY snapshot_on, edition, group_id
        ORDER BY snapshot_on, edition, group_id""",
}


def read_sources(root, db):
    db.executescript((ROOT / "sql/01_schema.sql").read_text(encoding="utf-8"))
    with db:
        for table, columns in HEADERS.items():
            with (root / f"{table}.csv").open(encoding="utf-8", newline="") as file:
                reader = csv.reader(file)
                if tuple(next(reader)) != columns:
                    raise ValueError(f"Wrong source columns: {table}")
                db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in columns)})", reader)


def require_zero(db, query, message):
    match = db.execute(query).fetchone()
    if match is not None:
        raise ValueError(f"{message}: {tuple(match)}")


def run_mart(db):
    require_zero(db, """SELECT event_id, version FROM event_feed GROUP BY event_id, version
        HAVING MIN(draw_id)<>MAX(draw_id) OR MIN(posted_on)<>MAX(posted_on)
        OR MIN(kind)<>MAX(kind) OR MIN(principal_vnd)<>MAX(principal_vnd) LIMIT 1""",
        "Conflicting payload for same event version")
    require_zero(db, """SELECT event_id FROM event_feed GROUP BY event_id
        HAVING MIN(draw_id) <> MAX(draw_id) OR MIN(kind) <> MAX(kind) LIMIT 1""",
        "Event identity changed draw or type")
    require_zero(db, """SELECT e.source_row FROM event_feed e JOIN draw d USING(draw_id)
        WHERE e.posted_on < d.opened_on OR (e.kind='DRAW' AND e.posted_on<>d.opened_on) LIMIT 1""",
        "Invalid event date for contract")
    db.executescript((ROOT / "sql/02_mart.sql").read_text(encoding="utf-8"))
    require_zero(db, "SELECT snapshot_on, edition, draw_id FROM draw_position WHERE balance_vnd < 0 LIMIT 1",
                 "Negative principal per draw")
    require_zero(db, "SELECT snapshot_key FROM monthly_reconciliation WHERE bridge_diff_vnd <> 0 LIMIT 1",
                 "Principal bridge did not reconcile")
    require_zero(db, """SELECT a.snapshot_key FROM facility_position a
        WHERE a.is_close=1 AND a.edition='RESTATED' AND a.quality_status <> 'KHOP' LIMIT 1""",
        "Restated close did not reconcile")
    require_zero(db, """SELECT a.snapshot_key FROM facility_position a
        LEFT JOIN monthly_reconciliation r USING(snapshot_key)
        WHERE a.is_close=1 AND r.snapshot_key IS NULL LIMIT 1""",
        "Missing bridge record")


def export_data(db, root):
    root.mkdir(parents=True, exist_ok=True)
    for name, query in EXPORTS.items():
        result = db.execute(query)
        write_csv(root / f"{name}.csv", (column[0] for column in result.description), result)


def build(root, database=None):
    generated = root / "generated"
    generate(generated / "source")
    with sqlite3.connect(":memory:") as db:
        read_sources(generated / "source", db)
        run_mart(db)
        export_data(db, generated / "powerbi")
        if database is not None:
            if database.exists():
                raise ValueError(f"Choose a new database path: {database}")
            with sqlite3.connect(database) as dest:
                db.backup(dest)
    build_project(generated / "powerbi", root / "powerbi")


def compare(new, current, directories=("generated", "powerbi")):
    for folder in directories:
        expected = {p.relative_to(new / folder) for p in (new / folder).rglob("*") if p.is_file()}
        saved = {p.relative_to(current / folder) for p in (current / folder).rglob("*")
                 if p.is_file() and ".pbi" not in p.parts}
        if expected != saved:
            raise RuntimeError(f"Stale {folder} paths: {sorted(expected ^ saved)}")
        for path in sorted(expected):
            first, second = new / folder / path, current / folder / path
            if path.suffix in {".csv", ".tmdl", ".json", ".pbip", ".pbir", ".pbism"} or path.name.startswith("."):
                if first.read_text(encoding="utf-8") == second.read_text(encoding="utf-8"):
                    continue
            elif filecmp.cmp(first, second, shallow=False):
                continue
            raise RuntimeError(f"Stale artifact: {folder}/{path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify committed files against a clean build")
    parser.add_argument("--database", type=Path, help="Optional new SQLite database file for ad hoc SQL")
    args = parser.parse_args()
    if args.check:
        with TemporaryDirectory(dir=ROOT) as folder:
            temporary = Path(folder)
            build(temporary, args.database)
            compare(temporary, ROOT)
        print("Generated input, marts and Power BI source match.")
    else:
        build(ROOT, args.database)
        print("Built synthetic data, SQL marts and Power BI source.")


if __name__ == "__main__":
    main()
