// Run with: node scripts/test_kri_dashboard_browser.cjs (Playwright + Chromium).
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL, fileURLToPath} = require('node:url');
const {chromium} = require('playwright');

const dashboard = pathToFileURL(path.resolve(__dirname, '../dashboards/project-2/index.html')).href;

async function run() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM_EXECUTABLE || undefined,
    args: ['--no-sandbox'],
  });
  try {
    const page = await browser.newPage({viewport: {width: 1320, height: 900}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(dashboard + '?view=governance');
    assert.equal(await page.locator('#kri-rows tr[data-kri]').count(), 8);
    async function row(id) { return page.locator('#kri-rows [data-kri="' + id + '"]'); }
    const evidence = page.locator('#evidence-detail');

    async function assertThresholdTracks() {
      await page.locator('nav [data-view="model"]').click();
      const rows = await page.locator('#model .threshold[data-kri-threshold]').evaluateAll(nodes => nodes.map(node => {
        const track = node.querySelector('.threshold-track');
        const scale = track.clientWidth;
        return {
          id: node.dataset.kriThreshold,
          position: parseFloat(track.querySelector('i').style.left),
          greenEnd: 100 * parseFloat(getComputedStyle(track, '::before').left) / scale,
          redStart: 100 * parseFloat(getComputedStyle(track, '::after').left) / scale,
          badge: node.querySelector('.status').className,
          amountAndThresholds: node.textContent,
        };
      }));
      const governed = await page.evaluate(() => KRI_SOURCE_ROWS);
      assert.equal(rows.length, 3);
      for (const row of rows) {
        const k = governed.find(source => source.id === row.id);
        const fmt = k.id === 'KRI-003' ? (n => n.toFixed(4)) : (n => (100*n).toFixed(2)+'%');
        const scale = Math.max(k.amber * 1.25, k.value * 1.05);
        const drawn = row.position <= row.greenEnd ? 'GREEN' : row.position <= row.redStart ? 'AMBER' : 'RED';
        assert.equal(drawn, k.status, k.id);
        assert.equal(row.badge, 'status ' + k.status);
        assert.ok(row.amountAndThresholds.includes(k.period), k.id);
        for (const n of [k.value, k.green, k.amber]) assert.ok(row.amountAndThresholds.includes(fmt(n)), k.id);
        assert.ok(Math.abs(row.position - 100*k.value/scale) < 0.01, k.id);
        assert.ok(Math.abs(row.greenEnd - 100*k.green/scale) < 0.03, k.id);
        assert.ok(Math.abs(row.redStart - 100*k.amber/scale) < 0.03, k.id);
      }
      await page.locator('nav [data-view="governance"]').click();
    }

    await assertThresholdTracks();

    const psi = await row('KRI-003');
    assert.equal(await psi.locator('td').nth(2).textContent(), '0.1270');
    await psi.focus();
    await psi.press('Enter');
    assert.match(await evidence.textContent(), /2017-12.*2017-11.*0\.1270.*EWS-003 \/ ACT-003/s);

    await (await row('KRI-008')).click();
    assert.match(await evidence.innerText(), /Recorded threshold state:\s+1\.32% · RED/);
    assert.doesNotMatch(await evidence.innerText(), /\bNow:/);
    const observedReference = page.locator('#observed-period-reference');
    assert.match(await observedReference.innerText(), /Observed outcomes reference.*2017-12.*Not a date filter/si);
    assert.equal(await observedReference.locator('select').isDisabled(), true);
    assert.match(await evidence.textContent(), /P5 frozen v1\.0\.1.*Not available \(static snapshot\).*≥ 5\.00% \/ < 2\.00%.*EWS-008 \/ ACT-008/s);
    for (const href of await evidence.locator('a').evaluateAll(links => links.map(a => a.href))) {
      assert.ok(fs.statSync(fileURLToPath(href)).isFile());
    }

    await page.locator('#status-filter').selectOption('GREEN');
    assert.match(await evidence.textContent(), /No KRI selected/);
    await (await row('KRI-004')).click();
    assert.match(await evidence.textContent(), /No open alert in the frozen snapshot/);
    assert.doesNotMatch(await evidence.textContent(), /ACT-004/);
    await page.locator('#reset-btn').click();
    assert.equal(await page.locator('#kri-rows tr[data-kri]').count(), 8);

    await page.locator('[data-language-option="vi"]').click();
    await page.setViewportSize({width: 400, height: 900});
    await (await row('KRI-002')).click();
    await evidence.getByText('Kỳ đo lường:', {exact: true}).waitFor();
    await evidence.getByText('Trạng thái ngưỡng ghi nhận:', {exact: true}).waitFor();
    assert.match(await observedReference.innerText(), /Kỳ tham chiếu kết quả quan sát.*Đây không phải bộ lọc ngày/si);
    assert.match(await evidence.textContent(), /2020-10.*2020-09.*EWS-002 \/ ACT-002/s);
    assert.match(await page.locator('#filters').getAttribute('class'), /\bopen\b/);
    await page.locator('#filters-close').click();
    await assertThresholdTracks();
    assert.deepEqual(errors, []);
    console.log('Dashboard browser: all 8 governed rows, PSI units, keyboard drill, historical periods, action links, filter/reset, governed threshold geometry and mobile Vietnamese verified.');
  } finally {
    await browser.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });

