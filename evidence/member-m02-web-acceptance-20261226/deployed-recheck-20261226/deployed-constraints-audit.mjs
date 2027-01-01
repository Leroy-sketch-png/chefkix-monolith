// Check the deployed correction UI and explicit graph constraints without changing a profile.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const here = path.dirname(import.meta.filename)
const root = path.resolve(here, '../../..')
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(root, 'package.json'))
const { chromium, request } = require('@playwright/test')
const site = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const synthetic = process.argv.includes('--synthetic-correction')
const image = path.join(root, 'evidence/m02-baseline-20261214/images',
  synthetic ? 'chicken_raw_slices.jpg' : 'oos_butter.jpg')
const report = { recordedUtc: new Date().toISOString(), site,
  scope: synthetic ? 'Synthetic UI control: intentionally correct a chicken image to butter. Not recognition evidence.'
    : 'Historical butter image, manual fallback or correction and explicit API constraints. No saved profile changes.', graphChecks: [] }
let browser, api
try {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('Test credentials unavailable')
  report.imageSha256 = createHash('sha256').update(await readFile(image)).digest('hex')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  report.loginHttp = login.status()
  const token = (await login.json()).data?.accessToken
  if (!login.ok() || !token) throw new Error('Test login failed')
  const me = await api.get('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } })
  const profile = (await me.json()).data || {}
  const user = { userId: profile.userId || profile.user?.userId || 'm02-test', username: 'm02-test', displayName: 'M02 Test' }
  browser = await chromium.launch({ executablePath: process.env.M02_CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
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
  const graphRequests = []
  page.on('request', req => {
    if (new URL(req.url()).pathname === '/api/photo-intelligence/photo-substitutions') graphRequests.push(req.postDataJSON())
  })
  await page.goto(`${site}/scan`, { waitUntil: 'domcontentloaded' })
  await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 60000 })
  const detecting = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 60000 })
  await page.getByTestId('ingredient-scanner-file-input').setInputFiles(image)
  const detected = await detecting
  const body = await detected.json()
  report.detection = { http: detected.status(), labels: (body.data?.detections || []).map(({ name, confidence }) => ({ name, confidence })) }
  if (!detected.ok()) throw new Error('Detection failed')
  const correct = page.getByRole('button', { name: 'Correct name' }).first()
  const hasCorrection = await correct.count() > 0
  if (hasCorrection) {
    report.entryMode = 'corrected_detection'
    await correct.click()
    await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill('butter')
  } else {
    report.entryMode = 'manual_after_empty_detection'
    await page.getByRole('textbox', { name: 'Or add ingredients manually' }).fill('butter')
    await page.getByRole('button', { name: 'Add ingredient', exact: true }).click()
  }
  report.requestsBeforeConfirmation = graphRequests.length
  const graphing = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 30000 })
  graphing.catch(() => {})
  await page.getByRole('button', { name: hasCorrection ? 'Use corrected name' : 'Find graph options for butter' }).click()
  if (hasCorrection) {
    await page.waitForTimeout(700)
    if (!graphRequests.length) {
      const show = page.getByRole('button', { name: /^(Find graph options for butter|Confirm butter and show substitutes)$/i }).first()
      if (await show.count()) {
        report.additionalShowAction = true
        await show.click()
      } else {
        report.availableRelevantButtons = await page.getByRole('button', { name: /butter|substitut|graph|correct/i }).allTextContents()
        await page.screenshot({ path: path.join(here, 'final-web-correction-diagnostic.jpg'), type: 'jpeg', quality: 90 })
        throw new Error('No graph request or visible corrected-ingredient action after correction')
      }
    }
  }
  const graph = await graphing
  const data = (await graph.json()).data || {}
  report.graph = { http: graph.status(), status: data.status, requests: graphRequests,
    candidates: (data.candidates || []).map(c => ({ name: c.alternative, targetResolved: c.targetResolved, sourceCount: (c.contextSources || []).length })) }
  const result = page.getByTestId('scan-graph-results')
  await result.waitFor({ state: 'visible', timeout: 15000 })
  report.ui = { displayedCards: await result.locator('ul > li > p:first-child').count(), text: (await result.innerText()).slice(0, 800) }
  await page.screenshot({ path: path.join(here, synthetic ? 'final-web-synthetic-correction.jpg' : 'final-web-butter-manual.jpg'), type: 'jpeg', quality: 90 })
  const selected = hasCorrection
    ? page.getByRole('checkbox', { name: /^Use butter in recipe search$/i })
    : page.getByRole('button', { name: /^Remove butter$/i })
  if (await selected.count()) {
    if (hasCorrection) await selected.uncheck()
    else await selected.click()
    await result.waitFor({ state: 'hidden', timeout: 10000 })
    report.unconfirmClearedGraph = true
  }
  await context.close()
  for (const [target, allergens] of [['chicken', []], ['chicken', ['soy']], ['rice', ['soy']]]) {
    const response = await api.post('/api/photo-intelligence/photo-substitutions', {
      headers: { Authorization: `Bearer ${token}` }, data: { ingredientToReplace: target, dishName: '',
        dishIngredients: [target], allergenConstraints: allergens, dietaryConstraints: [] },
    })
    const data = (await response.json().catch(() => ({}))).data || {}
    report.graphChecks.push({ target, allergens, http: response.status(), status: data.status,
      withheldCount: data.withheldCount, blockedCount: data.blockedCount, candidates: (data.candidates || []).map(c => c.alternative) })
  }
} catch (error) {
  report.error = String(error).slice(0, 350)
  process.exitCode = 1
} finally {
  await browser?.close()
  await api?.dispose()
  await writeFile(path.join(here, synthetic ? 'deployed-synthetic-correction-20261226.json' : 'deployed-constraints-audit-20261226.json'), JSON.stringify(report, null, 2) + '\n')
}
console.log(JSON.stringify({ correction: report.ui?.displayedCards, graph: report.graph?.status,
  checks: report.graphChecks, error: report.error }, null, 2))
