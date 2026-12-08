"""Build the static report and aggregate CSV files with the Python standard library."""

import argparse
import csv
from fractions import Fraction
from io import StringIO
from pathlib import Path
from string import Template
from html import escape

from monitoring import (
    CHANNELS, LAST_MONTH, REPORT_START, format_rate, month_label, pct, ratio,
    reconcile, require, roll_rows, simulate, summarize, vintage_rows,
)

ROOT = Path(__file__).resolve().parent
TOTAL = "Toàn danh mục"
APPETITE_DPD30 = Fraction(25, 1000)
APPETITE_DPD90 = Fraction(1, 100)
APPETITE_PARTNER = Fraction(35, 100)
WATCH_PARTNER = Fraction(32, 100)


def csv_bytes(rows):
    rows = list(rows)
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def derive(months):
    result = {}
    for month in range(REPORT_START - 1, LAST_MONTH + 1):
        entries = months[month]
        total = summarize(entries)
        current = {
            TOTAL: total,
            **{channel: summarize([e for e in entries if e.loan.channel == channel]) for channel in CHANNELS},
        }
        joint = {channel: ratio(k["dpd30_closing_vnd"], total["closing_vnd"]) for channel, k in current.items()}
        require(sum(joint[c] for c in CHANNELS) == joint[TOTAL], "DPD contribution tie-out")
        for channel, k in current.items():
            k.update(
                month=month_label(month),
                channel=channel,
                portfolio_upb_share_pct=pct(k["closing_vnd"], total["closing_vnd"]),
                dpd30_pct=pct(k["dpd30_closing_vnd"], k["closing_vnd"]),
                dpd90_pct=pct(k["dpd90_closing_vnd"], k["closing_vnd"]),
                new30_pct=pct(k["new_30plus_accounts"], k["opening_under30_accounts"]),
                high_ltv_pct=pct(k["high_ltv_closing_vnd"], k["closing_vnd"]),
                dpd30_contribution_pct=format_rate(joint[channel]),
                dpd30_contribution_change_pp=(
                    format_rate(joint[channel] - result[month - 1][1][channel])
                    if month > REPORT_START - 1 else ""
                ),
            )
        result[month] = (current, joint)
    return result


def num(value, decimals=2):
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def shown(value):
    return f"{num(float(value))}%"


def pp(value):
    return f"{'+' if float(value) > 0 else '−' if float(value) < 0 else ''}{num(abs(float(value)))} đpt"


def money(value):
    return num(value / 1_000_000_000)


def html_rows(rows):
    return "\n".join(
        '<tr><th scope="row">' + escape(str(row[0])) + "</th>"
        + "".join(f"<td>{escape(str(cell))}</td>" for cell in row[1:]) + "</tr>"
        for row in rows
    )


def report(result, roll, vintages):
    current, _ = result[LAST_MONTH]
    prior, _ = result[LAST_MONTH - 1]
    latest, last = current[TOTAL], prior[TOTAL]
    dpd30 = ratio(latest["dpd30_closing_vnd"], latest["closing_vnd"])
    prior_dpd30 = ratio(last["dpd30_closing_vnd"], last["closing_vnd"])
    dpd90 = ratio(latest["dpd90_closing_vnd"], latest["closing_vnd"])
    prior_dpd90 = ratio(last["dpd90_closing_vnd"], last["closing_vnd"])
    partner = current[CHANNELS[1]]
    partner_share = ratio(partner["closing_vnd"], latest["closing_vnd"])
    require(dpd30 >= APPETITE_DPD30 and prior_dpd30 >= APPETITE_DPD30
            and prior_dpd90 < APPETITE_DPD90 <= dpd90
            and WATCH_PARTNER <= partner_share < APPETITE_PARTNER, "Narrative trigger mismatch")
    require(float(partner["dpd30_contribution_change_pp"]) > 0
            and float(current[CHANNELS[0]]["dpd30_contribution_change_pp"]) < 0, "Narrative attribution mismatch")

    rows = (
        (totals[TOTAL]["month"], money(totals[TOTAL]["closing_vnd"]),
         shown(totals[TOTAL]["dpd30_pct"]), shown(totals[TOTAL]["dpd90_pct"]),
         shown(totals[TOTAL]["new30_pct"]))
        for month, (totals, _) in result.items() if month >= REPORT_START
    )
    segments = (
        (name, money(k["closing_vnd"]), shown(k["portfolio_upb_share_pct"]), shown(prior[name]["dpd30_pct"]),
         shown(k["dpd30_pct"]), shown(k["dpd90_pct"]), pp(k["dpd30_contribution_change_pp"]),
         shown(k["high_ltv_pct"]))
        for name, k in current.items()
    )
    migration = next(row for row in roll if row["month"] == latest["month"]
                     and row["start_dpd"] == "60–89" and row["end_dpd"] == "90+")
    cohort = next(row for row in vintages if row["vintage"] == "2026-08"
                  and row["mob"] == 3 and row["channel"] == CHANNELS[1])
    metrics = {
        "migration_accounts": migration["transition_accounts"],
        "migration_base": migration["starting_accounts"],
        "cohort_late": cohort["dpd30_accounts_at_mob"],
        "cohort_funded": cohort["funded_accounts"],
        "monthly_rows": html_rows(rows),
        "segment_rows": html_rows(segments),
        "closing": money(latest["closing_vnd"]),
        "growth": shown(format_rate(Fraction(latest["closing_vnd"], last["closing_vnd"]) - 1)),
        "dpd30": shown(latest["dpd30_pct"]),
        "dpd30_change": pp(format_rate(dpd30 - prior_dpd30)),
        "dpd90": shown(latest["dpd90_pct"]),
        "dpd90_change": pp(format_rate(dpd90 - prior_dpd90)),
        "dpd90_balance": money(latest["dpd90_closing_vnd"]),
        "partner_dpd30": shown(partner["dpd30_pct"]),
        "partner_share": shown(partner["portfolio_upb_share_pct"]),
        "partner_delta": pp(partner["dpd30_contribution_change_pp"]),
        "branch_delta": pp(current[CHANNELS[0]]["dpd30_contribution_change_pp"]),
        "partner_watch": shown(format_rate(WATCH_PARTNER)),
        "partner_cap": shown(format_rate(APPETITE_PARTNER)),
        "dpd30_cap": shown(format_rate(APPETITE_DPD30)),
        "dpd90_cap": shown(format_rate(APPETITE_DPD90)),
        "bridge_opening": money(latest["dpd30_opening_vnd"]),
        "bridge_entered": money(latest["dpd30_entered_vnd"]),
        "bridge_exited": money(latest["dpd30_exited_opening_vnd"]),
        "bridge_repaid": money(latest["dpd30_continuing_repayment_vnd"]),
        "bridge_closing": money(latest["dpd30_closing_vnd"]),
    }
    return Template((ROOT / "report_template.html").read_text(encoding="utf-8")).substitute(metrics).encode("utf-8")


def build():
    loans, entries = simulate()
    months, history = reconcile(loans, entries)
    result = derive(months)
    roll = [row for month in range(REPORT_START, LAST_MONTH + 1) for row in roll_rows(month, months[month])]
    vintages = list(vintage_rows(loans, history))
    return {
        "index.html": report(result, roll, vintages),
        "monthly_kpis.csv": csv_bytes(
            row for month, (totals, _) in result.items() if month >= REPORT_START for row in totals.values()
        ),
        "roll_rates.csv": csv_bytes(roll),
        "vintages.csv": csv_bytes(vintages),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare rebuilt and committed output bytes")
    args = parser.parse_args()
    for filename, content in build().items():
        path = ROOT / filename
        if args.check:
            require(path.is_file() and path.read_bytes() == content, f"Outdated output: {filename}")
        else:
            path.write_bytes(content)
        print(("Verified " if args.check else "Wrote ") + filename)


if __name__ == "__main__":
    main()
