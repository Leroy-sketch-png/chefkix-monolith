// Real YOLO → Next proxy → packaged Spring API. Only UI identity hydration is stubbed.
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const { spawn } = require('node:child_process')
const { performance } = require('node:perf_hooks')
const { loadCases, classifyCandidate } = require('./member_m02_cohort_browser.cjs')
const { installViewportProbe, readViewportTiming, awaitViewportCandidate } = require('./member_m02_viewport_probe.cjs')
const supportedClasses = new Set(require('./m02_supported_classes.json'))
const hash = b => crypto.createHash('sha256').update(b).digest('hex')
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
async function capture(page, target, file, caption) {
  await target.evaluate(el => {
    el.scrollIntoView({ block: 'center', behavior: 'instant' })
    el.style.outline = '4px solid #dc2626'
    el.style.outlineOffset = '3px'
  })
  const label = await page.evaluateHandle(text => {
    const el = document.createElement('div')
    el.textContent = text
    el.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#991b1b;color:white;padding:8px 14px;font:600 14px sans-serif'
    document.body.appendChild(el)
    return el
  }, caption)
  try { await page.screenshot({ path: file }) }
  finally {
    await label.evaluate(el => el.remove())
    await label.dispose()
    await target.evaluate(el => { el.style.outline = ''; el.style.outlineOffset = '' })
  }
}

async function runBrowser({ appBase, token, peanutToken, port, diagnosticFile }) {
  const fe = process.env.M02_FE_CLONE
  const config = process.env.M02_AI_CONFIG
  if (!fe || !config || !port) throw new Error('browser_configuration_missing')
  const root = path.resolve(__dirname, '..')
  const feSource = path.resolve(root, '..', 'chefkix-fe')
  const pins = {}
  for (const file of ['messages/en.json', 'messages/vi.json',
    'src/components/scan/PhotoGraphSubstitutionCard.tsx',
    'src/components/scan/PhotoGraphPairEvidence.tsx',
    'src/components/scan/PhotoIngredientGraphSubstitution.tsx',
    'src/features/graph-explorer/services/productGraphService.ts',
    'scripts/local-preview-rewrites.cjs', 'next.config.mjs',
    'src/components/scan/IngredientScanner.tsx', 'src/components/scan/ScanIngredientWorkspace.tsx',
      'src/lib/single-ingredient-scan.ts',
    'src/app/api/ingredient-detection/route.ts',
      'src/app/api/v1/knowledge/product/[...path]/route.ts',
    'src/app/api/photo-intelligence/photo-substitutions/route.ts']) {
    const normalized = p => fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n')
    const a = normalized(path.join(fe, file)), b = normalized(path.join(feSource, file))
    if (a !== b) throw new Error('fe_source_mismatch:' + file)
    pins[file] = hash(a)
  }
  const keyLine = fs.readFileSync(config, 'utf8').split(/\r?\n/).find(l => l.startsWith('AI_SERVICE_API_KEY='))
  if (!keyLine) throw new Error('ai_key_missing')
  const key = keyLine.slice('AI_SERVICE_API_KEY='.length).trim().replace(/^['"]|['"]$/g, '')
  const base = 'http://127.0.0.1:' + port
  const devPreview = process.env.M02_FE_DEV_PREVIEW === '1'
  const args = devPreview
    ? ['node_modules/next/dist/bin/next', 'dev', '--hostname', '127.0.0.1', '--port', String(port)]
    : ['.next/standalone/server.js']
  const child = spawn(process.execPath, args, {
    cwd: fe, windowsHide: true, stdio: 'ignore', env: { ...process.env, HOSTNAME: '127.0.0.1', PORT: String(port),
      ...(devPreview ? { NODE_ENV: 'development', NEXT_PUBLIC_BASE_URL: '/' } : {}),
      BACKEND_URL: appBase, CHEFKIX_LOCAL_PREVIEW: '1', NEXT_PUBLIC_INGREDIENT_DETECTION_MOCK: 'false',
      INGREDIENT_DETECTION_BACKEND_URL: 'http://127.0.0.1:8000/api/v1/ingredient-detection',
      ...(process.env.M02_FETCH_DIAGNOSTICS === '1' ? {
        M02_FETCH_DIAGNOSTIC_FILE: diagnosticFile,
        NODE_OPTIONS: [process.env.NODE_OPTIONS, '--require=' + path.join(__dirname, 'member_fetch_diagnostic.cjs')]
          .filter(Boolean).join(' '),
      } : {}),
      AI_SERVICE_API_KEY: key } })
  let browser
  try {
    let ready = false
    for (let i = 0; i < (devPreview ? 180 : 90); i++) {
      if (child.exitCode !== null) throw new Error('next_exited')
      try { if ((await fetch(base + '/scan', { signal: AbortSignal.timeout(devPreview ? 60000 : 2000) })).ok) { ready = true; break } } catch {}
      await sleep(1000)
    }
    if (!ready) throw new Error('next_start_timeout')
    const { chromium } = require(path.join(fe, 'node_modules', 'playwright'))
    browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
    const cases = ['m02-baseline-20261214', 'm02-supplement-20261215']
      .flatMap(d => loadCases(path.join(root, 'evidence', d, 'frozen-manifest.csv')))
    const fullCohort = process.env.M02_FULL_COHORT === '1'
    const recovery = process.env.M02_RECOVERY === '1'
    const assisted = process.env.M02_ASSISTED_RECOVERY === '1'
    const retryIds = (process.env.M02_RETRY_CASES || '').split(',').filter(Boolean)
    if ((fullCohort && (retryIds.length || recovery || assisted)) || (recovery && (retryIds.length || assisted)) ||
        (assisted && retryIds.length)) throw new Error('conflicting_cohort_options')
    // Positive cases that lacked a suggestion in the pinned diagnostic run. Controls stay excluded.
    const assistedIds = ['RICE-01', 'CHICKEN-02', 'RICE-02', 'RICE-03', 'CARROT-01', 'TOMATO-03', 'POTATO-01', 'BANANA-03']
    const selected = assisted ? assistedIds : recovery ? ['BANANA-03', 'CARROT-01'] : retryIds.length ? retryIds : ['LEMON-01', 'CHICKEN-01', 'GARLIC-01', 'TOMATO-01', 'CARROT-01']
    const inputs = fullCohort ? cases.map(item => ({ item, profile: 'empty' })) : selected.map(id => {
      const item = cases.find(c => c.case_id === id)
      if (!item) throw new Error('missing_frozen_case:' + id)
      return { item, profile: 'empty' }
    })
    if (fullCohort && (inputs.length !== 26 || new Set(inputs.map(c => c.item.case_id)).size !== 26)) {
      throw new Error('invalid_full_cohort')
    }
    if (!assisted) inputs.push({ item: recovery ? cases.find(c => c.case_id === 'LEMON-01') : inputs[0].item, profile: 'peanuts' })
    const results = []
    for (const { item, profile } of inputs) {
      const auth = profile === 'peanuts' ? peanutToken : token
      const user = { userId: profile === 'peanuts' ? 'fixture-peanuts' : 'fixture-empty',
        username: 'fixture', email: 'fixture@example.test', displayName: 'Fixture', firstName: 'Fixture',
        lastName: 'Cook', avatarUrl: '', allergenFlags: profile === 'peanuts' ? ['Peanuts'] : [],
        statistics: { currentLevel: 1, currentXP: 0, currentXPGoal: 1000, streakCount: 0, recipeCount: 0, postCount: 0 } }
      const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1600, height: 1050 }, serviceWorkers: 'block' })
      await context.addInitScript(({ user, auth }) => {
        localStorage.setItem('auth-storage', JSON.stringify({ state: {
          isAuthenticated: true, accessToken: auth, user, isLoading: false, isHydrated: true }, version: 0 }))
        localStorage.setItem('accessToken', auth)
      }, { user, auth })
      await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: base },
        { name: 'refresh_token', value: 'fixture', url: base, httpOnly: true, sameSite: 'Strict' }])
      const page = await context.newPage()
      await page.addInitScript(installViewportProbe)
      page.setDefaultTimeout(20000)
      await page.routeWebSocket('**/*', s => s.close())
      await page.route('**/*', async route => {
        const url = new URL(route.request().url())
        if (url.origin !== base) return route.abort('blockedbyclient')
        if (url.pathname === '/api/v1/auth/me') return route.fulfill({ json: { success: true, statusCode: 200, data: user } })
        if (url.pathname === '/api/v1/cooking-sessions/current') return route.fulfill({ json: { success: true, statusCode: 200, data: null } })
        if (url.pathname.startsWith('/api/') && !['/api/ingredient-detection',
          '/api/photo-intelligence/photo-substitutions'].includes(url.pathname) &&
          !(process.env.M02_PAIR_EVIDENCE_CHECK === '1' && route.request().method() === 'GET' &&
            /^\/api\/v1\/knowledge\/product\/foods\/(54|53|667|973)\/compounds$/.test(url.pathname))) {
          return route.fulfill({ status: 503, json: { success: false } })
        }
        return route.continue()
      })
      const result = { caseId: item.case_id, imageSha256: item.sha256, profile, outcome: 'error' }
      const stageTiming = process.env.M02_STAGE_TIMINGS === '1' ? (result.stageTiming = {}) : null
      let stage = 'scan'
      let attemptStart = performance.now()
      try {
        await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
        await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check()
        const start = performance.now()
        attemptStart = start
        const [response] = await Promise.all([
          page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 40000 }),
          page.getByTestId('ingredient-scanner-file-input').setInputFiles(item.imagePath),
        ])
        if (stageTiming) stageTiming.detectionResponseMs = Math.round(performance.now() - start)
        result.detectionHttp = response.status()
        const detection = await response.json()
        if (stageTiming) stageTiming.detectionBodyMs = Math.round(performance.now() - start)
        result.detectionSource = detection.meta?.source || null
        if (!response.ok() && typeof detection.code === 'string' && /^[A-Z_]{1,40}$/.test(detection.code)) {
          result.detectionFailureCode = detection.code
        }
        if (!response.ok() || detection.meta?.source !== 'real') throw new Error('real_detector_required')
        result.detectorModel = detection.meta.model
        if (!Array.isArray(detection.data?.detections)) throw new Error('invalid_detection_list')
        const detected = detection.data.detections.map(d => typeof d.name === 'string'
          ? d.name.trim().toLowerCase().replaceAll('_', ' ') : '')
        if (detected.some(name => !supportedClasses.has(name))) throw new Error('unexpected_detector_class')
        result.predictedClasses = [...new Set(detected)].sort()
        const candidate = page.getByRole('checkbox', { name: /^Use .+ in recipe search$/ }).first()
        const uncertain = page.getByText(/We could not pick one ingredient with enough confidence/)
        await candidate.or(uncertain).first().waitFor({ state: 'visible' })
        if (stageTiming) stageTiming.choiceVisibleMs = Math.round(performance.now() - start)
        let recoveredLabel
        const confirmationStart = performance.now()
        if (process.env.M02_REVIEW_UNCERTAIN === '1' && profile === 'empty' && await uncertain.isVisible()) {
          const targets = (item.expected_present_supported_classes || '').split(';').filter(Boolean)
          const reviewButtons = page.getByRole('button', { name: /^Review / })
          const offered = await reviewButtons.allTextContents()
          result.reviewNamesOffered = offered
          const target = targets.find(name => offered.some(button => button.toLowerCase() === ('review ' + name).toLowerCase()))
          if (target) {
            const reviewButton = page.getByRole('button', { name: 'Review ' + target, exact: false }).first()
            const screenshotDir = process.env.M02_REVIEW_SCREENSHOTS
            if (screenshotDir && item.case_id === 'CARROT-01') {
              fs.mkdirSync(screenshotDir, { recursive: true })
              await capture(page, reviewButton, path.join(screenshotDir, '01-review-name.png'),
                'Local production - uncertain detection - review before adding')
            }
            await reviewButton.click()
            const input = page.locator('#manual-ingredient')
            if (await input.inputValue() !== target || !await input.evaluate(el => document.activeElement === el)) {
              throw new Error('review_draft_not_focused')
            }
            result.reviewDraftOnly = true
            if (screenshotDir && item.case_id === 'CARROT-01') {
              await capture(page, input, path.join(screenshotDir, '02-editable-draft.png'),
                'Local production - editable manual draft - not yet added')
            }
            await page.getByRole('button', { name: 'Add ingredient', exact: true }).click()
            recoveredLabel = target
            result.recoveryMethod = 'manual_review_of_model_name'
          }
        }
        if (assisted && profile === 'empty') {
          const targets = (item.expected_present_supported_classes || '').split(';').filter(Boolean)
          if (targets.length !== 1) throw new Error('assisted_target_not_unique')
          const target = targets[0]
          if (await uncertain.isVisible()) {
            await page.locator('#manual-ingredient').fill(target)
            await page.getByRole('button', { name: 'Add ingredient', exact: true }).click()
            recoveredLabel = target
            result.recoveryMethod = 'manual_after_no_candidate'
          } else {
            const original = (await candidate.getAttribute('aria-label'))?.match(/^Use (.+) in recipe search$/)?.[1]
            if (!original) throw new Error('assisted_candidate_missing')
            if (classifyCandidate(original, targets) === 'confirm') result.recoveryMethod = 'confirmed_detected'
            else {
              await page.getByRole('button', { name: 'Correct name', exact: true }).click()
              await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill(target)
              await page.getByRole('button', { name: 'Use corrected name', exact: true }).click()
              recoveredLabel = target
              result.recoveryMethod = 'user_correction'
            }
          }
        }
        if (recovery && profile === 'empty') {
          if (item.case_id === 'BANANA-03') {
            const original = (await candidate.getAttribute('aria-label'))?.match(/^Use (.+) in recipe search$/)?.[1]
            if (!original || original.toLowerCase() === 'banana' || await uncertain.isVisible()) throw new Error('correction_precondition')
            result.originalLabel = original
            await page.getByRole('button', { name: 'Correct name', exact: true }).click()
            await page.getByRole('textbox', { name: 'Ingredient name you see' }).fill('banana')
            await page.getByRole('button', { name: 'Use corrected name', exact: true }).click()
            recoveredLabel = 'banana'
            result.recoveryMethod = 'user_correction'
          } else {
            if (!await uncertain.isVisible()) throw new Error('manual_precondition')
            await page.locator('#manual-ingredient').fill('carrot')
            await page.getByRole('button', { name: 'Add ingredient', exact: true }).click()
            recoveredLabel = 'carrot'
            result.recoveryMethod = 'manual_after_no_candidate'
          }
        }
        if (!recoveredLabel && await uncertain.isVisible()) {
          if (process.env.M02_CHECK_MANUAL_ENTRY === '1') {
            await page.getByRole('button', { name: 'Enter an ingredient manually' }).click()
            result.manualEntryFocused = await page.locator('#manual-ingredient').evaluate(
              input => document.activeElement === input,
            )
            if (!result.manualEntryFocused) throw new Error('manual_entry_focus_failed')
          }
          result.outcome = 'no_candidate'
          result.terminalVisibleMs = Math.round(performance.now() - start)
        }
        else {
          const label = recoveredLabel || (await candidate.getAttribute('aria-label'))?.match(/^Use (.+) in recipe search$/)?.[1]
          result.label = label
          const decision = recoveredLabel ? 'confirm' : classifyCandidate(label, (item.expected_present_supported_classes || '').split(';').filter(Boolean))
          if (decision !== 'confirm') {
            result.outcome = decision
            result.terminalVisibleMs = Math.round(performance.now() - start)
          }
          else {
            stage = 'graph'
            if (process.env.M02_SCREENSHOTS && item.case_id === 'LEMON-01' && profile === 'empty') {
              fs.mkdirSync(process.env.M02_SCREENSHOTS, { recursive: true })
              await capture(page, candidate.locator('xpath=ancestor::div[2]'),
                path.join(process.env.M02_SCREENSHOTS, 'lemon-confirmation.png'),
                'Local test · real YOLO · confirm before graph lookup')
            }
            const confirmStart = performance.now()
            if (!recoveredLabel) await candidate.check()
            const graph = page.getByRole('button', { name: 'Find graph options for ' + label, exact: true })
            await graph.waitFor({ state: 'visible' })
            result.confirmationAutomationMs = Math.round(performance.now() - (recoveredLabel ? confirmationStart : confirmStart))
            const [response] = await Promise.all([
              page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 40000 }),
              graph.click(),
            ])
            if (stageTiming) stageTiming.graphResponseMs = Math.round(performance.now() - start)
            result.graphHttp = response.status()
            const payload = await response.json()
            if (stageTiming) stageTiming.graphBodyMs = Math.round(performance.now() - start)
            if (!response.ok() || !payload.success || !payload.data) throw new Error('graph_response')
            const data = payload.data
            result.graphStatus = data.status
            // Record the graph's returned source so mixed detections cannot
            // silently credit a substitution for a different ingredient.
            result.graphSourceIngredient = data.sourceIngredient ?? null
            if (data.status === 'recommendations') {
              if (!data.candidates?.length) throw new Error('empty_candidates')
              const suggestion = page.getByTestId('scan-graph-results').getByText(data.candidates[0].alternative, { exact: true }).first()
              await suggestion.waitFor({ state: 'visible' })
              if (process.env.M02_REVIEW_SCREENSHOTS && item.case_id === 'CARROT-01' && result.recoveryMethod === 'manual_review_of_model_name') {
                await capture(page, suggestion, path.join(process.env.M02_REVIEW_SCREENSHOTS, '03-graph-suggestion.png'),
                  'Local production - graph suggestion after manual addition')
              }
              result.firstSuggestionVisibleMs = Math.round(performance.now() - start)
              if (stageTiming) stageTiming.suggestionDomMs = result.firstSuggestionVisibleMs
              try {
                await awaitViewportCandidate(page, suggestion)
              } catch {
                result.viewportTimingError = 'candidate_not_observed_in_viewport'
              }
              result.candidates = data.candidates.map(c => c.alternative)
                if (process.env.M02_BAKING_CHECK === '1' && ['carrot', 'apple'].includes(label?.toLowerCase())) {
                  if (!data.candidates[0].culinaryUses?.includes('BAKING')) throw new Error('baking_tag_missing')
                  const panel = page.getByTestId('scan-graph-results')
                  const filter = panel.getByLabel('Filter by cooking use')
                  await filter.selectOption('BAKING')
                  await panel.getByText(data.candidates[0].alternative, { exact: true }).first().waitFor({ state: 'visible' })
                  await filter.selectOption('SAUTEING')
                  await panel.getByText('No graph links have a matching use tag.', { exact: false }).waitFor({ state: 'visible' })
                  await filter.selectOption('')
                  await panel.getByText(data.candidates[0].alternative, { exact: true }).first().waitFor({ state: 'visible' })
                  result.bakingFilter = { pass: true, bakingVisible: true, sauteingNoMatch: true, allRestored: true }
                }
              if (process.env.M02_CATALOG_APPLY === '1' &&
                  ['carrot', 'potato', 'apple', 'banana'].includes(label?.toLowerCase())) {
                const reference = data.candidates[0].contextSources?.[0]
                if (!reference || reference.kind !== 'RECIPE_EXAMPLE') throw new Error('catalog_source_missing')
                const link = page.getByTestId('scan-graph-results').getByRole('link', {
                  name: reference.title, exact: true,
                })
                await link.waitFor({ state: 'visible' })
                if (await link.getAttribute('href') !== reference.url) throw new Error('catalog_source_link_mismatch')
                result.catalogSourceVisible = true
                if (process.env.M02_CATALOG_SCREENSHOTS && profile === 'empty' &&
                    ['CARROT-03', 'POTATO-03', 'APPLE-01', 'BANANA-01'].includes(item.case_id)) {
                  fs.mkdirSync(process.env.M02_CATALOG_SCREENSHOTS, { recursive: true })
                  await capture(page, link.locator('xpath=ancestor::li[1]'),
                    path.join(process.env.M02_CATALOG_SCREENSHOTS, item.case_id.toLowerCase() + '.png'),
                    'Local graph · ' + label + ' · recipe example')
                }
              }
              result.outcome = 'suggestion_visible'
            } else {
              const messages = {
                constraint_evidence_incomplete: /withheld because the graph cannot verify/,
                allergen_profile_unavailable: /We could not verify your saved allergy profile/,
                source_not_in_graph: /That ingredient is not in the current knowledge graph/,
                no_graph_edges: /The graph has no substitution link/,
                ambiguous_source: /I found more than one graph match/,
                no_candidates_after_filter: /The graph has no candidate that passes/,
              }
              if (!messages[data.status]) throw new Error('unexpected_graph_status')
              await page.getByTestId('scan-graph-results').getByText(messages[data.status]).waitFor({ state: 'visible' })
              result.outcome = data.status
            }
            result.terminalVisibleMs = Math.round(performance.now() - start)
            if (data.status === 'recommendations' && process.env.M02_PAIR_EVIDENCE_CHECK === '1') {
              result.pairEvidence = await require('./member_m02_pair_evidence_probe.cjs').inspectPairEvidence(page, data.candidates)
            }
            if (process.env.M02_SCREENSHOTS && item.case_id === 'LEMON-01') {
              const panel = page.getByTestId('scan-graph-results')
              const target = data.status === 'recommendations'
                ? panel.getByText(data.candidates[0].alternative, { exact: true }).first().locator('xpath=ancestor::li[1]')
                : panel.getByRole('status').first()
              fs.mkdirSync(process.env.M02_SCREENSHOTS, { recursive: true })
              await capture(page, target, path.join(process.env.M02_SCREENSHOTS, 'lemon-' + profile + '.png'),
                'Local test · real Spring graph · synthetic profile: ' + profile)
            }
          }
        }
      } catch (e) {
        result.outcome = e.name === 'TimeoutError' ? 'timeout' : 'error'
        result.stage = stage
        result.errorType = e.name
        if (/^[a-z_]+$/.test(e.message || '')) result.errorReason = e.message
      }
      finally {
        if (attemptStart !== null && result.terminalVisibleMs == null) {
          result.terminalVisibleMs = Math.round(performance.now() - attemptStart)
        }
        try { result.viewportTiming = await readViewportTiming(page) } catch {}
        await context.close()
      }
      results.push(result)
    }
    const fetchDiagnostics = process.env.M02_FETCH_DIAGNOSTICS === '1'
      ? (fs.existsSync(diagnosticFile) ? fs.readFileSync(diagnosticFile, 'utf8').trim().split('\n').filter(Boolean).map(JSON.parse) : [])
      : undefined
    let t08Synthetic
    if (process.env.M02_T08_SYNTHETIC === '1') {
      const user = { userId: 'fixture-peanuts', username: 'fixture', email: 'fixture@example.test',
        displayName: 'Fixture', firstName: 'Fixture', lastName: 'Cook', avatarUrl: '', allergenFlags: ['Peanuts'],
        statistics: { currentLevel: 1, currentXP: 0, currentXPGoal: 1000, streakCount: 0, recipeCount: 0, postCount: 0 } }
      const item = cases.find(c => c.case_id === 'LEMON-01')
      t08Synthetic = await require('./member_m02_t08_browser.cjs').runT08Browser(browser, base, peanutToken, user, item.imagePath)
    }
    return { fullCohort, assisted, retryIds, fetchDiagnostics,
      frontendMode: devPreview ? 'next-dev-local-preview' : 'standalone-production',
      outcomeCounts: results.reduce((counts, result) => {
      counts[result.outcome] = (counts[result.outcome] || 0) + 1
      return counts
    }, {}), feSourcePins: pins, nextBuildId: devPreview ? null : fs.readFileSync(path.join(fe, '.next', 'BUILD_ID'), 'utf8').trim(),
      scope: 'Real YOLO, Next and Spring JWT/graph; UI identity hydration stub, synthetic profiles, automated confirmation',
      cases: results, ...(t08Synthetic ? { t08Synthetic } : {}) }
  } finally {
    if (browser) await browser.close()
    child.kill()
  }
}
module.exports = { runBrowser }
