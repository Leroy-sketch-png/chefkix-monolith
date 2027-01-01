// Local-only detector diagnostic. Records statuses and error codes, never credentials or image bytes.
const fs = require('node:fs')
const path = require('node:path')
const { performance } = require('node:perf_hooks')
const { loadCases } = require('./member_m02_cohort_browser.cjs')

async function main() {
  const output = process.argv[2]
  const config = process.env.M02_AI_CONFIG
  if (!output || !path.isAbsolute(output) || !config || !path.isAbsolute(config)) throw new Error('absolute_paths_required')
  const line = fs.readFileSync(config, 'utf8').split(/\r?\n/).find(value => value.startsWith('AI_SERVICE_API_KEY='))
  if (!line) throw new Error('ai_key_missing')
  const key = line.slice('AI_SERVICE_API_KEY='.length).trim().replace(/^['"]|['"]$/g, '')
  const root = path.resolve(__dirname, '..', 'evidence')
  const cases = ['m02-baseline-20261214', 'm02-supplement-20261215']
    .flatMap(dir => loadCases(path.join(root, dir, 'frozen-manifest.csv')))
  const observations = []
  for (const item of cases) {
    const start = performance.now()
    const result = { caseId: item.case_id, imageSha256: item.sha256 }
    try {
      const form = new FormData()
      const ext = path.extname(item.imagePath).toLowerCase()
      const type = ext === '.png' ? 'image/png' : 'image/jpeg'
      form.append('image', new Blob([fs.readFileSync(item.imagePath)], { type }), item.file)
      const response = await fetch('http://127.0.0.1:8000/api/v1/ingredient-detection', {
        method: 'POST', headers: { 'X-AI-Service-Key': key, Accept: 'application/json' },
        body: form, signal: AbortSignal.timeout(30000),
      })
      result.http = response.status
      const payload = await response.json().catch(() => null)
      result.validDetectionShape = Array.isArray(payload?.detections ?? payload?.data?.detections)
    } catch (error) {
      result.errorType = error.name
      const code = error.cause?.code || error.code
      if (typeof code === 'string' && /^[A-Z0-9_]{1,40}$/.test(code)) result.errorCode = code
    }
    result.elapsedMs = Math.round(performance.now() - start)
    observations.push(result)
  }
  const receipt = { observedAtUtc: new Date().toISOString(),
    scope: 'Direct local YOLO service diagnostic; excludes Next, graph and user confirmation', observations }
  fs.writeFileSync(output, JSON.stringify(receipt, null, 2) + '\n')
  const failures = observations.filter(item => item.http !== 200 || !item.validDetectionShape)
  console.log(JSON.stringify({ cases: observations.length, failures: failures.length }))
  if (failures.length) process.exitCode = 2
}
main().catch(error => { console.error(error.message); process.exitCode = 1 })
