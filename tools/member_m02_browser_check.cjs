// Local-only M-02 smoke check. Credentials are supplied through the environment.
// Uses an already supplied, hash-pinned image and never changes profile settings.
const { chromium } = require(process.env.CHEFKIX_PLAYWRIGHT_MODULE || 'playwright')
const { performance } = require('node:perf_hooks')
const { createHash } = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')

async function main() {
  const base = 'http://localhost:3000'
  const file = process.env.M02_IMAGE
  const entries = process.env.M02_FROZEN_MANIFEST
    ? require('./member_m02_cohort_browser.cjs').loadCases(process.env.M02_FROZEN_MANIFEST)
      .map(item => ({ name: item.file, sha256: item.sha256 }))
    : JSON.parse(fs.readFileSync(process.env.M02_MANIFEST, 'utf8')).images
  const entry = entries.find(item => item.name === path.basename(file || ''))
  if (!entry || !file) throw new Error('image_not_pinned')
  const sha256 = createHash('sha256').update(fs.readFileSync(file)).digest('hex')
  if (sha256 !== entry.sha256) throw new Error('image_hash_mismatch')
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) {
    throw new Error('test_credentials_missing')
  }
  let stage = 'launch'
  const receipt = { observedAtUtc: new Date().toISOString(), imageSha256: sha256 }
  let browser
  try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
    receipt.browserVersion = browser.version()
    const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1440, height: 1000 } })
    const page = await context.newPage()
    page.setDefaultTimeout(20000)
    stage = 'sign_in'
    await page.goto(base + '/auth/sign-in?returnTo=%2Fscan')
    await page.locator('input[name=emailOrUsername]').fill(process.env.M02_TEST_USER)
    await page.locator('input[name=password]').fill(process.env.M02_TEST_PASSWORD)
    await page.locator('form button[type=submit]').click()
    await page.waitForURL(url => url.pathname === '/scan', { timeout: 25000 })
    stage = 'scan'
    const toggle = page.getByRole('checkbox', { name: 'Scan one ingredient' })
    await toggle.check()
    const started = performance.now()
    await page.getByTestId('ingredient-scanner-file-input').setInputFiles(file)
    const candidate = page.getByRole('checkbox', { name: 'Use lemon in recipe search' }).first()
    await candidate.waitFor()
    receipt.detectionVisibleMs = Math.round(performance.now() - started)
    receipt.graphButtonBeforeConfirmation = await page.getByRole('button', { name: 'Find graph options for lemon' }).count()
    if (receipt.graphButtonBeforeConfirmation !== 0) throw new Error('unconfirmed_graph_visible')
    stage = 'confirm'
    await candidate.check()
    const confirmedAt = performance.now()
    const graph = page.getByRole('button', { name: 'Find graph options for lemon' })
    await graph.waitFor()
    stage = 'graph'
    await graph.click()
    await page.getByText('Graph-listed options for lemon', { exact: true }).waitFor()
    await page.getByText('Lime', { exact: true }).waitFor()
    receipt.visibleCandidate = 'Lime'
    receipt.submitToVisibleMs = Math.round(performance.now() - started)
    receipt.confirmedToVisibleMs = Math.round(performance.now() - confirmedAt)
    const panel = page.getByTestId('scan-graph-results')
    const bounds = await panel.evaluate(element => {
      const box = element.getBoundingClientRect()
      const parent = element.closest('li')?.getBoundingClientRect()
      return { left: box.left, right: box.right, parentLeft: parent?.left, parentRight: parent?.right }
    })
    receipt.graphFitsConfirmedRow = bounds.parentLeft !== undefined &&
      bounds.left >= bounds.parentLeft - 1 && bounds.right <= bounds.parentRight + 1
    if (!receipt.graphFitsConfirmedRow) throw new Error('graph_panel_overflow')
    if (process.env.M02_SCREENSHOT_DIR) {
      await panel.evaluate(element => { element.style.outline = '3px solid #e33b26' })
      await panel.scrollIntoViewIfNeeded()
      await page.screenshot({ path: path.join(process.env.M02_SCREENSHOT_DIR, 'graph-visible.png'), fullPage: true })
      const lime = panel.locator('li').filter({ has: page.getByText('Lime', { exact: true }) }).first()
      await lime.getByRole('button', { name: 'Check shared compounds' }).click()
      const pair = lime.getByTestId('photo-substitution-pair-evidence')
      await pair.getByText(/shared compound relation/).waitFor({ state: 'visible' })
      receipt.pairEvidenceVisible = true
      await pair.evaluate(element => { element.style.outline = '3px solid #e33b26' })
      await pair.scrollIntoViewIfNeeded()
      await page.screenshot({ path: path.join(process.env.M02_SCREENSHOT_DIR, 'same-pair-evidence.png'), fullPage: true })
    }
    stage = 'remove'
    const list = page.getByRole('list', { name: 'Confirmed scan ingredients' })
    await list.getByRole('button', { name: 'Remove lemon' }).click()
    await graph.waitFor({ state: 'hidden' })
    receipt.graphButtonAfterRemoval = await graph.count()
    await page.getByText('Graph-listed options for lemon', { exact: true }).waitFor({ state: 'hidden' })
    if (receipt.graphButtonAfterRemoval !== 0) throw new Error('removed_graph_visible')
    if (process.env.M02_SCREENSHOT_DIR) {
      await page.screenshot({ path: path.join(process.env.M02_SCREENSHOT_DIR, 'graph-removed.png'), fullPage: true })
    }
    receipt.status = 'visible_and_removed'
  } catch (error) {
    receipt.status = 'failed'
    receipt.failedStage = stage
    receipt.errorType = error.name
  } finally {
    if (browser) await browser.close()
  }
  receipt.limitations = [
    'One local attempt. Confirmation was automated.',
    'No user deliberation time, independent cohort or safety claim.',
    'Runtime source revision must be verified separately.',
  ]
  console.log(JSON.stringify(receipt, null, 2))
  if (receipt.status !== 'visible_and_removed') process.exitCode = 1
}

main().catch(error => {
  console.log(JSON.stringify({ status: 'unavailable', errorType: error.name }))
  process.exitCode = 2
})
