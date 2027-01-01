// Real saved-profile allergy check for the user-provided test account only.
// The profile must start with two empty allergy lists. Never log profile values or tokens.
import { createRequire } from 'node:module'
import { writeFile } from 'node:fs/promises'
import path from 'node:path'

const here = path.dirname(import.meta.filename)
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(process.cwd(), 'package.json'))
const { chromium, request } = require('@playwright/test')
const site = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const image = path.resolve(here, '../../m02-baseline-20261214/images/chicken_raw_slices.jpg')
const output = process.env.M02_AUDIT_OUTPUT || path.join(here, 'deployed-saved-allergy-20261226.json')
const report = { recordedUtc: new Date().toISOString(), scope: 'Authenticated UI and server-saved test allergy, with restoration.' }
let api, browser, headers, attempted = false
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const check = (condition, code) => { if (!condition) throw new Error(code) }
const empty = value => Array.isArray(value) && value.length === 0
const onlySoy = value => Array.isArray(value) && value.length === 1 && value[0] === 'soybeans'

async function profileLists() {
  const [profile, settings] = await Promise.all([
    api.get('/api/v1/auth/me', { headers }), api.get('/api/v1/auth/settings/cooking', { headers }),
  ])
  check(profile.ok() && settings.ok(), 'profile_read_failed')
  return [(await profile.json()).data?.allergenFlags, (await settings.json()).data?.allergies]
}

async function restore() {
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      const lists = await profileLists()
      if (lists.every(empty)) return true
      // Do not overwrite a concurrent profile change.
      if (!lists.every(onlySoy)) return false
      const response = await api.put('/api/v1/auth/update', { headers, data: { allergenFlags: [] } })
      if (response.ok() && (await profileLists()).every(empty)) return true
    } catch { /* retry transient failures */ }
    await sleep(1500)
  }
  return false
}

try {
  check(process.env.M02_TEST_USER === 'testuser' && !!process.env.M02_TEST_PASSWORD, 'test_account_required')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  const token = (await login.json()).data?.accessToken
  check(login.ok() && !!token, 'login_failed')
  headers = { Authorization: `Bearer ${token}` }
  const initial = await profileLists()
  check(initial.every(empty), 'profile_not_empty_no_change')
  report.initialListsEmpty = true
  attempted = true
  const update = await api.put('/api/v1/auth/update', { headers, data: { allergenFlags: ['soybeans'] } })
  check(update.ok(), 'profile_update_failed')
  const saved = await profileLists()
  check(saved.every(onlySoy), 'profile_update_not_verified')
  report.testProfileSaved = true
  const me = await api.get('/api/v1/auth/me', { headers })
  const profile = (await me.json()).data
  check(!!profile?.userId, 'profile_identity_missing')
  browser = await chromium.launch({ executablePath: process.env.M02_CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: site }])
  await context.addInitScript(({ accessToken, user }) => {
    localStorage.setItem('chefkix-kitchen-audio-preferences', JSON.stringify({ guidanceChoiceMade: true, preferences: {
      spokenGuidanceEnabled: false, timerVoiceEnabled: true, timerChimesEnabled: true, soundEffectsEnabled: true,
    } }))
    localStorage.setItem('auth-storage', JSON.stringify({ state: { isAuthenticated: true, accessToken, isLoading: false, isHydrated: true, user }, version: 0 }))
    localStorage.setItem('accessToken', accessToken)
  }, { accessToken: token, user: { userId: profile.userId, username: 'm02-test', displayName: 'M02 Test', allergenFlags: saved[0] } })
  const page = await context.newPage()
  let graphRequests = 0, requestHasSoy = false
  page.on('request', req => {
    if (new URL(req.url()).pathname === '/api/photo-intelligence/photo-substitutions') {
      graphRequests++
      requestHasSoy ||= (req.postDataJSON()?.allergenConstraints || []).includes('soybeans')
    }
  })
  await page.goto(`${site}/scan`, { waitUntil: 'domcontentloaded', timeout: 90000 })
  await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
  const detectionPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 60000 })
  await page.getByTestId('ingredient-scanner-file-input').setInputFiles(image)
  const detection = await detectionPromise
  const labels = ((await detection.json()).data?.detections || []).map(d => d.name)
  check(detection.ok() && labels.includes('chicken'), 'target_not_suggested')
  report.requestsBeforeConfirmation = graphRequests
  const graphPromise = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 30000 })
  graphPromise.catch(() => {})
  await page.getByRole('button', { name: /^Confirm chicken and show substitutes$/i }).click()
  const graph = await graphPromise
  const result = (await graph.json()).data || {}
  const panel = page.getByTestId('scan-graph-results')
  await panel.waitFor({ state: 'visible', timeout: 15000 })
  report.graph = { http: graph.status(), status: result.status, savedSoyApplied: (result.allergenConstraints || []).includes('soybeans'),
    requestExplicitlyIncludedSoy: requestHasSoy, candidates: (result.candidates || []).length,
    visibleCards: await panel.locator('ul > li > p:first-child').count(), statusVisible: await panel.getByRole('status').count() > 0 }
  const selected = page.getByRole('checkbox', { name: /^Use chicken in recipe search$/i })
  await selected.uncheck()
  await panel.waitFor({ state: 'hidden', timeout: 10000 })
  report.unconfirmCleared = true
  await context.close()
  check(report.requestsBeforeConfirmation === 0 && graph.ok() && report.graph.savedSoyApplied &&
    report.graph.candidates === 0 && report.graph.visibleCards === 0 && report.graph.statusVisible &&
    ['constraint_evidence_incomplete', 'no_candidates_after_filter'].includes(result.status), 'allergy_behavior_not_verified')
  report.behaviorVerified = true
} catch (error) {
  report.error = error instanceof Error && /^[a-z_]+$/.test(error.message) ? error.message : 'audit_failed'
  process.exitCode = 1
} finally {
  if (attempted) {
    report.profileRestored = await restore()
    if (!report.profileRestored) { report.cleanupRequired = true; process.exitCode = 1 }
  }
  await browser?.close()
  await api?.dispose()
  await writeFile(output, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' })
}
console.log(JSON.stringify(report))
