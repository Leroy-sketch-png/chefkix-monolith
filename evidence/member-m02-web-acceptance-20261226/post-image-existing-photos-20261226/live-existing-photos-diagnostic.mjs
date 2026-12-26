// Diagnostic only. Existing licensed thumbnails do not establish a fresh, independent cohort.
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { pathToFileURL } from 'node:url'
import path from 'node:path'

const require = createRequire(import.meta.url)
const { chromium, request } = require('@playwright/test')
const [manifestFile, outputFile, evidenceModule] = process.argv.slice(2)
const base = process.env.M02_LIVE_URL
const username = process.env.M02_TEST_USER
const password = process.env.M02_TEST_PASSWORD
if (!manifestFile || !outputFile || !evidenceModule || !base || !username || !password) {
  throw new Error('Manifest, output, evidence module and authorized test environment are required.')
}
const origin = new URL(base)
if (origin.protocol !== 'https:') throw new Error('An HTTPS deployment is required.')
const { identity, matchingBox, usableSource } = await import(pathToFileURL(path.resolve(evidenceModule)).href)
const items = JSON.parse(await readFile(manifestFile, 'utf8'))
const report = {
  recordedUtc: new Date().toISOString(), origin: origin.origin,
  scope: 'Existing photos with supplied provenance. Exploratory live UI diagnostic, not fresh or independently adjudicated.',
  cases: [],
}
const write = () => writeFile(outputFile, JSON.stringify(report, null, 2) + '\n')
const url = route => new URL(route, origin).href
const endpoint = (r, route) => new URL(r.url()).pathname === route && r.request().method() === 'POST'
const escaped = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
let api, browser
try {
  api = await request.newContext()
  const login = await api.post(url('/api/v1/auth/login'), {
    data: { emailOrUsername: username, password }, timeout: 60000,
  })
  if (!login.ok()) throw new Error('Login failed')
  const token = (await login.json()).data?.accessToken
  if (!token) throw new Error('Missing access token')
  const me = await api.get(url('/api/v1/auth/me'), { headers: { Authorization: `Bearer ${token}` } })
  if (!me.ok()) throw new Error('Profile read failed')
  const profile = (await me.json()).data
  const user = profile?.user ?? profile
  if (!user?.userId) throw new Error('Missing test user')
  const storageState = await api.storageState()
  browser = await chromium.launch({
    ...(process.env.M02_BROWSER_EXECUTABLE ? { executablePath: process.env.M02_BROWSER_EXECUTABLE } : {}),
  })
  for (const item of items) {
    const row = {
      id: item.id, label: item.target, sha256: item.sha256,
      attribution: item.attribution, license: item.license, sourcePage: item.page,
      modification: item.modification,
    }
    report.cases.push(row)
    let context
    let stage = 'file-validation'
    try {
      const file = path.resolve(path.dirname(manifestFile), item.file)
      const hash = createHash('sha256').update(await readFile(file)).digest('hex')
      if (hash !== item.sha256) throw new Error('Hash mismatch')
      context = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: 'block', storageState })
      await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: origin.origin }])
      await context.addInitScript(({ token, user }) => {
        localStorage.setItem('auth-storage', JSON.stringify({ state: {
          isAuthenticated: true, accessToken: token, user, isLoading: false, isHydrated: true,
        }, version: 0 }))
        localStorage.setItem('accessToken', token)
      }, { token, user })
      const page = await context.newPage()
      let graphRequests = 0
      page.on('request', r => {
        if (new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions') graphRequests++
      })
      stage = 'scan-page'
      await page.goto(url('/scan'), { waitUntil: 'domcontentloaded', timeout: 90000 })
      await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
      const detectionPromise = page.waitForResponse(r => endpoint(r, '/api/ingredient-detection'), { timeout: 90000 })
      detectionPromise.catch(() => {})
      await page.evaluate(() => { window.__m02Diagnostic = { start: performance.now() } })
      stage = 'detection'
      await page.getByTestId('ingredient-scanner-file-input').setInputFiles(file)
      const detection = await detectionPromise
      const data = await detection.json()
      row.detectionHttp = detection.status()
      row.provider = data.meta?.source ?? null
      const detections = data.data?.detections ?? []
      row.detectedNames = detections.map(d => d.name)
      const matching = detections.filter(d => identity(d.name) === identity(item.target))
      row.matchingLabel = matching.length > 0
      row.matchingYoloBox = matching.some(matchingBox)
      row.graphRequestsBeforeConfirmation = graphRequests
      if (row.provider !== 'real' || !detection.ok() || data.success !== true || !row.matchingLabel) continue
      const confirm = page.getByRole('button', { name: new RegExp(`^Confirm ${escaped(item.target)} and show substitutes$`, 'i') })
      stage = 'confirmation'
      await confirm.waitFor({ state: 'visible', timeout: 15000 })
      await confirm.evaluate(element => {
        window.__m02Diagnostic.ready = performance.now()
        element.addEventListener('click', () => {
          const t = window.__m02Diagnostic
          t.clicked = performance.now()
          const inView = element => {
            if (!element || document.visibilityState !== 'visible') return false
            const r = element.getBoundingClientRect()
            if (r.width <= 0 || r.height <= 0 || r.top < 0 || r.left < 0 || r.bottom > innerHeight || r.right > innerWidth) return false
            const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)
            return hit === element || element.contains(hit)
          }
          const tick = () => {
            const card = document.querySelector('[data-testid="scan-graph-results"] ul > li')
            const title = card?.querySelector('p:first-child')
            const source = card?.querySelector('a')
            if (!t.visible && inView(title)) t.visible = performance.now()
            if (!t.sourceVisible && inView(title) && inView(source)) t.sourceVisible = performance.now()
            if (!t.sourceVisible && performance.now() - t.clicked < 10000) requestAnimationFrame(tick)
          }
          requestAnimationFrame(tick)
        }, { once: true, capture: true })
      })
      row.graphRequestsBeforeConfirmation = graphRequests
      const graphPromise = page.waitForResponse(r => endpoint(r, '/api/photo-intelligence/photo-substitutions'), { timeout: 60000 })
      graphPromise.catch(() => {})
      await confirm.click()
      stage = 'graph'
      const graph = await graphPromise
      const result = (await graph.json()).data ?? {}
      row.graphHttp = graph.status()
      row.graphStatus = result.status ?? null
      row.candidates = (result.candidates ?? []).map(c => ({
        alternative: c.alternative, resolved: c.targetResolved === true,
        sourceCount: (c.contextSources ?? []).filter(usableSource).length,
      }))
      const root = page.getByTestId('scan-graph-results')
      await root.waitFor({ state: 'visible', timeout: 20000 })
      await page.waitForFunction(() => Boolean(document.querySelector('[data-testid="scan-graph-results"] > div')), null, { timeout: 20000 })
      const card = root.locator('ul > li').first()
      row.cardCount = await root.locator('ul > li').count()
      if (row.cardCount) {
        row.firstCandidate = (await card.locator(':scope > p:first-child').innerText()).trim()
        const candidate = (result.candidates ?? []).find(c => identity(c.alternative) === identity(row.firstCandidate))
        const source = candidate?.contextSources?.find(usableSource)
        row.resolvedSourceInResponse = candidate?.targetResolved === true && Boolean(source)
        if (source) {
          const link = card.getByRole('link', { name: source.title, exact: true })
          row.matchingSourceRendered = await link.count() > 0 && await link.isVisible() && await link.getAttribute('href') === source.url
        }
        await page.waitForTimeout(1000)
      }
      const t = await page.evaluate(() => window.__m02Diagnostic)
      if (Number.isFinite(t.clicked) && Number.isFinite(t.ready)) {
        const rounded = x => Math.round(x)
        row.timingMs = {
          scanToReady: rounded(t.ready - t.start), confirmationWait: rounded(t.clicked - t.ready),
          confirmToVisibleTitle: Number.isFinite(t.visible) ? rounded(t.visible - t.clicked) : null,
          machineToVisibleTitle: Number.isFinite(t.visible) ? rounded(t.ready - t.start + t.visible - t.clicked) : null,
          machineToVisibleTitleAndSource: Number.isFinite(t.sourceVisible) ? rounded(t.ready - t.start + t.sourceVisible - t.clicked) : null,
        }
      }
      stage = 'unconfirm'
      const selected = page.getByRole('checkbox', { name: new RegExp(`^Use ${escaped(item.target)} in recipe search$`, 'i') })
      await selected.uncheck({ timeout: 10000 })
      await root.waitFor({ state: 'hidden', timeout: 10000 })
      row.unconfirmClearedGraph = true
    } catch (error) {
      row.errorStage = stage
      row.errorType = error?.name ?? 'Error'
    } finally {
      await context?.close()
      await write()
    }
  }
} finally {
  await browser?.close()
  await api?.dispose()
  await write()
}
console.log(JSON.stringify(report.cases.map(c => ({
  id: c.id, match: c.matchingLabel, box: c.matchingYoloBox, cards: c.cardCount, error: c.errorStage,
}))))
