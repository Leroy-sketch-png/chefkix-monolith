// Observe deployed browser stages without recording credentials, headers or request bodies.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { performance } from 'node:perf_hooks'

const here = path.dirname(import.meta.filename)
const root = path.resolve(here, '../../..')
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(root, 'package.json'))
const { chromium, request } = require('@playwright/test')
const site = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const images = path.join(root, 'evidence/m02-baseline-20261214/images')
const manifest = JSON.parse(await readFile(path.join(here, '../deployed-recheck-20261226/historical-cases.json'), 'utf8'))
const report = { recordedUtc: new Date().toISOString(), scope: 'Historical fixtures on deployed UI. Browser-event timing, no server traces or revision attestation.', cases: [] }
const short = process.env.M02_STAGE_SHORT === '1'
const output = short ? 'deployed-stage-metadata-20261226.json' : 'deployed-stage-timing-20261226.json'
let browser, api
try {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('Test credentials unavailable')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  const token = (await login.json()).data?.accessToken
  if (!login.ok() || !token) throw new Error('Test login failed')
  const me = await api.get('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } })
  const profile = (await me.json()).data || {}
  const user = { userId: profile.userId || profile.user?.userId || 'm02-test', username: 'm02-test', displayName: 'M02 Test' }
  browser = await chromium.launch({ executablePath: process.env.M02_CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
  for (const id of (short ? ['CHICKEN-01', 'RICE-01'] : ['CHICKEN-01', 'RICE-01', 'CHICKEN-01', 'RICE-01', 'CHICKEN-01', 'RICE-01'])) {
    const item = manifest.cases.find(c => c.case_id === id)
    const file = path.join(images, item.file)
    const hash = createHash('sha256').update(await readFile(file)).digest('hex')
    if (hash !== item.sha256) throw new Error('Fixture hash mismatch')
    const row = { trial: report.cases.length + 1, id, sha256: hash, requests: [] }
    report.cases.push(row)
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
    await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: site }])
    await context.addInitScript(({ accessToken, user }) => {
      localStorage.setItem('chefkix-kitchen-audio-preferences', JSON.stringify({ guidanceChoiceMade: true, preferences: {
        spokenGuidanceEnabled: false, timerVoiceEnabled: true, timerChimesEnabled: true, soundEffectsEnabled: true,
      } }))
      localStorage.setItem('auth-storage', JSON.stringify({ state: { isAuthenticated: true, accessToken, isLoading: false, isHydrated: true, user }, version: 0 }))
      localStorage.setItem('accessToken', accessToken)
    }, { accessToken: token, user })
    const page = await context.newPage()
    const seen = new WeakMap()
    let start = 0
    const elapsed = () => Math.round(performance.now() - start)
    page.on('request', req => {
      const pathname = new URL(req.url()).pathname
      if (!start || !['/api/ingredient-detection', '/api/photo-intelligence/photo-substitutions'].includes(pathname)) return
      const entry = { path: pathname, startMs: elapsed() }
      row.requests.push(entry)
      seen.set(req, entry)
    })
    page.on('response', response => {
      const entry = seen.get(response.request())
      if (entry) { entry.headersMs = elapsed(); entry.http = response.status() }
    })
    page.on('requestfinished', req => {
      const entry = seen.get(req)
      if (entry) entry.endMs = elapsed()
    })
    page.on('requestfailed', req => {
      const entry = seen.get(req)
      if (entry) entry.failedMs = elapsed()
    })
    try {
      await page.goto(`${site}/scan`, { waitUntil: 'domcontentloaded', timeout: 90000 })
      await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
      const detecting = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 60000 })
      detecting.catch(() => {})
      start = performance.now()
      await page.getByTestId('ingredient-scanner-file-input').setInputFiles(file)
      const detection = await detecting
      row.detectionHeadersMs = elapsed()
      row.detectionHttp = detection.status()
      const data = await detection.json()
      row.detectionMeta = { model: data.meta?.model, speed: data.meta?.speed ?? null }
      row.labels = (data.data?.detections || []).map(({ name, confidence, method }) => ({ name, confidence, method: method ?? null }))
      const confirm = page.getByRole('button', { name: new RegExp(`^Confirm ${item.target_class} and show substitutes$`, 'i') })
      await confirm.waitFor({ state: 'visible', timeout: 12000 })
      row.readyMs = elapsed()
      const graphing = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 30000 })
      graphing.catch(() => {})
      row.confirmMs = elapsed()
      await confirm.click()
      const graph = await graphing
      row.graphHeadersMs = elapsed()
      row.graphHttp = graph.status()
      await page.waitForFunction(() => {
        const card = document.querySelector('[data-testid="scan-graph-results"] ul > li > p:first-child')
        if (!card || document.visibilityState !== 'visible') return false
        const r = card.getBoundingClientRect()
        if (r.width <= 0 || r.height <= 0 || r.top < 0 || r.left < 0 || r.bottom > innerHeight || r.right > innerWidth) return false
        const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)
        return hit === card || (hit && card.contains(hit))
      }, null, { timeout: 15000, polling: 'raf' })
      row.visibleMs = elapsed()
      row.activeMs = row.readyMs + row.visibleMs - row.confirmMs
      row.confirmationWaitMs = row.confirmMs - row.readyMs
      row.outcome = 'visible'
    } catch (error) {
      row.outcome = 'test_error'
      row.error = String(error).slice(0, 250)
    } finally {
      await context.close()
      await writeFile(path.join(here, output), JSON.stringify(report, null, 2) + '\n')
    }
  }
} catch (error) {
  report.error = String(error).slice(0, 250)
  process.exitCode = 1
} finally {
  await browser?.close()
  await api?.dispose()
  await writeFile(path.join(here, output), JSON.stringify(report, null, 2) + '\n')
}
console.log(JSON.stringify(report.cases.map(({ id, outcome, activeMs, requests }) => ({
  id, outcome, activeMs, requests: requests.filter(r => /ingredient-detection|photo-substitutions/.test(r.path)),
})), null, 2))
