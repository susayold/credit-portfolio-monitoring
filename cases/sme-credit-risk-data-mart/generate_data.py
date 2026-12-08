"""Deterministic synthetic operational extracts and a separate finance control."""
from __future__ import annotations

import csv
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 20261208
BILLION = 1_000_000_000
MILLION = 1_000_000
START = date(2026, 6, 1)
END = date(2026, 11, 30)
RESTATED = "2026-12-03T10:00:00Z"

HEADERS = {
    "obligor": ("obligor_id", "obligor_name", "group_id", "industry"),
    "facility": ("facility_id", "obligor_id", "branch", "opened_on"),
    "limit_history": ("facility_id", "effective_on", "known_at", "limit_vnd", "decision_ref"),
    "draw": ("draw_id", "facility_id", "opened_on", "due_on"),
    "event_feed": ("source_row", "event_id", "version", "draw_id", "posted_on", "ingested_at", "kind", "principal_vnd"),
    "calendar": ("snapshot_on", "edition", "cutoff_at", "is_close"),
    "finance_control": ("snapshot_on", "facility_id", "available_at", "control_vnd"),
    "collateral_snapshot": ("snapshot_on", "facility_id", "allocated_eligible_vnd"),
}


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def stamp(day, hour="03:30:00"):
    return f"{day}T{hour}Z"


def generate(root: Path):
    rng = random.Random(SEED)
    rows = {name: [] for name in HEADERS}
    # Journal records the economic truth from the separate simulated finance process.
    # Delivery events are emitted separately so delays/replays never alter controls.
    journal = defaultdict(list)
    event_count = 0
    record_count = 0
    special = {
        1: ("Phân phối Mô phỏng 001", "G001", 70),
        2: ("Phân phối Mô phỏng 002", "G002", 50),
        3: ("Phân phối Mô phỏng 003", "G003", 30),
        4: ("Phân phối Mô phỏng 004", "G001", 33),
    }

    def transaction(drawing, fid, posted, kind, amount, *, delivered=None, replay=False, preliminary=None):
        nonlocal event_count, record_count
        event_count += 1
        eid = f"EV{event_count:05d}"
        journal[fid].append((posted, amount))

        def deliver(version, economic_date, warehouse_time, signed):
            nonlocal record_count
            record_count += 1
            rows["event_feed"].append((
                f"SRC{record_count:05d}", eid, version, drawing, economic_date,
                warehouse_time, kind, signed,
            ))

        if preliminary is not None:
            old_date, old_amount = preliminary
            deliver(1, old_date, stamp(old_date), old_amount)
        version = 1 if preliminary is None else 2
        deliver(version, posted, delivered or stamp(posted), amount)
        if replay:
            deliver(version, posted, stamp(posted + timedelta(days=1)), amount)

    def draw(fid, seq, posted, due, amount, **opts):
        did = f"{fid}-K{seq:02d}"
        rows["draw"].append((did, fid, posted, due))
        transaction(did, fid, posted, "DRAW", amount, **opts)
        return did

    for n in range(1, 43):
        fid = f"F{n:03d}"
        borrower_n = n if n < 41 else n - 20
        oid = f"SME{borrower_n:03d}"
        if n <= 4:
            name, group, limit = special[n]
        else:
            name, group, limit = f"Doanh nghiệp Mô phỏng {borrower_n:03d}", f"G{5+(borrower_n-5)//2:03d}", rng.randint(24, 74)
        if n <= 40:
            industry = ("Phân phối thép", "Phân phối thiết bị", "Phân phối bao bì")[0 if n <= 4 else rng.randrange(3)]
            rows["obligor"].append((oid, name, group, industry))
        branch = ("HCM", "Hà Nội", "Đà Nẵng")[0 if n <= 4 else rng.randrange(3)]
        rows["facility"].append((fid, oid, branch, START))
        rows["limit_history"].append((fid, START, stamp(START, "01:00:00"), limit*BILLION, f"QD-{fid}-01"))
        if n == 1:
            rows["limit_history"].extend((
                (fid, date(2026, 11, 20), "2026-11-18T08:00:00Z", 60*BILLION, "QD-F001-02"),
                (fid, date(2026, 12, 1), "2026-11-30T04:00:00Z", 75*BILLION, "QD-F001-03"),
            ))
            draw(fid, 1, date(2026, 10, 28), date(2026, 12, 27), 45*BILLION)
            draw(fid, 2, date(2026, 11, 23), date(2027, 1, 22), 20*BILLION)
        elif n == 2:
            did = draw(fid, 1, date(2026, 11, 10), date(2026, 12, 20), 56*BILLION, replay=True)
            transaction(did, fid, date(2026, 11, 28), "REPAY", -12*BILLION, delivered="2026-12-01T03:00:00Z")
        elif n == 3:
            did = draw(fid, 1, date(2026, 9, 3), date(2026, 10, 25), 20*BILLION)
            transaction(did, fid, date(2026, 11, 8), "REPAY", -5*BILLION)
        elif n == 4:
            did = draw(fid, 1, date(2026, 10, 11), date(2026, 12, 10), 12*BILLION)
            transaction(
                did, fid, date(2026, 11, 18), "REPAY", -2*BILLION,
                preliminary=(date(2026, 11, 15), -3*BILLION),
            )
            transaction(did, fid, date(2026, 11, 25), "ADJUST", 250*MILLION)
        else:
            posted = START + timedelta(days=rng.randint(0, 36))
            seq = 1
            while posted <= END:
                due = posted + timedelta(days=rng.randint(30, 49))
                amount = rng.randint(limit * 100, limit * 420) * MILLION
                did = draw(fid, seq, posted, due, amount)
                first = posted + timedelta(days=rng.randint(7, 20))
                last = due + timedelta(days=rng.choice((-5, -3, -1, 0, 0, 4, 11, 33)))
                first_amount = amount // 3
                if first <= END:
                    transaction(did, fid, first, "REPAY", -first_amount)
                if last <= END:
                    transaction(did, fid, last, "REPAY", -(amount-first_amount))
                seq += 1
                posted += timedelta(days=rng.randint(36, 59))

    day = START
    while day <= END:
        month_end = (day + timedelta(days=1)).month != day.month
        close_at = stamp(day, "17:00:00")  # 00:00 the following day in Vietnam.
        rows["calendar"].append((day, "ORIGINAL", close_at, int(month_end)))
        if month_end:
            rows["calendar"].append((day, "RESTATED", RESTATED, 1))
            for fid, *_ in rows["facility"]:
                # In the simulation the independent finance control is available at close.
                principal = sum(amount for booked, amount in journal[fid] if booked <= day)
                rows["finance_control"].append((day, fid, close_at, principal))
                # Already allocated, eligible and haircutted. No shared collateral is multiplied.
                eligible = rng.randint(4, 36)*BILLION
                rows["collateral_snapshot"].append((day, fid, eligible))
        day += timedelta(days=1)

    root.mkdir(parents=True, exist_ok=True)
    for name, header in HEADERS.items():
        write_csv(root / f"{name}.csv", header, rows[name])
