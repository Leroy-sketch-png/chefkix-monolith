// Compare the same frozen photos across synthetic profile scenarios.
const fs = require('node:fs')
const path = require('node:path')
const { createHash } = require('node:crypto')
const root = path.join(__dirname, '..', 'evidence')
const files = [
  'member-m02-bridge-sources-v2-20261215.json',
  'member-m02-allergen-peanuts-20261215.json',
  'member-m02-allergen-profileunavailable-20261215.json',
]
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const inputs = files.map(file => {
  const bytes = fs.readFileSync(path.join(root, file))
  return { file, sha256: hash(bytes), receipt: JSON.parse(bytes) }
})
const baseline = inputs[0].receipt.cases.filter(c => c.outcome === 'suggestion_visible')
if (baseline.length !== 8) throw new Error('unexpected_baseline_count')
const rows = baseline.map(base => {
  const comparisons = inputs.slice(1).map(({ receipt }) => {
    const matches = receipt.cases.filter(c => c.caseId === base.caseId)
    if (matches.length !== 1) throw new Error('missing_or_duplicate_case')
    const c = matches[0]
    if (c.imageSha256 !== base.imageSha256) throw new Error('image_mismatch')
    return { scenario: receipt.syntheticAllergenScenario, label: c.detectedLabel,
      outcome: c.outcome, blocked: c.graphDisposition?.blockedCount,
      withheld: c.graphDisposition?.withheldCount, visibleCandidates: c.visibleCandidates || [],
      terminalVisibleMs: c.terminalVisibleMs }
  })
  return { caseId: base.caseId, imageSha256: base.imageSha256, baselineLabel: base.detectedLabel,
    baselineCandidates: base.visibleCandidates, comparisons }
})
if (inputs.slice(1).some(i => i.receipt.cases.length !== baseline.length)) throw new Error('extra_cases')
const result = {
  scope: 'Synthetic profile control flow only; no real allergen completeness or safety validation',
  inputs: inputs.map(({ file, sha256 }) => ({ file, sha256 })),
  labelsMatch: rows.every(r => r.comparisons.every(c => c.label === r.baselineLabel)),
  allWithheld: rows.every(r => r.comparisons.every(c => c.visibleCandidates.length === 0 &&
    ['constraint_evidence_incomplete', 'no_candidates_after_filter', 'allergen_profile_unavailable'].includes(c.outcome))),
  rows,
}
if (!result.labelsMatch || !result.allWithheld) throw new Error('scenario_comparison_failed')
const out = path.join(root, 'member-m02-allergen-comparison-20261215.json')
fs.writeFileSync(out, JSON.stringify(result, null, 2) + '\n')
console.log(JSON.stringify({ cases: rows.length, labelsMatch: result.labelsMatch, allWithheld: result.allWithheld }))
