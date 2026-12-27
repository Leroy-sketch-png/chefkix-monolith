// Isolated local browser test. Uses a synthetic issuer and real YOLO/backend.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import path from 'node:path'

const here = path.dirname(import.meta.filename)
const base = process.env.M02_WEB_BASE
const issuer = process.env.M02_ISSUER_CONTAINER
if (!base?.startsWith('http://127.0.0.1:') || !/^m02-web-[a-f0-9]+-issuer$/.test(issuer || '')) {
  throw new Error('Only the isolated local test stack is permitted')
}
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE)
const { chromium } = require('@playwright/test')
const { fullyVisibleElement, matchingBox, supportedCandidate, usableSource } = await import(
  pathToFileURL(process.env.M02_EVIDENCE_MODULE).href)
const cases = JSON.parse(await readFile(process.env.M02_CASES, 'utf8'))
const report = {
  recordedUtc: new Date().toISOString(),
  scope: 'Local production candidates, real YOLO and backend, synthetic issuer. Private vision is disabled; not deployed-web evidence.',
  revisions: JSON.parse(process.env.M02_REVISIONS), images: JSON.parse(process.env.M02_IMAGES), cases: [],
}
const token = soy => JSON.parse(execFileSync('docker', ['exec', issuer, 'curl', '-fsS',
  'http://localhost:18080/token' + (soy ? '?subject=soy' : '')], { encoding: 'utf8' })).access_token
const browser = await chromium.launch({ executablePath: process.env.M02_CHROME ||
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', headless: true })
const endpoint = (response, route) => new URL(response.url()).pathname === route && response.request().method() === 'POST'
const escaped = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
try {
  for (const item of cases) {
    const row = { id: item.id, label: item.label, scenario: item.scenario, failures: [] }
    report.cases.push(row)
    const check = (ok, message) => { if (!ok) row.failures.push(message) }
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: 'block' })
    let stage = 'setup'
    try {
      const hash = createHash('sha256').update(await readFile(item.file)).digest('hex')
      if (hash !== item.sha256) throw new Error('Image hash mismatch')
      row.imageSha256 = hash
      const userId = item.scenario === 'soy' ? 'm02-e2e-soy' : 'm02-e2e-test'
      await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: base }])
      await context.addInitScript(({ accessToken, userId }) => {
        const user = { userId, username: userId, displayName: 'M02 Test' }
        localStorage.setItem('auth-storage', JSON.stringify({ state: {
          isAuthenticated: true, accessToken, user, isLoading: false, isHydrated: true,
        }, version: 0 }))
        localStorage.setItem('accessToken', accessToken)
      }, { accessToken: token(item.scenario === 'soy'), userId })
      const page = await context.newPage()
      let graphCount = 0
      page.on('request', r => { if (new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions') graphCount++ })
      stage = 'scan'
      await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
      await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
      const detection = page.waitForResponse(r => endpoint(r, '/api/ingredient-detection'), { timeout: 90000 })
      detection.catch(() => {})
      await page.evaluate(() => { window.__audit = { start: performance.now() } })
      await page.getByTestId('ingredient-scanner-file-input').setInputFiles(item.file)
      const response = await detection
      const payload = await response.json()
      const found = payload.data?.detections || []
      row.detectionHttp = response.status()
      row.methods = found.map(d => ({ name: d.name, method: d.method, matchingYoloBox: matchingBox(d) }))
      row.graphBeforeConfirm = graphCount
      check(response.ok() && payload.success === true && payload.meta?.source === 'real', 'Detector response unsuccessful')
      check(graphCount === 0, 'Graph requested before confirmation')
      const target = found.find(d => d.name.toLowerCase() === item.label.toLowerCase())
      check(Boolean(target), 'Expected label absent')
      check(Boolean(target && matchingBox(target)), 'No matching YOLO box')
      if (!target) continue
      stage = 'confirm'
      let selectedName = item.label
      if (item.scenario === 'correct-unsupported') {
        await page.getByRole('button', { name: 'Correct name' }).first().click()
        selectedName = 'unsupported test ingredient'
        await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill(selectedName)
      }
      const confirm = item.scenario === 'correct-unsupported'
        ? page.getByRole('button', { name: 'Use corrected name' })
        : page.getByRole('button', { name: new RegExp('^Confirm ' + escaped(item.label) + ' and show substitutes$', 'i') })
      await confirm.waitFor({ state: 'visible', timeout: 15000 })
      await confirm.evaluate(el => {
        window.__audit.ready = performance.now()
        el.addEventListener('click', () => {
          window.__audit.click = performance.now()
          const tick = () => {
            const title = document.querySelector('[data-testid="scan-graph-results"] ul > li > p:first-child')
            const r = title?.getBoundingClientRect()
            if (r && r.width > 0 && r.height > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight) {
              const hit = document.elementFromPoint((r.left+r.right)/2, (r.top+r.bottom)/2)
              if (hit === title || title.contains(hit)) { window.__audit.visible = performance.now(); return }
            }
            if (performance.now() - window.__audit.click < 20000) requestAnimationFrame(tick)
          }
          requestAnimationFrame(tick)
        }, { once: true, capture: true })
      })
      const graph = page.waitForResponse(r => endpoint(r, '/api/photo-intelligence/photo-substitutions'), { timeout: 60000 })
      graph.catch(() => {})
      await confirm.click()
      stage = 'graph'
      const graphResponse = await graph
      const data = (await graphResponse.json()).data || {}
      row.graphHttp = graphResponse.status()
      row.graphStatus = data.status
      row.candidates = (data.candidates || []).map(c => ({ alternative: c.alternative,
        resolved: c.targetResolved === true, usableSources: (c.contextSources || []).filter(usableSource).length }))
      check(graphResponse.ok() && graphCount === 1, 'Graph request failed or duplicated')
      check(graphResponse.request().postDataJSON()?.ingredientToReplace?.toLowerCase() === selectedName.toLowerCase(),
        'Graph used a different ingredient')
      const root = page.getByTestId('scan-graph-results')
      await root.waitFor({ state: 'visible', timeout: 20000 })
      await root.locator(':scope > div').waitFor({ state: 'visible', timeout: 20000 })
      const cards = root.locator('ul > li')
      if (item.scenario === 'soy' || item.scenario === 'correct-unsupported') {
        check(await cards.count() === 0, 'Unsupported or restricted candidate displayed')
        if (item.scenario === 'soy') check(data.status === 'constraint_evidence_incomplete', 'Unexpected allergy status')
      } else {
        stage = 'render'
        const first = cards.first()
        const title = first.locator(':scope > p:first-child')
        if (await cards.count() === 0) check(false, 'No rendered suggestion')
        else {
          const text = (await title.innerText()).trim()
          const candidate = supportedCandidate(data.candidates, text)
          check(Boolean(candidate), 'Rendered candidate lacks a resolved source')
          const source = candidate?.contextSources?.find(usableSource)
          if (source) {
            const link = first.getByRole('link', { name: source.title, exact: true })
            row.sourceInViewport = await link.count() > 0 && await link.evaluate(fullyVisibleElement)
            check(row.sourceInViewport, 'Source outside viewport or obscured')
          }
          try { await page.waitForFunction(() => Number.isFinite(window.__audit.visible), null, { timeout: 20000 }) }
          catch { check(false, 'Suggestion never became visible in viewport') }
          const t = await page.evaluate(() => window.__audit)
          if ([t.start, t.ready, t.click, t.visible].every(Number.isFinite)) {
            row.timingMs = { scanToReady: Math.round(t.ready-t.start), confirmationWait: Math.round(t.click-t.ready),
              confirmToVisible: Math.round(t.visible-t.click), machineTotal: Math.round(t.ready-t.start+t.visible-t.click) }
          }
        }
      }
      stage = 'unconfirm'
      await page.getByRole('checkbox', { name: new RegExp('^Use ' + escaped(selectedName) + ' in recipe search$', 'i') }).uncheck({ timeout: 10000 })
      await root.waitFor({ state: 'hidden', timeout: 10000 })
      row.unconfirmCleared = true
    } catch (error) {
      row.failures.push('Failed at ' + stage + ' (' + (error?.name || 'Error') + ')')
    } finally {
      await context.close()
      row.passed = row.failures.length === 0
      await writeFile(path.join(here, process.env.M02_BROWSER_RECEIPT || 'browser-results.json'), JSON.stringify(report, null, 2) + '\n')
    }
  }
} finally { await browser.close() }
console.log(JSON.stringify(report.cases.map(({id, passed, failures}) => ({id, passed, failures}))))
if (report.cases.some(r => !r.passed)) process.exitCode = 1
