const test = require('node:test')
const assert = require('node:assert/strict')
const path = require('node:path')
const { parseCsv, classifyCandidate, graphDisposition, loadCases } = require('./member_m02_cohort_browser.cjs')

test('parses quoted fields, embedded newlines and CRLF', () => {
  assert.deepEqual(parseCsv('id,note\r\n1,"a, ""quote""\nnext"\r\n'), [
    { id: '1', note: 'a, "quote"\nnext' },
  ])
  assert.throws(() => parseCsv('id,note\n1,"unfinished'), /invalid_csv/)
  assert.throws(() => parseCsv('id,note\n1'), /invalid_csv_shape/)
})

test('only a visible, frozen labelled positive may be confirmed', () => {
  assert.equal(classifyCandidate(' Lemon ', ['lemon']), 'confirm')
  assert.equal(classifyCandidate('lemon', ['rice']), 'wrong_or_out_of_scope')
  assert.equal(classifyCandidate('butter', []), 'wrong_or_out_of_scope')
  assert.equal(classifyCandidate('', ['lemon']), 'no_candidate')
})

test('the frozen manifest and all fourteen image hashes verify', () => {
  const cases = loadCases(path.join(__dirname, '..', 'evidence', 'm02-baseline-20261214', 'frozen-manifest.csv'))
  assert.equal(cases.length, 14)
  assert.equal(new Set(cases.map(item => item.sha256)).size, 14)
})

test('the supplemental manifest and all twelve image hashes verify', () => {
  const cases = loadCases(path.join(__dirname, '..', 'evidence', 'm02-supplement-20261215', 'frozen-manifest.csv'))
  assert.equal(cases.length, 12)
  assert.equal(new Set(cases.map(item => item.expected_present_supported_classes)).size, 6)
})

test('graph disposition binds the confirmed source and retains only counts', () => {
  const data = { sourceIngredient: ' Lemon ', allergenConstraints: ['private'], withheldCount: 2, blockedCount: 1 }
  assert.deepEqual(graphDisposition(data, 'lemon'), {
    constraintCount: 1, withheldCount: 2, blockedCount: 1, sourceMatchesConfirmedLabel: true,
  })
  assert.throws(() => graphDisposition(data, 'lime'), /invalid_graph_disposition/)
  assert.throws(() => graphDisposition({ ...data, blockedCount: -1 }, 'lemon'), /invalid_graph_disposition/)
})
