// Local-only diagnostic. Real Next proxies and YOLO, Mongo-backed controller,
// synthetic identity and a reconstructed legacy graph in an isolated container.
const fs = require('node:fs')
const path = require('node:path')
const { performance } = require('node:perf_hooks')
const { loadCases, classifyCandidate, graphDisposition } = require('./member_m02_cohort_browser.cjs')

const base = 'http://127.0.0.1:3201'
const token = process.env.M02_BRIDGE_TOKEN
if (!token || token.length < 32 || !process.env.M02_PLAYWRIGHT_MODULE || !process.env.M02_BRIDGE_OUTPUT) {
  throw new Error('Explicit local bridge configuration required')
}
const { chromium } = require(process.env.M02_PLAYWRIGHT_MODULE)
const allergenScenario = process.env.M02_BRIDGE_ALLERGEN_SCENARIO || 'None'
if (!['None', 'Peanuts', 'ProfileUnavailable'].includes(allergenScenario)) throw new Error('invalid_allergen_scenario')
const user = {
  userId: 'member-fixture', username: 'member-fixture', email: 'member@example.test',
  displayName: 'Member Fixture', firstName: 'Member', lastName: 'Fixture', avatarUrl: '',
  statistics: { currentLevel: 1, currentXP: 0, currentXPGoal: 1000, streakCount: 0, recipeCount: 0, postCount: 0 },
  allergenFlags: allergenScenario === 'Peanuts' ? ['Peanuts'] : [],
}
const withheldText = {
  source_not_in_graph: /That ingredient is not in the current knowledge graph/,
  no_graph_edges: /The graph has no substitution link/,
  ambiguous_source: /I found more than one graph match/,
  constraint_evidence_incomplete: /withheld because the graph cannot verify/,
  allergen_profile_unavailable: /We could not verify your saved allergy profile/,
  no_candidates_after_filter: /The graph has no candidate that passes/,
  ingredient_not_in_dish: /Which ingredient from this dish/,
}

const demoCases = new Set(['CHICKEN-01', 'GARLIC-01', 'LEMON-01', 'LEMON-02', 'TOMATO-01', 'CONTROL-10'])

async function captureFocus(page, locator, file, caption) {
  await locator.evaluate(el => {
    el.scrollIntoView({ block: 'center', behavior: 'instant' })
    el.style.outline = '4px solid #dc2626'
    el.style.outlineOffset = '3px'
  })
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
  const label = await page.evaluateHandle(text => {
    const el = document.createElement('div')
    el.textContent = text
    el.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#991b1b;color:white;padding:8px 14px;font:600 14px sans-serif'
    document.body.appendChild(el)
    return el
  }, caption)
  await page.screenshot({ path: file, fullPage: false })
  await label.evaluate(el => el.remove())
  await label.dispose()
  await locator.evaluate(el => { el.style.outline = ''; el.style.outlineOffset = '' })
}

async function run(page, item, screenshotDir) {
  const result = { caseId: item.case_id, imageSha256: item.sha256, outcome: 'error' }
  let stage = 'scan'
  try {
    await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check()
    const start = performance.now()
    const [detection] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 40000 }),
      page.getByTestId('ingredient-scanner-file-input').setInputFiles(item.imagePath),
    ])
    result.detectionHttpStatus = detection.status()
    const detected = await detection.json()
    if (!detection.ok() || detected.meta?.source !== 'real') throw new Error('real_detector_required')
    result.detectorModel = detected.meta.model
    if (item.control_group) {
      result.controlGroup = item.control_group
      result.rawDetections = (detected.data?.detections || []).map(d => ({
        name: d.name, confidence: d.confidence, boundingBox: d.boundingBox,
      }))
      result.detectorDevice = detected.meta.device
      result.detectorSpeed = detected.meta.speed
    }
    const candidate = page.getByRole('checkbox', { name: /^Use .+ in recipe search$/ }).first()
    const uncertain = page.getByText(/We could not pick one ingredient with enough confidence/)
    await candidate.or(uncertain).first().waitFor({ state: 'visible', timeout: 30000 })
    result.detectionVisibleMs = Math.round(performance.now() - start)
    if (await uncertain.isVisible()) {
      result.outcome = 'no_candidate'
    } else {
      const label = (await candidate.getAttribute('aria-label'))?.match(/^Use (.+) in recipe search$/)?.[1]
      if (!label) throw new Error('missing_label')
      result.detectedLabel = label
      const present = (item.expected_present_supported_classes || '').split(';').filter(Boolean)
      const uncertainLabels = (item.uncertain_supported_classes || '').split(';').filter(Boolean)
      const decision = item.control_group && !present.includes(label.toLowerCase())
        ? (uncertainLabels.includes(label.toLowerCase()) ? 'uncertain_review' : 'unexpected_for_review')
        : classifyCandidate(label, present)
      if (decision !== 'confirm') {
        result.outcome = decision
      } else {
        stage = 'confirmation'
        if (screenshotDir && process.env.M02_BRIDGE_DEMO_STEPS === 'true' && demoCases.has(item.case_id)) {
          await captureFocus(page, candidate.locator('xpath=ancestor::div[2]'),
            path.join(screenshotDir, item.case_id + '-confirmation.png'),
            'Local test · YOLO detection · confirm before graph lookup')
        }
        const confirmStart = performance.now()
        await candidate.check()
        const graph = page.getByRole('button', { name: `Find graph options for ${label}`, exact: true })
        await graph.waitFor({ state: 'visible' })
        result.confirmationAutomationMs = Math.round(performance.now() - confirmStart)
        stage = 'graph'
        const [response] = await Promise.all([
          page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 40000 }),
          graph.click(),
        ])
        result.graphHttpStatus = response.status()
        if (!response.ok()) throw new Error('graph_http_error')
        const payload = await response.json()
        if (!payload.success || !payload.data) throw new Error('invalid_graph')
        const data = payload.data
        result.graphDisposition = graphDisposition(data, label)
        result.graphStatus = data.status
        if (allergenScenario !== 'None') result.syntheticAllergenConstraints = data.allergenConstraints
        if (data.status === 'recommendations') {
          const panel = page.getByTestId('scan-graph-results')
          const names = data.candidates.map(c => c.alternative)
          if (!names.length) throw new Error('empty_recommendations')
          await panel.getByText(names[0], { exact: true }).first().waitFor({ state: 'visible' })
          result.firstSuggestionVisibleMs = Math.round(performance.now() - start)
          result.visibleCandidates = names
          result.outcome = 'suggestion_visible'
          result.sourceLinks = []
          for (const c of data.candidates) {
            for (const source of c.contextSources || []) {
              await panel.getByRole('link', { name: source.title }).waitFor({ state: 'visible' })
              result.sourceLinks.push(source.url)
            }
          }
          if (screenshotDir && result.sourceLinks.length && process.env.M02_BRIDGE_DEMO_STEPS === 'true') {
            if (demoCases.has(item.case_id)) {
              const card = panel.getByText(names[0], { exact: true }).first().locator('xpath=ancestor::li[1]')
              await captureFocus(page, card, path.join(screenshotDir, item.case_id + '-result.png'),
                'Local test · real YOLO · reconstructed graph · synthetic identity')
            }
          } else if (screenshotDir && result.sourceLinks.length) {
            await panel.evaluate(el => el.scrollIntoView({ block: 'center' }))
            await page.addStyleTag({ content: '[data-testid="scan-graph-results"] { outline: 4px solid #dc2626; outline-offset: 3px; }' })
            await page.evaluate(() => {
              const label = document.createElement('div')
              label.textContent = 'Local test · real YOLO · reconstructed graph · synthetic identity'
              label.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#991b1b;color:white;padding:8px 14px;font:600 14px sans-serif'
              document.body.appendChild(label)
            })
            await page.screenshot({ path: path.join(screenshotDir, item.case_id + '.png'),
              fullPage: process.env.M02_BRIDGE_FULL_PAGE === 'true' })
          }
        } else {
          const message = withheldText[data.status]
          if (!message) throw new Error('unknown_graph_status')
          await graph.locator('..').getByText(message).waitFor({ state: 'visible' })
          result.outcome = data.status
          if (screenshotDir && process.env.M02_BRIDGE_DEMO_STEPS === 'true' &&
              allergenScenario !== 'None' && item.case_id === 'LEMON-01') {
            await captureFocus(page, page.getByTestId('scan-graph-results'),
              path.join(screenshotDir, item.case_id + '-withheld.png'),
              'Local test · synthetic allergy profile · suggestions withheld')
          }
        }
      }
    }
    result.terminalVisibleMs = Math.round(performance.now() - start)
  } catch (error) {
    result.outcome = error.name === 'TimeoutError' ? 'timeout' : 'error'
    result.failedStage = stage
    result.errorType = error.name
  }
  return result
}

async function main() {
  const mixed = process.env.M02_BRIDGE_MIXED_CONTROLS === 'true'
  if (mixed && allergenScenario !== 'None') throw new Error('conflicting_diagnostic_modes')
  const cases = mixed ? require('./member_m02_mixed_controls_loader.cjs').loadMixedControls(path.join(__dirname, '..')) : [
    ...loadCases(path.join(__dirname, '..', 'evidence', 'm02-baseline-20261214', 'frozen-manifest.csv')),
    ...loadCases(path.join(__dirname, '..', 'evidence', 'm02-supplement-20261215', 'frozen-manifest.csv')),
  ]
  if (allergenScenario !== 'None') {
    const selected = new Set(['LEMON-01', 'LEMON-02', 'LEMON-03', 'CHICKEN-01', 'CHICKEN-03', 'GARLIC-01', 'GARLIC-02', 'TOMATO-01'])
    for (let i = cases.length - 1; i >= 0; i--) if (!selected.has(cases[i].case_id)) cases.splice(i, 1)
    if (cases.length !== selected.size) throw new Error('invalid_allergen_cohort')
  }
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  const receipt = { startedAtUtc: new Date().toISOString(), browserVersion: browser.version(),
    syntheticAllergenScenario: allergenScenario,
    screenshotMode: process.env.M02_BRIDGE_FULL_PAGE === 'true' ? 'full_page' : 'viewport',
    demoSteps: process.env.M02_BRIDGE_DEMO_STEPS === 'true',
    scope: allergenScenario !== 'None'
      ? '8 previously successful frozen photos; real YOLO and Next, reconstructed graph, synthetic profile scenario, automated confirmation'
      : mixed
      ? '9 exploratory controls, one exact duplicate excluded; provisional visual labels, real YOLO and Next proxies, reconstructed graph and automated confirmation'
      : '26 frozen images, one pass; real YOLO and Next proxies, Mongo-backed MockMvc controller, reconstructed graph, synthetic identity and automated confirmation', cases: [] }
  if (mixed) receipt.manifestSha256 = require('./member_m02_mixed_controls_loader.cjs').HASH
  try {
    const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1600, height: 1050 }, serviceWorkers: 'block' })
    await context.addInitScript(({ user, token }) => {
      localStorage.setItem('auth-storage', JSON.stringify({ state: { isAuthenticated: true, accessToken: token, user, isLoading: false, isHydrated: true }, version: 0 }))
      localStorage.setItem('accessToken', token)
    }, { user, token })
    await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: base }, { name: 'refresh_token', value: 'fixture', url: base, httpOnly: true, sameSite: 'Strict' }])
    const page = await context.newPage()
    page.setDefaultTimeout(20000)
    await page.routeWebSocket('**/*', socket => socket.close())
    await page.route('**/*', async route => {
      const url = new URL(route.request().url())
      if (url.origin !== base) return route.abort('blockedbyclient')
      if (url.pathname === '/api/v1/auth/me') return route.fulfill({ json: { success: true, statusCode: 200, data: user } })
      if (url.pathname === '/api/v1/cooking-sessions/current') return route.fulfill({ json: { success: true, statusCode: 200, data: null } })
      if (url.pathname === '/api/ingredient-detection' || url.pathname === '/api/photo-intelligence/photo-substitutions') return route.continue()
      if (url.pathname.startsWith('/api/')) return route.fulfill({ status: 503, json: { success: false } })
      return route.continue()
    })
    for (const item of cases) receipt.cases.push(await run(page, item, process.env.M02_BRIDGE_SCREENSHOTS))
  } finally { await browser.close() }
  receipt.finishedAtUtc = new Date().toISOString()
  receipt.outcomeCounts = receipt.cases.reduce((counts, item) => {
    counts[item.outcome] = (counts[item.outcome] || 0) + 1
    return counts
  }, {})
  fs.writeFileSync(process.env.M02_BRIDGE_OUTPUT, JSON.stringify(receipt, null, 2) + '\n')
  console.log(JSON.stringify(receipt.outcomeCounts))
}
main().catch(error => { console.error(error.name); process.exitCode = 1 })
