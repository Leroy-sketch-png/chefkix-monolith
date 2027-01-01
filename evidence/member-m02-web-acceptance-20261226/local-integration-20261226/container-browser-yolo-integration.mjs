// Browser acceptance against the FE production container and real local services.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const here = process.env.M02_INTEGRATION_OUTPUT_DIR
if (!here) throw new Error('Set M02_INTEGRATION_OUTPUT_DIR to a new directory')
await mkdir(here, { recursive: true })
const root = process.env.M02_WORKSPACE_ROOT
if (!root) throw new Error('Set M02_WORKSPACE_ROOT')
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE ||
  path.join(root, 'artifacts/m02-current-20261226/fe-build/package.json'))
const { chromium } = require('@playwright/test')
const sharp = require('sharp')
const base = process.env.M02_WEB_BASE
const issuer = process.env.M02_ISSUER_CONTAINER
if (!base?.startsWith('http://127.0.0.1:') || !/^m02-web-[a-f0-9]+-issuer$/.test(issuer || '')) {
  throw new Error('This audit requires its isolated container runner')
}
const images = process.env.M02_IMAGES_DIR ||
  path.join(root, 'artifacts/m02-current-20261226/monolith/evidence/m02-baseline-20261214/images')
const token = subject => JSON.parse(execFileSync('docker', [
  'exec', issuer, 'curl', '-fsS', 'http://localhost:18080/token' + (subject ? '?subject=' + subject : ''),
], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] })).access_token
const report = {
  recordedUtc: new Date().toISOString(),
  scope: 'Local production FE container, private Docker network, real AI and Mongo-backed API, test issuer, historical photos, private vision guard disabled',
  images: { frontend: process.env.M02_FE_IMAGE, ai: process.env.M02_AI_IMAGE, backend: process.env.M02_BACKEND_IMAGE,
    backendJarSha256: process.env.M02_BACKEND_JAR_SHA256 },
  detectorEndpoint: process.env.M02_DETECTOR_ENDPOINT,
  timingMethod: 'Application User Timing measures are recorded alongside independent browser event and viewport measurements. Active time subtracts confirmation wait from scan to visible. Automation scroll time included.',
  cases: [],
}
const browser = await chromium.launch({ executablePath: process.env.M02_CHROME ||
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', headless: true })

function usableSource(source) {
  try {
    return new URL(source.url).protocol === 'https:' && Boolean(source.title?.trim()) &&
      ['SUBSTITUTION_GUIDE', 'RECIPE_EXAMPLE'].includes(source.kind)
  } catch { return false }
}

// Only the explicit upstream method is evidence of the source.
function detectionOrigin(method) {
  return ['yolo', 'grain_evidence', 'local_vision_guard'].includes(method) ? method : 'unknown'
}

async function captureMarked(page, locator, filename) {
  await locator.scrollIntoViewIfNeeded()
  const box = await locator.boundingBox()
  if (!box) throw new Error('Screenshot target is not visible')
  const x = Math.max(1, Math.floor(box.x - 4)), y = Math.max(1, Math.floor(box.y - 4))
  const w = Math.min(1278 - x, Math.ceil(box.width + 8)), h = Math.min(898 - y, Math.ceil(box.height + 8))
  if (w <= 0 || h <= 0) throw new Error('Screenshot target is outside the viewport')
  const overlay = Buffer.from('<svg width="1280" height="900"><rect x="' + x + '" y="' + y +
    '" width="' + w + '" height="' + h + '" fill="none" stroke="#e11d48" stroke-width="4"/></svg>')
  const screenshot = await page.screenshot({ type: 'jpeg', quality: 90 })
  await sharp(screenshot).composite([{ input: overlay }]).jpeg({ quality: 90 }).toFile(path.join(here, filename))
}

async function runCase({ name, file, label, soy = false, correct = false }) {
  const image = path.join(images, file)
  const row = { name, imageSha256: createHash('sha256').update(await readFile(image)).digest('hex') }
  report.cases.push(row)
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  const userId = soy ? 'm02-e2e-soy' : 'm02-e2e-test'
  await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: base }])
  await context.addInitScript(({ accessToken, userId }) => {
    const user = { userId, username: userId, displayName: 'M02 Test' }
    localStorage.setItem('auth-storage', JSON.stringify({ state: {
      isAuthenticated: true, accessToken, user, isLoading: false, isHydrated: true,
    }, version: 0 }))
    localStorage.setItem('accessToken', accessToken)
    window.__m02Audit = {}
    const findReady = () => {
      if (window.__m02Audit.file === undefined || window.__m02Audit.ready !== undefined) return
      const button = [...document.querySelectorAll('button')].find(el =>
        /^Confirm .+ and show substitutes$/i.test(el.getAttribute('aria-label') || el.innerText))
      if (button && button.getBoundingClientRect().width > 0 && !button.disabled) {
        window.__m02Audit.ready = performance.now()
      }
    }
    new MutationObserver(findReady).observe(document, { childList: true, subtree: true, attributes: true,
      attributeFilter: ['aria-label', 'disabled', 'class'] })
    document.addEventListener('change', event => {
      if (event.target?.matches('[data-testid="ingredient-scanner-file-input"]')) {
        window.__m02Audit.file = performance.now()
      }
    }, true)
    document.addEventListener('click', event => {
      const button = event.target?.closest('button')
      if (button && (/^Confirm .+ and show substitutes$/i.test(button.getAttribute('aria-label') || button.innerText) ||
        /^Use corrected name$/i.test(button.innerText))) {
        findReady()
        window.__m02Audit.confirm = performance.now()
      }
    }, true)
  }, { accessToken: token(soy ? 'soy' : ''), userId })
  const page = await context.newPage()
  let graphRequests = 0
  page.on('request', request => {
    if (new URL(request.url()).pathname === '/api/photo-intelligence/photo-substitutions') graphRequests++
  })
  try {
    await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 60000 })
    const detection = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 90000 })
    await page.getByTestId('ingredient-scanner-file-input').setInputFiles(image)
    const detected = await detection
    const payload = await detected.json()
    row.detection = { http: detected.status(), model: payload.meta?.model,
      labels: (payload.data?.detections || []).map(d => ({ id: d.id, name: d.name,
        confidence: d.confidence, boundingBox: d.boundingBox, origin: detectionOrigin(d.method) })) }
    if (!detected.ok() || !row.detection.labels.length) throw new Error('No successful detection')
    if (!correct && !row.detection.labels.some(d => d.name.toLowerCase() === label)) {
      throw new Error('Expected target not detected')
    }
    if (!correct) {
      const target = row.detection.labels.find(d => d.name.toLowerCase() === label)
      const expected = label === 'chicken' ? ['yolo'] : ['yolo', 'grain_evidence']
      if (!expected.includes(target.origin)) throw new Error('Missing or unexpected detection method')
      if (target.origin === 'yolo') {
        const b = target.boundingBox
        if (!Number.isFinite(target.confidence) || target.confidence < 0.2 || !b ||
          ![b.x, b.y, b.width, b.height].every(Number.isFinite) || b.x < 0 || b.y < 0 ||
          b.width <= 0 || b.height <= 0 || b.x + b.width > 1.0001 || b.y + b.height > 1.0001) {
          throw new Error('Invalid raw YOLO box')
        }
        row.validYoloBox = true
      } else row.validYoloBox = false
      const methodLabel = target.origin === 'yolo' ?
        page.getByText('YOLO suggested: ' + target.name, { exact: true }) :
        page.getByText('Possible dry white rice. Check that it is uncooked rice, not seeds or pasta.', { exact: true })
      await methodLabel.waitFor({ state: 'visible' })
      row.methodVisible = true
      if (!soy) {
        const filename = 'yolo-integration-' + name + '-detection.jpg'
        await captureMarked(page, methodLabel, filename)
        row.screenshots = [filename]
      }
    }
    if (graphRequests !== 0) throw new Error('Graph called before confirmation')
    if (correct) {
      await page.getByRole('button', { name: 'Correct name' }).first().click()
      await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill(label)
    }
    const graph = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 30000 })
    if (correct) await page.getByRole('button', { name: 'Use corrected name' }).click()
    else {
      const confirmButton = page.getByRole('button', { name: /^Confirm .+ and show substitutes$/i }).first()
      const buttonLabel = await confirmButton.getAttribute('aria-label') || await confirmButton.innerText()
      const selectedName = buttonLabel.match(/^Confirm (.+) and show substitutes$/i)?.[1]?.trim()
      const matches = row.detection.labels.filter(d => d.name?.toLowerCase() === selectedName?.toLowerCase())
      if (!selectedName || matches.length !== 1) throw new Error('Confirmed detection cannot be uniquely traced')
      row.confirmedDetection = matches[0]
      await confirmButton.click()
    }
    const response = await graph
    const data = (await response.json()).data || {}
    row.graph = { http: response.status(), status: data.status,
      candidates: (data.candidates || []).map(c => ({ alternative: c.alternative,
        resolved: c.targetResolved, sourceCount: (c.contextSources || []).length,
        usableSourceCount: (c.contextSources || []).filter(usableSource).length })) }
    if (!response.ok() || graphRequests !== 1) throw new Error('Unexpected graph request')
    const result = page.getByTestId('scan-graph-results')
    await result.waitFor({ state: 'visible', timeout: 15000 })
    const cards = result.locator('ul > li > p:first-child')
    if (soy) {
      if (data.status !== 'constraint_evidence_incomplete' || await cards.count() !== 0) {
        throw new Error('Allergy was not withheld as expected')
      }
      row.withheld = true
    } else if (correct) {
      const eligible = row.graph.candidates.filter(c => c.resolved && c.usableSourceCount > 0)
      row.renderedCardCount = await cards.count()
      if (row.renderedCardCount !== (data.status === 'recommendations' ? eligible.length : 0)) {
        throw new Error('Unsupported correction displayed a card')
      }
      row.correctionHandled = true
    } else {
      if (data.status !== 'recommendations' || !row.graph.candidates.length ||
        row.graph.candidates.some(c => !c.resolved || !c.usableSourceCount || c.alternative.toLowerCase() === label)) {
        throw new Error('Missing resolved, sourced alternatives')
      }
      const card = cards.first()
      await card.waitFor({ state: 'visible', timeout: 15000 })
      await card.scrollIntoViewIfNeeded()
      await page.waitForFunction(() => {
        const el = document.querySelector('[data-testid="scan-graph-results"] ul > li > p:first-child')
        if (!el || document.visibilityState !== 'visible') return false
        const box = el.getBoundingClientRect()
        const hit = document.elementFromPoint((box.left + box.right) / 2, (box.top + box.bottom) / 2)
        return box.width > 0 && box.height > 0 && box.left >= 0 && box.right <= innerWidth &&
          box.top >= 0 && box.bottom <= innerHeight && (hit === el || el.contains(hit))
      })
      const times = await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() =>
        requestAnimationFrame(() => resolve({ ...window.__m02Audit, visible: performance.now() })))))
      if (![times.file, times.ready, times.confirm, times.visible].every(Number.isFinite) ||
        times.ready < times.file || times.confirm < times.ready || times.visible < times.confirm) {
        throw new Error('Timing markers missing or out of order')
      }
      row.timingMs = { total: Math.round(times.visible - times.file),
        detectionToReady: Math.round(times.ready - times.file),
        confirmationWait: Math.round(times.confirm - times.ready),
        active: Math.round((times.visible - times.file) - (times.confirm - times.ready)),
        afterConfirm: Math.round(times.visible - times.confirm) }
      await page.waitForFunction(() => performance.getEntriesByName('m02.scan_to_visible', 'measure').length === 1,
        null, { timeout: 15000 })
      const measures = await page.evaluate(() => Object.fromEntries(performance.getEntriesByType('measure')
        .filter(e => e.name.startsWith('m02.')).map(e => [e.name, e.duration])))
      if (!['m02.scan_to_visible', 'm02.scan_to_detection', 'm02.confirmation_wait', 'm02.confirm_to_visible']
        .every(key => Number.isFinite(measures[key])) ||
        Math.abs(measures['m02.scan_to_visible'] - measures['m02.scan_to_detection'] -
          measures['m02.confirmation_wait'] - measures['m02.confirm_to_visible']) > 0.1) {
        throw new Error('Application timing measures are incomplete or inconsistent')
      }
      row.appTimingMs = Object.fromEntries(Object.entries(measures).map(([key, value]) => [key, Math.round(value)]))
      row.appTimingMs.active = Math.round(measures['m02.scan_to_visible'] - measures['m02.confirmation_wait'])
      row.firstVisibleCandidate = await card.innerText()
      const filename = 'yolo-integration-' + name + '-suggestion.jpg'
      await captureMarked(page, card, filename)
      row.screenshots.push(filename)
    }
    await page.getByRole('checkbox', { name: new RegExp('^Use ' + label + ' in recipe search$', 'i') }).uncheck()
    await result.waitFor({ state: 'hidden', timeout: 10000 })
    row.unconfirmCleared = true
    row.passed = true
  } catch (error) {
    row.passed = false
    row.error = String(error).slice(0, 450)
  } finally {
    await context.close()
  }
}

try {
  for (let i = 1; i <= 1; i++) {
    const cases = [
      { name: 'chicken-' + i, file: 'chicken_raw_broiler.jpg', label: 'chicken' },
      { name: 'rice-' + i, file: 'rice_uncooked.jpg', label: 'rice' },
      { name: 'soy-allergy-' + i, file: 'chicken_raw_broiler.jpg', label: 'chicken', soy: true },
      { name: 'corrected-butter-' + i, file: 'oos_butter.jpg', label: 'butter', correct: true },
    ]
    if (i % 2 === 0) cases.reverse()
    for (const item of cases) await runCase(item)
  }
} finally {
  await browser.close()
  await writeFile(path.join(here, 'container-browser-yolo-integration.json'), JSON.stringify(report, null, 2) + '\n')
}
console.log(JSON.stringify(report.cases.map(({ name, passed, error }) => ({ name, passed, error }))))
if (report.cases.some(row => !row.passed)) process.exitCode = 1
