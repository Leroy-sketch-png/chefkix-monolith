// Runs only against the disposable T-08 fixture graph and synthetic profile.
async function runT08Browser(browser, base, token, user, imagePath) {
  const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1600, height: 1050 }, serviceWorkers: 'block' })
  try {
    await context.addInitScript(({ user, token }) => {
      localStorage.setItem('auth-storage', JSON.stringify({ state: {
        isAuthenticated: true, accessToken: token, user, isLoading: false, isHydrated: true }, version: 0 }))
      localStorage.setItem('accessToken', token)
    }, { user, token })
    await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: base },
      { name: 'refresh_token', value: 'fixture', url: base, httpOnly: true, sameSite: 'Strict' }])
    const page = await context.newPage()
    page.setDefaultTimeout(20000)
    await page.routeWebSocket('**/*', socket => socket.close())
    await page.route('**/*', async route => {
      const url = new URL(route.request().url())
      if (url.origin !== base) return route.abort('blockedbyclient')
      if (url.pathname === '/api/v1/auth/me') return route.fulfill({ json: { success: true, statusCode: 200, data: user } })
      if (url.pathname === '/api/v1/cooking-sessions/current') return route.fulfill({ json: { success: true, statusCode: 200, data: null } })
      if (url.pathname.startsWith('/api/') && !['/api/ingredient-detection', '/api/photo-intelligence/photo-substitutions'].includes(url.pathname)) {
        return route.fulfill({ status: 503, json: { success: false } })
      }
      return route.continue()
    })
    await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check()
    await page.getByTestId('ingredient-scanner-file-input').setInputFiles(imagePath)
    await page.getByRole('button', { name: 'Correct name', exact: true }).click()
    await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill('T08 Fixture Unknown Only')
    await page.getByRole('button', { name: 'Use corrected name', exact: true }).click()
    const [response] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions'),
      page.getByRole('button', { name: 'Find graph options for T08 Fixture Unknown Only', exact: true }).click(),
    ])
    const data = (await response.json())?.data
    const panel = page.getByTestId('scan-graph-results')
    const message = panel.getByText(/graph option was withheld because the graph cannot verify its allergen or dietary data/)
    await message.waitFor({ state: 'visible' })
    const pass = response.ok() && data?.status === 'constraint_evidence_incomplete' &&
      data.withheldCount === 1 && data.blockedCount === 0 && data.candidates.length === 0 && await message.isVisible()
    if (!pass) throw new Error('t08_browser_mismatch')
    let screenshotSha256
    if (process.env.M02_T08_SCREENSHOT) {
      const path = require('node:path')
      if (!path.isAbsolute(process.env.M02_T08_SCREENSHOT)) throw new Error('absolute_screenshot_path_required')
      await message.scrollIntoViewIfNeeded()
      await message.evaluate(el => {
        el.style.outline = '4px solid #dc2626'
        const label = document.createElement('div')
        label.id = 'member-t08-annotation'
        label.textContent = 'Local test · T-08 synthetic profile · evidence withheld'
        label.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#991b1b;color:white;padding:8px 14px;font:600 14px sans-serif'
        document.body.appendChild(label)
      })
      const image = await page.screenshot({ path: process.env.M02_T08_SCREENSHOT })
      screenshotSha256 = require('node:crypto').createHash('sha256').update(image).digest('hex')
    }
    return { pass, http: response.status(), status: data.status, withheld: data.withheldCount,
      candidateCount: data.candidates.length, explanationVisible: true, ...(screenshotSha256 ? { screenshotSha256 } : {}),
      scope: 'Synthetic graph/profile, real UI and API; user correction' }
  } finally {
    await context.close()
  }
}
module.exports = { runT08Browser }
