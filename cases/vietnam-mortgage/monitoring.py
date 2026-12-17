"""Deterministic servicing scenario and exact month-end balances in VND."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from random import Random

SEED = 20261130
FIRST_MONTH = 2025 * 12 + 6  # July 2025, with January at offset 0.
REPORT_START = 2026 * 12
LAST_MONTH = REPORT_START + 10
CHANNELS = ("Chi nhánh", "Đối tác dự án")
ACTIVE = ("0", "1–29", "30–59", "60–89", "90+")
LATE = frozenset(ACTIVE[2:])
PAID = "Tất toán"
NEW = "Mới giải ngân"

# Integer relative weights for ending DPD buckets, in ACTIVE order.
BASE_WEIGHTS = {
    "0": (976, 21, 3, 0, 0),
    "1–29": (590, 300, 110, 0, 0),
    "30–59": (190, 150, 390, 270, 0),
    "60–89": (60, 80, 120, 310, 430),
    "90+": (15, 15, 30, 80, 860),
}
STRESS_WEIGHTS = {
    "0": (925, 66, 9, 0, 0),
    "1–29": (400, 330, 270, 0, 0),
    "30–59": (105, 85, 380, 430, 0),
    "60–89": (30, 50, 90, 290, 540),
    "90+": (5, 10, 15, 70, 900),
}


@dataclass(frozen=True)
class Loan:
    loan_id: int
    origination: int
    channel: str
    ltv: int
    original_vnd: int
    term_months: int


@dataclass(frozen=True)
class Entry:
    month: int
    loan: Loan
    start_band: str
    end_band: str
    opening: int
    draw: int
    repayment: int
    payoff: int

    @property
    def closing(self):
        return self.opening + self.draw - self.repayment - self.payoff


def month_label(month):
    year, offset = divmod(month, 12)
    return date(year, offset + 1, 1).strftime("%Y-%m")


def simulate():
    rng = Random(SEED)
    loans = []
    entries = []
    active = []
    for month in range(FIRST_MONTH, LAST_MONTH + 1):
        next_active = []
        for loan, opening, start_band in active:
            stress = month >= REPORT_START + 7 and loan.channel == CHANNELS[1] and loan.ltv > 75
            if start_band in ("0", "1–29") and rng.randrange(1000) < 4:
                entry = Entry(month, loan, start_band, PAID, opening, 0, 0, opening)
            else:
                weights = STRESS_WEIGHTS if stress else BASE_WEIGHTS
                end_band = rng.choices(ACTIVE, weights=weights[start_band])[0]
                # Principal collected in the current band is a simplifying assumption.
                repayment = min(opening, loan.original_vnd // loan.term_months) if end_band == "0" else 0
                if repayment == opening:
                    entry = Entry(month, loan, start_band, PAID, opening, 0, 0, opening)
                else:
                    entry = Entry(month, loan, start_band, end_band, opening, 0, repayment, 0)
                    next_active.append((loan, entry.closing, end_band))
            entries.append(entry)

        for _ in range(125):
            partner = rng.randrange(100) < (42 if month >= REPORT_START + 5 else 27)
            ltv = rng.randint(65, 85) if partner else rng.randint(45, 80)
            loan = Loan(
                len(loans) + 1, month, CHANNELS[int(partner)], ltv,
                rng.randrange(1300, 4201, 25) * 1_000_000,
                rng.choice((180, 240, 300)),
            )
            loans.append(loan)
            entries.append(Entry(month, loan, NEW, "0", 0, loan.original_vnd, 0, 0))
            next_active.append((loan, loan.original_vnd, "0"))
        active = next_active
    return loans, entries


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(entries):
    inflow = outflow = ongoing_repayments = 0
    for e in entries:
        if e.start_band not in LATE and e.end_band in LATE:
            inflow += e.closing
        elif e.start_band in LATE and e.end_band not in LATE:
            outflow += e.opening
        elif e.start_band in LATE and e.end_band in LATE:
            ongoing_repayments += e.repayment

    opening, draws, repayments, payoffs, closing = (
        sum(getattr(e, field) for e in entries)
        for field in ("opening", "draw", "repayment", "payoff", "closing")
    )
    late_opening = sum(e.opening for e in entries if e.start_band in LATE)
    late_closing = sum(e.closing for e in entries if e.end_band in LATE)
    due_90 = sum(e.closing for e in entries if e.end_band == "90+")
    eligible = [e for e in entries if e.opening > 0 and e.start_band not in LATE]
    new_late = sum(e.end_band in LATE for e in eligible)
    require(opening + draws - repayments - payoffs == closing, "Total balance bridge")
    require(late_opening + inflow - outflow - ongoing_repayments == late_closing, "30+ balance bridge")
    require(0 <= due_90 <= late_closing <= closing, "Nested delinquency balances")
    return {
        "active_accounts": sum(e.closing > 0 for e in entries),
        "opening_vnd": opening,
        "disbursed_vnd": draws,
        "principal_repaid_vnd": repayments,
        "payoff_vnd": payoffs,
        "closing_vnd": closing,
        "dpd30_opening_vnd": late_opening,
        "dpd30_entered_vnd": inflow,
        "dpd30_exited_opening_vnd": outflow,
        "dpd30_continuing_repayment_vnd": ongoing_repayments,
        "dpd30_closing_vnd": late_closing,
        "dpd90_closing_vnd": due_90,
        "opening_under30_accounts": len(eligible),
        "new_30plus_accounts": new_late,
        "high_ltv_closing_vnd": sum(e.closing for e in entries if e.loan.ltv > 75),
    }


def reconcile(loans, entries):
    # The vintage denominator comes from the register, while DPD outcomes
    # come from servicing entries. Reconcile both sides before calculating.
    registered = {}
    for loan in loans:
        require(loan.loan_id not in registered, f"Duplicate registered loan {loan.loan_id}")
        registered[loan.loan_id] = loan

    by_month = defaultdict(list)
    history = {}
    for e in entries:
        key = (e.loan.loan_id, e.month)
        require(registered.get(e.loan.loan_id) == e.loan, f"Loan register mismatch {key}")
        require(key not in history, f"Duplicate loan-month {key}")
        require(min(e.opening, e.draw, e.repayment, e.payoff, e.closing) >= 0, f"Negative VND {key}")
        require((e.end_band == PAID) == (e.closing == 0), f"Exit/closing mismatch {key}")
        if e.start_band == NEW:
            require(e.month == e.loan.origination and e.draw == e.loan.original_vnd
                    and e.opening == 0 and e.end_band == "0", f"Invalid origination {key}")
        else:
            previous = history.get((e.loan.loan_id, e.month - 1))
            require(previous and previous.closing == e.opening > 0 and e.draw == 0
                    and previous.end_band == e.start_band, f"Broken loan continuity {key}")
        by_month[e.month].append(e)
        history[key] = e

    for loan in registered.values():
        require((loan.loan_id, loan.origination) in history, "Missing origination")
    prior_closing = 0
    prior_dpd30 = 0
    for month in range(FIRST_MONTH, LAST_MONTH + 1):
        totals = summarize(by_month[month])
        require(totals["opening_vnd"] == prior_closing, f"Opening mismatch {month}")
        require(totals["dpd30_opening_vnd"] == prior_dpd30, f"30+ opening mismatch {month}")
        segments = [summarize([e for e in by_month[month] if e.loan.channel == channel])
                    for channel in CHANNELS]
        require(all(sum(s[k] for s in segments) == v for k, v in totals.items()), f"Segment tie-out {month}")
        prior_closing = totals["closing_vnd"]
        prior_dpd30 = totals["dpd30_closing_vnd"]
    return by_month, history


def vintage_rows(loans, history):
    cohorts = defaultdict(list)
    for loan in loans:
        cohorts[(loan.origination, loan.channel)].append(loan)
    for (origination, channel), cohort in sorted(cohorts.items()):
        for mob in (3, 6):
            mature = origination + mob <= LAST_MONTH
            observations = [history.get((loan.loan_id, origination + mob)) for loan in cohort]
            late = sum(e is not None and e.end_band in LATE for e in observations)
            yield {
                "vintage": month_label(origination), "channel": channel, "mob": mob,
                "funded_accounts": len(cohort), "assessed_accounts": len(cohort) if mature else "",
                "dpd30_accounts_at_mob": late if mature else "",
                "dpd30_pct_at_mob": pct(late, len(cohort)) if mature else "",
                "status": "MATURE" if mature else "NOT_YET_MATURE",
            }


def roll_rows(month, entries):
    existing = [e for e in entries if e.opening > 0]
    denominators = Counter(e.start_band for e in existing)
    counts = Counter((e.start_band, e.end_band) for e in existing)
    balances = defaultdict(int)
    for e in existing:
        balances[(e.start_band, e.end_band)] += e.opening
    require(sum(counts.values()) == len(existing), "Roll-rate population")
    require(sum(balances.values()) == sum(e.opening for e in entries), "Roll-rate opening VND")
    for start in ACTIVE:
        for end in (*ACTIVE, PAID):
            count = counts[start, end]
            yield {
                "month": month_label(month), "start_dpd": start, "end_dpd": end,
                "starting_accounts": denominators[start], "transition_accounts": count,
                "transition_pct": pct(count, denominators[start]),
                "transition_opening_vnd": balances[start, end],
            }


def ratio(numerator, denominator):
    return Fraction(numerator, denominator) if denominator else None


def pct(numerator, denominator):
    value = ratio(numerator, denominator)
    return format_rate(value)


def format_rate(value):
    return f"{float(value * 100):.4f}" if value is not None else ""
