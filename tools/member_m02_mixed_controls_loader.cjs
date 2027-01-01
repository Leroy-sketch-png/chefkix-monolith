// Frozen exploratory controls. Exclude exact duplicates before any inference.
const fs = require('node:fs')
const path = require('node:path')
const { createHash } = require('node:crypto')
const HASH = 'ab27d7ec53ec87b8b9e01dd4dd64751f62346153d4d0e2349cac1f0141409556'
const hash = bytes => createHash('sha256').update(bytes).digest('hex')

function loadMixedControls(root) {
  const bytes = fs.readFileSync(path.join(root, 'evidence', 'member-m02-mixed-controls-manifest-20261215.json'))
  if (hash(bytes) !== HASH) throw new Error('mixed_manifest_hash_mismatch')
  const manifest = JSON.parse(bytes)
  if (manifest.rows.length !== 10 || new Set(manifest.rows.map(r => r.caseId)).size !== 10) {
    throw new Error('invalid_mixed_cohort')
  }
  const cases = manifest.rows.map(row => {
    if (!/^CONTROL-(0[1-9]|10)$/.test(row.caseId) || row.file !== row.caseId + '.jpg' ||
        !['oos', 'mixed'].includes(row.proposedGroup)) throw new Error('invalid_mixed_row')
    const imagePath = path.join(root, 'evidence', 'local-only', 'm02-mixed-controls-20261215', 'images', row.file)
    if (hash(fs.readFileSync(imagePath)) !== row.sha256) throw new Error('mixed_image_hash_mismatch')
    return { case_id: row.caseId, imagePath, sha256: row.sha256, control_group: row.proposedGroup,
      expected_present_supported_classes: row.visibleSupported.join(';'),
      uncertain_supported_classes: row.uncertainSupported.join(';'),
      excludedExactDuplicateOf: row.excludedExactDuplicateOf }
  }).filter(row => !row.excludedExactDuplicateOf)
  if (cases.length !== 9) throw new Error('unexpected_mixed_exclusions')
  return cases
}

module.exports = { loadMixedControls, HASH }
