// Sequential deployed UI audit with browser-observed stage timing. Historical fixtures are not fresh-cohort evidence.
// Set M02_TEST_USER, M02_TEST_PASSWORD, M02_PLAYWRIGHT_PACKAGE_JSON and optionally M02_CHROME_PATH.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { performance } from 'node:perf_hooks'

const here = path.dirname(import.meta.filename)
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(process.cwd(), 'package.json'))
const { chromium, request } = require('@playwright/test')
const site = process.env.M02_WEB_BASE || 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const images = path.resolve(here, '../../m02-baseline-20261214/images')
const manifest = JSON.parse(await readFile(path.join(here, 'historical-cases.json'), 'utf8'))
const output = process.env.M02_AUDIT_OUTPUT || path.join(here, 'deployed-expanded-audit-20261226.json')
const screenshotDir = process.env.M02_AUDIT_SCREENSHOT_DIR
const screenshotCases = new Set(['CHICKEN-01', 'RICE-01', 'LEMON-01'])
const report = {
  recordedUtc: new Date().toISOString(), site,
  scope: 'Historical images only. Browser-observed stage timing includes client and network time. No profile changes or deployment revision attestation.',
  cases: [],
}
const matchingYoloBox = detection => {
  if (detection.method !== 'yolo' && detection.method !== 'local_vision_guard') return null
  const evidence = detection.method === 'yolo'
    ? { ...detection, method: 'yolo' } : detection.detectorEvidence
  const box = evidence?.boundingBox
  if (evidence?.method !== 'yolo' || typeof evidence.name !== 'string' || typeof detection.name !== 'string'
    || evidence.name.trim().toLowerCase() !== detection.name.trim().toLowerCase()
    || !Number.isFinite(evidence.confidence) || evidence.confidence < 0.2 || evidence.confidence > 1
    || !box || !['x', 'y', 'width', 'height'].every(k => Number.isFinite(box[k]))
    || box.x < 0 || box.y < 0 || box.width <= 0 || box.height <= 0
    || box.x + box.width > 1.0001 || box.y + box.height > 1.0001) return null
  return { method: 'yolo', name: evidence.name, confidence: evidence.confidence,
    boundingBox: { x: box.x, y: box.y, width: box.width, height: box.height } }
}
const sourceValid = source => {
  try {
    return new URL(source.url).protocol === 'https:' && !!source.title?.trim()
      && ['SUBSTITUTION_GUIDE', 'RECIPE_EXAMPLE'].includes(source.kind)
  } catch { return false }
}
const visibleCard = () => {
  const cards = document.querySelectorAll('[data-testid="scan-graph-results"] ul > li > p:first-child')
  for (const card of cards) {
    const r = card.getBoundingClientRect()
    if (document.visibilityState !== 'visible' || r.width <= 0 || r.height <= 0
      || r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight) continue
    const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)
    if (hit === card || (hit && card.contains(hit))) return card.textContent?.trim() || false
  }
  return false
}
const captureMarked = async (page, id, stage, locator) => {
  if (!screenshotDir || !screenshotCases.has(id)) return
  await mkdir(screenshotDir, { recursive: true })
  let marked = false
  try {
    if (locator) {
      await locator.scrollIntoViewIfNeeded()
      await locator.evaluate(el => {
        const rect = el.getBoundingClientRect()
        const frame = document.createElement('div')
        frame.dataset.m02Frame = 'yes'
        Object.assign(frame.style, { position: 'fixed', pointerEvents: 'none', zIndex: '2147483647',
          left: `${rect.left - 4}px`, top: `${rect.top - 4}px`, width: `${rect.width + 8}px`,
          height: `${rect.height + 8}px`, boxSizing: 'border-box', border: '4px solid #b45309', borderRadius: '12px' })
        document.body.appendChild(frame)
      })
      marked = true
    } else {
      marked = await page.evaluate(() => {
        for (const el of document.querySelectorAll('[data-testid="scan-graph-results"] ul > li')) {
          const r = el.getBoundingClientRect()
          const title = el.querySelector('p:first-child')
          const t = title?.getBoundingClientRect()
          if (!t || t.width <= 0 || t.height <= 0 || t.left < 0 || t.top < 0 || t.right > innerWidth || t.bottom > innerHeight) continue
          const hit = document.elementFromPoint((t.left + t.right) / 2, (t.top + t.bottom) / 2)
          if (hit !== title && !title.contains(hit)) continue
          if (r.width <= 0 || r.height <= 0) continue
          el.dataset.m02Mark = 'yes'; el.style.outline = '4px solid #b45309'
          return true
        }
        return false
      })
    }
    if (marked) await page.screenshot({ path: path.join(screenshotDir, `${id}-${stage}.png`), fullPage: false })
  } finally {
    await page.evaluate(() => {
      document.querySelectorAll('[data-m02-frame]').forEach(el => el.remove())
      document.querySelectorAll('[data-m02-mark]').forEach(el => {
        el.style.removeProperty('outline'); delete el.dataset.m02Mark
      })
    })
  }
}
const save = () => writeFile(output, JSON.stringify(report, null, 2) + '\n')
await writeFile(output, '', { flag: 'wx' })
let api, browser
try {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('missing_test_credentials')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  report.loginHttp = login.status()
  const token = (await login.json()).data?.accessToken
  if (!login.ok() || !token) throw new Error('login_failed')
  const me = await api.get('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } })
  const profile = (await me.json()).data || {}
  const user = { userId: profile.userId || profile.user?.userId || 'm02-test', username: 'm02-test', displayName: 'M02 Test' }
  browser = await chromium.launch({
    executablePath: process.env.M02_CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
  })
  const ids = process.env.M02_AUDIT_CASES?.split(',').map(id => id.trim()).filter(Boolean)
  const cases = ids ? ids.map(id => {
    const item = manifest.cases.find(c => c.case_id === id)
    if (!item) throw new Error('unknown_case')
    return item
  }) : manifest.cases
  report.plannedCaseCount = cases.length
  for (const item of cases) {
    const file = path.join(images, item.file)
    const hash = createHash('sha256').update(await readFile(file)).digest('hex')
    if (hash !== item.sha256) throw new Error('fixture_hash_mismatch')
    const row = { id: item.case_id, role: item.case_role, target: item.target_class, sha256: hash }
    report.cases.push(row)
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
    let step = 'setup', graphRequests = 0, detectionRequestAt = null, graphRequestAt = null
    try {
      await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: site }])
      await context.addInitScript(({ accessToken, user }) => {
        localStorage.setItem('chefkix-kitchen-audio-preferences', JSON.stringify({ guidanceChoiceMade: true, preferences: {
          spokenGuidanceEnabled: false, timerVoiceEnabled: true, timerChimesEnabled: true, soundEffectsEnabled: true,
        } }))
        localStorage.setItem('auth-storage', JSON.stringify({ state: { isAuthenticated: true, accessToken,
          isLoading: false, isHydrated: true, user }, version: 0 }))
        localStorage.setItem('accessToken', accessToken)
      }, { accessToken: token, user })
      const page = await context.newPage()
      page.on('request', req => {
        const route = new URL(req.url()).pathname
        if (route === '/api/ingredient-detection') detectionRequestAt = performance.now()
        if (route === '/api/photo-intelligence/photo-substitutions') { graphRequests++; graphRequestAt = performance.now() }
      })
      await page.goto(`${site}/scan`, { waitUntil: 'domcontentloaded', timeout: 90000 })
      await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
      step = 'detection'
      const detectionPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 60000 })
      detectionPromise.catch(() => {})
      const start = performance.now()
      await page.getByTestId('ingredient-scanner-file-input').setInputFiles(file)
      const detection = await detectionPromise
      const detectionHeaders = performance.now()
      const data = await detection.json().catch(() => ({}))
      const detectionBody = performance.now()
      row.detection = { http: detection.status(), model: data.meta?.model ?? null,
        labels: (data.data?.detections || []).map(d => ({ name: d.name, confidence: d.confidence,
          method: d.method ?? null, yoloBox: matchingYoloBox(d) })) }
      row.graphRequestsBeforeConfirmation = graphRequests
      if (!detection.ok()) { row.outcome = 'detection_error'; if (detection.status() === 429) break; continue }
      row.unsupportedLabels = [...new Set(row.detection.labels.filter(d => item.truth[d.name.toLowerCase()] === 'ABSENT').map(d => d.name))]
      if (item.case_role !== 'positive') { row.outcome = 'control_not_confirmed'; continue }
      if (!row.detection.labels.some(d => d.name.toLowerCase() === item.target_class)) {
        row.outcome = 'target_not_suggested'; continue
      }
      step = 'confirmation'
      const confirm = page.getByRole('button', { name: new RegExp(`^Confirm ${item.target_class} and show substitutes$`, 'i') })
      await confirm.waitFor({ state: 'visible', timeout: 12000 })
      const ready = performance.now()
      try { await captureMarked(page, item.case_id, 'confirm', confirm) } catch { row.screenshotError = true }
      const graphPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 30000 })
      graphPromise.catch(() => {})
      const click = performance.now()
      await confirm.click()
      step = 'graph'
      const graph = await graphPromise
      const graphHeaders = performance.now()
      const result = (await graph.json().catch(() => ({}))).data || {}
      const graphBody = performance.now()
      row.graph = { http: graph.status(), status: result.status,
        candidates: (result.candidates || []).map(c => ({ name: c.alternative, targetResolved: c.targetResolved === true,
          sources: (c.contextSources || []).map(({ kind, title, url }) => ({ kind, title, url })),
        })) }
      if (!graph.ok()) { row.outcome = 'graph_error'; continue }
      if (result.status !== 'recommendations') { row.outcome = 'graph_withheld_or_empty'; continue }
      step = 'visible_card'
      const card = await page.waitForFunction(visibleCard, null, { timeout: 15000, polling: 'raf' })
      const name = await card.jsonValue()
      const end = performance.now()
      row.firstVisibleCandidate = name
      const matched = row.graph.candidates.find(c => c.name?.trim().toLowerCase() === String(name).toLowerCase())
      row.visibleCandidateHasPairSource = !!(matched?.targetResolved && matched.sources.some(sourceValid))
      row.timingMs = { uploadToReady: Math.round(ready - start), confirmationWait: Math.round(click - ready),
        confirmToVisible: Math.round(end - click), excludingWait: Math.round(ready - start + end - click), wall: Math.round(end - start) }
      row.stageTimingMs = {
        uploadToDetectionRequest: detectionRequestAt === null ? null : Math.round(detectionRequestAt - start),
        detectionRequestToHeaders: detectionRequestAt === null ? null : Math.round(detectionHeaders - detectionRequestAt),
        detectionHeadersToBody: Math.round(detectionBody - detectionHeaders),
        detectionBodyToReady: Math.round(ready - detectionBody),
        confirmToGraphRequest: graphRequestAt === null ? null : Math.round(graphRequestAt - click),
        graphRequestToHeaders: graphRequestAt === null ? null : Math.round(graphHeaders - graphRequestAt),
        graphHeadersToBody: Math.round(graphBody - graphHeaders),
        graphBodyToVisible: Math.round(end - graphBody),
      }
      row.outcome = 'suggestion_visible'
      try { await captureMarked(page, item.case_id, 'suggestion') } catch { row.screenshotError = true }
      step = 'unconfirm'
      const selected = page.getByRole('checkbox', { name: new RegExp(`^Use ${item.target_class} in recipe search$`, 'i') })
      if (await selected.count()) {
        await selected.uncheck()
        await page.getByTestId('scan-graph-results').waitFor({ state: 'hidden', timeout: 10000 })
        row.unconfirmClearedGraph = true
      } else row.unconfirmClearedGraph = false
    } catch (error) {
      row.outcome ||= 'test_error'
      row.failedStep = step
      row.errorType = error?.name || 'Error'
    } finally {
      await context.close()
      await save()
    }
  }
} catch (error) {
  report.errorType = error?.message === 'missing_test_credentials' ? 'missing_test_credentials'
    : error?.message === 'login_failed' ? 'login_failed' : error?.name || 'Error'
  process.exitCode = 1
} finally {
  await browser?.close()
  await api?.dispose()
  await save()
}
console.log(JSON.stringify(report.cases.map(({ id, outcome, visibleCandidateHasPairSource, timingMs }) => ({
  id, outcome, visibleCandidateHasPairSource, timingMs,
})), null, 2))
