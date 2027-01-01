// Local authenticated FooDB product provenance check. No research graph is used.
const { chromium } = require(process.env.CHEFKIX_PLAYWRIGHT_MODULE || 'playwright')
const { createHash } = require('node:crypto')
const fs = require('node:fs')

async function main() {
  const expected = createHash('sha256')
    .update(fs.readFileSync(process.env.MEMBER_PRODUCT_MANIFEST))
    .digest('hex')
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) {
    throw new Error('Missing test account')
  }
  const result = { observedAtUtc: new Date().toISOString(), expectedManifestSha256: expected }
  let browser
  let page
  let stage = 'sign_in'
  try {
    browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
    result.browserVersion = browser.version()
    page = await browser.newPage({ locale: 'en-US' })
    result.productResponses = []
    page.on('response', response => {
      const pathname = new URL(response.url()).pathname
      if (pathname.includes('/knowledge/product/')) {
        result.productResponses.push({ pathname, status: response.status() })
      }
    })
    page.setDefaultTimeout(25000)
    await page.goto('http://localhost:3000/auth/sign-in?returnTo=%2Fexplore%2Fgraph')
    await page.locator('input[name=emailOrUsername]').fill(process.env.M02_TEST_USER)
    await page.locator('input[name=password]').fill(process.env.M02_TEST_PASSWORD)
    await page.locator('form button[type=submit]').click()
    await page.waitForURL(url => url.pathname === '/explore/graph')
    stage = 'food_search'
    const [searchResponse] = await Promise.all([
      page.waitForResponse(response =>
        new URL(response.url()).pathname === '/api/v1/knowledge/product/foods'
      ),
      page.getByRole('textbox', { name: 'Choose one food from the pinned records' }).fill('butter'),
    ])
    result.searchHttpStatus = searchResponse.status()
    if (result.searchHttpStatus !== 200) throw new Error('Product search unavailable')
    stage = 'product_response'
    const [response] = await Promise.all([
      page.waitForResponse(response =>
        new URL(response.url()).pathname === '/api/v1/knowledge/product/foods/667/compounds',
      ),
      page.getByText('Butter', { exact: true }).click(),
    ])
    result.httpStatus = response.status()
    if (result.httpStatus !== 200) throw new Error('Product response unavailable')
    const payload = await response.json()
    result.returnedManifestSha256 = payload.data?.provenance?.manifestSha256
    if (result.returnedManifestSha256 !== expected) throw new Error('Manifest mismatch')
    stage = 'footer'
    await page.getByText('Where these records come from').click()
    await page.getByText(expected, { exact: true }).waitFor({ state: 'visible' })
    result.footerMatchesManifest = true
    if (process.env.M03_CAPTURE_PATH) {
      const footer = page.getByText(expected, { exact: true }).first()
      await footer.evaluate(element => {
        element.style.outline = '3px solid #e33b26'
        element.style.outlineOffset = '4px'
      })
      await footer.scrollIntoViewIfNeeded()
      await page.screenshot({ path: process.env.M03_CAPTURE_PATH, fullPage: true })
      result.captureSha256 = createHash('sha256')
        .update(fs.readFileSync(process.env.M03_CAPTURE_PATH)).digest('hex')
    }
    result.status = 'matched'
  } catch (error) {
    result.status = 'failed'
    result.failedStage = stage
    result.errorType = error.name
    if (page) {
      result.pagePath = new URL(page.url()).pathname
      result.heading = (await page.locator('main h1').first().textContent().catch(() => ''))?.slice(0, 100)
      result.alerts = (await page.getByRole('alert').allTextContents()).map(text => text.slice(0, 180))
    }
  } finally {
    if (browser) await browser.close()
  }
  result.scope = 'FooDB product graph only; does not establish research graph_eval_v4 acceptance.'
  console.log(JSON.stringify(result, null, 2))
  if (result.status !== 'matched') process.exitCode = 1
}

main().catch(error => {
  console.log(JSON.stringify({ status: 'unavailable', errorType: error.name }))
  process.exitCode = 2
})
