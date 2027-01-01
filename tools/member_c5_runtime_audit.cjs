// Audit C5 T-03/T-09 on a packaged application in a disposable network.
// Approved local artifacts are copied only to the temporary container. No rows or tokens are recorded.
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
  return Object.fromEntries(['kg_ingredients', 'kg_techniques', 'user_profiles'].map(name => [name,
    hash(mongo('EJSON.stringify(db.getCollection(' + JSON.stringify(name) + ').find().sort({_id:1}).toArray())'))]))
}
async function main() {
  if (!output || !path.isAbsolute(output) || !fs.existsSync(jar)) throw new Error('absolute_output_and_packaged_jar_required')
  const receipt = { startedAtUtc: new Date().toISOString(), jarSha256: hash(fs.readFileSync(jar)),
    scope: 'Packaged Spring Boot, synthetic JWT/profile, isolated Mongo and local pinned artifacts',
    observations: {}, checks: {} }
  const artifacts = {
    foodb: process.env.MEMBER_FOODB_BUNDLE,
    archive: process.env.MEMBER_FOODB_ARCHIVE,
    t395: process.env.MEMBER_T395_BUNDLE,
    crosswalk: process.env.MEMBER_CROSSWALK,
  }
  for (const value of Object.values(artifacts)) {
    if (!value || !path.isAbsolute(value) || !fs.existsSync(value)) throw new Error('absolute_artifact_paths_required')
  }
  const fileHash = file => hash(fs.readFileSync(file))
  receipt.manifests = {
    foodb: fileHash(path.join(artifacts.foodb, 'manifest.json')),
    t395: fileHash(path.join(artifacts.t395, 'manifest.json')),
    crosswalk: fileHash(artifacts.crosswalk),
  }
  if (receipt.manifests.foodb !== 'a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f' ||
      receipt.manifests.t395 !== 'ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1' ||
      receipt.manifests.crosswalk !== 'c3cbfc549d467af14b19917b0a54f9497e20b6a36a4556744d695b8b6a0312d2') {
    throw new Error('artifact_pin_mismatch')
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
      APP_TYPESENSE_STARTUP_SYNC_ENABLED: 'false', GRAPH_EVIDENCE_ENABLED: 'true',
      GRAPH_EVIDENCE_BUNDLE_PATH: '/tmp/member-t395',
      GRAPH_EVIDENCE_EXPECTED_MANIFEST_SHA256: receipt.manifests.t395,
      GRAPH_EVIDENCE_CROSSWALK_PATH: '/tmp/member-crosswalk.json',
      GRAPH_EVIDENCE_CROSSWALK_SHA256: receipt.manifests.crosswalk,
      CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_ENABLED: 'true',
      CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_BUNDLE_PATH: '/tmp/member-foodb',
      CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_SOURCE_ARCHIVE_PATH: '/tmp/member-foodb.zip',
      CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_EXPECTED_MANIFEST_SHA256: receipt.manifests.foodb,
      AI_SERVICE_URL: 'http://127.0.0.1:1', LOGGING_FILE_NAME: '/tmp/member-app.log',
    }
    docker(['create', '--pull', 'never', '--name', names.app, '--network', names.network, '-w', '/app',
      ...Object.entries(env).flatMap(([k,v]) => ['-e', k + '=' + v]),
      'maven:3.9.9-eclipse-temurin-21', 'java', '-jar', '/app.jar']); created.push(['container', names.app])
    docker(['cp', jar, names.app + ':/app.jar'])
    docker(['cp', keyPath, names.app + ':/public.pem'])
    for (const [source, destination] of [[artifacts.foodb, '/tmp/member-foodb'],
      [artifacts.archive, '/tmp/member-foodb.zip'], [artifacts.t395, '/tmp/member-t395'],
      [artifacts.crosswalk, '/tmp/member-crosswalk.json']]) {
      docker(['cp', source, names.app + ':' + destination])
    }
    if (process.env.MEMBER_T395_TAMPER === '1') {
      const altered = path.join(temporary, 'manifest-tampered.json')
      fs.writeFileSync(altered, Buffer.concat([fs.readFileSync(path.join(artifacts.t395, 'manifest.json')), Buffer.from(' ')]))
      receipt.tamperedManifestSha256 = fileHash(altered)
      docker(['cp', altered, names.app + ':/tmp/member-t395/manifest.json'])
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
    async function get(route) {
      const response = await fetch(base + '/api/v1' + route, {
        headers: { Authorization: 'Bearer ' + token('fixture-empty'), Accept: 'application/json' },
        signal: AbortSignal.timeout(90000),
      })
      const body = await response.json()
      return { http: response.status, body: body.data ?? body }
    }
    await until(async () => (await get('/knowledge/ingredients/milk/substitutions')).http === 200,
      180000, 'application')
    if (process.env.MEMBER_T395_TAMPER === '1') {
      const pair = await get('/graph/evidence?sourceIngredientId=726&candidateIngredientId=1351')
      const snapshot = await get('/graph/evidence/snapshot?centerIngredientId=1&depth=0&limit=1')
      const summarize = r => ({ http: r.http, state: r.body.status,
        integrity: r.body.artifactIntegrity?.status, expected: r.body.artifactIntegrity?.expectedSha256,
        hasEvidence: Boolean(r.body.evidence || r.body.snapshot) })
      receipt.observations = { pair: summarize(pair), snapshot: summarize(snapshot) }
      receipt.checks = { tamperRefused: Object.values(receipt.observations).every(r =>
        r.http === 503 && r.state === 'REFUSED' && r.integrity === 'INVALID' &&
        r.expected === receipt.manifests.t395 && !r.hasEvidence) }
    } else {
    const routes = {
      suggestions: '/knowledge/ingredients/milk/substitutions',
      legacyGraph: '/knowledge/graph?root=milk&depth=1&limit=25',
      snapshot: '/graph/evidence/snapshot?centerIngredientId=1&depth=0&limit=1',
      pair: '/graph/evidence?sourceIngredientId=726&candidateIngredientId=1351',
      productSearch: '/knowledge/product/foods?q=butter&limit=10',
      productFood: '/knowledge/product/foods/667/compounds',
    }
    const observe = async route => {
      const { http, body } = await get(route)
      return { http, sha256: hash(JSON.stringify(body)), state: body.status || null,
        itemCount: Array.isArray(body) ? body.length : null,
        nodeCount: Array.isArray(body.nodes) ? body.nodes.length : null,
        edgeCount: Array.isArray(body.edges) ? body.edges.length : null,
        integrity: body.artifactIntegrity?.status || null,
        observedManifest: body.artifactIntegrity?.observedSha256 || body.provenance?.manifestSha256 || null,
        snapshotManifest: body.snapshot?.provenance?.manifestSha256 || null }
    }
    const mutationAudit = process.env.MEMBER_C5_FULL_MUTATION_AUDIT === '1'
      ? require('./member_c5_mutation_audit.cjs').createMutationAudit({ mongo, docker, redisContainer: names.redis, hash })
      : null
    const mutationBefore = await mutationAudit?.start()
    const domainBefore = snapshot()
    const unknown = await get('/graph/evidence?sourceIngredientId=999999999&candidateIngredientId=1351')
    receipt.unknownIdentity = { http: unknown.http, state: unknown.body.status,
      reason: unknown.body.unavailableReason, identity: unknown.body.identityResolution?.status,
      hasEvidence: Boolean(unknown.body.evidence) }
    const before = {}
    for (const key of ['suggestions', 'legacyGraph']) before[key] = await observe(routes[key])
    const reads = {}
    for (const [key, route] of Object.entries(routes)) reads[key] = await observe(route)
    if (process.env.MEMBER_FE_CLONE) {
      receipt.browser = await require('./member_c5_browser_audit.cjs').runBrowser({
        appBase: base, token: token('fixture-empty'), port: await freePort(), manifests: receipt.manifests,
      })
    }
    const after = {}
    for (const key of ['suggestions', 'legacyGraph']) after[key] = await observe(routes[key])
    const domainAfter = snapshot()
    if (mutationAudit) receipt.mutationAudit = await mutationAudit.finish(mutationBefore)
    receipt.observations = { before, reads, after, domainBefore, domainAfter }
    receipt.checks = {
      allReads200: Object.values(reads).every(r => r.http === 200),
      unknownIdentityRefused: receipt.unknownIdentity.http === 503 && receipt.unknownIdentity.state === 'UNAVAILABLE' &&
        receipt.unknownIdentity.reason === 'IDENTITY_UNKNOWN' && receipt.unknownIdentity.identity === 'UNKNOWN' &&
        !receipt.unknownIdentity.hasEvidence,
      nonemptyLegacyBaseline: before.suggestions.itemCount > 0 && before.legacyGraph.nodeCount > 1 && before.legacyGraph.edgeCount > 0,
      t395ManifestVerified: reads.snapshot.integrity === 'VERIFIED' &&
        reads.snapshot.observedManifest === receipt.manifests.t395 && reads.snapshot.snapshotManifest === receipt.manifests.t395 &&
        reads.pair.integrity === 'VERIFIED' && reads.pair.observedManifest === receipt.manifests.t395 &&
        reads.snapshot.state === 'AVAILABLE' && reads.pair.state === 'AVAILABLE',
      foodbManifestVerified: reads.productSearch.observedManifest === receipt.manifests.foodb &&
        reads.productFood.observedManifest === receipt.manifests.foodb,
      suggestionsUnchanged: before.suggestions.http === 200 && before.suggestions.sha256 === after.suggestions.sha256 &&
        before.suggestions.sha256 === reads.suggestions.sha256,
      legacyGraphUnchanged: before.legacyGraph.http === 200 && before.legacyGraph.sha256 === after.legacyGraph.sha256 &&
        before.legacyGraph.sha256 === reads.legacyGraph.sha256,
      domainUnchanged: JSON.stringify(domainBefore) === JSON.stringify(domainAfter),
    }
    if (receipt.mutationAudit) {
      const audit = receipt.mutationAudit
      receipt.checks.allMongoCollectionsUnchanged = JSON.stringify(audit.mongoBefore) === JSON.stringify(audit.mongoAfter)
      receipt.checks.noObservedMongoWrites = audit.startMarkerPresent && audit.endMarkerPresent &&
        audit.positiveControlDetected && audit.observedWriteOperations.length === 0 && audit.unknownMongoOperations.length === 0
      receipt.checks.redisStateUnchanged = JSON.stringify(audit.redisBefore) === JSON.stringify(audit.redisAfter)
      receipt.checks.noObservedRedisWrites = audit.redisMonitor.positiveControlDetected &&
        audit.redisMonitor.observedWrites.length === 0 && audit.redisMonitor.unknownCommands.length === 0
    }
    if (receipt.browser) receipt.checks.browserHashesVisible = receipt.browser.t395.localPanelVisible &&
      receipt.browser.foodb.explorerFooterVisible
    }
  } catch (error) {
    receipt.infrastructureError = error.message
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
  console.log(JSON.stringify({ checks: receipt.checks, infrastructureError: receipt.infrastructureError || null }))
  const expectedChecks = process.env.MEMBER_T395_TAMPER === '1' ? 1 : (process.env.MEMBER_FE_CLONE ? 9 : 8)
  const mutationChecks = process.env.MEMBER_C5_FULL_MUTATION_AUDIT === '1' && process.env.MEMBER_T395_TAMPER !== '1' ? 4 : 0
  if (receipt.infrastructureError || Object.values(receipt.checks).length !== expectedChecks + mutationChecks ||
      !Object.values(receipt.checks).every(Boolean)) process.exitCode = 2
}

main().catch(error => { console.error(error.message); process.exitCode = 1 })
