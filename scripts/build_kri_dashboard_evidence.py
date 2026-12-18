"""Validate and generate the public dashboard's KRI evidence from tracked aggregate CSVs."""

import argparse
import csv
import json
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/kri-evidence.js"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(root, name):
    with (root / "outputs" / (name + ".csv")).open(
        encoding="utf-8-sig", newline=""
    ) as file:
        rows = {}
        for row in csv.DictReader(file):
            key = row["kri_id"]
            require(
                re.fullmatch(r"KRI-[0-9]{3}", key or "") and key not in rows,
                f"Missing or duplicate KRI in {name}: {key}",
            )
            rows[key] = row
        return rows


def classify(value, green, amber, direction):
    if direction == "higher_bad" and green <= amber:
        return "GREEN" if value <= green else "AMBER" if value <= amber else "RED"
    if direction == "lower_bad" and amber <= green:
        return "GREEN" if value >= green else "AMBER" if value >= amber else "RED"
    raise ValueError(f"Invalid threshold direction/order: {direction}")


def collect(root):
    kris, alerts, actions = (
        read(root, name)
        for name in (
            "kri_status_summary",
            "early_warning_alerts",
            "management_action_summary",
        )
    )
    require(kris, "KRI source is empty")
    adverse = {k for k, r in kris.items() if r["status"] in {"AMBER", "RED"}}
    require(
        adverse == alerts.keys() == actions.keys(), "Alert/action coverage mismatch"
    )
    require(
        len({r["ews_id"] for r in alerts.values()}) == len(alerts),
        "Duplicate alert IDs",
    )
    require(
        len({r["action_id"] for r in actions.values()}) == len(actions),
        "Duplicate action IDs",
    )

    result = []
    for key, row in sorted(kris.items()):
        value, green, amber = (
            Decimal(row[k])
            for k in ("current_value", "green_threshold", "amber_threshold")
        )
        direction = row["direction"]
        require(
            classify(value, green, amber, direction) == row["status"],
            f"KRI status mismatch: {key}",
        )
        prior = Decimal(row["prior_value"]) if row["prior_value"] else None
        if prior is None:
            require(
                row["prior_period"] == "NOT_AVAILABLE"
                and not row["change"]
                and row["alert_state"] == "STATIC_REVIEW",
                f"Partial prior period: {key}",
            )
        else:
            require(
                row["prior_period"] not in {"", "NOT_AVAILABLE"}
                and bool(row["change"]),
                f"Missing comparison: {key}",
            )
            require(
                abs(value - prior - Decimal(row["change"])) <= Decimal("1e-12"),
                f"Movement mismatch: {key}",
            )
            require(
                classify(prior, green, amber, direction) == row["prior_status"],
                f"Prior status mismatch: {key}",
            )
        escalation = None
        if key in alerts:
            alert, action = alerts[key], actions[key]
            for field in (
                "metric",
                "owner",
                "current_period",
                "prior_period",
                "current_value",
                "prior_value",
                "status",
                "alert_state",
                "affected_accounts",
                "source_scope",
                "direction",
                "green_threshold",
                "amber_threshold",
            ):
                require(
                    alert[field] == row[field], f"Alert differs from KRI: {key} {field}"
                )
            for left, right in (
                ("alert_id", "ews_id"),
                ("owner", "owner"),
                ("due_date", "due_date"),
                ("status", "workflow_status"),
                ("quantified_remediation", "recommended_action"),
            ):
                require(
                    action[left] == alert[right],
                    f"Action differs from alert: {key} {left}",
                )
            escalation = dict(
                id=alert["ews_id"],
                action=action["action_id"],
                instruction=action["quantified_remediation"],
                status=action["status"],
                due=action["due_date"],
            )
        result.append(
            dict(
                id=key,
                metric=row["metric"],
                owner=row["owner"],
                value=float(value),
                status=row["status"],
                state=row["alert_state"],
                affected=int(row["affected_accounts"]),
                period=row["current_period"],
                priorPeriod=row["prior_period"] if prior is not None else None,
                priorValue=float(prior) if prior is not None else None,
                direction=direction,
                green=float(green),
                amber=float(amber),
                escalation=escalation,
            )
        )
    return result


def render(rows):
    body = json.dumps(rows, ensure_ascii=False, allow_nan=False, indent=2)
    return (
        "// Generated by scripts/build_kri_dashboard_evidence.py.\nconst KRI_SOURCE_ROWS = "
        + body
        + ";\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Validate without rewriting evidence"
    )
    args = parser.parse_args()
    rows = collect(ROOT)
    data = render(rows)
    if args.check:
        if data != OUT.read_text(encoding="utf-8"):
            raise SystemExit(
                "Dashboard KRI evidence is stale. Re-run scripts/build_kri_dashboard_evidence.py."
            )
        print(
            f"{len(rows)} dashboard KRIs reconcile to frozen values, periods, alerts and actions."
        )
    else:
        OUT.write_text(data, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
