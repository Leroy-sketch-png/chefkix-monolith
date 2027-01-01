// Local, team-only M-03 browser check for the one approved directed pair.
const { chromium } = require(process.env.CHEFKIX_PLAYWRIGHT_MODULE || 'playwright')
const { createHash } = require('node:crypto')
const fs = require('node:fs')

const BASE = 'http://localhost:3000'
const paths = new Set([
  '/api/v1/knowledge/product/foods/667/compounds',
  '/api/v1/knowledge/product/foods/973/compounds',
  '/api/v1/graph/evidence',
  '/api/v1/graph/evidence/snapshot',
])
const digest = bytes => createHash('sha256').update(bytes).digest('hex')

async function main() {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('test_credentials_missing')
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  const receipt = { observedAtUtc: new Date().toISOString(), browserVersion: browser.version(),
    scope: 'local team-only M-03, approved Butter to Coconut oil pair', responses: [], status: 'failed' }
  try {
    const page = await browser.newPage({ locale: 'en-US', serviceWorkers: 'block' })
    page.setDefaultTimeout(25000)
    page.on('response', response => {
      const pathname = new URL(response.url()).pathname
      if (paths.has(pathname)) receipt.responses.push({ pathname, status: response.status() })
    })
    await page.goto(BASE + '/auth/sign-in?returnTo=%2Fscan')
    await page.locator('input[name=emailOrUsername]').fill(process.env.M02_TEST_USER)
    await page.locator('input[name=password]').fill(process.env.M02_TEST_PASSWORD)
    await page.locator('form button[type=submit]').click()
    await page.waitForURL(url => url.pathname === '/scan', { timeout: 45000 })
    await page.goto(BASE + '/local-research/graph')
    await page.getByRole('button', { name: 'Load approved pair evidence' }).click()
    const panel = page.getByTestId('m03-available')
    await panel.waitFor({ state: 'visible' })
    const content = await panel.innerText()
    if (!content.includes('106 TRAIN_PAIRS') || !content.includes('17 shared listed compounds') ||
        !content.includes('ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1') ||
        !content.includes('a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f')) {
      throw new Error('unexpected_pinned_evidence')
    }
    if (receipt.responses.length !== 4 || receipt.responses.some(item => item.status !== 200)) {
      throw new Error('unexpected_source_responses')
    }
    receipt.trainPairs = 106
    receipt.sharedListedCompounds = 17
    if (process.env.M03_CAPTURE_PATH) {
      await panel.evaluate(element => { element.style.outline = '3px solid #e33b26' })
      await panel.scrollIntoViewIfNeeded()
      await page.screenshot({ path: process.env.M03_CAPTURE_PATH, fullPage: true })
      receipt.captureSha256 = digest(fs.readFileSync(process.env.M03_CAPTURE_PATH))
    }
    const countBefore = receipt.responses.length
    await page.getByRole('button', { name: /Show refused case/ }).click()
    await page.getByTestId('m03-refused').waitFor({ state: 'visible' })
    receipt.refusedWithoutSourceRequests = receipt.responses.length === countBefore
    if (!receipt.refusedWithoutSourceRequests) throw new Error('refused_case_called_source')
    receipt.status = 'matched'
  } catch (error) {
    receipt.errorType = error.name
    receipt.errorCode = /^[a-z_]+$/.test(error.message) ? error.message : 'browser_check_failed'
  } finally {
    await browser.close()
  }
  console.log(JSON.stringify(receipt, null, 2))
  if (receipt.status !== 'matched') process.exitCode = 1
}

main().catch(error => {
  console.error(JSON.stringify({ status: 'unavailable', errorType: error.name }))
  process.exitCode = 2
})
