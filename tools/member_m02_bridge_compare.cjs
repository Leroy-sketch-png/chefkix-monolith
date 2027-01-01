// Compare paired frozen cases. Timings are descriptive for these runs only.
const fs = require('node:fs')
const { createHash } = require('node:crypto')
const [baselinePath, currentPath, outputPath] = process.argv.slice(2)
if (!baselinePath || !currentPath || !outputPath) throw new Error('Provide baseline, current and output paths')

function read(file) {
  const bytes = fs.readFileSync(file)
  const data = JSON.parse(bytes)
  if (!Array.isArray(data.cases) || data.cases.length !== 26 ||
      new Set(data.cases.map(c => c.caseId)).size !== 26 ||
      data.cases.some(c => !/^[a-f0-9]{64}$/.test(c.imageSha256))) {
    throw new Error('Invalid frozen case receipt')
  }
  return { sha256: createHash('sha256').update(bytes).digest('hex'), cases: data.cases }
}
function summarize(cases) {
  const outcomes = {}
  for (const c of cases) outcomes[c.outcome] = (outcomes[c.outcome] || 0) + 1
  const times = cases.filter(c => c.outcome === 'suggestion_visible')
    .map(c => c.firstSuggestionVisibleMs).sort((a, b) => a - b)
  if (times.some(t => !Number.isFinite(t) || t < 0)) throw new Error('Invalid timing')
  const middle = Math.floor(times.length / 2)
  return { outcomes, suggestionLatencyMs: times.length ? {
    count: times.length, min: times[0], max: times.at(-1),
    median: times.length % 2 ? times[middle] : (times[middle - 1] + times[middle]) / 2,
  } : null }
}
const baseline = read(baselinePath)
const current = read(currentPath)
const currentById = new Map(current.cases.map(c => [c.caseId, c]))
const differences = []
for (const a of baseline.cases) {
  const b = currentById.get(a.caseId)
  if (!b || a.imageSha256 !== b.imageSha256) throw new Error('Cases or image hashes differ')
  for (const field of ['outcome', 'detectedLabel', 'graphStatus', 'visibleCandidates']) {
    if (JSON.stringify(a[field] ?? null) !== JSON.stringify(b[field] ?? null)) {
      differences.push({ caseId: a.caseId, field, baseline: a[field] ?? null, current: b[field] ?? null })
    }
  }
}
const result = {
  scope: 'Paired frozen images, one pass per backend; timing is descriptive and includes automated confirmation.',
  pairedCases: baseline.cases.length,
  baseline: { sha256: baseline.sha256, ...summarize(baseline.cases) },
  current: { sha256: current.sha256, ...summarize(current.cases) },
  differences,
}
fs.writeFileSync(outputPath, JSON.stringify(result, null, 2) + '\n')
console.log(JSON.stringify({ pairedCases: result.pairedCases, differences: differences.length }))
