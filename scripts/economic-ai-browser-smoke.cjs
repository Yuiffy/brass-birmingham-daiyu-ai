// Exercise the promoted policy through the actual browser-owned cloud session.
const { chromium } = require(process.env.BRASS_PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const url = process.env.BRASS_DEMO_URL || 'http://127.0.0.1:5183';
const output = process.env.BRASS_SMOKE_OUTPUT || 'output/strength-20261023b/browser';
const method = 'rule_economic_conversion_v2';

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const errors = [], results = [];
  try {
    for (const players of [2, 3, 4]) {
      const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
      const page = await context.newPage();
      page.on('pageerror', e => errors.push(e.message));
      page.on('console', e => { if (e.type() === 'error') errors.push(e.text()); });
      const text = () => page.evaluate(() => JSON.parse(window.render_game_to_text()));
      await page.goto(url);
      await page.getByText('AI：经济规划增强版 · 支持 2～4 人', { exact: true }).waitFor();
      await page.locator('#np').selectOption(String(players));
      await page.locator('#seed').fill('730001');
      await page.getByRole('button', { name: 'Start New Game', exact: true }).click();
      await page.waitForFunction(() => typeof window.render_game_to_text === 'function' && JSON.parse(window.render_game_to_text()).mode !== 'setup');
      const pause = page.getByRole('button', { name: '暂停 AI 对局', exact: true });
      if (await pause.isEnabled()) await pause.click();
      await page.getByRole('combobox', { name: '对局模式' }).selectOption('ai-vs-ai');
      await page.getByRole('button', { name: '2×', exact: true }).click();
      await page.waitForFunction(expected => {
        const s = JSON.parse(window.render_game_to_text());
        return s.ai_playback.moves >= 2 && s.analysis?.method === expected && s.ai_playback.status === 'running';
      }, method, { timeout: 60000 });
      // Keep the spectator-continuation fix when inspecting the board tab.
      const beforeInspect = (await text()).ai_playback.moves;
      await page.getByRole('button', { name: '对局', exact: true }).click();
      await page.waitForFunction(m => JSON.parse(window.render_game_to_text()).ai_playback.moves > m, beforeInspect, { timeout: 60000 });
      await page.getByRole('button', { name: 'AI 分析', exact: true }).click();
      await pause.click();
      await page.waitForTimeout(300);
      const paused = await text();
      assert.equal(paused.analysis.method, method);
      assert.equal(paused.analysis.model_id, null);
      assert.equal(paused.game.players.length, players);
      await page.waitForTimeout(1400);
      assert.equal((await text()).ai_playback.moves, paused.ai_playback.moves);
      await page.getByRole('button', { name: 'AI 分析或前进一步', exact: true }).click();
      await page.waitForFunction(m => JSON.parse(window.render_game_to_text()).ai_playback.moves === m + 1, paused.ai_playback.moves, { timeout: 60000 });
      assert.equal((await text()).ai_playback.status, 'paused');
      await page.getByRole('button', { name: '评分含义', exact: true }).click();
      await page.getByText(/不是胜率/).first().waitFor();
      await page.screenshot({ path: `${output}/${players}p-ai.png`, fullPage: true });
      await page.getByRole('button', { name: '继续 AI 对局', exact: true }).click();
      await page.waitForFunction(m => JSON.parse(window.render_game_to_text()).ai_playback.moves > m + 1, paused.ai_playback.moves, { timeout: 60000 });
      await pause.click();
      await page.getByRole('combobox', { name: '对局模式' }).selectOption('manual');
      const saved = await text();
      await page.reload();
      await page.getByRole('button', { name: 'Join Game', exact: true }).click();
      await page.locator('.join-list .join-btn').first().click();
      await page.waitForFunction(() => JSON.parse(window.render_game_to_text()).mode !== 'setup');
      assert.deepEqual((await text()).game.players, saved.game.players);
      results.push({ players, method, spectatorInspection: true, pause: true, step: true, resume: true, explanation: true, reload: true });
      await context.close();
      console.log(`Verified ${players}P economic AI browser flow`);
    }
    assert.deepEqual(errors, []);
    fs.writeFileSync(`${output}/verification.json`, JSON.stringify({ url, results, errors }, null, 2) + '\n');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
