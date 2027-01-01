// Local-only browser evidence. Never records credentials, tokens or source rows.
const { chromium } = require(process.env.CHEFKIX_PLAYWRIGHT_MODULE || 'playwright')
const { createHash } = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')

const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const requireCheck = (condition, code) => { if (!condition) throw new Error(code) }
const unwrap = body => body?.data ?? body

async function main() {
  const base = process.env.MEMBER_BASE_URL
  requireCheck(/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(base || ''), 'loopback_required')
  requireCheck(process.env.M02_TEST_USER && process.env.M02_TEST_PASSWORD, 'credentials_missing')
  const t395 = hash(fs.readFileSync(process.env.MEMBER_T395_MANIFEST))
  const foodb = hash(fs.readFileSync(process.env.MEMBER_FOODB_MANIFEST))
  const receipt = { observedAtUtc: new Date().toISOString(), status: 'failed',
    scope: 'local preview, live backend; T395 research panel and FooDB product Explorer are separate',
    independentlyHashedLocalManifests: { t395, foodb } }
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  let stage = 'sign_in'
  let page
  try {
    receipt.browserVersion = browser.version()
    page = await browser.newPage({ locale: 'en-US', serviceWorkers: 'block' })
    receipt.authResponses = []
    page.on('response', response => {
      const pathname = new URL(response.url()).pathname
      if (pathname === '/api/v1/auth/login' || pathname === '/api/v1/auth/me') {
        receipt.authResponses.push({ pathname, status: response.status() })
      }
    })
    page.setDefaultTimeout(30000)
    await page.goto(base + '/auth/sign-in?returnTo=%2Fscan')
    await page.locator('input[name=emailOrUsername]').fill(process.env.M02_TEST_USER)
    await page.locator('input[name=password]').fill(process.env.M02_TEST_PASSWORD)
    await page.locator('form button[type=submit]').click()
    await page.waitForURL(url => url.pathname === '/scan', { timeout: 15000 })
    stage = 't395_snapshot'
    await page.goto(base + '/local-research/graph')
    const [snapshotResponse] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/graph/evidence/snapshot'),
      page.getByRole('button', { name: 'Load approved pair evidence' }).click(),
    ])
    requireCheck(snapshotResponse.status() === 200, 'snapshot_http')
    const snapshot = unwrap(await snapshotResponse.json())
    const integrity = snapshot?.artifactIntegrity
    receipt.t395 = { http: snapshotResponse.status(), status: snapshot?.status,
      integrity: integrity?.status, expected: integrity?.expectedSha256,
      observed: integrity?.observedSha256, provenance: snapshot?.snapshot?.provenance?.manifestSha256 }
    requireCheck(snapshot?.status === 'AVAILABLE' && integrity?.status === 'VERIFIED' &&
      integrity.expectedSha256 === t395 && integrity.observedSha256 === t395 &&
      snapshot.snapshot?.provenance?.manifestSha256 === t395, 'snapshot_hash_mismatch')
    const panel = page.getByTestId('m03-available')
    await panel.waitFor({ state: 'visible' })
    requireCheck((await panel.innerText()).includes(t395), 'research_footer_mismatch')
    receipt.t395.researchPanelDisplaysObservedHash = true
    if (process.env.MEMBER_CAPTURE_DIR) {
      fs.mkdirSync(process.env.MEMBER_CAPTURE_DIR, { recursive: true })
      await panel.evaluate(el => { el.style.outline = '3px solid #e33b26' })
      await panel.scrollIntoViewIfNeeded()
      const file = path.join(process.env.MEMBER_CAPTURE_DIR, 't395-research-panel.png')
      await page.screenshot({ path: file, fullPage: true })
      receipt.t395.screenshotSha256 = hash(fs.readFileSync(file))
    }
    stage = 'foodb_explorer'
    await page.goto(base + '/explore/graph')
    const [search] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/knowledge/product/foods'),
      page.getByRole('textbox', { name: 'Choose one food from the pinned records' }).fill('butter'),
    ])
    requireCheck(search.status() === 200, 'foodb_search_http')
    const [productResponse] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/knowledge/product/foods/667/compounds'),
      page.getByText('Butter', { exact: true }).click(),
    ])
    requireCheck(productResponse.status() === 200, 'foodb_http')
    const product = unwrap(await productResponse.json())
    receipt.foodb = { http: productResponse.status(), provenance: product?.provenance?.manifestSha256 }
    requireCheck(receipt.foodb.provenance === foodb, 'foodb_hash_mismatch')
    await page.getByText('Where these records come from').click()
    const footer = page.getByText(foodb, { exact: true }).first()
    await footer.waitFor({ state: 'visible' })
    receipt.foodb.explorerDisplaysReturnedHash = true
    if (process.env.MEMBER_CAPTURE_DIR) {
      await footer.evaluate(el => { el.style.outline = '3px solid #e33b26'; el.style.outlineOffset = '4px' })
      await footer.scrollIntoViewIfNeeded()
      const file = path.join(process.env.MEMBER_CAPTURE_DIR, 'foodb-explorer-footer.png')
      await page.screenshot({ path: file, fullPage: true })
      receipt.foodb.screenshotSha256 = hash(fs.readFileSync(file))
    }
    receipt.status = 'matched'
  } catch (error) {
    receipt.failedStage = stage
    receipt.errorCode = /^[a-z0-9_]+$/.test(error.message) ? error.message : error.name
    if (page) {
      receipt.pagePath = new URL(page.url()).pathname
      receipt.alerts = (await page.getByRole('alert').allTextContents().catch(() => [])).map(s => s.slice(0, 160))
    }
    process.exitCode = 1
  } finally {
    await browser.close()
  }
  console.log(JSON.stringify(receipt, null, 2))
}
main().catch(error => { console.error(JSON.stringify({ status: 'unavailable', errorType: error.name })); process.exitCode = 2 })
