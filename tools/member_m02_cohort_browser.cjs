// Local, authenticated M-02 browser measurement. No profile changes or model tuning.
const fs = require('node:fs')
const path = require('node:path')
const { createHash } = require('node:crypto')
const { performance } = require('node:perf_hooks')

const MANIFEST_SHA256 = '03e03577b32d6006f69bc7ae3e9f78020ba1df2052f37b5c88572eb0451d9e6a'
const MANIFEST_COUNTS = new Map([
  [MANIFEST_SHA256, 14],
  ['1da2201386e0143a6a724540662db31f8c31c35f5074fdefcd016d45a99bf18a', 12],
])
const hash = bytes => createHash('sha256').update(bytes).digest('hex')

// RFC 4180 fields, including escaped quotes and embedded newlines.
function parseCsv(text) {
  const rows = []
  let row = [], field = '', quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++ }
      else if (c === '"') quoted = false
      else field += c
    } else if (c === '"' && field === '') quoted = true
    else if (c === ',') { row.push(field); field = '' }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++
      row.push(field); rows.push(row); row = []; field = ''
    } else field += c
  }
  if (quoted) throw new Error('invalid_csv')
  if (field || row.length) { row.push(field); rows.push(row) }
  const headers = rows.shift()
  if (!headers || rows.some(item => item.length !== headers.length)) throw new Error('invalid_csv_shape')
  return rows.map(values => Object.fromEntries(headers.map((key, i) => [key, values[i]])))
}

function classifyCandidate(label, present) {
  if (!label) return 'no_candidate'
  return present.map(value => value.trim().toLowerCase()).includes(label.trim().toLowerCase())
    ? 'confirm' : 'wrong_or_out_of_scope'
}

function loadCases(manifestPath) {
  const bytes = fs.readFileSync(manifestPath)
  const expectedCount = MANIFEST_COUNTS.get(hash(bytes))
  if (!expectedCount) throw new Error('manifest_hash_mismatch')
  const rows = parseCsv(bytes.toString('utf8').replace(/^\uFEFF/, ''))
  if (rows.length !== expectedCount || new Set(rows.map(row => row.case_id)).size !== expectedCount) throw new Error('invalid_cohort')
  return rows.map(row => {
    if (path.basename(row.file) !== row.file) throw new Error('invalid_image_path')
    const file = path.join(path.dirname(manifestPath), 'images', row.file)
    if (hash(fs.readFileSync(file)) !== row.sha256) throw new Error('image_hash_mismatch')
    return { ...row, imagePath: file }
  })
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

const FOODB_MANIFEST = 'a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f'
const normalize = value => typeof value === 'string' ? value.trim().toLowerCase() : ''

function graphDisposition(data, label) {
  if (!data || normalize(data.sourceIngredient) !== normalize(label) ||
      !Array.isArray(data.allergenConstraints) ||
      !Number.isSafeInteger(data.withheldCount) || data.withheldCount < 0 ||
      !Number.isSafeInteger(data.blockedCount) || data.blockedCount < 0) {
    throw new Error('invalid_graph_disposition')
  }
  return {
    constraintCount: data.allergenConstraints.length,
    withheldCount: data.withheldCount,
    blockedCount: data.blockedCount,
    sourceMatchesConfirmedLabel: true,
  }
}

// Evidence is checked after the suggestion timer stops. No account or profile values are stored.
async function inspectVisiblePairs(page, panel, candidates) {
  const observations = []
  for (let i = 0; i < candidates.length; i++) {
    const candidate = candidates[i]
    const card = panel.locator('ul').first().locator(':scope > li').nth(i)
    const identity = candidate.productGraphIdentity
    const observation = { candidate: candidate.alternative, identityStatus: identity?.status || 'missing' }
    try {
      await card.getByText(candidate.alternative, { exact: true }).first().waitFor({ state: 'visible' })
      if (identity?.status !== 'resolved') {
        await card.getByText(/Exact FooDB IDs are not resolved for both foods/).waitFor({ state: 'visible' })
        observation.status = 'unresolved_visible'
      } else {
        const ids = [identity.originalFoodId, identity.candidateFoodId]
        if (ids.some(id => typeof id !== 'string' || !/^[1-9]\d{0,18}$/.test(id)) || ids[0] === ids[1]) {
          throw new Error('invalid_pair_ids')
        }
        const responses = await Promise.all([
          ...ids.map(id => page.waitForResponse(r =>
            new URL(r.url()).pathname === '/api/v1/knowledge/product/foods/' + id + '/compounds',
          { timeout: 20000 })),
          card.getByRole('button', { name: 'Check shared compounds' }).click(),
        ])
        const bodies = await Promise.all(responses.slice(0, 2).map(async response => {
          if (!response.ok()) throw new Error('pair_source_unavailable')
          return (await response.json()).data
        }))
        if (bodies.some((body, index) => body?.status !== 'AVAILABLE' ||
            body.food?.id !== 'foodb:1.0:food-id:' + ids[index] ||
            body.provenance?.manifestSha256 !== FOODB_MANIFEST || !Array.isArray(body.compounds))) {
          throw new Error('pair_source_mismatch')
        }
        const candidateIds = new Set(bodies[1].compounds.map(compound => compound.id))
        const shared = new Set(bodies[0].compounds.filter(compound => candidateIds.has(compound.id)).map(compound => compound.id)).size
        const detail = card.getByTestId('photo-substitution-pair-evidence')
        await detail.getByText(new RegExp('^' + shared + ' shared compound relation')).waitFor({ state: 'visible' })
        await detail.getByText(new RegExp('^The source records list ' + bodies[0].compounds.length + ' and ' +
          bodies[1].compounds.length + ' eligible compound relations')).waitFor({ state: 'visible' })
        Object.assign(observation, {
          status: 'same_pair_visible', originalFoodId: ids[0], candidateFoodId: ids[1],
          originalCompoundCount: bodies[0].compounds.length, candidateCompoundCount: bodies[1].compounds.length,
          sharedCount: shared, manifestSha256: FOODB_MANIFEST,
        })
      }
    } catch (error) {
      observation.status = 'verification_failed'
      observation.errorType = error.name
    }
    observations.push(observation)
  }
  return observations
}

async function runCase(page, base, item) {
  const result = { caseId: item.case_id, imageSha256: item.sha256, outcome: 'error' }
  let stage = 'open_scan'
  try {
    await page.goto(base + '/scan', { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check()
    stage = 'detection'
    const started = performance.now()
    const [detection] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 20000 }),
      page.getByTestId('ingredient-scanner-file-input').setInputFiles(item.imagePath),
    ])
    result.detectionHttpStatus = detection.status()
    if (!detection.ok()) throw new Error('detection_http_error')
    const detectionPayload = await detection.json()
    if (!detectionPayload.success || detectionPayload.meta?.source !== 'real') {
      throw new Error('real_detector_required')
    }
    result.detectorSource = detectionPayload.meta.source
    if (typeof detectionPayload.meta.model === 'string') result.detectorModel = detectionPayload.meta.model
    const candidate = page.getByRole('checkbox', { name: /^Use .+ in recipe search$/ }).first()
    const uncertain = page.getByText(/We could not pick one ingredient with enough confidence/)
    await candidate.or(uncertain).first().waitFor({ state: 'visible', timeout: 20000 })
    result.detectionVisibleMs = Math.round(performance.now() - started)
    if (await uncertain.isVisible()) {
      result.outcome = 'no_candidate'
      result.terminalVisibleMs = Math.round(performance.now() - started)
      return result
    }
    const label = (await candidate.getAttribute('aria-label'))?.match(/^Use (.+) in recipe search$/)?.[1]
    if (!label) throw new Error('candidate_label_missing')
    result.detectedLabel = label
    const present = (item.expected_present_supported_classes || '').split(';').filter(Boolean)
    const decision = classifyCandidate(label, present)
    result.decision = decision
    if (decision !== 'confirm') {
      result.outcome = decision
      result.terminalVisibleMs = Math.round(performance.now() - started)
      return result
    }
    stage = 'confirmation'
    const decisionStarted = performance.now()
    await candidate.check()
    const graph = page.getByRole('button', { name: `Find graph options for ${label}`, exact: true })
    await graph.waitFor({ state: 'visible' })
    const graphStarted = performance.now()
    result.confirmationAutomationMs = Math.round(graphStarted - decisionStarted)
    stage = 'graph'
    const [response] = await Promise.all([
      page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 35000 }),
      graph.click(),
    ])
    result.graphHttpStatus = response.status()
    let graphData
    let resultPanel
    if (!response.ok()) {
      await graph.locator('..').getByRole('alert').waitFor({ state: 'visible', timeout: 35000 })
      result.outcome = 'graph_error'
    } else {
      const payload = await response.json()
      const data = payload.data
      if (!payload.success || !data || typeof data.status !== 'string') throw new Error('invalid_graph_response')
      result.graphDisposition = graphDisposition(data, label)
      result.graphStatus = data.status
      if (data.status === 'recommendations') {
        if (!Array.isArray(data.candidates) || !data.candidates.length) throw new Error('empty_recommendations')
        const heading = page.getByText(`Graph-listed options for ${data.sourceIngredient}`, { exact: true })
        const panel = heading.locator('..')
        graphData = data
        resultPanel = panel
        const names = data.candidates.map(candidate => candidate.alternative)
        if (names.some(name => typeof name !== 'string' || !name.trim())) throw new Error('invalid_candidate')
        await panel.getByText(names[0], { exact: true }).first().waitFor({ state: 'visible', timeout: 35000 })
        result.firstSuggestionVisibleMs = Math.round(performance.now() - started)
        for (const name of names.slice(1)) {
          await panel.getByText(name, { exact: true }).first().waitFor({ state: 'visible', timeout: 35000 })
        }
        result.visibleCandidates = names
        result.outcome = 'suggestion_visible'
      } else {
        const message = withheldText[data.status]
        if (!message) throw new Error('unknown_graph_status')
        await graph.locator('..').getByText(message).waitFor({ state: 'visible', timeout: 35000 })
        result.outcome = data.status
      }
    }
    result.graphToTerminalMs = Math.round(performance.now() - graphStarted)
    result.terminalVisibleMs = Math.round(performance.now() - started)
    if (result.outcome === 'suggestion_visible') {
      result.submitToSuggestionMs = result.firstSuggestionVisibleMs
      result.automationAdjustedMs = result.firstSuggestionVisibleMs - result.confirmationAutomationMs
      stage = 'pair_evidence'
      result.pairEvidence = await inspectVisiblePairs(page, resultPanel, graphData.candidates)
    }
  } catch (error) {
    result.outcome = error.name === 'TimeoutError' ? 'timeout' : 'error'
    result.failedStage = stage
    result.errorType = error.name
  }
  return result
}

async function main() {
  const base = process.env.M02_BASE_URL || 'http://127.0.0.1:3200'
  if (!['127.0.0.1', 'localhost'].includes(new URL(base).hostname)) throw new Error('local_base_required')
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('test_credentials_missing')
  const cases = loadCases(process.env.M02_FROZEN_MANIFEST)
  const { chromium } = require(process.env.CHEFKIX_PLAYWRIGHT_MODULE || 'playwright')
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH })
  const receipt = {
    startedAtUtc: new Date().toISOString(), manifestSha256: hash(fs.readFileSync(process.env.M02_FROZEN_MANIFEST)),
    browserVersion: browser.version(), scope: `${cases.length} frozen local cases, one pass, automated confirmation; no human time or safety claim`,
    cases: [],
  }
  try {
    const context = await browser.newContext({ locale: 'en-US', serviceWorkers: 'block' })
    const page = await context.newPage()
    page.setDefaultTimeout(20000)
    const authResponses = []
    page.on('response', response => {
      const pathname = new URL(response.url()).pathname
      if (pathname.includes('/auth/') && response.request().method() === 'POST') {
        authResponses.push({ pathname, status: response.status() })
      }
    })
    await page.goto(base + '/auth/sign-in?returnTo=%2Fscan', { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.locator('input[name=emailOrUsername]').fill(process.env.M02_TEST_USER)
    await page.locator('input[name=password]').fill(process.env.M02_TEST_PASSWORD)
    await page.locator('form button[type=submit]').click()
    try {
      await page.waitForURL(url => url.pathname === '/scan', { timeout: 25000, waitUntil: 'domcontentloaded' })
    } catch {
      throw new Error('sign_in_failed ' + JSON.stringify({
        pagePath: new URL(page.url()).pathname, authResponses,
      }))
    }
    for (const item of cases) {
      receipt.cases.push(await runCase(page, base, item))
    }
  } finally {
    await browser.close()
  }
  receipt.finishedAtUtc = new Date().toISOString()
  receipt.outcomeCounts = receipt.cases.reduce((counts, item) => {
    counts[item.outcome] = (counts[item.outcome] || 0) + 1
    return counts
  }, {})
  console.log(JSON.stringify(receipt, null, 2))
}

module.exports = { parseCsv, classifyCandidate, graphDisposition, loadCases, runCase }
if (require.main === module) main().catch(error => {
  console.error(JSON.stringify({ status: 'unavailable', errorType: error.name, reason: error.message }))
  process.exitCode = 1
})
