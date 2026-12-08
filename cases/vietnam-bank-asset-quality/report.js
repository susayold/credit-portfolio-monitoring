"use strict";

const data = JSON.parse(document.querySelector("#project-data").textContent);
const period = document.querySelector("#period");
const sort = document.querySelector("#sort");
const ticker = document.querySelector("#ticker");
const flowPeriod = document.querySelector("#flow-period");
const display = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const money = value => display.format(value / 1_000_000_000);
const decimal = value => value === null ? "—" : display.format(value);
const signed = value => value > 0 ? "+" + decimal(value) : decimal(value);
const dateLabel = value => value.split("-").reverse().join("/");
const flowLabel = row => dateLabel(row.period_start) + " – " + dateLabel(row.period_end);
const flowKey = row => row.period_start + "/" + row.period_end;

function link(label, source, page) {
  const node = document.createElement("a");
  node.textContent = label;
  node.href = data.sources[source].url + (page ? "#page=" + page : "");
  return node;
}

function table(id, records) {
  const body = document.querySelector(id + " tbody");
  body.replaceChildren();
  for (const record of records) {
    const row = body.insertRow();
    for (const [i, value] of record.entries()) {
      const cell = document.createElement(i === 0 ? "th" : "td");
      if (i === 0) cell.scope = "row";
      if (value instanceof Node) cell.append(value);
      else cell.textContent = value;
      row.append(cell);
    }
  }
}

function setOptions(input, entries) {
  input.replaceChildren(...entries.map(([value, name]) => new Option(name, value)));
}

function scopeCell(row) {
  const node = document.createElement("div");
  node.append(data.definitions[row.comparison_scope], document.createElement("br"),
    link("Nhóm nợ · tr. " + row.groups_page, row.source_id, row.groups_page), " · ",
    link("Dự phòng · tr. " + row.allowance_page, row.source_id, row.allowance_page));
  if (row.stock_note) {
    const note = document.createElement("small");
    note.textContent = row.stock_note;
    node.append(note);
  }
  return node;
}

function renderPeers() {
  const view = data.stock.filter(row => row.as_of === period.value);
  view.sort((a, b) => (b[sort.value] ?? -Infinity) - (a[sort.value] ?? -Infinity) || a.ticker.localeCompare(b.ticker));
  document.querySelector("#coverage").textContent =
    view.length + "/" + Object.keys(data.banks).length + " ngân hàng có dữ liệu đã đối soát tại " + dateLabel(period.value) + ".";
  table("#peer-table", view.map(row => [
    row.ticker + " · " + data.banks[row.ticker], money(row.gross_loans), decimal(row.group2_pct),
    decimal(row.npl_pct), decimal(row.core_coverage_pct), signed(row.npl_rate_change_pp), scopeCell(row),
  ]));
}

function renderFlows() {
  const matching = data.flows.filter(row => row.ticker === ticker.value && flowKey(row) === flowPeriod.value);
  const order = Object.keys(data.categories);
  matching.sort((a, b) => order.indexOf(a.component) - order.indexOf(b.component));
  table("#flows-table", matching.map(row => [
    data.categories[row.component], money(row.opening), money(row.charge_net), money(row.utilisation),
    money(row.other_signed), money(row.closing), row.residual,
    link("Tr. " + row.flow_page + (row.flow_end_page === row.flow_page ? "" : "–" + row.flow_end_page),
      row.source_id, row.flow_page),
  ]));
  document.querySelector("#flow-note").textContent = matching.length
    ? "Cuối kỳ = đầu kỳ + trích lập ròng − sử dụng + điều chỉnh có dấu. " +
      (matching.find(row => row.flow_note)?.flow_note ?? "")
    : "Chưa có cầu nối dự phòng đủ bằng chứng cho kỳ đang chọn.";
}

function renderBank() {
  const view = data.stock.filter(row => row.ticker === ticker.value);
  table("#trend-table", view.map(row => [
    dateLabel(row.as_of), money(row.group2), money(row.npl), decimal(row.npl_pct),
    signed(row.npl_stock_effect_pp), signed(row.npl_base_effect_pp), scopeCell(row),
  ]));
  const options = new Map(data.flows.filter(row => row.ticker === ticker.value)
    .map(row => [flowKey(row), flowLabel(row)]));
  setOptions(flowPeriod, [...options].reverse());
  renderFlows();
}

const periods = [...new Set(data.stock.map(r => r.as_of))].reverse();
setOptions(period, periods.map(day => [day, dateLabel(day)]));
setOptions(ticker, Object.entries(data.banks).map(([code, name]) => [code, code + " · " + name]));
ticker.value = "VIB";

table("#scope-table", data.scopes.map(row => [
  dateLabel(row.as_of), money(row.npl), money(row.loans), money(row.disclosed_base),
  decimal(row.narrow_rate_pct), decimal(row.broad_rate_pct), decimal(row.reported_bps / 100),
  link("Tr. " + row.page, row.source_id, row.page),
]));
const fieldNames = {
  group1: "Nhóm 1", group2: "Nhóm 2", group3: "Nhóm 3", group4: "Nhóm 4", group5: "Nhóm 5",
  gross_loans: "Cho vay khách hàng gộp", general_allowance: "Dự phòng chung",
  specific_allowance: "Dự phòng cụ thể", total_allowance: "Tổng dự phòng",
};
const integer = new Intl.NumberFormat("vi-VN");
table("#version-table", data.versions.map(row => {
  const evidence = document.createElement("div");
  evidence.append(link("BCTC năm", row.original_source, row.original_page), " · ",
    link("BCTC quý III", row.revised_source, row.revised_page));
  return [fieldNames[row.field], integer.format(row.original), integer.format(row.revised),
    integer.format(row.delta), evidence];
}));
table("#source-table", Object.values(data.sources).map(source => [
  source.source_id, dateLabel(source.statement_end), source.review, source.publisher,
  link("Mở PDF", source.source_id),
]));

period.addEventListener("change", renderPeers);
sort.addEventListener("change", renderPeers);
ticker.addEventListener("change", renderBank);
flowPeriod.addEventListener("change", renderFlows);
renderPeers();
renderBank();
