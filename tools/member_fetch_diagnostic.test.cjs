const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const path = require('node:path')

function loadDiagnostic(fetch) {
  const entries = []
  let clock = 0
  const context = {
    require: () => ({ appendFileSync: (_destination, text) => entries.push(JSON.parse(text)) }),
    process: { env: { M02_FETCH_DIAGNOSTIC_FILE: 'fixture' } },
    performance: { now: () => (clock += 10) },
    fetch,
  }
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'member_fetch_diagnostic.cjs'), 'utf8'), context)
  return { fetch: context.fetch, entries }
}

test('records only status and elapsed time for the local detector', async () => {
  const diagnostic = loadDiagnostic(async () => ({ status: 200 }))
  await diagnostic.fetch('http://127.0.0.1:8000/api/v1/ingredient-detection', { headers: { Authorization: 'fixture-secret' } })
  await diagnostic.fetch('https://example.test/other')
  assert.deepEqual(diagnostic.entries, [{ status: 200, responseHeadersMs: 10 }])
})

test('preserves fetch errors without recording messages or credentials', async () => {
  const failure = Object.assign(new TypeError('fixture-secret'), { cause: { code: 'ECONNRESET' } })
  const diagnostic = loadDiagnostic(async () => { throw failure })
  await assert.rejects(diagnostic.fetch('http://127.0.0.1:8000/api/v1/ingredient-detection'), error => error === failure)
  assert.deepEqual(diagnostic.entries, [{ errorType: 'TypeError', code: 'ECONNRESET', responseHeadersMs: 10 }])
})
