// Authored fixtures for isolated runtime control-flow checks only.
const known = 'T08 Fixture Known'
const unknown = 'T08 Fixture Unknown'
const sources = [
  ['T08 Fixture Mixed', [known, unknown]],
  ['T08 Fixture Unknown Only', [unknown]],
  ['T08 Fixture Known Only', [known]],
]

function documents() {
  const targets = [[known, ['groundnuts']], [unknown, []]]
  return [
    ...targets.map(([name, allergenFlags]) => ({
      _id: name.toLowerCase().replaceAll(' ', '-'), canonicalName: name.toLowerCase(), name, allergenFlags,
    })),
    ...sources.map(([name, alternatives]) => ({
      _id: name.toLowerCase().replaceAll(' ', '-'), canonicalName: name.toLowerCase(), name,
      substitutions: alternatives.map(alternative => ({ alternative, context: 'synthetic fixture' })),
    })),
  ]
}

async function check(request) {
  const scenarios = [
    ['unrestricted', 'fixture-empty', sources[0][0], 'recommendations', 2, 0, 0],
    ['declared_mixed', 'fixture-peanuts', sources[0][0], 'constraint_evidence_incomplete', 0, 1, 1],
    ['declared_unknown', 'fixture-peanuts', sources[1][0], 'constraint_evidence_incomplete', 0, 0, 1],
    ['declared_known', 'fixture-peanuts', sources[2][0], 'no_candidates_after_filter', 0, 1, 0],
  ]
  const results = []
  for (const [id, subject, source, status, count, blocked, withheld] of scenarios) {
    const r = await request(subject, { ingredientToReplace: source, dishName: '', dishIngredients: [source],
      allergenConstraints: [], dietaryConstraints: [] })
    const actual = { http: r.http, status: r.data?.status, candidateCount: r.data?.candidates?.length,
      blocked: r.data?.blockedCount, withheld: r.data?.withheldCount }
    results.push({ id, ...actual, pass: actual.http === 200 && actual.status === status &&
      actual.candidateCount === count && actual.blocked === blocked && actual.withheld === withheld })
  }
  return results
}

module.exports = { documents, check }
