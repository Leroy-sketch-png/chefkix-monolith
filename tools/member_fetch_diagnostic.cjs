// Test-only fetch wrapper. Never records headers, bodies, URLs or messages.
const fs = require('node:fs')
const originalFetch = globalThis.fetch
const destination = process.env.M02_FETCH_DIAGNOSTIC_FILE
if (destination && originalFetch) {
  globalThis.fetch = async function (...args) {
    const started = performance.now()
    const input = args[0]
    const address = typeof input === 'string' ? input : input?.url || input?.href
    const target = typeof address === 'string' &&
      address.startsWith('http://127.0.0.1:8000/api/v1/ingredient-detection')
    const record = value => {
      if (target) {
        try { fs.appendFileSync(destination, JSON.stringify({ ...value,
          responseHeadersMs: Math.round(performance.now() - started) }) + '\n') } catch {}
      }
    }
    try {
      const response = await originalFetch.apply(this, args)
      record({ status: response.status })
      return response
    }
    catch (error) {
      const safe = value => typeof value === 'string' && /^[A-Z0-9_]{1,40}$/.test(value) ? value : null
      record({ errorType: error.name === 'TypeError' ? 'TypeError' : 'FetchError',
        code: safe(error.cause?.code || error.code) })
      throw error
    }
  }
}
