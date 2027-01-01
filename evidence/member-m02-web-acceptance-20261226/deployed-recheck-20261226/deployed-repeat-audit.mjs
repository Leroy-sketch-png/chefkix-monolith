// Sequential read-only UI diagnostics using historical, explicitly non-fresh photos.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { performance } from 'node:perf_hooks'

const here = path.dirname(import.meta.filename)
const root = path.resolve(here, '../../..')
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(root, 'package.json'))
const { chromium, request } = require('@playwright/test')
const sharp = require('sharp')
const site = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const imageRoot = path.join(root, 'evidence/m02-baseline-20261214/images')
const manifest = JSON.parse(await readFile(path.join(here, 'historical-cases.json'), 'utf8'))
const ids = process.argv.length > 2 ? process.argv.slice(2) : ['CHICKEN-01', 'RICE-01', 'CHICKEN-01', 'RICE-01', 'CHICKEN-01', 'RICE-01']
const receipt = 'deployed-repeat-audit-20261226.json'
async function capture(page, locator, stem) {
  const raw = await page.screenshot({ type: 'jpeg', quality: 90 })
  await sharp(raw).toFile(path.join(here, `${stem}.jpg`))
  const box = await locator.boundingBox()
  if (!box) return
  const x = Math.max(1, Math.floor(box.x - 4)), y = Math.max(1, Math.floor(box.y - 4))
  const w = Math.min(1278 - x, Math.ceil(box.width + 8)), h = Math.min(898 - y, Math.ceil(box.height + 8))
  const mark = Buffer.from(`<svg width="1280" height="900"><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none" stroke="#b00020" stroke-width="4"/></svg>`)
  await sharp(raw).composite([{ input: mark }]).jpeg({ quality: 90 }).toFile(path.join(here, `${stem}-marked.jpg`))
}
const report = { recordedUtc: new Date().toISOString(), site, scope: 'Historical diagnostic; not a fresh cohort or revision attestation', cases: [] }
let browser, api
try {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('Missing authorized test credentials')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  report.loginHttp = login.status()
  const token = (await login.json().catch(() => ({}))).data?.accessToken
  if (!login.ok() || !token) throw new Error('Test login failed')
  const me = await api.get('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } })
  const profile = (await me.json().catch(() => ({}))).data || {}
  const user = { userId: profile.userId || profile.user?.userId || 'm02-test', username: 'm02-test', displayName: 'M02 Test' }
  browser = await chromium.launch({ executablePath: process.env.M02_CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', headless: true })
  for (const [index, id] of ids.entries()) {
    const item = manifest.cases.find(c => c.case_id === id)
    if (!item) throw new Error(`Missing historical case ${id}`)
    const file = path.join(imageRoot, item.file)
    const hash = createHash('sha256').update(await readFile(file)).digest('hex')
    if (hash !== item.sha256) throw new Error(`Image hash mismatch ${id}`)
    const row = { trial: index + 1, id, target: item.target_class, role: item.case_role, sha256: hash, graphRequestsBeforeConfirmation: 0 }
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
    let graphRequests = 0
    page.on('request', req => { if (new URL(req.url()).pathname === '/api/photo-intelligence/photo-substitutions') graphRequests++ })
    try {
      await page.goto(`${site}/scan`, { waitUntil: 'domcontentloaded', timeout: 90000 })
      await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
      const detectionPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 45000 })
      detectionPromise.catch(() => {})
      const start = performance.now()
      await page.getByTestId('ingredient-scanner-file-input').setInputFiles(file)
      const detection = await detectionPromise
      const data = await detection.json().catch(() => ({}))
      row.detection = { http: detection.status(), model: data.meta?.model,
        labels: (data.data?.detections || []).map(({ id, name, confidence, method }) => ({ id, name, confidence, method: method ?? null })) }
      row.graphRequestsBeforeConfirmation = graphRequests
      if (item.case_role !== 'positive') { row.outcome = 'control_not_confirmed'; continue }
      if (!detection.ok() || !row.detection.labels.some(d => d.name.toLowerCase() === item.target_class)) {
        row.outcome = 'target_not_suggested'; continue
      }
      const confirm = page.getByRole('button', { name: new RegExp(`^Confirm ${item.target_class} and show substitutes$`, 'i') })
      await confirm.waitFor({ state: 'visible', timeout: 8000 })
      const ready = performance.now()
      if (process.env.M02_SCREENSHOTS === '1' && ['CHICKEN-01', 'RICE-01'].includes(id)) await capture(page, confirm, `final-web-${id}-confirm`)
      row.graphRequestsBeforeConfirmation = graphRequests
      if (graphRequests !== 0) { row.outcome = 'premature_graph_request'; continue }
      const graphPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 20000 })
      graphPromise.catch(() => {})
      const click = performance.now()
      await confirm.click()
      const graph = await graphPromise
      const result = (await graph.json().catch(() => ({}))).data || {}
      row.graph = { http: graph.status(), status: result.status,
        candidates: (result.candidates || []).map(c => ({ name: c.alternative, targetResolved: c.targetResolved, sources: (c.contextSources || []).map(({ kind, title, url }) => ({ kind, title, url })) })) }
      if (result.status !== 'recommendations') { row.outcome = 'no_recommendations'; continue }
      await page.waitForFunction(() => {
        const card = document.querySelector('[data-testid="scan-graph-results"] ul > li > p:first-child')
        if (!card || document.visibilityState !== 'visible') return false
        const r = card.getBoundingClientRect()
        if (r.width <= 0 || r.height <= 0 || r.top < 0 || r.left < 0 || r.bottom > innerHeight || r.right > innerWidth) return false
        const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)
        return hit === card || (hit && card.contains(hit))
      }, null, { timeout: 15000, polling: 'raf' })
      const end = performance.now()
      row.firstVisibleCandidate = await page.locator('[data-testid="scan-graph-results"] ul > li > p:first-child').first().innerText()
      row.timingMs = { uploadToReady: Math.round(ready - start), confirmationWait: Math.round(click - ready),
        confirmToVisible: Math.round(end - click), excludingWait: Math.round(ready - start + end - click) }
      row.outcome = 'suggestion_visible'
      if (process.env.M02_SCREENSHOTS === '1' && ['CHICKEN-01', 'RICE-01'].includes(id)) {
        await capture(page, page.locator('[data-testid="scan-graph-results"] ul > li > p:first-child').first(), `final-web-${id}-suggestion`)
      }
      const selected = page.getByRole('checkbox', { name: new RegExp(`^Use ${item.target_class} in recipe search$`, 'i') })
      if (await selected.count()) {
        await selected.uncheck()
        await page.getByTestId('scan-graph-results').waitFor({ state: 'hidden', timeout: 10000 })
        row.unconfirmClearedGraph = true
      }
    } catch (error) { row.outcome ||= 'test_error'; row.error = String(error).slice(0, 350) }
    finally {
      await context.close()
      await writeFile(path.join(here, receipt), JSON.stringify(report, null, 2) + '\n')
    }
  }
} catch (error) { report.error = String(error).slice(0, 350); process.exitCode = 1 }
finally {
  await browser?.close(); await api?.dispose()
  await writeFile(path.join(here, receipt), JSON.stringify(report, null, 2) + '\n')
}
console.log(JSON.stringify(report.cases.map(c => ({ id: c.id, outcome: c.outcome, timingMs: c.timingMs })), null, 2))
