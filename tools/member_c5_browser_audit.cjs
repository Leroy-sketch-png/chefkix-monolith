// Local-only T-03 browser audit. Uses the real packaged backend and a synthetic UI identity.
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const http = require('node:http')
const { spawn } = require('node:child_process')

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex')
const check = (condition, code) => { if (!condition) throw new Error(code) }

async function freePort() {
  const server = http.createServer()
  await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve))
  const port = server.address().port
  await new Promise(resolve => server.close(resolve))
  return port
}

async function localIngress(port, nextPort, appBase) {
  const backend = new URL(appBase)
  const server = http.createServer((request, response) => {
    const pathname = new URL(request.url, 'http://localhost').pathname
    const backendRead = request.method === 'GET' && (
      /^\/api\/v1\/graph\/evidence(?:\/snapshot)?$/.test(pathname) ||
      /^\/api\/v1\/knowledge\/product\/foods(?:\/[1-9][0-9]{0,18}\/compounds)?$/.test(pathname))
    const headers = { ...request.headers }
    if (backendRead) {
      headers.host = backend.host
      delete headers.origin
    }
    const upstream = http.request({ hostname: '127.0.0.1', port: backendRead ? backend.port : nextPort,
      path: request.url, method: request.method, headers }, incoming => {
      response.writeHead(incoming.statusCode, incoming.headers)
      incoming.pipe(response)
    })
    upstream.on('error', () => {
      if (!response.headersSent) response.writeHead(502)
      response.end()
    })
    request.pipe(upstream)
  })
  await new Promise((resolve, reject) => server.once('error', reject).listen(port, '127.0.0.1', resolve))
  return server
}

async function runBrowser({ appBase, token, port, manifests }) {
  const fe = process.env.MEMBER_FE_CLONE
  check(fe && path.isAbsolute(fe), 'fe_clone_required')
  const source = path.resolve(__dirname, '..', '..', 'chefkix-fe')
  const pins = {}
  for (const file of ['next.config.mjs', 'scripts/local-preview-rewrites.cjs',
    'src/features/graph-explorer/components/ProductCompositionExplorer.tsx',
    'src/features/graph-explorer/components/LocalM03ResearchPanel.tsx',
    'src/features/graph-explorer/services/graphExplorerService.ts',
    'src/features/graph-explorer/services/productGraphService.ts',
    'src/features/graph-explorer/services/localResearchEvidence.ts']) {
    const normalize = root => fs.readFileSync(path.join(root, file), 'utf8').replace(/\r\n/g, '\n')
    const contents = normalize(fe)
    check(contents === normalize(source), 'fe_source_mismatch:' + file)
    pins[file] = hash(contents)
  }
  const origin = 'http://localhost:' + port
  const standalone = process.env.MEMBER_FE_STANDALONE === '1'
  if (standalone) check(fs.existsSync(path.join(fe, '.next', 'standalone', 'server.js')), 'standalone_build_required')
  const nextPort = standalone ? await freePort() : port
  const ingress = standalone ? await localIngress(port, nextPort, appBase) : null
  const args = standalone ? ['.next/standalone/server.js'] :
    ['node_modules/next/dist/bin/next', 'dev', '-p', String(port), '-H', '127.0.0.1']
  const child = spawn(process.execPath, args,
    { cwd: fe, windowsHide: true, stdio: 'ignore', env: { ...process.env, NODE_ENV: standalone ? 'production' : 'development',
      HOSTNAME: '127.0.0.1', PORT: String(nextPort),
      CHEFKIX_LOCAL_PREVIEW: '1', NEXT_PUBLIC_LOCAL_PREVIEW: 'true',
      NEXT_PUBLIC_GRAPH_EXPLORER_ENABLED: 'true', NEXT_PUBLIC_GRAPH_EVIDENCE_ENABLED: 'true',
      NEXT_PUBLIC_M03_RESEARCH_PANEL_ENABLED: 'true', NEXT_PUBLIC_DISABLE_EVENT_TRACKING: 'true',
      NEXT_PUBLIC_BASE_URL: '/', BACKEND_URL: appBase, NEXT_TELEMETRY_DISABLED: '1' } })
  let browser
  try {
    let ready = false
    for (let i = 0; i < 120; i++) {
      check(child.exitCode === null, 'next_exited')
      try { if ((await fetch(origin + '/local-research/graph', { signal: AbortSignal.timeout(3000) })).ok) { ready = true; break } } catch {}
      await sleep(1000)
    }
    check(ready, 'next_timeout')
    const { chromium } = require(path.join(fe, 'node_modules', 'playwright'))
    browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
    const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1600, height: 1050 }, serviceWorkers: 'block' })
    const user = { userId: 'fixture-empty', username: 'fixture', email: 'fixture@example.test',
      displayName: 'Fixture Cook', firstName: 'Fixture', lastName: 'Cook', allergenFlags: [],
      statistics: { currentLevel: 1, currentXP: 0, currentXPGoal: 1000, streakCount: 0, recipeCount: 0, postCount: 0 } }
    await context.addInitScript(({ user, token }) => {
      localStorage.setItem('auth-storage', JSON.stringify({ state: {
        isAuthenticated: true, accessToken: token, user, isLoading: false, isHydrated: true }, version: 0 }))
      localStorage.setItem('accessToken', token)
    }, { user, token })
    await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: origin },
      { name: 'refresh_token', value: 'fixture', url: origin, httpOnly: true, sameSite: 'Strict' }])
    const page = await context.newPage()
    page.setDefaultTimeout(60000)
    await page.routeWebSocket('**/*', socket => socket.close())
    await page.route('**/*', async route => {
      const url = new URL(route.request().url())
      if (url.origin !== origin) return route.abort('blockedbyclient')
      if (url.pathname === '/api/v1/auth/me') return route.fulfill({ json: { success: true, statusCode: 200, data: user } })
      if (url.pathname.startsWith('/api/') && !['/api/v1/graph/evidence', '/api/v1/graph/evidence/snapshot',
        '/api/v1/knowledge/product/foods', '/api/v1/knowledge/product/foods/667/compounds',
        '/api/v1/knowledge/product/foods/973/compounds'].includes(url.pathname)) {
        return route.fulfill({ status: 503, json: { success: false } })
      }
      return route.continue()
    })
    const receipt = { scope: standalone
      ? 'Next production standalone with explicit loopback test ingress, real Spring and pinned artifacts; synthetic UI identity'
      : 'Local Next dev preview, real packaged Spring and pinned artifacts; synthetic UI identity',
      runtime: standalone ? 'production-standalone-with-local-ingress' : 'next-dev-preview',
      nextBuildId: standalone ? fs.readFileSync(path.join(fe, '.next', 'BUILD_ID'), 'utf8').trim() : null,
      browserVersion: browser.version(), feSourcePins: pins }
    async function capture(target, filename, label) {
      if (!process.env.MEMBER_C5_SCREENSHOTS) return
      const dir = process.env.MEMBER_C5_SCREENSHOTS
      fs.mkdirSync(dir, { recursive: true })
      await target.scrollIntoViewIfNeeded()
      await target.evaluate(el => {
        el.scrollIntoView({ block: 'center', behavior: 'instant' })
        el.style.outline = '4px solid #dc2626'
        el.style.outlineOffset = '4px'
      })
      await page.waitForFunction(el => {
        const rect = el.getBoundingClientRect()
        return rect.top >= 0 && rect.bottom <= window.innerHeight && rect.left >= 0 && rect.right <= window.innerWidth
      }, await target.elementHandle())
      await page.waitForTimeout(150)
      const banner = await page.evaluateHandle(text => {
        const el = document.createElement('div')
        el.textContent = text
        el.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#991b1b;color:white;padding:8px 14px;font:600 14px sans-serif'
        document.body.appendChild(el)
        return el
      }, label)
      try {
        const file = path.join(dir, filename)
        await page.screenshot({ path: file })
        return hash(fs.readFileSync(file))
      } finally {
        await banner.evaluate(el => el.remove())
        await banner.dispose()
        await target.evaluate(el => { el.style.outline = ''; el.style.outlineOffset = '' })
      }
    }
    await page.goto(origin + '/local-research/graph', { waitUntil: 'domcontentloaded', timeout: 120000 })
    const [snapshot] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/graph/evidence/snapshot'),
      page.getByRole('button', { name: 'Load approved pair evidence' }).click(),
    ])
    check(snapshot.status() === 200, 'snapshot_http')
    const raw = await snapshot.json()
    const data = raw.data ?? raw
    check(data.status === 'AVAILABLE' && data.artifactIntegrity?.status === 'VERIFIED' &&
      data.artifactIntegrity.observedSha256 === manifests.t395 &&
      data.snapshot?.provenance?.manifestSha256 === manifests.t395, 'snapshot_hash')
    const panel = page.getByTestId('m03-available')
    await panel.waitFor({ state: 'visible' })
    check((await panel.innerText()).includes(manifests.t395), 'research_footer_hash')
    receipt.t395 = { http: 200, observedManifest: manifests.t395, localPanelVisible: true,
      screenshotSha256: await capture(panel, 't395-local-panel.png', 'Local research panel · verified T395 manifest') }
    await page.goto(origin + '/explore/graph', { waitUntil: 'domcontentloaded', timeout: 120000 })
    const [search] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/knowledge/product/foods'),
      page.getByRole('textbox', { name: 'Choose one food from the pinned records' }).fill('butter'),
    ])
    check(search.status() === 200, 'search_http')
    const [food] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/knowledge/product/foods/667/compounds'),
      page.getByText('Butter', { exact: true }).click(),
    ])
    check(food.status() === 200, 'food_http')
    const foodBody = await food.json()
    check((foodBody.data ?? foodBody).provenance?.manifestSha256 === manifests.foodb, 'food_hash')
    await page.getByText('Where these records come from').click()
    const footer = page.getByText(manifests.foodb, { exact: true }).first()
    await footer.waitFor({ state: 'visible' })
    receipt.foodb = { http: 200, observedManifest: manifests.foodb, explorerFooterVisible: true,
      screenshotSha256: await capture(footer.locator('xpath=ancestor::p[1]'), 'foodb-explorer-footer.png', 'Local Explorer · verified FooDB manifest') }
    return receipt
  } finally {
    if (browser) await browser.close()
    child.kill()
    if (ingress) await new Promise(resolve => ingress.close(resolve))
  }
}
module.exports = { runBrowser }
