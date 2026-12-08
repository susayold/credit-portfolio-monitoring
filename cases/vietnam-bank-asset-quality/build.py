"""Validate source extracts, run SQL and publish an offline-first report."""
import argparse
import csv
from datetime import date
from decimal import Decimal
from fractions import Fraction
from io import StringIO
import json
from pathlib import Path
import re
import sqlite3
from string import Template
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SNAP_AMOUNTS = (
    "group1", "group2", "group3", "group4", "group5", "loans_outside_groups",
    "gross_loans", "general_allowance", "specific_allowance", "other_allowance", "total_allowance",
)
FLOW_AMOUNTS = ("opening", "charge_net", "utilisation", "other_signed", "closing")
SCOPES = {
    "FIVE_GROUPS": "Năm nhóm nợ trong thuyết minh",
    "FIVE_GROUPS_INCL_MARGIN": "Năm nhóm nợ, có dư nợ ký quỹ nằm trong nhóm 1",
}
CATEGORY = {"general": "Dự phòng chung", "specific": "Dự phòng cụ thể",
            "other": "Dự phòng khác", "total": "Tổng dự phòng cho vay"}
UNITS = {"VND": 1, "VND_MILLION": 1_000_000}
BANKS = {
    "ACB": "Á Châu", "BID": "BIDV", "CTG": "VietinBank", "MBB": "MB",
    "STB": "Sacombank", "TCB": "Techcombank", "TPB": "TPBank",
    "VCB": "Vietcombank", "VIB": "VIB", "VPB": "VPBank", "HDB": "HDBank",
    "MSB": "MSB", "OCB": "OCB",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        require(reader.fieldnames and all(None not in r and None not in r.values() for r in rows),
                "Malformed CSV " + name)
        return rows


def integers(row, fields):
    try:
        return {**row, **{field: int(row[field]) for field in fields}}
    except ValueError as error:
        raise ValueError(f"Invalid integer amount in {row}") from error


def validate_source(row):
    url = urlsplit(row["url"])
    require(url.scheme == "https" and url.hostname and not url.fragment, "Invalid PDF URL")
    require(re.fullmatch("[a-f0-9]{64}", row["sha256"]) and int(row["bytes"]) > 1000
            and int(row["pages"]) > 0, f"Invalid source receipt {row['source_id']}")
    require(row["ticker"] in BANKS and row["basis"] == "VN_CONSOLIDATED", "Unexpected reporting basis")
    require(row["source_unit"] in UNITS, "Unknown source unit")
    date.fromisoformat(row["statement_end"])


def locate(sources, row, pages, end):
    source = sources[row["source_id"]]
    require(source["ticker"] == row["ticker"] and date.fromisoformat(end) <= date.fromisoformat(source["statement_end"]),
            f"Invalid source period {row}")
    for key in pages:
        require(1 <= int(row[key]) <= int(source["pages"]), f"Invalid PDF page {row['source_id']} {key}")


def in_vnd(row, source, amounts):
    factor = UNITS[source["source_unit"]]
    return {**row, **{field: row[field] * factor for field in amounts}}


def load():
    documents = read("sources")
    sources = {row["source_id"]: row for row in documents}
    require(len(documents) == len(sources), "Duplicate source ID")
    for row in documents:
        validate_source(row)

    stocks = [integers(row, SNAP_AMOUNTS) for row in read("loan_snapshots")]
    for row in stocks:
        locate(sources, row, ("groups_page", "allowance_page", "gross_page"), row["as_of"])
        require(min(row[f] for f in SNAP_AMOUNTS) >= 0 and row["gross_loans"] > 0, "Invalid stock")
        require(row["comparison_scope"] in SCOPES, "Unknown loan scope")
    stocks = [in_vnd(row, sources[row["source_id"]], SNAP_AMOUNTS) for row in stocks]
    require(len({(r["ticker"], r["as_of"]) for r in stocks}) == len(stocks), "Duplicate bank-date")

    flows = [integers(row, FLOW_AMOUNTS) for row in read("provision_flows")]
    for row in flows:
        locate(sources, row, ("flow_page", "flow_end_page"), row["period_end"])
        start, end = date.fromisoformat(row["period_start"]), date.fromisoformat(row["period_end"])
        require(start < end and row["component"] in CATEGORY, "Invalid flow period or category")
        require(min(row[k] for k in ("opening", "utilisation", "closing")) >= 0, "Unexpected flow sign")
    flows = [in_vnd(row, sources[row["source_id"]], FLOW_AMOUNTS) for row in flows]
    keys = {(r["ticker"], r["period_start"], r["period_end"], r["component"]) for r in flows}
    require(len(keys) == len(flows), "Duplicate provision period-component")

    scopes = [integers(row, ("reported_bps", "loans", "purchased_debt", "eligible_securities", "eligible_interbank",
                              "disclosed_base")) for row in read("vib_scope")]
    for row in scopes:
        locate(sources, row, ("page",), row["as_of"])
        require(row["ticker"] == "VIB", "Unexpected scope data")
        require(row["loans"] + row["purchased_debt"] + row["eligible_securities"] + row["eligible_interbank"]
                == row["disclosed_base"], "Disclosed denominator does not reconcile")
    scopes = [in_vnd(row, sources[row["source_id"]],
                     ("loans", "purchased_debt", "eligible_securities", "eligible_interbank", "disclosed_base"))
              for row in scopes]
    require(len({r["as_of"] for r in scopes}) == len(scopes), "Duplicate VIB scope date")
    versions = [integers(row, ("original", "revised", "delta")) for row in read("restatements")]
    require(len({(r["ticker"], r["as_of"], r["field"]) for r in versions}) == len(versions),
            "Duplicate presentation change")
    for r in versions:
        for revision in ("original", "revised"):
            locate(sources, {**r, "source_id": r[revision + "_source"]}, (revision + "_page",), r["as_of"])
        require(sources[r["original_source"]]["source_unit"] == sources[r["revised_source"]]["source_unit"]
                and r["field"] in SNAP_AMOUNTS and r["revised"] - r["original"] == r["delta"],
                "Invalid presentation change")
        r["revised_unit"] = sources[r["revised_source"]]["source_unit"]
    return sources, stocks, flows, scopes, versions


def query_tables(stocks, flows, versions=()):
    original_stocks = {(row["ticker"], row["as_of"], row["field"]):
                       row["original"] * UNITS[row["revised_unit"]] for row in versions}
    stock_index = {(r["ticker"], r["as_of"]): r for r in stocks}
    by_period = {}
    for row in flows:
        key = (row["ticker"], row["period_start"], row["period_end"])
        by_period.setdefault(key, {})[row["component"]] = row
    for (ticker, start, end), items in by_period.items():
        total = items.get("total")
        if total and "general" in items and "specific" in items:
            components = [items[name] for name in ("general", "specific", "other") if name in items]
            require(all(total[f] == sum(r[f] for r in components) for f in FLOW_AMOUNTS),
                    f"Provision component tie-out failed: {ticker} {start}–{end}")
        closing_stock = stock_index.get((ticker, end))
        opening_date = date.fromordinal(date.fromisoformat(start).toordinal() - 1).isoformat()
        opening_stock = stock_index.get((ticker, opening_date))
        opening_bases = {row["opening_basis"] for row in items.values()}
        require(len(opening_bases) == 1 and opening_bases <= {"SELECTED_STOCK", "ORIGINAL_VERSION"},
                f"Inconsistent opening basis: {ticker} {start}")
        use_original = opening_bases == {"ORIGINAL_VERSION"}
        for name, key in (("general", "general_allowance"), ("specific", "specific_allowance"),
                          ("other", "other_allowance"), ("total", "total_allowance")):
            if closing_stock and name in items:
                require(closing_stock[key] == items[name]["closing"], f"Provision stock-to-flow mismatch: {ticker} {end} {name}")
            if name in items and (opening_stock or use_original):
                opening = original_stocks.get((ticker, opening_date, key)) if use_original and key != "other_allowance" else opening_stock[key]
                require(opening == items[name]["opening"], f"Provision carry-forward mismatch: {ticker} {start} {name}")

    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        for table, data, numbers in (("snapshots", stocks, SNAP_AMOUNTS),
                                      ("provision_flows", flows, FLOW_AMOUNTS)):
            fields = list(data[0])
            definitions = ", ".join(f"{field} {'INTEGER' if field in numbers else 'TEXT'}" for field in fields)
            db.execute(f"CREATE TABLE {table} ({definitions})")
            placeholders = ", ".join("?" for _ in fields)
            db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", [tuple(r.values()) for r in data])
        db.executescript((ROOT / "analysis.sql").read_text(encoding="utf-8"))
        trend = [dict(r) for r in db.execute("SELECT * FROM trend_base ORDER BY as_of, ticker")]
        checked_flows = [dict(r) for r in db.execute(
            "SELECT * FROM flow_check ORDER BY period_end, ticker, period_start, component"
        )]
    for r in trend:
        require(r["five_groups"] > 0 and r["loan_gap"] == r["allowance_gap"] == 0,
                f"Balance does not reconcile: {r['ticker']} {r['as_of']} {r['loan_gap']=} {r['allowance_gap']=}")
    for r in checked_flows:
        require(r["residual"] == 0, f"Provision flow does not reconcile: {r}")
    return trend, checked_flows


def percent(numerator, denominator):
    if not denominator:
        return None
    return rounded(Fraction(numerator, denominator) * 100)


def rounded(value):
    return float(round(Decimal(value.numerator) / Decimal(value.denominator), 6))


def indicators(trend):
    for r in trend:
        curr, base = r["npl"], r["five_groups"]
        r.update(
            npl_pct=percent(curr, base),
            npl_gross_pct=percent(curr, r["gross_loans"]),
            group2_pct=percent(r["group2"], base),
            group5_of_npl_pct=percent(r["group5"], curr),
            core_coverage_pct=percent(r["core_allowance"], curr),
            coverage_total_pct=percent(r["total_allowance"], curr),
        )
        old_npl, old_base = r.pop("prior_npl"), r.pop("prior_five_groups")
        r["npl_change"] = r["group2_change"] = r["npl_rate_change_pp"] = None
        r["npl_stock_effect_pp"] = r["npl_base_effect_pp"] = None
        old_group2 = r.pop("prior_group2")
        if old_base is not None:
            stock_effect = Fraction(curr - old_npl, old_base)
            base_effect = Fraction(curr, base) - Fraction(curr, old_base)
            change = Fraction(curr, base) - Fraction(old_npl, old_base)
            require(change == stock_effect + base_effect, "Rate effects do not add")
            r.update(npl_change=curr - old_npl, group2_change=r["group2"] - old_group2,
                     npl_rate_change_pp=rounded(change * 100), npl_stock_effect_pp=rounded(stock_effect * 100),
                     npl_base_effect_pp=rounded(base_effect * 100))
    return trend


def scope_checks(trend, scopes):
    vib = {r["as_of"]: r for r in trend if r["ticker"] == "VIB"}
    for scope in scopes:
        row = vib[scope["as_of"]]
        require(row["gross_loans"] == scope["loans"], "VIB gross loan scope mismatch")
        basis = Fraction(row["npl"] * 10_000, scope["disclosed_base"])
        require(round(basis) == scope["reported_bps"], "VIB published rate does not reproduce")
        scope.update(npl=row["npl"], narrow_rate_pct=percent(row["npl"], scope["loans"]),
                     broad_rate_pct=percent(row["npl"], scope["disclosed_base"]))
    return scopes


def output_csv(rows):
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def check_versions(trend, versions):
    indexed = {(row["ticker"], row["as_of"]): row for row in trend}
    for row in versions:
        current = indexed[row["ticker"], row["as_of"]]
        require(current[row["field"]] == row["revised"] * UNITS[row["revised_unit"]]
                and current["source_id"] == row["revised_source"],
                "Trend does not select the revised historical value")


def build():
    sources, stocks, flows, scopes, versions = load()
    trend, flows = query_tables(stocks, flows, versions)
    indicators(trend)
    scope_checks(trend, scopes)
    check_versions(trend, versions)
    payload = {"sources": sources, "banks": {k: BANKS[k] for k in sorted({r["ticker"] for r in trend})},
               "stock": trend, "flows": flows, "scopes": scopes, "versions": versions,
               "definitions": SCOPES, "categories": CATEGORY}
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    latest = max(r["as_of"] for r in trend)
    template = Template((ROOT / "report.html").read_text(encoding="utf-8"))
    page = template.substitute(data=data, bank_count=len(payload["banks"]), stock_count=len(trend),
                               flow_count=len(flows), source_count=len(sources), latest=latest)
    return {"index.html": page.encode("utf-8"), "kpis.csv": output_csv(trend),
            "provision_reconciliation.csv": output_csv(flows), "vib_denominator_reconciliation.csv": output_csv(scopes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate and check output bytes")
    args = parser.parse_args()
    for filename, payload in build().items():
        target = ROOT / filename
        if args.check:
            require(target.is_file() and target.read_bytes() == payload, "Outdated " + filename)
        else:
            target.write_bytes(payload)
        print(("Verified " if args.check else "Wrote ") + filename)


if __name__ == "__main__":
    main()
