const { performance } = require('node:perf_hooks')

// Exercise the actual disclosure controls after the primary suggestion timing.
async function inspectPairEvidence(page, candidates) {
  const panel = page.getByTestId('scan-graph-results')
  const cards = panel.locator('ul').first().locator(':scope > li')
  if (await cards.count() !== candidates.length) throw new Error('pair_card_count_mismatch')
  const results = []
  for (let index = 0; index < candidates.length; index++) {
    const candidate = candidates[index]
    const card = cards.nth(index)
    const identity = candidate.productGraphIdentity
    const entry = { alternative: candidate.alternative, identityStatus: identity?.status ?? 'missing',
      originalFoodId: identity?.originalFoodId ?? null, candidateFoodId: identity?.candidateFoodId ?? null }
    const button = card.getByRole('button', { name: 'Check shared compounds' })
    if (identity?.status !== 'resolved') {
      if (await button.count()) throw new Error('unresolved_pair_action')
      await card.getByText('Exact FooDB IDs are not resolved for both foods; no compound comparison was made.').waitFor()
      results.push({ ...entry, outcome: 'unresolved' })
      continue
    }
    const responses = []
    const observe = response => {
      const match = new URL(response.url()).pathname.match(/^\/api\/v1\/knowledge\/product\/foods\/(\d+)\/compounds$/)
      if (match) responses.push({ foodId: match[1], http: response.status() })
    }
    page.on('response', observe)
    const start = performance.now()
    try {
      await button.click()
      const detail = card.getByTestId('photo-substitution-pair-evidence')
      await detail.waitFor()
      await detail.getByText('Checking the two pinned source records…').waitFor({ state: 'hidden' })
      const text = await detail.textContent()
      const count = text.match(/(\d+) shared compound relations? in this export\./)
      const unavailable = text.includes('The two source records or their matching graph manifest could not be verified.')
      const noShared = text.includes('No shared eligible compound relations were found in this export.')
      if (!count && !unavailable && !noShared) throw new Error('unknown_pair_evidence_state')
      const outcome = count || noShared ? 'available' : 'unavailable'
      if (outcome === 'available') {
        if (!text.includes('a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f') ||
            !text.includes('Presence overlap does not establish quantity, cooking suitability, or allergen safety.')) {
          throw new Error('pair_provenance_or_boundary_missing')
        }
        const ids = responses.filter(r => r.http === 200).map(r => r.foodId).sort()
        if (JSON.stringify(ids) !== JSON.stringify([identity.originalFoodId, identity.candidateFoodId].sort())) {
          throw new Error('pair_response_ids_mismatch')
        }
      }
      results.push({ ...entry, outcome, sharedCount: count ? Number(count[1]) : noShared ? 0 : null,
        elapsedMs: Math.round(performance.now() - start), responses })
      await card.getByRole('button', { name: 'Hide compound details' }).click()
    } finally {
      page.off('response', observe)
    }
  }
  return results
}

module.exports = { inspectPairEvidence }
