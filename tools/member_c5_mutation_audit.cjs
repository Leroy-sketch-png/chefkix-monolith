const { spawn } = require('node:child_process')

// Only for the disposable member_fixture database and its isolated Redis container.
function createMutationAudit({ mongo, docker, redisContainer, hash }) {
  const json = expression => JSON.parse(mongo(expression))
  const snapshotMongo = () => {
    const names = json("JSON.stringify(db.getCollectionNames().filter(n => !n.startsWith('system.')).sort())")
    return Object.fromEntries(names.map(name => {
      const docs = mongo('EJSON.stringify(db.getCollection(' + JSON.stringify(name) + ').find().sort({_id:1}).toArray())')
      return [name, hash(docs)]
    }))
  }
  const redis = args => docker(['exec', redisContainer, 'redis-cli', '--no-auth-warning', '-a', 'fixture-only', ...args])
  const snapshotRedis = () => {
    const keys = JSON.parse(redis(['--json', 'KEYS', '*'])).sort()
    return Object.fromEntries(keys.map(key => {
      // The key is passed as a positional argument, never interpolated into shell code.
      const dump = docker(['exec', redisContainer, 'sh', '-c',
        'redis-cli --no-auth-warning -a fixture-only --raw DUMP "$1" | base64', 'sh', key])
      const ttl = Number(redis(['PTTL', key]))
      return [hash(key), { valueSha256: hash(dump), expiry: ttl === -1 ? 'persistent' : ttl >= 0 ? 'expiring' : 'missing' }]
    }))
  }
  function monitorRedis() {
    const child = spawn('docker', ['exec', redisContainer, 'redis-cli', '--no-auth-warning', '-a', 'fixture-only', 'MONITOR'],
      { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] })
    let buffer = '', ready = false, phase = 'waiting', ended = false, failed = false
    const counts = {}, writes = [], unknown = [], control = []
    const reads = new Set(['GET','MGET','HGET','HGETALL','HKEYS','HVALS','SMEMBERS','LRANGE','ZRANGE',
      'EXISTS','TTL','PTTL','DUMP','KEYS','SCAN','TYPE','PING','INFO','ECHO','AUTH','SELECT','CLIENT','HELLO'])
    const writeCommands = new Set(['SET','SETEX','PSETEX','MSET','MSETNX','DEL','UNLINK','INCR','INCRBY','DECR',
      'DECRBY','HSET','HDEL','HINCRBY','SADD','SREM','LPUSH','RPUSH','LPOP','RPOP','ZADD','ZREM',
      'EXPIRE','PEXPIRE','PERSIST','RENAME','RENAMENX','FLUSHDB','FLUSHALL','EVAL','EVALSHA','MULTI','EXEC'])
    child.stdout.on('data', chunk => {
      buffer += chunk.toString('utf8')
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      for (const raw of lines) {
        const line = raw.trim()
        if (line === 'OK') { ready = true; continue }
        const words = [...line.matchAll(/"([^"]*)"/g)].map(m => m[1])
        const command = words[0]?.toUpperCase()
        if (!command) continue
        if (command === 'ECHO' && words[1] === 'member-c5-control-start') { phase = 'control'; continue }
        if (command === 'ECHO' && words[1] === 'member-c5-control-end') { phase = 'waiting'; continue }
        if (command === 'ECHO' && words[1] === 'member-c5-audit-start') { phase = 'active'; continue }
        if (command === 'ECHO' && words[1] === 'member-c5-audit-end') { phase = 'after'; ended = true; continue }
        if (phase === 'active') {
          counts[command] = (counts[command] || 0) + 1
          if (writeCommands.has(command)) writes.push({ command, keySha256: words[1] ? hash(words[1]) : null })
          else if (!reads.has(command)) unknown.push(command)
        } else if (phase === 'control' && words[1] === 'member-c5-audit-control' && writeCommands.has(command)) {
          control.push(command)
        }
      }
    })
    child.on('error', () => { failed = true })
    child.on('exit', () => { failed = true })
    const wait = async predicate => {
      const deadline = Date.now() + 10000
      while (!predicate()) {
        if (failed || Date.now() > deadline) throw new Error('redis_monitor_unavailable')
        await new Promise(resolve => setTimeout(resolve, 50))
      }
    }
    return {
      async start() {
        await wait(() => ready)
        redis(['ECHO', 'member-c5-control-start'])
        redis(['SET', 'member-c5-audit-control', 'fixture'])
        redis(['DEL', 'member-c5-audit-control'])
        redis(['ECHO', 'member-c5-control-end'])
        redis(['ECHO', 'member-c5-audit-start'])
        await wait(() => phase === 'active' && control.includes('SET') && control.includes('DEL'))
      },
      async finish() {
        try {
          redis(['ECHO', 'member-c5-audit-end'])
          await wait(() => ended)
          return { commandCounts: counts, observedWrites: writes, unknownCommands: unknown,
            positiveControlDetected: true }
        } finally { child.kill() }
      },
      stop() { child.kill() },
    }
  }
  const mark = label => mongo("db.runCommand({find:'user_profiles',filter:{userId:'fixture-empty'},limit:1,comment:" +
    JSON.stringify('member-c5-audit-' + label) + "}); 'ok'")
  let monitor
  async function start() {
    const status = json('JSON.stringify(db.setProfilingLevel(2, {slowms:0}))')
    if (status.ok !== 1) throw new Error('profiler_enable_failed')
    const since = mongo('new Date().toISOString()')
    mark('start')
    monitor = monitorRedis()
    await monitor.start()
    return { since, mongo: snapshotMongo(), redis: snapshotRedis() }
  }
  async function finish(before) {
    const after = { mongo: snapshotMongo(), redis: snapshotRedis() }
    mark('end')
    const redisMonitor = await monitor.finish()
    const query = "const rows=db.getCollection('system.profile').find({ts:{$gte:new Date(" +
      JSON.stringify(before.since) + ")}}).toArray();" +
      "JSON.stringify(rows.map(r=>({op:r.op,ns:r.ns,command:Object.keys(r.command||{})[0]||'',comment:r.command?.comment===" +
      "'member-c5-audit-start'?'start':r.command?.comment==='member-c5-audit-end'?'end':null," +
      "writesPipeline:(r.command?.pipeline||[]).some(x=>x.$out!==undefined||x.$merge!==undefined)})))"
    const rows = json(query)
    const writes = new Set(['insert','update','delete','findAndModify','findandmodify','create','drop',
      'renameCollection','createIndexes','dropIndexes','collMod','bulkWrite','mapReduce','commitTransaction'])
    const writeRows = rows.filter(r => ['insert','update','remove'].includes(r.op) || writes.has(r.command) || r.writesPipeline)
    const reads = new Set(['find','aggregate','getMore','count','distinct','listCollections','listIndexes','collStats','dbStats','ping'])
    const unknownRows = rows.filter(r => !writeRows.includes(r) &&
      (!['query','command','getmore'].includes(r.op) || !reads.has(r.command)))
    const counts = {}
    for (const row of rows) {
      const key = [row.op, row.command, row.ns].join(' / ')
      counts[key] = (counts[key] || 0) + 1
    }
    // A separate, deliberately reverted write proves that profiling detects transient mutations.
    mongo("db.member_audit_control.insertOne({_id:'control'}); db.member_audit_control.deleteOne({_id:'control'}); 'ok'")
    const control = json("JSON.stringify(db.getCollection('system.profile').find({ns:'member_fixture.member_audit_control'}).toArray().map(r=>r.op))")
    mongo("db.member_audit_control.drop(); db.setProfilingLevel(0); 'ok'")
    return {
      redisMonitor, mongoBefore: before.mongo, mongoAfter: after.mongo,
      redisBefore: before.redis, redisAfter: after.redis,
      profileOperationCounts: counts, observedWriteOperations: writeRows.map(r => ({ op: r.op, command: r.command, ns: r.ns })),
      unknownMongoOperations: unknownRows.map(r => ({ op: r.op, command: r.command, ns: r.ns })),
      startMarkerPresent: rows.some(r => r.comment === 'start'), endMarkerPresent: rows.some(r => r.comment === 'end'),
      positiveControlDetected: control.includes('insert') && control.includes('remove'),
    }
  }
  return { start, finish, stop: () => monitor?.stop() }
}
module.exports = { createMutationAudit }
