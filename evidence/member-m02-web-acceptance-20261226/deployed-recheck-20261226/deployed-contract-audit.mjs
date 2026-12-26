// Read-only authenticated contract check. Never writes tokens or profile data.
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const here = path.dirname(import.meta.filename)
const root = path.resolve(here, '../../..')
const require = createRequire(process.env.M02_PLAYWRIGHT_PACKAGE_JSON || path.join(root, 'package.json'))
const { request } = require('@playwright/test')
const site = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
const manifest = JSON.parse(await readFile(path.join(here, 'historical-cases.json'), 'utf8'))
const report = { recordedUtc: new Date().toISOString(), site,
  scope: 'API response shape only. Raw fixture uploads may differ from the browser image preparation.', detections: [], graphs: [] }
let api
try {
  if (!process.env.M02_TEST_USER || !process.env.M02_TEST_PASSWORD) throw new Error('Test credentials unavailable')
  api = await request.newContext({ baseURL: site, timeout: 60000 })
  const login = await api.post('/api/v1/auth/login', { data: {
    emailOrUsername: process.env.M02_TEST_USER, password: process.env.M02_TEST_PASSWORD,
  } })
  const token = (await login.json()).data?.accessToken
  report.loginHttp = login.status()
  if (!login.ok() || !token) throw new Error('Test login failed')
  const headers = { Authorization: `Bearer ${token}` }
  for (const id of ['CHICKEN-01', 'RICE-01']) {
    const item = manifest.cases.find(c => c.case_id === id)
    const bytes = await readFile(path.join(root, 'evidence/m02-baseline-20261214/images', item.file))
    const digest = createHash('sha256').update(bytes).digest('hex')
    if (digest !== item.sha256) throw new Error('Fixture hash mismatch')
    const detection = await api.post('/api/ingredient-detection?single_ingredient=true', {
      headers, multipart: { image: { name: 'ingredient-scan.jpg', mimeType: 'image/jpeg', buffer: bytes } },
    })
    const body = await detection.json().catch(() => ({}))
    report.detections.push({ id, sha256: digest, http: detection.status(), model: body.meta?.model,
      labels: (body.data?.detections || []).map(d => ({ name: d.name, confidence: d.confidence,
        hasMethodField: Object.hasOwn(d, 'method'), method: d.method ?? null, fields: Object.keys(d).sort() })) })
  }
  for (const target of ['chicken', 'rice']) {
    const response = await api.post('/api/photo-intelligence/photo-substitutions', { headers, data: {
      ingredientToReplace: target, dishName: '', dishIngredients: [target], allergenConstraints: [], dietaryConstraints: [],
    } })
    const data = (await response.json().catch(() => ({}))).data || {}
    report.graphs.push({ target, http: response.status(), status: data.status,
      candidates: (data.candidates || []).map(c => ({ name: c.alternative, fields: Object.keys(c).sort(),
        hasContextSourcesField: Object.hasOwn(c, 'contextSources'), sourceCount: (c.contextSources || []).length })) })
  }
} catch (error) {
  report.error = String(error).slice(0, 250)
  process.exitCode = 1
} finally {
  await api?.dispose()
  await writeFile(path.join(here, 'deployed-contract-audit-20261226.json'), JSON.stringify(report, null, 2) + '\n')
}
console.log(JSON.stringify({ detections: report.detections, graphs: report.graphs, error: report.error }, null, 2))
