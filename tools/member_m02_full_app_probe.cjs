// Exercise the packaged Spring application in an isolated, disposable network.
// All identities, profiles and signing keys are synthetic. No token is written.
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const net = require('node:net')
const crypto = require('node:crypto')
const { spawnSync } = require('node:child_process')

const root = path.resolve(__dirname, '..')
const output = process.argv[2]
const jar = path.join(root, 'application', 'target', 'application-1.0.0-SNAPSHOT.jar')
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex')
const suffix = crypto.randomBytes(8).toString('hex')
const names = Object.fromEntries(['network', 'mongo', 'redis', 'app', 'proxy'].map(n => [n, 'ck-member-' + n + '-' + suffix]))
const created = []
let temporary
function docker(args, allowFailure = false) {
  const p = spawnSync('docker', args, { encoding: 'utf8', windowsHide: true, timeout: 120000, maxBuffer: 16 * 1024 * 1024 })
  if (p.status !== 0 && !allowFailure) throw new Error('docker_' + args[0] + '_failed')
  return (p.stdout || '').trim()
}
async function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer().once('error', reject)
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port
      server.close(error => error ? reject(error) : resolve(port))
    })
  })
}
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(test, timeout, stage) {
  const end = Date.now() + timeout
  while (Date.now() < end) {
    try { if (await test()) return } catch {}
    await sleep(1000)
  }
  throw new Error(stage + '_timeout')
}
function mongo(expression) {
  return docker(['exec', names.mongo, 'mongosh', '--quiet', 'member_fixture', '--eval', expression])
}
function snapshot() {
  return hash(mongo('EJSON.stringify({graph:db.kg_ingredients.find().sort({_id:1}).toArray(),profiles:db.user_profiles.find().sort({_id:1}).toArray()})'))
}
async function main() {
  if (!output || !path.isAbsolute(output) || !fs.existsSync(jar)) throw new Error('absolute_output_and_packaged_jar_required')
  const receipt = { startedAtUtc: new Date().toISOString(), jarSha256: hash(fs.readFileSync(jar)),
    scope: 'Packaged Spring Boot, real JWT validation, Mongo and Redis; synthetic profiles and locally seeded graph',
    cases: [], checks: {}, browser: [] }
  const pairEvidenceCheck = process.env.M02_PAIR_EVIDENCE_CHECK === '1'
  let foodb
  if (pairEvidenceCheck) {
    foodb = { bundle: process.env.M02_FOODB_BUNDLE, archive: process.env.M02_FOODB_ARCHIVE }
    if (!foodb.bundle || !foodb.archive || !path.isAbsolute(foodb.bundle) || !path.isAbsolute(foodb.archive) ||
        hash(fs.readFileSync(path.join(foodb.bundle, 'manifest.json'))) !== 'a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f' ||
        hash(fs.readFileSync(foodb.archive)) !== '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c') {
      throw new Error('approved_foodb_artifact_pins_required')
    }
    receipt.foodbManifestSha256 = 'a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f'
  }
  const { publicKey, privateKey } = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 })
  const publicPem = publicKey.export({ type: 'spki', format: 'pem' })
  const encode = value => Buffer.from(JSON.stringify(value)).toString('base64url')
  function token(subject) {
    const now = Math.floor(Date.now() / 1000)
    const unsigned = encode({ alg: 'RS256', typ: 'JWT', kid: 'fixture' }) + '.' +
      encode({ sub: subject, iss: 'http://localhost:8180/realms/nottisn', iat: now, exp: now + 1800 })
    return unsigned + '.' + crypto.sign('RSA-SHA256', Buffer.from(unsigned), privateKey).toString('base64url')
  }
  try {
    temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'ck-member-app-'))
    const keyPath = path.join(temporary, 'public.pem')
    fs.writeFileSync(keyPath, publicPem)
    const port = await freePort()
    const base = 'http://127.0.0.1:' + port
    docker(['network', 'create', '--internal', names.network]); created.push(['network', names.network])
    docker(['run', '-d', '--pull', 'never', '--name', names.mongo, '--network', names.network,
      '--network-alias', 'mongo', '--tmpfs', '/data/db', 'mongo:7.0']); created.push(['container', names.mongo])
    docker(['run', '-d', '--pull', 'never', '--name', names.redis, '--network', names.network,
      '--network-alias', 'redis', 'redis:7-alpine', 'redis-server', '--requirepass', 'fixture-only']); created.push(['container', names.redis])
    await until(() => { try { return mongo('db.runCommand({ping:1}).ok') === '1' } catch { return false } }, 60000, 'mongo')
    mongo("db.user_profiles.insertMany([" + [
      { userId: 'fixture-empty', allergenFlags: [] },
      { userId: 'fixture-peanuts', allergenFlags: ['Peanuts'] },
      { userId: 'fixture-missing' },
      { userId: 'fixture-null', allergenFlags: null },
    ].map((p, i) => JSON.stringify({ _id: 'profile-' + i, username: 'fixture-' + i,
      email: 'fixture-' + i + '@example.test', ...p })).join(',') + '])')
    const env = {
      MONGODB_URI: 'mongodb://mongo:27017/member_fixture', SPRING_DATA_REDIS_HOST: 'redis',
      SPRING_DATA_REDIS_PORT: '6379', SPRING_DATA_REDIS_PASSWORD: 'fixture-only',
      SPRING_KAFKA_BOOTSTRAP_SERVERS: '127.0.0.1:1', SPRING_KAFKA_LISTENER_AUTO_STARTUP: 'false',
      SPRING_SECURITY_OAUTH2_RESOURCESERVER_JWT_JWK_SET_URI: 'http://' + names.proxy + ':8082/jwks',
      IDP_URL: 'http://127.0.0.1:1', KEYCLOAK_URL: 'http://127.0.0.1:1', IDP_CLIENT_SECRET: 'fixture-only',
      APP_OTP_SECRET: 'fixture-only-long-otp-secret', TYPESENSE_API_KEY: 'fixture-only',
      APP_TYPESENSE_STARTUP_SYNC_ENABLED: 'false', GRAPH_EVIDENCE_ENABLED: 'false',
      AI_SERVICE_URL: 'http://127.0.0.1:1', LOGGING_FILE_NAME: '/tmp/member-app.log',
      ...(pairEvidenceCheck ? {
        CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_ENABLED: 'true',
        CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_BUNDLE_PATH: '/tmp/member-foodb',
        CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_SOURCE_ARCHIVE_PATH: '/tmp/member-foodb.zip',
        CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_EXPECTED_MANIFEST_SHA256: receipt.foodbManifestSha256,
      } : {}),
      ...(process.env.M02_CATALOG_APPLY === '1' ? {
        MEMBER_PHOTO_GRAPH_CATALOG_ENABLED: 'true',
        MEMBER_PHOTO_GRAPH_CATALOG_APPLY: 'true',
      } : {}),
    }
    receipt.memberCatalogAppliedInDisposableDatabase = process.env.M02_CATALOG_APPLY === '1'
    docker(['create', '--pull', 'never', '--name', names.app, '--network', names.network, '-w', '/app',
      ...Object.entries(env).flatMap(([k,v]) => ['-e', k + '=' + v]),
      'maven:3.9.9-eclipse-temurin-21', 'java', '-jar', '/app.jar']); created.push(['container', names.app])
    docker(['cp', jar, names.app + ':/app.jar'])
    docker(['cp', keyPath, names.app + ':/public.pem'])
    if (pairEvidenceCheck) {
      docker(['cp', foodb.bundle, names.app + ':/tmp/member-foodb'])
      docker(['cp', foodb.archive, names.app + ':/tmp/member-foodb.zip'])
    }
    docker(['start', names.app])
    // Docker Desktop does not publish ports on an internal-only network.
    // A separate loopback-published forwarder joins that network.
    docker(['create', '--pull', 'never', '--name', names.proxy, '--network', 'bridge',
      '-p', '127.0.0.1:' + port + ':8081', 'maven:3.9.9-eclipse-temurin-21',
      'java', '/MemberFixtureForward.java', names.app, '8080']); created.push(['container', names.proxy])
    docker(['cp', path.join(__dirname, 'MemberFixtureForward.java'), names.proxy + ':/MemberFixtureForward.java'])
    docker(['cp', keyPath, names.proxy + ':/public.pem'])
    docker(['network', 'connect', names.network, names.proxy])
    docker(['start', names.proxy])
    const request = async (subject, body, authorization = true) => {
      const response = await fetch(base + '/api/v1/knowledge/substitutions/from-photo', {
        method: 'POST', headers: { 'Content-Type': 'application/json',
          ...(authorization ? { Authorization: 'Bearer ' + token(subject) } : {}) },
        body: JSON.stringify(body), signal: AbortSignal.timeout(10000),
      })
      let payload = null
      try { payload = await response.json() } catch {}
      return { http: response.status, data: payload?.data }
    }
    const body = { ingredientToReplace: 'Lemon', dishName: '', dishIngredients: ['Lemon'],
      allergenConstraints: [], dietaryConstraints: [] }
    await until(async () => {
      const r = await request('fixture-empty', body)
      receipt.lastReadiness = { http: r.http, status: r.data?.status || null }
      return r.http === 200 && r.data?.status === 'recommendations'
    }, 180000, 'application')
    if (process.env.M02_T08_SYNTHETIC === '1') {
      const fixture = require('./member_m02_t08_synthetic.cjs')
      mongo('db.kg_ingredients.insertMany(' + JSON.stringify(fixture.documents()) + ')')
      receipt.t08Synthetic = { scope: 'Authored fixture records in disposable Mongo only', cases: await fixture.check(request) }
      receipt.checks.t08SyntheticPassed = receipt.t08Synthetic.cases.every(c => c.pass)
    }
    const before = snapshot()
    for (const [id, subject, input, auth, expected] of [
      ['empty', 'fixture-empty', body, true, 'recommendations'],
      ['peanuts', 'fixture-peanuts', body, true, 'constraint_evidence_incomplete'],
      ['missing_profile', 'fixture-absent', body, true, 'allergen_profile_unavailable'],
      ['missing_flags', 'fixture-missing', body, true, 'allergen_profile_unavailable'],
      ['null_flags', 'fixture-null', body, true, 'allergen_profile_unavailable'],
      ['dish_mismatch', 'fixture-empty', { ...body, dishIngredients: ['Garlic'] }, true, 'ingredient_not_in_dish'],
      ['unauthenticated', 'fixture-empty', body, false, 401],
    ]) {
      const r = await request(subject, input, auth)
      const actual = expected === 401 ? r.http : r.data?.status
      receipt.cases.push({ id, http: r.http, status: r.data?.status || null,
        candidateCount: r.data?.candidates?.length ?? null, blocked: r.data?.blockedCount ?? null,
        withheld: r.data?.withheldCount ?? null, expected, pass: actual === expected })
    }
    receipt.checks.readOnlyGraphAndProfiles = before === snapshot()
    receipt.checks.apiCasesPassed = receipt.cases.every(c => c.pass)
    // Intentional writes to the disposable fixture only, after the read-only snapshot.
    receipt.profileUpdateCases = []
    for (const [id, update, expected] of [
      ['unrelated_update', { displayName: 'Fixture Cook' }, 'allergen_profile_unavailable'],
      ['explicit_empty', { allergenFlags: [] }, 'recommendations'],
      ['explicit_peanuts', { allergenFlags: ['Peanuts'] }, 'constraint_evidence_incomplete'],
    ]) {
      const response = await fetch(base + '/api/v1/auth/update', {
        method: 'PUT', headers: { 'Content-Type': 'application/json',
          Authorization: 'Bearer ' + token('fixture-missing') },
        body: JSON.stringify(update), signal: AbortSignal.timeout(10000),
      })
      const check = await request('fixture-missing', body)
      receipt.profileUpdateCases.push({ id, updateHttp: response.status, searchHttp: check.http,
        status: check.data?.status || null, expected,
        pass: response.ok && check.http === 200 && check.data?.status === expected })
    }
    receipt.checks.profileUpdatesPassed = receipt.profileUpdateCases.every(c => c.pass)
    if (process.env.M02_FE_CLONE) {
      receipt.browser = await require('./member_m02_full_app_browser.cjs').runBrowser({
        appBase: base, token: token('fixture-empty'), peanutToken: token('fixture-peanuts'), port: await freePort(),
        diagnosticFile: path.join(temporary, 'fetch-errors.jsonl'),
      })
      if (receipt.browser.assisted) {
        receipt.checks.browserAssistedCompleted = receipt.browser.cases.length === 8 &&
          receipt.browser.cases.every(c => c.recoveryMethod && !['error', 'timeout'].includes(c.outcome))
      } else receipt.checks.browserPositiveAndWithheld =
        receipt.browser.cases.some(c => c.outcome === 'suggestion_visible') &&
        receipt.browser.cases.some(c => c.profile === 'peanuts' && c.outcome === 'constraint_evidence_incomplete') &&
        receipt.browser.cases.every(c => !['error', 'timeout'].includes(c.outcome))
      if (process.env.M02_REVIEW_UNCERTAIN === '1') {
        const reviewed = receipt.browser.cases.filter(c => c.recoveryMethod === 'manual_review_of_model_name')
        receipt.checks.browserManualReviewVerified = reviewed.length > 0 &&
          reviewed.every(c => c.reviewDraftOnly && c.outcome === 'suggestion_visible')
      }
      if (pairEvidenceCheck) {
        const visible = receipt.browser.cases.filter(c => c.outcome === 'suggestion_visible')
        const pairs = visible.flatMap(c => c.pairEvidence || [])
        receipt.checks.browserPairEvidenceVerified = visible.length > 0 &&
          visible.every(c => c.pairEvidence?.length === c.candidates?.length) &&
          pairs.some(p => p.outcome === 'available') &&
          pairs.every(p => p.identityStatus === 'resolved' ? p.outcome === 'available' : p.outcome === 'unresolved')
      }
    }
  } catch (error) {
    receipt.infrastructureError = error.message
    if (created.some(([kind, name]) => kind === 'container' && name === names.app)) {
      // Synthetic configuration only. Keep the short log locally for diagnosis.
      receipt.appLogTail = docker(['logs', '--tail', '30', names.app], true).split('\n')
    }
  } finally {
    for (const [kind, name] of created.reverse()) {
      docker(kind === 'network' ? ['network', 'rm', name] : ['rm', '-f', name], true)
    }
    if (temporary && path.dirname(temporary) === os.tmpdir() && path.basename(temporary).startsWith('ck-member-app-')) {
      fs.rmSync(temporary, { recursive: true, force: true })
    }
  }
  receipt.finishedAtUtc = new Date().toISOString()
  fs.writeFileSync(output, JSON.stringify(receipt, null, 2) + '\n')
  console.log(JSON.stringify({ cases: receipt.cases.length, checks: receipt.checks,
    infrastructureError: receipt.infrastructureError || null, browserCases: receipt.browser.cases?.length || 0 }))
  if (receipt.infrastructureError || !receipt.checks.apiCasesPassed || !receipt.checks.readOnlyGraphAndProfiles || !receipt.checks.profileUpdatesPassed ||
      receipt.checks.browserPositiveAndWithheld === false || receipt.checks.t08SyntheticPassed === false ||
      receipt.checks.browserAssistedCompleted === false || receipt.checks.browserManualReviewVerified === false ||
      receipt.checks.browserPairEvidenceVerified === false) process.exitCode = 2
}

main().catch(error => { console.error(error.message); process.exitCode = 1 })
