const test = require('node:test')
const assert = require('node:assert/strict')
const { installViewportProbe, readViewportTiming, awaitViewportCandidate } = require('./member_m02_viewport_probe.cjs')

test('local browser measures a visible candidate after submission and scroll', async () => {
  const { chromium } = require(process.env.M02_PLAYWRIGHT_MODULE || 'playwright')
  const browser = await chromium.launch({
    headless: true, ...(process.env.PLAYWRIGHT_EXECUTABLE_PATH
      ? { executablePath: process.env.PLAYWRIGHT_EXECUTABLE_PATH } : {}),
  })
  try {
    const page = await browser.newPage({ viewport: { width: 800, height: 600 } })
    await page.addInitScript(installViewportProbe)
    const html = [
      '<input type="file" data-testid="ingredient-scanner-file-input">',
      '<div data-testid="scan-graph-results" style="margin-top:2000px"></div>',
    ].join('')
    await page.goto('data:text/html,' + encodeURIComponent(html))
    await page.evaluate(() => document.querySelector('[type="file"]').addEventListener('change', () => {
      const option = document.createElement('input')
      option.type = 'checkbox'
      option.setAttribute('aria-label', 'Use lemon in recipe search')
      const results = document.querySelector('[data-testid="scan-graph-results"]')
      results.before(option)
      option.addEventListener('change', () => {
        const button = document.createElement('button')
        button.setAttribute('aria-label', 'Find graph options for lemon')
        button.textContent = 'Find'
        results.before(button)
      })
    }))
    await page.getByTestId('ingredient-scanner-file-input').setInputFiles({
      name: 'fixture.jpg', mimeType: 'image/jpeg', buffer: Buffer.from('synthetic'),
    })
    await page.getByRole('checkbox').check()
    await page.getByRole('button', { name: 'Find graph options for lemon' }).click()
    await page.evaluate(() => {
      document.querySelector('[data-testid="scan-graph-results"]').innerHTML =
        '<div><ul><li><p>lime</p></li></ul></div>'
    })
    await page.waitForTimeout(100)
    const before = await readViewportTiming(page)
    assert.equal(before.submitted, true)
    assert.equal(before.firstViewportVisibleMs, null)
    assert.equal(typeof before.candidateDomMs, 'number')
    const after = await awaitViewportCandidate(page, page.getByText('lime', { exact: true }))
    assert.equal(after.automatedScroll, true)
    assert.equal(typeof after.firstViewportVisibleMs, 'number')
    assert.ok(after.confirmationMs <= after.graphClickMs)
    assert.ok(after.graphClickMs <= after.candidateDomMs)
    assert.ok(after.candidateDomMs <= after.firstViewportVisibleMs)
    assert.ok(after.optionDomMs <= after.confirmationMs)
    assert.ok(after.confirmationMs <= after.graphReadyDomMs)
    assert.ok(after.graphReadyDomMs <= after.graphClickMs)
    assert.equal(after.estimatedMachineVisibleMs + after.excludedInteractionMs, after.firstViewportVisibleMs)

    await page.getByTestId('ingredient-scanner-file-input').setInputFiles({
      name: 'second.jpg', mimeType: 'image/jpeg', buffer: Buffer.from('synthetic second'),
    })
    await page.waitForTimeout(100)
    assert.equal((await readViewportTiming(page)).firstViewportVisibleMs, null)
    await page.evaluate(() => {
      const overlay = document.createElement('div')
      overlay.id = 'blocking-overlay'
      overlay.style.cssText = 'position:fixed;inset:0;z-index:9999;background:white'
      document.body.appendChild(overlay)
      document.querySelector('[data-testid="scan-graph-results"]').innerHTML =
        '<div><ul><li><p>pear</p></li></ul></div>'
    })
    await page.waitForTimeout(100)
    assert.equal((await readViewportTiming(page)).firstViewportVisibleMs, null)
    await page.evaluate(() => document.getElementById('blocking-overlay').remove())
    await page.waitForFunction(() => typeof window.__memberM02ViewportTiming.firstViewportVisibleMs === 'number')
  } finally {
    await browser.close()
  }
})
