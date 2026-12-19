(function () {
  "use strict";

  const root = document.getElementById("project-root");
  const projectId = document.body.dataset.projectId;
  const project = window.PORTFOLIO_PROJECTS && window.PORTFOLIO_PROJECTS[projectId];

  if (!root || !project) {
    if (root) {
      root.innerHTML = '<main class="container" style="padding:80px 0"><h1>Project page unavailable</h1><p>Return to <a href="index.html">the portfolio overview</a>.</p></main>';
    }
    return;
  }

  const escapeHtml = function (value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  };

  const header = `
    <a class="skip-link" href="#main-content">Skip to project content</a>
    <div class="scroll-progress" data-scroll-progress aria-hidden="true"></div>
    <header class="site-header">
      <a class="brand" href="index.html" aria-label="Financial Risk Analytics Portfolio home">
        <span class="brand-mark" data-i18n-ignore>FR</span>
        <span class="brand-copy"><strong>Financial Risk Analytics</strong><small>Completed risk analytics project</small></span>
      </a>
      <button class="menu-button" type="button" data-menu-button aria-expanded="false" aria-label="Open navigation">
        <span></span><span></span><span></span>
      </button>
      <nav class="site-nav" data-site-nav aria-label="Primary navigation">
        <a href="#problem">Problem</a>
        <a href="#data">Data</a>
        <a href="#process">Process</a>
        <a href="#results">Results</a>
        <a href="#validation">Validation</a>
        <a href="#artifacts">Artifacts</a>
        <a href="#artifacts">Project files</a>
      </nav>
    </header>`;

  const metrics = project.metrics.map(function (metric) {
    return `<article><strong>${escapeHtml(metric.value)}</strong><span>${escapeHtml(metric.label)}</span></article>`;
  }).join("");

  const dataLayers = project.dataLayers.map(function (layer) {
    return `
      <article class="data-layer reveal">
        <span class="layer-meta">${escapeHtml(layer.meta)}</span>
        <h3>${escapeHtml(layer.title)}</h3>
        <p>${escapeHtml(layer.text)}</p>
      </article>`;
  }).join("");

  const formulas = project.formulas.map(function (formula) {
    return `
      <article class="formula-card reveal">
        <h3>${escapeHtml(formula.name)}</h3>
        <code>${escapeHtml(formula.expression)}</code>
        <p>${escapeHtml(formula.meaning)}</p>
        <span class="formula-use"><strong class="inline-label">Decision use:</strong> ${escapeHtml(formula.use)}</span>
      </article>`;
  }).join("");

  const process = project.process.map(function (step, index) {
    return `
      <article class="process-step reveal">
        <span class="step-number">${String(index + 1).padStart(2, "0")}</span>
        <div class="process-copy">
          <h3>${escapeHtml(step.title)}</h3>
          <p>${escapeHtml(step.text)}</p>
          <small><strong class="inline-label">Evidence:</strong> ${escapeHtml(step.evidence)}</small>
        </div>
      </article>`;
  }).join("");

  const tables = project.resultTables.map(function (table) {
    const headers = table.headers.map(function (headerCell) {
      return `<th scope="col">${escapeHtml(headerCell)}</th>`;
    }).join("");
    const rows = table.rows.map(function (row) {
      return `<tr>${row.map(function (cell) { return `<td>${escapeHtml(cell)}</td>`; }).join("")}</tr>`;
    }).join("");
    return `
      <div class="result-block reveal" style="margin-top:28px">
        <h3>${escapeHtml(table.title)}</h3>
        <p class="muted">${escapeHtml(table.note)}</p>
        <div class="result-table-wrap">
          <table class="result-table">
            <thead><tr>${headers}</tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>`;
  }).join("");

  const alerts = project.alerts.map(function (alert) {
    return `<li class="${escapeHtml(alert.tone)}">${escapeHtml(alert.text)}</li>`;
  }).join("");

  const charts = project.charts.map(function (chart) {
    return `
      <figure class="chart-card reveal">
        <button class="chart-button" type="button" data-expand-image="${escapeHtml(chart.src)}" data-image-alt="${escapeHtml(chart.alt)}" aria-label="Open chart: ${escapeHtml(chart.alt)}">
          <img src="${escapeHtml(chart.src)}" alt="${escapeHtml(chart.alt)}" loading="lazy">
        </button>
        <figcaption>${escapeHtml(chart.caption)}</figcaption>
      </figure>`;
  }).join("");

  const validationCards = project.validation.cards.map(function (card) {
    return `<article class="validation-card reveal"><h3>${escapeHtml(card.title)}</h3><p>${escapeHtml(card.text)}</p></article>`;
  }).join("");

  const limitations = project.limitations.map(function (item) {
    return `<li>${escapeHtml(item)}</li>`;
  }).join("");

  const employerValues = project.employerValues.map(function (item) {
    return `<article class="employer-card reveal"><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.text)}</p></article>`;
  }).join("");

  const artifacts = project.artifacts.length ? project.artifacts.map(function (artifact) {
    return `
      <li>
        <a href="${escapeHtml(artifact.href)}">
          <span><strong>${escapeHtml(artifact.label)}</strong><small>${escapeHtml(artifact.detail)}</small></span>
          <span class="artifact-type" data-i18n-ignore>${escapeHtml(artifact.type)}</span>
        </a>
      </li>`;
  }).join("") : '<li><span class="muted">No validated public artifacts are claimed for this deferred or unfinished project.</span></li>';

  const heroAction = project.heroAction ? `
    <div class="hero-actions" style="margin-top:22px">
      <a class="button primary" href="${escapeHtml(project.heroAction.href)}">${escapeHtml(project.heroAction.label)}</a>
      <span class="muted">${escapeHtml(project.heroAction.detail)}</span>
    </div>` : "";

  const formulaSection = project.formulas.length ? `
    <section class="project-section" id="formulas">
      <p class="eyebrow">Analytical core</p>
      <h2>Formulas that drive the decision</h2>
      <p class="lead">Each formula is shown with its business meaning and the decision it supports. Tool choice is secondary to correct risk logic.</p>
      <div class="formula-grid">${formulas}</div>
    </section>` : "";

  const chartSection = project.charts.length ? `
    <section class="project-section" id="visuals">
      <p class="eyebrow">Visual evidence</p>
      <h2>What the analytical outputs show</h2>
      <p class="lead">Charts are generated from the analytical outputs. Select a chart to inspect the underlying result at full size.</p>
      <div class="chart-grid">${charts}</div>
    </section>` : "";

  const tocLinks = [
    ["problem", "Decision problem"],
    ["data", "Data"],
    ...(project.formulas.length ? [["formulas", "Formulas"]] : []),
    ["process", "Process"],
    ...(project.resultTables.length ? [["results", "Results"]] : []),
    ...(project.charts.length ? [["visuals", "Visuals"]] : []),
    ["validation", "Validation"],
    ["power-bi", "Power BI"],
    ["artifacts", "Artifacts"]
  ].map(function (item) { return `<a href="#${item[0]}">${item[1]}</a>`; }).join("");

  root.style.setProperty("--project-accent", project.accent);
  root.innerHTML = `
    ${header}
    <main id="main-content">
      <section class="project-hero" style="--project-accent:${escapeHtml(project.accent)}">
        <div class="container project-hero-grid">
          <div>
            <div class="project-kicker">
              <p class="eyebrow">${escapeHtml(project.category)}</p>
              <span class="status ${escapeHtml(project.statusClass)}">${escapeHtml(project.status)}</span>
            </div>
            <h1>${escapeHtml(project.title)}</h1>
            <p class="project-thesis">${escapeHtml(project.thesis)}</p>
            <div class="tag-list">${project.tags.map(function (tag) { return `<span class="tag">${escapeHtml(tag)}</span>`; }).join("")}</div>
            ${heroAction}
            <a class="bi-jump" href="#power-bi">Power BI report ↓</a>
          </div>
        </div>
      </section>

      <section class="metric-rail" aria-label="Project headline evidence">${metrics}</section>

      <div class="project-shell">
        <aside class="project-toc" aria-label="Project contents">
          <strong>On this page</strong>
          <nav>${tocLinks}</nav>
        </aside>

        <div class="project-main">
          <section class="project-section" id="problem">
            <p class="eyebrow">Business problem</p>
            <h2>Decision supported by the analysis</h2>
            <blockquote class="decision-question">${escapeHtml(project.business.question)}</blockquote>
            <div class="three-up">
              <article class="info-block reveal"><h3>Why it matters</h3><p>${escapeHtml(project.business.context)}</p></article>
              <article class="info-block reveal"><h3>Analytical deliverables</h3><p>${escapeHtml(project.business.output)}</p></article>
              <article class="info-block reveal"><h3>Analytical approach</h3><p>${escapeHtml(project.employerValues[0].text)}</p></article>
            </div>
          </section>

          <section class="project-section" id="data">
            <p class="eyebrow">Population & evidence</p>
            <h2>Data architecture and claim boundary</h2>
            <p class="lead">The project distinguishes observed evidence, proxy assumptions, synthetic controls and reference data before any result is interpreted.</p>
            <div class="data-layer-grid">${dataLayers}</div>
          </section>

          ${formulaSection}

          <section class="project-section" id="process">
            <p class="eyebrow">End-to-end flow</p>
            <h2>How the project moves from source to decision</h2>
            <div class="process-list">${process}</div>
          </section>

          ${project.resultTables.length ? `
            <section class="project-section" id="results">
              <p class="eyebrow">Analytical results</p>
              <h2>Results, interpretation and management action</h2>
              ${tables}
              <h3 style="margin-top:34px">Material risk signals</h3>
              <ul class="alert-list">${alerts}</ul>
              <div class="decision-panel reveal">
                <div><h3>Risk assessment</h3><p>${escapeHtml(project.decision.finding)}</p></div>
                <div class="recommendation"><h3>Management recommendation</h3><p>${escapeHtml(project.decision.recommendation)}</p></div>
              </div>
            </section>` : `
            <section class="project-section" id="results">
              <p class="eyebrow">Current state</p>
              <h2>No result is claimed before implementation</h2>
              <ul class="alert-list">${alerts}</ul>
              <div class="decision-panel reveal">
                <div><h3>Risk assessment</h3><p>${escapeHtml(project.decision.finding)}</p></div>
                <div class="recommendation"><h3>Recommendation</h3><p>${escapeHtml(project.decision.recommendation)}</p></div>
              </div>
            </section>`}

          ${chartSection}

          <section class="project-section" id="validation">
            <p class="eyebrow">Control evidence</p>
            <h2>Validation and limitations</h2>
            <p class="lead">${escapeHtml(project.validation.headline)}</p>
            <div class="validation-grid">${validationCards}</div>
            <h3 style="margin-top:32px">Scope boundaries</h3>
            <ul>${limitations}</ul>
          </section>

          <section class="project-section" id="power-bi">
            <p class="eyebrow">Additional reporting work</p>
            <h2>Portfolio monitoring in Power BI</h2>
            <div class="bi-report">
              <div class="bi-caption">
                <p>Power BI Desktop · 8 report pages · 92 DAX measures</p>
                <button type="button" class="button" id="bi-expand">Full screen</button>
              </div>
              <div class="bi-frame">
                <button type="button" class="bi-exit" aria-label="Exit full screen">×</button>
                <img loading="lazy" width="1251" height="685" src="powerbi/report-01.png?v=3" alt="Power BI Desktop · 01" id="bi-slide">
                <div class="bi-tabs" aria-label="Power BI pages">
                  ${['Overview','Model drift','Migration','Vintage','Credit policy','ECL','Banks & SME','Early warning'].map((label,i)=>'<button type="button" data-bi="'+(i+1)+'" aria-pressed="'+(i===0)+'">0'+(i+1)+' · '+label+'</button>').join('')}
                </div>
              </div>
              <small>Desktop screenshots. Select a tab to view each page.</small>
            </div>
            <article class="bi-insight" data-i18n-ignore aria-live="polite" aria-atomic="true">
              <div class="bi-meta"><b></b><span></span></div>
              <h3></h3>
              <div class="bi-analysis"><p></p><p></p></div>
              <div class="bi-decision"><strong></strong><p></p></div>
            </article>
            <div class="measure-library">
              <h3>DAX measures</h3>
              <div class="measure-tools">
                <select aria-label="Model table" id="measure-table" data-i18n-ignore></select>
                <input type="search" id="measure-query" placeholder="Search DAX" aria-label="Search DAX">
              </div>
              <div id="measure-code" data-i18n-ignore></div>
            </div>
          </section>

          <section class="project-section" id="artifacts">
            <p class="eyebrow">Supporting analysis</p>
            <h2>Methods, controls and source outputs</h2>
            <p class="lead">Key conclusions are linked to the methodology, control reports and supporting summary data.</p>
            <ul class="artifact-list">${artifacts}</ul>
          </section>

          <section class="project-section" id="value">
            <p class="eyebrow">Analytical capabilities</p>
            <h2>Risk analysis and governance capabilities</h2>
            <div class="employer-grid">${employerValues}</div>
          </section>
        </div>
      </div>
      <section class="project-next" style="--project-accent:${escapeHtml(project.accent)}">
        <div class="container project-next-inner">
          <div><p class="eyebrow" style="color:rgba(255,255,255,.72)">Analytical documentation</p><h2>Review the complete methodology and results</h2><p>This repository contains the completed analysis, validation controls and supporting source outputs.</p></div>
          <a class="button" href="#artifacts">Review supporting analysis</a>
        </div>
      </section>
    </main>

    <footer class="site-footer">
      <div class="container footer-inner">
        <div class="footer-summary"><strong>Financial Risk Analytics Portfolio</strong><p>Independent analytical projects built on a governed data pool, with explicit evidence, assumptions and production-use boundaries.</p></div>
        <address class="footer-contact" id="contact">
          <span class="footer-contact-label">Contact</span>
          <strong data-i18n-ignore>Nguyễn Phạm Khôi Nguyên</strong>
          <a data-i18n-ignore href="tel:+84865385817">0865385817</a>
          <a data-i18n-ignore href="mailto:nguyen28052005@gmail.com">nguyen28052005@gmail.com</a>
        </address>
        <nav class="footer-links" aria-label="Footer navigation"><a href="#problem">Problem</a><a href="#results">Results</a><a href="#artifacts">Evidence</a><a href="README.md">README</a></nav>
      </div>
    </footer>

    <dialog class="image-dialog" data-image-dialog aria-label="Expanded project chart">
      <button class="dialog-close" type="button" data-dialog-close aria-label="Close image">X</button>
      <img src="" alt="">
    </dialog>`;
  {
  const formulas = {
  "Segments": {
    "Accounts": "SUM('Segments'[CountRows])",
    "Matured": "SUM('Segments'[Eligible])",
    "Exposure": "SUM('Segments'[Amount])",
    "Bad": "SUM('Segments'[Events])",
    "EL proxy": "SUM('Segments'[Loss])",
    "Bad rate": "DIVIDE([Bad],[Matured])",
    "Exposure share": "DIVIDE([Exposure],CALCULATE([Exposure],REMOVEFILTERS(Segments)))",
    "Loss share": "DIVIDE([EL proxy],CALCULATE([EL proxy],REMOVEFILTERS(Segments)))",
    "EL intensity": "DIVIDE([EL proxy],[Exposure])"
  },
  "Originations": {
    "Booked": "SUM('Originations'[Volume])",
    "Assessed": "SUM('Originations'[Eligible])",
    "Bad accounts": "SUM('Originations'[Events])",
    "Booked amount": "SUM('Originations'[Amount])",
    "Expected loss": "SUM('Originations'[Loss])",
    "Event rate": "DIVIDE([Bad accounts],[Assessed])",
    "Maturity": "DIVIDE([Assessed],[Booked])",
    "Mean PD": "DIVIDE(SUM(Originations[PD total]),[Assessed])"
  },
  "Servicing": {
    "Population": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Base]), Servicing[Month] = LastMonth)",
    "Opening": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Start]), Servicing[Month] = LastMonth)",
    "Inflow": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[New]), Servicing[Month] = LastMonth)",
    "Cures": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Recovered]), Servicing[Month] = LastMonth)",
    "To default": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Charged]), Servicing[Month] = LastMonth)",
    "Closures": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Closed]), Servicing[Month] = LastMonth)",
    "Other": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Net]), Servicing[Month] = LastMonth)",
    "Ending": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[End]), Servicing[Month] = LastMonth)",
    "DPD 30+": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[R30]), Servicing[Month] = LastMonth)",
    "DPD 60+": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[R60]), Servicing[Month] = LastMonth)",
    "DPD 90+": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[R90]), Servicing[Month] = LastMonth)",
    "Defaults": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Default count]), Servicing[Month] = LastMonth)",
    "New defaults": "VAR LastMonth = MAX(Servicing[Month]) RETURN CALCULATE(MAX(Servicing[Flow]), Servicing[Month] = LastMonth)",
    "Bridge gap": "[Opening]+[Inflow]-[Cures]-[To default]-[Closures]+[Other]-[Ending]"
  },
  "Cohorts": {
    "Cohort size": "CALCULATE(SUM(Cohorts[Volume]),Cohorts[MOB]=1)",
    "DPD by age": "DIVIDE(SUM(Cohorts[Late]),SUM(Cohorts[Volume]))",
    "Default by age": "DIVIDE(SUM(Cohorts[Defaults N]),SUM(Cohorts[Volume]))",
    "MOB 3": "CALCULATE([DPD by age],Cohorts[MOB]=3)",
    "MOB 6": "CALCULATE([DPD by age],Cohorts[MOB]=6)",
    "MOB 12": "CALCULATE([DPD by age],Cohorts[MOB]=12)",
    "MOB 24": "CALCULATE([DPD by age],Cohorts[MOB]=24)",
    "MOB 36": "CALCULATE([DPD by age],Cohorts[MOB]=36)",
    "Default at 36": "CALCULATE([Default by age],Cohorts[MOB]=36)"
  },
  "Migration": {
    "Transitions": "SUM(Migration[N])",
    "Current": "DIVIDE(SUM(Migration[C0]),[Transitions])",
    "1–29": "DIVIDE(SUM(Migration[C1]),[Transitions])",
    "30–59": "DIVIDE(SUM(Migration[C2]),[Transitions])",
    "60–89": "DIVIDE(SUM(Migration[C3]),[Transitions])",
    "90+": "DIVIDE(SUM(Migration[C4]),[Transitions])",
    "Default": "DIVIDE(SUM(Migration[C5]),[Transitions])",
    "Closed": "DIVIDE(SUM(Migration[C6]),[Transitions])",
    "Worse": "DIVIDE(SUM(Migration[W]),[Transitions])",
    "Stable": "DIVIDE(SUM(Migration[S]),[Transitions])",
    "Better": "DIVIDE(SUM(Migration[B]),[Transitions])",
    "Cure rate": "DIVIDE(SUM(Migration[Cured]),SUM(Migration[Eligible]))"
  },
  "Indicators": {
    "Indicators count": "COUNTROWS(Indicators)",
    "Red": "COALESCE(CALCULATE(COUNTROWS('Indicators'),KEEPFILTERS('Indicators'[Status]=\"RED\")),0)",
    "Amber": "COALESCE(CALCULATE(COUNTROWS('Indicators'),KEEPFILTERS('Indicators'[Status]=\"AMBER\")),0)",
    "Green": "COALESCE(CALCULATE(COUNTROWS('Indicators'),KEEPFILTERS('Indicators'[Status]=\"GREEN\")),0)"
  },
  "Actions": {
    "Actions count": "COUNTROWS(Actions)",
    "Open items": "COALESCE(CALCULATE(COUNTROWS('Actions'),KEEPFILTERS('Actions'[Status]=\"OPEN\")),0)",
    "Closed items": "COALESCE(CALCULATE(COUNTROWS('Actions'),KEEPFILTERS('Actions'[Status]=\"CLOSED\")),0)",
    "Closure rate": "DIVIDE([Closed items],[Actions count])"
  },
  "Scores": {
    "AUC": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[A]),'Scores'[Month]=D)",
    "KS": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[K]),'Scores'[Month]=D)",
    "Gini": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[G]),'Scores'[Month]=D)",
    "PD PSI": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[P]),'Scores'[Month]=D)",
    "O to E": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[O]),'Scores'[Month]=D)",
    "Calibration gap": "VAR D = MAX('Scores'[Month]) RETURN CALCULATE(MAX('Scores'[Gap]),'Scores'[Month]=D)"
  },
  "Rules": {
    "Approved": "MAX(Rules[A])",
    "Review": "MAX(Rules[R])",
    "Declined": "MAX(Rules[D])",
    "Auto bad": "MAX(Rules[B])",
    "Capture": "MAX(Rules[C])",
    "Auto EL": "MAX(Rules[E])"
  },
  "Scenarios": {
    "Weight": "MAX(Scenarios[W])",
    "Scenario loss": "MAX(Scenarios[E])",
    "ECL rate": "MAX(Scenarios[R])",
    "vs base": "MAX(Scenarios[U])"
  },
  "Provision": {
    "Eligible loans": "SUM('Provision'[N])",
    "EAD": "SUM('Provision'[E])",
    "Base": "SUM('Provision'[B])",
    "Weighted": "SUM('Provision'[W])",
    "Downside": "SUM('Provision'[D])",
    "Severe": "SUM('Provision'[S])",
    "Downside uplift": "DIVIDE([Downside]-[Base],[Base])"
  },
  "Stress": {
    "Stressed ECL": "MAX(Stress[E])",
    "Change": "MAX(Stress[D])"
  },
  "Banks": {
    "NPL": "MAX(Banks[N])/100",
    "Group 2": "MAX(Banks[G])/100",
    "Coverage": "MAX(Banks[C])/100",
    "NPL delta": "MAX(Banks[D])/100"
  },
  "Mortgages": {
    "All loans": "VAR D = MAX('Mortgages'[Month]) RETURN CALCULATE(MAX('Mortgages'[A]),'Mortgages'[Month]=D)/100",
    "Branch": "VAR D = MAX('Mortgages'[Month]) RETURN CALCULATE(MAX('Mortgages'[B]),'Mortgages'[Month]=D)/100",
    "Partner": "VAR D = MAX('Mortgages'[Month]) RETURN CALCULATE(MAX('Mortgages'[C]),'Mortgages'[Month]=D)/100"
  }
};
  const table = document.querySelector('#measure-table');
  const query = document.querySelector('#measure-query');
  const code = document.querySelector('#measure-code');
  for (const [name, measures] of Object.entries(formulas)) {
    table.add(new Option(name + ' (' + Object.keys(measures).length + ')', name));
  }
  function showMeasures() {
    const keyword = query.value.trim().toLowerCase();
    code.replaceChildren();
    for (const [name, expression] of Object.entries(formulas[table.value])) {
      if (!(name+' '+expression).toLowerCase().includes(keyword)) continue;
      const pre = document.createElement('pre');
      const label = document.createElement('strong');
      label.textContent = name;
      pre.append(label, ' = '+expression);
      code.append(pre);
    }
    if (!code.children.length) code.textContent = '0 / '+Object.keys(formulas[table.value]).length;
  }
  table.onchange = () => {query.value = ''; showMeasures()};
  query.oninput = showMeasures;
  showMeasures();
  }
  const viewer = document.querySelector('.bi-report');
  const slide = viewer.querySelector('#bi-slide');
  const tabs = [...viewer.querySelectorAll('[data-bi]')];
  let idle, index = 0;
  const wide = () => document.fullscreenElement === viewer || viewer.classList.contains('bi-wide');
  const briefings = [
  [
    [
      "Kết quả quan sát · Hồ sơ đã giải ngân",
      "Nhóm giải ngân tháng 12/2017 vượt ngưỡng cảnh báo đỏ 3,35 điểm phần trăm",
      "Trong 1.347.681 hồ sơ đã giải ngân, có 1.291.521 hồ sơ đủ thời gian theo dõi. Tỷ lệ hồ sơ xấu của nhóm này là 20,16%. Nếu đưa cả 56.160 hồ sơ chưa đủ thời gian theo dõi vào mẫu số, ta sẽ đánh giá thấp rủi ro.",
      "Tháng 12/2017 là lứa giải ngân gần nhất đủ thời gian đánh giá. Trong 10.045 hồ sơ, có 2.145 hồ sơ xấu. Tỷ lệ này tăng từ 20,88% ở lứa tháng 11 lên 21,35% ở lứa tháng 12, vượt ngưỡng đỏ 18%.",
      "Tôi đề xuất tách mức tăng theo hạng rủi ro và mục đích vay, sau đó kiểm tra FICO và tỷ lệ nợ trên thu nhập. Kết quả sẽ cho biết nên điều chỉnh chính sách ở phân khúc nào."
    ],
    [
      "Observed outcomes · Booked accounts",
      "The December 2017 bad rate exceeded the red threshold by 3.35 percentage points",
      "Of 1,347,681 booked accounts, 1,291,521 had enough follow-up to measure outcomes. Their bad rate was 20.16%. Including the 56,160 unseasoned accounts in the denominator would understate risk.",
      "In the latest eligible cohort, 2,145 of 10,045 accounts met the study’s bad-outcome definition. The rate rose from 20.88% in November to 21.35% in December, above the 18% red threshold.",
      "I would break down the increase by grade and loan purpose, then check FICO and debt-to-income ratios to identify where a policy change would have the most impact."
    ]
  ],
  [
    [
      "Giám sát mô hình · Tháng 12/2017",
      "Mô hình phân hạng kém hơn và dự báo rủi ro thấp hơn thực tế",
      "Từ tháng 11 sang tháng 12, AUC giảm từ 0,610 xuống 0,597 và KS giảm từ 16,47% xuống 13,84%. Cả hai chỉ số cho thấy khả năng phân biệt hồ sơ tốt và xấu yếu đi trong kỳ.",
      "Xác suất vỡ nợ dự báo bình quân là 18,47%, trong khi tỷ lệ quan sát là 21,35%. Chênh lệch 2,89 điểm phần trăm vẫn trong vùng xanh của dự án, nhưng PSI của phân phối PD đã lên 0,127, thuộc vùng vàng.",
      "Tôi đề xuất Model Risk kiểm tra thay đổi cơ cấu điểm tín dụng, FICO, tỷ lệ nợ trên thu nhập và dữ liệu thiếu. Cần xác định nguyên nhân trước khi quyết định hiệu chỉnh mô hình."
    ],
    [
      "Model monitoring · December 2017",
      "The model ranked borrowers less effectively and underestimated risk",
      "From November to December, AUC fell from 0.610 to 0.597 and KS fell from 16.47% to 13.84%. Both measures point to weaker separation between good and bad outcomes in this cohort.",
      "Mean predicted default probability was 18.47% against a 21.35% observed bad rate. The 2.89 percentage point calibration gap remained within the study’s green band, while the PD distribution’s PSI reached 0.127, in the amber band.",
      "I would ask Model Risk to check shifts in score bands, FICO, debt-to-income ratios and missing values before deciding whether to recalibrate."
    ]
  ],
  [
    [
      "Mô phỏng thu hồi nợ · 1,8 triệu lượt chuyển nhóm",
      "93,39% lượt giữ nguyên nhóm, nhưng rủi ro tập trung ở các khoản đã quá hạn",
      "Tỷ lệ ổn định cao chủ yếu vì hơn 1,6 triệu lượt bắt đầu ở nhóm đúng hạn. Khi chỉ xét nhóm quá hạn 60–89 ngày, 12.227 trên 29.037 lượt chuyển sang nhóm 90 ngày trở lên, tương đương 42,11%.",
      "Trong số các lượt bắt đầu ở nhóm 90 ngày trở lên, 48,73% chuyển sang vỡ nợ ở kỳ tiếp theo. Hai tỷ lệ này có mẫu số riêng và phản ánh giả định của mô phỏng.",
      "Tôi đề xuất kiểm thử phương án liên hệ khách hàng từ nhóm 30–59 ngày và theo dõi tỷ lệ chuyển nhóm ở kỳ sau. Trước khi áp dụng, cần đối chiếu với lịch sử thu hồi nợ thực tế."
    ],
    [
      "Synthetic servicing · 1.8 million transitions",
      "A 93.39% stability rate masks risk in already overdue accounts",
      "Over 1.6 million transitions began with a current account, which explains the high overall stability rate. Among accounts starting 60–89 days past due, 12,227 of 29,037 transitions moved to 90+ days, or 42.11%.",
      "Of the transitions starting at 90+ days, 48.73% moved into default in the next period. These percentages use separate starting populations and reflect the simulation assumptions.",
      "I would test earlier outreach at 30–59 days past due and track next-period migration. The collections team should validate the simulated transitions against actual servicing records before rollout."
    ]
  ],
  [
    [
      "Hai mô phỏng độc lập · Tuổi khoản vay và kênh giải ngân",
      "Tỷ lệ quá hạn toàn danh mục giảm nhẹ trong khi kênh đối tác xấu đi",
      "Trong mô phỏng vay mua nhà tháng 11/2026, tỷ trọng dư nợ quá hạn từ 30 ngày giảm từ 2,95% xuống 2,92%. Riêng kênh đối tác dự án tăng từ 4,16% lên 4,51%, hơn gấp đôi mức 2,13% của kênh chi nhánh.",
      "Mô phỏng vintage riêng cho thấy tỷ lệ quá hạn từ 30 ngày theo số tài khoản tăng từ 6,29% ở tháng thứ 12 lên 16,29% ở tháng thứ 36. Vì vậy, khi so sánh các lứa giải ngân, cần đặt chúng ở cùng tuổi khoản vay.",
      "Tôi đề xuất giữ trần dư nợ kênh đối tác, tạm hoãn mở rộng cho vay với tỷ lệ khoản vay trên giá trị tài sản (LTV) vượt 75% và rà soát các khoản vừa chuyển sang nhóm quá hạn từ 90 ngày."
    ],
    [
      "Two independent simulations · Loan age and origination channel",
      "Overall mortgage arrears eased, but the partner channel deteriorated",
      "In the November 2026 mortgage simulation, the share of balances at least 30 days past due fell from 2.95% to 2.92%. For project partners it rose from 4.16% to 4.51%, more than twice the branch rate of 2.13%.",
      "In the separate vintage simulation, the share of accounts 30+ days overdue rose from 6.29% at month 12 to 16.29% at month 36. Comparing origination cohorts at the same age helps separate seasoning from a change in credit quality.",
      "I would keep the partner exposure cap, pause expansion above 75% loan-to-value and review loans that just crossed 90 days past due."
    ]
  ],
  [
    [
      "Mô phỏng chính sách · Cùng 1.291.521 hồ sơ",
      "P1 giảm tỷ lệ hồ sơ xấu trong nhóm duyệt tự động nhưng cần thẩm định thêm 391.570 hồ sơ",
      "Cho vay hợp nhất nợ chiếm 61,25% tổng dư nợ phân tích. Khi thử hạ ngưỡng duyệt tự động từ 25% ở P0 xuống 20% ở P1, tỷ lệ hồ sơ xấu trong nhóm được duyệt tự động giảm từ 17,64% xuống 14,64%.",
      "Đổi lại, số hồ sơ phải thẩm định thủ công tăng từ 261.015 lên 652.585. Tổn thất kỳ vọng của nhóm duyệt tự động giảm gần một nửa, nhưng chưa thể coi đó là khoản tiết kiệm toàn danh mục vì chưa biết bao nhiêu hồ sơ sẽ được duyệt sau thẩm định.",
      "Tôi đề xuất chạy thử P1 trên phạm vi hẹp. Trước khi mở rộng, cần đo thời gian xử lý, tỷ lệ duyệt sau thẩm định và tổng tổn thất của hai nhóm duyệt tự động và duyệt thủ công."
    ],
    [
      "Historical policy replay · Same 1,291,521 accounts",
      "P1 lowers the bad rate on automatic approvals but sends 391,570 more cases to review",
      "Debt consolidation represents 61.25% of full-book exposure. In the historical replay, lowering the automatic approval cutoff from 25% under P0 to 20% under P1 brought the bad rate among automatic approvals down from 17.64% to 14.64%.",
      "Manual reviews rose from 261,015 to 652,585. Expected loss on automatic approvals nearly halved. The final decisions on reviewed cases are unknown, so we cannot claim those savings across the portfolio.",
      "I would pilot P1 on a limited scale and measure turnaround time, approval after review and losses across both approval routes before expanding."
    ]
  ],
  [
    [
      "Ước tính ECL · Tháng 12/2018",
      "Giả định về thời hạn tính tổn thất làm ECL tăng 35,62%",
      "Trên cùng 186.566 khoản vay, ECL ước tính cho 12 tháng là 87,49 triệu đơn vị phân tích. Khi tính tổn thất cho cả thời hạn còn lại của 90.111 hồ sơ được xếp vào Stage 2 theo tiêu chí thay thế, ECL tăng lên 118,65 triệu.",
      "Ở kịch bản bất lợi, ECL đạt 167,03 triệu, cao hơn 53,85% so với kịch bản cơ sở 108,57 triệu. Mức tăng này vượt ngưỡng cảnh báo 50%. Kịch bản nghiêm trọng có trọng số 0% trong ECL bình quân.",
      "Tôi đề xuất kiểm chứng dấu hiệu gia tăng đáng kể rủi ro tín dụng của nhóm Stage 2 và đánh giá nhu cầu dự phòng bổ sung. Các con số trên là kết quả phân tích độ nhạy, chưa phải số dự phòng đã hạch toán."
    ],
    [
      "ECL sensitivity · December 2018",
      "Extending the loss horizon raises estimated ECL by 35.62%",
      "Across the same 186,566 loans, the 12-month estimate was 87.49 million analytical units. Applying a lifetime horizon to the 90,111 accounts assigned to Stage 2 by proxy raised the estimate to 118.65 million.",
      "Downside ECL reached 167.03 million, 53.85% above the 108.57 million base case. That exceeds the 50% alert threshold. The severe scenario carries zero weight in the probability-weighted estimate.",
      "I would verify evidence of a significant increase in credit risk for the Stage 2 accounts and assess the need for a buffer. These figures measure sensitivity and do not represent a booked allowance."
    ]
  ],
  [
    [
      "BCTC ngân hàng và mô phỏng SME · Hai nguồn độc lập",
      "Báo cáo SME đã đủ điều kiện phát hành, khoản vượt hạn mức 5 tỷ đồng vẫn còn",
      "Trong số 12 ngân hàng được so sánh tại ngày 30/09/2026, STB có tỷ lệ nợ nhóm 3–5 cao nhất, ở mức 7,33%. Tỷ lệ bao phủ theo cách tính của dự án là 34,83%. Cần xem thêm biến động nợ nhóm 2 và số dự phòng đã sử dụng để đánh giá diễn biến này.",
      "Trong bài mô phỏng SME tháng 11, khoản thu gốc ghi nhận muộn giúp đối soát dư nợ F002 từ 56 xuống 44 tỷ đồng. Báo cáo chuyển từ HOLD sang READY. Riêng F001 vẫn có dư nợ 65 tỷ đồng trên hạn mức 60 tỷ đồng.",
      "Tôi đề xuất phát hành bản dữ liệu đã đối soát và tiếp tục xử lý vi phạm F001. Bộ phận vận hành cần xác minh lần giải ngân ngày 23/11 trước khi đề nghị đóng cảnh báo."
    ],
    [
      "Bank disclosures and simulated SME limits · Independent sources",
      "The SME report is ready for release, but a VND 5 billion breach remains",
      "Among the 12 banks compared on 30 September 2026, STB had the highest group 3–5 loan ratio at 7.33%. Core provision coverage was 34.83% under the study definition. I would examine group 2 balances and provision utilisation alongside these ratios.",
      "In the separate November SME simulation, a late principal receipt reconciled F002 from VND 56 billion to 44 billion. The report moved from HOLD to READY. F001 still had VND 65 billion outstanding against a VND 60 billion limit.",
      "I would release the reconciled figures and keep the F001 breach open. Operations should verify the 23 November drawdown before recommending closure."
    ]
  ],
  [
    [
      "Mô phỏng quản trị cảnh báo · Ngày 11/07/2026",
      "Bảy cảnh báo đã có người phụ trách, cả bảy vẫn đang mở",
      "Trong 8 chỉ số rủi ro, 6 chỉ số ở mức đỏ, 1 ở mức vàng và 1 ở mức xanh. Các chỉ số dùng kỳ dữ liệu khác nhau. Bảng này tổng hợp trách nhiệm xử lý, không thể hiện bảy sự cố xảy ra trong cùng một tháng.",
      "Với tỷ lệ hồ sơ xấu 21,35%, nhóm Portfolio Risk phải chứng minh tỷ lệ đã về mức 18% hoặc thấp hơn trong hai kỳ đủ điều kiện. Với PSI 0,127, nhóm Model Risk phải xác định yếu tố gây dịch chuyển và theo dõi các kỳ tiếp theo.",
      "Tôi đề xuất Hội đồng Rủi ro yêu cầu từng nhóm trình bằng chứng chậm nhất ngày 15/08/2026. Chỉ đóng cảnh báo khi đáp ứng tiêu chí hoặc có ngoại lệ được phê duyệt theo quy định của từng chỉ số."
    ],
    [
      "Simulated governance · Register as of 11 July 2026",
      "Seven alerts have owners and all seven remain open",
      "Of eight risk indicators, six were red, one amber and one green. The indicators come from different reporting periods. This register tracks responsibility across those reviews, so the alerts should not be read as seven events in a single month.",
      "With the observed bad rate at 21.35%, Portfolio Risk needs evidence of a return to 18% or below for two eligible periods. At a PSI of 0.127, Model Risk needs to identify the drivers of the shift and monitor subsequent cohorts.",
      "I would ask each owner to bring evidence to the Risk Committee by the 15 August 2026 review deadline. Close each item only when its criteria are met or a permitted exception has been approved."
    ]
  ]
];
  const insight = document.querySelector('.bi-insight');
  function showBriefing() {
    const vi = document.documentElement.lang === 'vi';
    const [scope,title,first,second,decision] = briefings[index][vi ? 0 : 1];
    insight.lang = vi ? 'vi' : 'en';
    insight.querySelector('b').textContent = (vi ? 'Nhận xét' : 'Key findings') + '  /  0' + (index+1);
    insight.querySelector('.bi-meta span').textContent = scope;
    insight.querySelector('h3').textContent = title;
    const paragraphs = insight.querySelectorAll('p');
    paragraphs[0].textContent = first;
    paragraphs[1].textContent = second;
    insight.querySelector('strong').textContent = vi ? 'Đề xuất' : 'Recommendation';
    paragraphs[2].textContent = decision;
  }
  window.addEventListener('portfolio:languagechange',showBriefing);
  showBriefing();
  function selectPage(n) {
    index = (n + tabs.length) % tabs.length;
    showBriefing();
    slide.src = 'powerbi/report-0'+(index+1)+'.png?v=3';
    slide.alt = 'Power BI Desktop · '+tabs[index].textContent;
    tabs.forEach((el,i)=>el.setAttribute('aria-pressed',String(i===index)));
    tabs[index].scrollIntoView({block:'nearest',inline:'nearest'});
  }
  function reveal() {
    if (!wide()) return;
    viewer.classList.add('bi-controls');
    clearTimeout(idle);
    idle = setTimeout(()=>viewer.classList.remove('bi-controls'),1800);
  }
  function exit() {
    if (document.fullscreenElement===viewer) document.exitFullscreen();
    viewer.classList.remove('bi-wide','bi-controls');
  }
  function expand() {
    if (wide()) return exit();
    viewer.classList.remove('bi-controls');
    if (viewer.requestFullscreen) viewer.requestFullscreen().catch(()=>viewer.classList.add('bi-wide'));
    else viewer.classList.add('bi-wide');
  }
  viewer.addEventListener('pointermove',reveal);
  viewer.addEventListener('click',function(e) {
    const b=e.target.closest('[data-bi]');
    if (b) selectPage(Number(b.dataset.bi)-1);
    else if (e.target.closest('.bi-exit')) exit();
    else if (e.target.closest('#bi-expand') || (e.target===slide && !wide())) expand();
    else if (wide()) reveal();
  });
  document.addEventListener('keydown',e=>{
    if (!wide()) return;
    if (e.key==='Escape') exit();
    else if (e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();selectPage(index+(e.key==='ArrowLeft'?-1:1));
    } else if(e.key==='Tab') reveal();
  });
})();
