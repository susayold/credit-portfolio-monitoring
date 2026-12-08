"""Create a portable Power BI Desktop PBIP (PBIR report and TMDL model)."""
from __future__ import annotations

import csv
import json
import uuid
from decimal import Decimal
from pathlib import Path

NAME = "SME_Limit_Monitoring"
URL = "https://developer.microsoft.com/json-schemas/fabric/"
THEME = "CY24SU10"
INK = "#17364F"
TEAL = "#126E68"
GRAY = "#486275"
PALE = "#EFF6F8"
OFF_WHITE = "#F7FAFC"
WHITE = "#FFFFFF"
NAMESPACE = uuid.UUID("64dee853-bc82-4bce-a6f1-dbfb0b6b5082")

# Source column, display column and storage type. Money is imported in VND then displayed in billions.
CLOSE = (
    ("snapshot_on", "Ngày chốt", "text"),
    ("edition", "Phiên", "text"),
    ("cutoff_at", "Cutoff UTC", "text"),
    ("release_status", "Phát hành", "text"),
    ("facilities", "Hạn mức", "int"),
    ("held_facilities", "Chờ đối soát", "int"),
    ("confirmed_breaches", "Vượt xác nhận", "int"),
    ("confirmed_excess_vnd", "Phần vượt tỷ", "money"),
    ("reported_balance_vnd", "Dư nợ công bố tỷ", "money"),
    ("reported_utilization", "Sử dụng danh mục", "ratio"),
    ("reported_par30", "PAR30", "ratio"),
)
FACILITY = (
    ("snapshot_key", "SnapshotKey", "key"),
    ("snapshot_on", "Ngày chốt", "text"),
    ("edition", "Phiên", "text"),
    ("facility_id", "Mã hạn mức", "text"),
    ("obligor_id", "Mã khách hàng", "text"),
    ("group_id", "Nhóm KH", "text"),
    ("branch", "Chi nhánh", "text"),
    ("industry", "Ngành", "text"),
    ("alert", "Cảnh báo", "text"),
    ("balance_vnd", "Dư nợ tỷ", "money"),
    ("control_vnd", "Kiểm soát tỷ", "money"),
    ("limit_vnd", "Hạn mức tỷ", "money"),
    ("variance_vnd", "Sai lệch tỷ", "money"),
    ("utilization", "Sử dụng", "ratio"),
    ("dpd", "DPD", "int"),
    ("excess_vnd", "Phần vượt tỷ", "money"),
    ("opening_vnd", "Đầu kỳ tỷ", "money"),
    ("drawn_vnd", "Giải ngân tỷ", "money"),
    ("repaid_vnd", "Thu gốc tỷ", "money"),
    ("adjusted_vnd", "Điều chỉnh tỷ", "money"),
    ("bridge_diff_vnd", "Lệch cầu nối tỷ", "money"),
    ("allocated_eligible_vnd", "TSBĐ phân bổ tỷ", "money"),
    ("decision_ref", "Quyết định hạn mức", "text"),
    ("limit_effective_on", "Hiệu lực hạn mức", "text"),
)
EVIDENCE = (
    ("snapshot_key", "SnapshotKey", "key"),
    ("facility_id", "Mã hạn mức", "text"),
    ("source_row", "Dòng nguồn", "text"),
    ("event_id", "Mã giao dịch", "text"),
    ("version", "Phiên bản", "int"),
    ("draw_id", "Khế ước", "text"),
    ("posted_on", "Ngày hạch toán", "text"),
    ("ingested_at", "Nhận UTC", "text"),
    ("kind", "Loại", "text"),
    ("principal_vnd", "Gốc có dấu tỷ", "money"),
    ("evidence_status", "Xử lý tại cutoff", "text"),
)
TABLES = {"KyChot": ("close_summary", CLOSE), "HanMuc": ("snapshots", FACILITY),
          "GiaoDich": ("evidence", EVIDENCE)}
MEASURES = {
    "Dư nợ bản trình lại": ('CALCULATE(MAX(KyChot[Dư nợ công bố tỷ]), KyChot[Phiên] = "RESTATED")', "#,0.00"),
    "PAR30 bản trình lại": ('CALCULATE(MAX(KyChot[PAR30]), KyChot[Phiên] = "RESTATED")', "0.00%"),
}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def schema(path):
    return {"$schema": f"{URL}{path}/schema.json"}


def js(path, schema_path, **data):
    write(path, json.dumps({**schema(schema_path), **data}, ensure_ascii=False, indent=2) + "\n")


def stable_id(name):
    return str(uuid.uuid5(NAMESPACE, name))


def m_string(value):
    return '"' + value.replace('"', '""') + '"'


def storage_type(kind):
    return {"text": ("string", "type text"), "key": ("string", "type text"), "int": ("int64", "Int64.Type"),
            "money": ("double", "type number"), "ratio": ("double", "type number")}[kind]


def m_rows(source, columns):
    with source.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            fields = []
            for name, _, kind in columns:
                value = row[name]
                if value == "":
                    point = "null"
                elif kind == "money":
                    point = format(Decimal(int(value)) / 1_000_000_000, "f")
                elif kind in {"int", "ratio"}:
                    point = value
                else:
                    point = m_string(value)
                fields.append(point)
            yield "\t\t\t\t\t\t{" + ", ".join(fields) + "}"


def tmdl_table(table, source, columns):
    result = [f"table {table}", f"\tlineageTag: {stable_id(table)}"]
    for title, (dax, fmt) in (MEASURES if table == "KyChot" else {}).items():
        result.extend(("", f"\tmeasure '{title}' = {dax}", f"\t\tformatString: {fmt}",
                       f"\t\tlineageTag: {stable_id(table + ':measure:' + title)}"))
    for source_name, label, kind in columns:
        result.extend(("", f"\tcolumn '{label}'", f"\t\tdataType: {storage_type(kind)[0]}",
                       f"\t\tlineageTag: {stable_id(table + ':' + source_name)}", "\t\tsummarizeBy: none",
                       f"\t\tsourceColumn: {source_name}"))
        if kind == "key":
            result.append("\t\tisHidden")
        elif kind in {"money", "ratio", "int"}:
            result.append("\t\tformatString: " + {"money": "#,0.00;(#,0.00);0.00", "ratio": "0.00%", "int": "0"}[kind])

    types = ", ".join(n + " = " + storage_type(k)[1].removeprefix("type ") for n, _, k in columns)

    return "\n".join(result) + (
        f"\n\n\tpartition {table} = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        "\t\t\t\t#table(\n"
        f"\t\t\t\t\ttype table [{types}],\n"
        "\t\t\t\t\t{\n"
        + ",\n".join(m_rows(source, columns)) + "\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t)\n"
        "\n\tannotation PBI_ResultType = Table\n"
    )


def lit(v):
    if isinstance(v, bool):
        raw = str(v).lower()
    elif isinstance(v, (int, float)):
        raw = f"{v}D"
    else:
        raw = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": raw}}}


def fill(value):
    return {"solid": {"color": lit(value)}}


def props(**items):
    return [{"properties": items}]


def proj(table, column, measure=False):
    return {
        "field": {("Measure" if measure else "Column"): {"Expression": {"SourceRef": {"Entity": table}},
                                                       "Property": column}},
        "queryRef": f"{table}.{column}", "nativeQueryRef": column, "active": True,
    }


def container(title, bordered=True):
    options = {
        "background": props(show=lit(bordered), color=fill(WHITE), transparency=lit(0)),
        "border": props(show=lit(bordered), color=fill("#DCE6EB"), radius=lit(6), width=lit(1)),
    }
    if title:
        options["title"] = props(show=lit(True), text=lit(title), fontFamily=lit("Segoe UI Semibold"),
                                 fontSize=lit(12), fontColor=fill(INK))
    return options


def data_visual(kind, fields, title, styles=None, sort=None):
    query = {"queryState": {role: {"projections": terms} for role, terms in fields.items()}}
    if sort:
        term, direction = sort
        query["sortDefinition"] = {"sort": [{"field": term["field"], "direction": direction}]}
    return {
        "visualType": kind,
        "query": query,
        "objects": styles or {},
        "visualContainerObjects": container(title),
        "drillFilterOtherVisuals": True,
    }


def table_visual(table, columns, title, sort=None):
    styles = {
        "columnHeaders": props(fontSize=lit(11), fontColor=fill(WHITE), backColor=fill(INK), wordWrap=lit(True)),
        "values": props(fontSize=lit(11), fontColor=fill(INK), backColorPrimary=fill(WHITE),
                        backColorSecondary=fill(OFF_WHITE), wordWrap=lit(False)),
        "grid": props(rowPadding=lit(4), gridHorizontal=lit(True), gridHorizontalColor=fill("#E5EDF1")),
        "total": props(totals=lit(False)),
    }
    ordered = (proj(table, sort[0]), sort[1]) if sort else None
    return data_visual("tableEx", {"Values": [proj(table, c) for c in columns]}, title, styles, ordered)


def chart_visual(measure, title):
    common_axis = {"show": lit(True), "showAxisTitle": lit(False), "labelColor": fill(GRAY), "fontSize": lit(10)}
    return data_visual("lineChart", {"Category": [proj("KyChot", "Ngày chốt")], "Y": [proj("KyChot", measure, True)]},
                       title, {
                           "categoryAxis": props(**common_axis),
                           "valueAxis": props(**common_axis, gridlineShow=lit(True), gridlineColor=fill("#DCE6EB")),
                           "legend": props(show=lit(False)),
                           "dataPoint": props(defaultColor=fill(TEAL)),
                       }, (proj("KyChot", "Ngày chốt"), "Ascending"))


def textbox(text, size=13, color=GRAY, bold=False):
    return {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [{
            "textRuns": [{"value": text, "textStyle": {"fontFamily": "Segoe UI Semibold" if bold else "Segoe UI",
                                                       "fontSize": f"{size}px", "color": color}}],
            "horizontalTextAlignment": "left",
        }]}}]},
        "visualContainerObjects": container(None, False),
    }


def slicer(column):
    return data_visual("slicer", {"Values": [proj("HanMuc", column)]}, None, {
        "data": props(mode=lit("Dropdown")),
        "items": props(fontFamily=lit("Segoe UI"), textSize=lit(11), fontColor=fill(INK)),
    })


def add_page(report, slug, title, visuals):
    page_id = uuid.uuid5(NAMESPACE, f"page:{slug}").hex[:20]
    definition = report / "definition/pages" / page_id
    js(definition / "page.json", "item/report/definition/page/1.3.0",
       name=page_id, displayName=title, displayOption="FitToPage", height=900, width=1440,
       objects={"background": props(color=fill(OFF_WHITE), transparency=lit(0))})
    for order, (label, (x, y, w, h), visual) in enumerate(visuals, start=1):
        vis_id = uuid.uuid5(NAMESPACE, f"{page_id}:{label}").hex[:20]
        js(definition / "visuals" / vis_id / "visual.json", "item/report/definition/visualContainer/2.0.0",
           name=vis_id, position={"x": x, "y": y, "width": w, "height": h,
                                  "z": order*1000, "tabOrder": order*1000}, visual=visual)
    return page_id


def build_project(data_dir: Path, root: Path):
    model = root / f"{NAME}.SemanticModel"
    report = root / f"{NAME}.Report"
    js(root / f"{NAME}.pbip", "pbip/pbipProperties/1.0.0",
       version="1.0", artifacts=[{"report": {"path": report.name}}], settings={"enableAutoRecovery": True})
    js(report / "definition.pbir", "item/report/definitionProperties/2.0.0",
       version="4.0", datasetReference={"byPath": {"path": f"../{model.name}"}})
    js(model / "definition.pbism", "item/semanticModel/definitionProperties/1.0.0",
       version="4.2", settings={"qnaEnabled": False})
    write(model / "definition/database.tmdl", f"database {stable_id('database')}\n"
          "\tcompatibilityLevel: 1600\n\tcompatibilityMode: powerBI\n")
    write(model / "definition/model.tmdl",
          "model Model\n\tculture: vi-VN\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\n"
          "annotation __PBI_TimeIntelligenceEnabled = 0\n\nannotation PBI_ProTooling = [\"DevMode\"]\n\n"
          + "annotation PBI_QueryOrder = " + json.dumps(list(TABLES)) + "\n\n"
          + "\n".join(f"ref table {t}" for t in TABLES) + "\n")
    write(model / "definition/relationships.tmdl",
          f"relationship {stable_id('evidence-to-snapshot')}\n"
          "\tfromColumn: GiaoDich.SnapshotKey\n\ttoColumn: HanMuc.SnapshotKey\n")
    for table, (source, columns) in TABLES.items():
        write(model / "definition/tables" / f"{table}.tmdl", tmdl_table(table, data_dir / f"{source}.csv", columns))

    base_theme = {"name": THEME, "reportVersionAtImport": "5.61", "type": "SharedResources"}
    js(report / "definition/report.json", "item/report/definition/report/1.2.0",
       themeCollection={"baseTheme": base_theme}, layoutOptimization="None",
       settings={"defaultDrillFilterOtherVisuals": True},
       resourcePackages=[{"name": "SharedResources", "type": "SharedResources",
                          "items": [{"name": THEME, "path": f"BaseThemes/{THEME}.json", "type": "BaseTheme"}]}])
    js(report / "definition/version.json", "item/report/definition/versionMetadata/1.0.0", version="2.0.0")

    first = add_page(report, "overview", "Tổng quan kỳ chốt", [
        ("heading", (32, 16, 1200, 50), textbox("Giám sát hạn mức tín dụng SME", 30, INK, True)),
        ("context", (32, 70, 1376, 45), textbox("Dữ liệu mô phỏng  ·  Hạn mức vốn lưu động quay vòng  ·  Kỳ chốt 06–11/2026", 15)),
        ("balance", (32, 131, 678, 280), chart_visual("Dư nợ bản trình lại", "Dư nợ cuối kỳ theo bản trình lại (tỷ VND)")),
        ("par30", (730, 131, 678, 280), chart_visual("PAR30 bản trình lại", "Tỷ trọng dư nợ 30+ DPD theo bản trình lại")),
        ("closings", (32, 434, 1376, 388), table_visual("KyChot",
            ["Ngày chốt", "Phiên", "Phát hành", "Hạn mức", "Chờ đối soát", "Vượt xác nhận", "Phần vượt tỷ",
             "Dư nợ công bố tỷ", "Sử dụng danh mục", "PAR30"], "Đối chiếu hai phiên chốt tháng",
            ("Ngày chốt", "Descending"))),
        ("note", (32, 840, 1376, 45), textbox("HOLD: số dư công bố, tỷ lệ sử dụng và PAR30 để trống. Mở tab Điều tra cảnh báo để xem chi tiết theo hạn mức.", 13)),
    ])
    second = add_page(report, "investigate", "Điều tra cảnh báo", [
        ("heading", (32, 16, 1300, 50), textbox("Điều tra hạn mức và giao dịch", 30, INK, True)),
        ("context", (32, 70, 1376, 35), textbox("Chọn 2026-11-30 và F001 hoặc F002. Bấm một dòng hạn mức để lọc bảng giao dịch phía dưới.", 14)),
        ("date", (32, 113, 230, 76), slicer("Ngày chốt")),
        ("edition", (276, 113, 230, 76), slicer("Phiên")),
        ("facility", (520, 113, 225, 76), slicer("Mã hạn mức")),
        ("alert", (759, 113, 251, 76), slicer("Cảnh báo")),
        ("group", (1024, 113, 230, 76), slicer("Nhóm KH")),
        ("snapshot", (32, 205, 1376, 292), table_visual("HanMuc",
            ["Ngày chốt", "Phiên", "Mã hạn mức", "Nhóm KH", "Cảnh báo", "Dư nợ tỷ", "Hạn mức tỷ",
             "Kiểm soát tỷ", "Sai lệch tỷ", "Phần vượt tỷ", "Sử dụng", "DPD", "Quyết định hạn mức"],
            "Số dư và hạn mức theo phiên", ("Ngày chốt", "Descending"))),
        ("evidence", (32, 516, 1376, 305), table_visual("GiaoDich",
            ["Mã hạn mức", "Mã giao dịch", "Dòng nguồn", "Phiên bản", "Khế ước", "Ngày hạch toán",
             "Nhận UTC", "Loại", "Gốc có dấu tỷ", "Xử lý tại cutoff"], "Truy vết giao dịch",
             ("Ngày hạch toán", "Descending"))),
        ("note", (32, 841, 1376, 43), textbox("Số tiền tính bằng tỷ đồng. Giá trị tại bản gốc bị chặn dùng để điều tra. Ngày nhận lưu theo UTC.", 13)),
    ])
    js(report / "definition/pages/pages.json", "item/report/definition/pagesMetadata/1.0.0",
       pageOrder=[first, second], activePageName=first)
