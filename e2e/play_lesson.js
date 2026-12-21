// Проходит урок в браузере: tryFirst, все задачи по line, открывает закрепление.
// Запуск через Playwright MCP browser_run_code_unsafe, перед этим задать window.__LESSON = 'L18'.
async (page) => {
  const id = await page.evaluate(() => window.__LESSON);
  const L = await page.evaluate(async (id) => (await fetch(`/lessons/${id}.json`)).json(), id);
  const out = [];
  const mv = async (uci) => {
    const box = await page.locator('cg-board').boundingBox();
    const black = await page.locator('.cg-wrap.orientation-black').count();
    const xy = (s) => { let f = s.charCodeAt(0) - 97, r = +s[1] - 1; if (black) { f = 7 - f; r = 7 - r; }
      return [box.x + (f + 0.5) * box.width / 8, box.y + (7 - r + 0.5) * box.height / 8]; };
    const [a, b] = xy(uci.slice(0, 2)), [c, d] = xy(uci.slice(2, 4));
    await page.mouse.click(a, b); await page.waitForTimeout(150); await page.mouse.click(c, d); await page.waitForTimeout(400);
    if (uci.length > 4 && await page.locator('.promo').count()) { await page.locator('.promo button').nth('qrbn'.indexOf(uci[4])).click(); }
    await page.waitForTimeout(1500);
  };
  const text = async () => (await page.locator('main').innerText()).replace(/^[\s\S]*?\nH\n/, '');
  await page.getByRole('button', { name: L.title }).first().click(); await page.waitForTimeout(800);
  if (L.tryFirst && await page.getByRole('button', { name: /Не вижу/ }).count()) {
    await mv(L.tryFirst.accepted[0]);
    out.push('TRY ' + ((await text()).includes('Нашёл') ? 'ok' : 'FAIL: ' + (await text()).slice(0, 300)));
    await page.getByRole('button', { name: 'К объяснению' }).click(); await page.waitForTimeout(500);
  }
  const tz = page.getByRole('button', { name: /К задачам/ }); if (await tz.count()) { await tz.click(); await page.waitForTimeout(800); }
  for (const it of L.practice) {
    for (let i = 0; i < it.line.length; i += 2) await mv(it.line[i]);
    const t = await text();
    out.push(it.id + ' ' + (t.includes('Верно') ? 'ok' : 'FAIL: ' + t.slice(0, 400)));
    const why = it.why ? page.getByRole('button', { name: it.why.options[it.why.correct] }) : null;
    if (why && await why.count()) { await why.first().click(); await page.waitForTimeout(300); }
    const nxt = page.getByRole('button', { name: /Дальше|К закреплению|К итогу/ });
    if (await nxt.count()) { await nxt.first().click(); await page.waitForTimeout(1500); }
  }
  out.push('DRILL: ' + (await text()).slice(0, 200));
  return out.join('\n');
}
