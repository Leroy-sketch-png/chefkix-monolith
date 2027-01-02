// Run with mongosh. CKI_APPLY=1 enables writes. Default is a read-only preview.
// CKI_CATALOG_PATH must point to the v2 draft JSON. Use the chefkix database.
const fs = require('fs');

const catalog = JSON.parse(fs.readFileSync(process.env.CKI_CATALOG_PATH, 'utf8'));
if (catalog.schema !== 'chefkix.ingredient-identity-draft.v2')
  throw new Error('Unexpected catalog schema');
const normalize = value => String(value ?? '').trim().replace(/\s+/gu, ' ').toLowerCase().normalize('NFC');
const bindings = new Map();
const ids = new Set(catalog.identities.map(row => row.id));
for (const row of catalog.graphBindings) {
  const key = normalize(row.graphName);
  if (!key || bindings.has(key) || !ids.has(row.ckiId) || !/^CKI-\d{4}$/.test(row.ckiId))
    throw new Error('Invalid binding');
  bindings.set(key, row);
}
if (!bindings.size || bindings.size !== catalog.graphBindings.length
    || ids.size !== catalog.identities.length) throw new Error('Unexpected catalog size');
const collection = db.getSiblingDB('chefkix').getCollection('kg_ingredients');
if (process.env.CKI_APPLY === '1' && db.getSiblingDB('chefkix').getCollection('kg_graph_release').findOne({ _id: 'active' }))
  throw new Error('Published graph is active. Use the versioned graph release migration.');
const nodes = collection.find().toArray();
if (process.env.CKI_SNAPSHOT === '1') {
  print(EJSON.stringify(nodes));
  quit(0);
}
const names = new Map();
const ambiguous = new Set();
function register(name, node) {
  const key = normalize(name);
  if (!key) return;
  const old = names.get(key);
  if (old && String(old._id) !== String(node._id)) ambiguous.add(key);
  else names.set(key, node);
}
for (const node of nodes) register(node.canonicalName, node);
const canonical = new Set(names.keys());
for (const node of nodes)
  for (const alias of node.aliases ?? [])
    if (!canonical.has(normalize(alias))) register(alias, node);

const operations = [];
let boundNodes = 0, boundEdges = 0, skipped = 0;
for (const node of nodes) {
  const binding = bindings.get(normalize(node.canonicalName));
  if (!binding || (node.ckiId != null && node.ckiId !== binding.ckiId)) { skipped++; continue; }
  boundNodes++;
  const set = {};
  const guard = { _id: node._id, canonicalName: node.canonicalName };
  if (node.ckiId !== binding.ckiId || node.ckiStatus !== binding.status) {
    set.ckiId = binding.ckiId;
    set.ckiStatus = binding.status;
  }
  for (const [index, edge] of (node.substitutions ?? []).entries()) {
    if (!edge?.alternative) continue;
    const key = normalize(edge.alternative);
    const target = ambiguous.has(key) || !canonical.has(key) ? null : names.get(key);
    const targetBinding = target && bindings.get(normalize(target.canonicalName));
    if (!targetBinding || (target.ckiId != null && target.ckiId !== targetBinding.ckiId)
        || (edge.alternativeCkiId != null && edge.alternativeCkiId !== targetBinding.ckiId)) {
      skipped++; continue;
    }
    boundEdges++;
    if (edge.alternativeCkiId !== targetBinding.ckiId || edge.alternativeCkiStatus !== targetBinding.status) {
      set['substitutions.' + index + '.alternativeCkiId'] = targetBinding.ckiId;
      set['substitutions.' + index + '.alternativeCkiStatus'] = targetBinding.status;
      guard['substitutions.' + index + '.alternative'] = edge.alternative;
    }
  }
  if (Object.keys(set).length) operations.push({ updateOne: { filter: guard, update: { $set: set } } });
}
let modified = 0;
if (process.env.CKI_APPLY === '1' && operations.length)
  modified = collection.bulkWrite(operations, { ordered: true }).modifiedCount;
print(JSON.stringify({ mode: process.env.CKI_APPLY === '1' ? 'apply' : 'preview',
  nodes: nodes.length, boundNodes, boundEdges, skipped, pendingDocuments: operations.length, modified }));
