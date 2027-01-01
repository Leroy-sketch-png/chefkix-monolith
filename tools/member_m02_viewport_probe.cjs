// Injected only by the local M-02 browser runner. No network or storage writes.
function installViewportProbe() {
  const selector = '[data-testid="scan-graph-results"] > div > ul > li > p:first-child'
  const state = {
    submitted: false, confirmationMs: null, graphClickMs: null, optionDomMs: null,
    candidateDomMs: null, firstViewportVisibleMs: null, automatedScroll: false,
    graphReadyDomMs: null, excludedInteractionMs: null, estimatedMachineVisibleMs: null,
  }
  let start = null
  let pendingFrame = false
  let previousCandidate = null
  let previousOption = null
  let previousGraph = null
  const optionSelector = 'input[aria-label^="Use "][aria-label$=" in recipe search"]'
  const graphSelector = 'button[aria-label^="Find graph options for "]'
  const elapsed = () => Math.round(performance.now() - start)
  const visibleAtViewport = element => {
    if (!element?.isConnected || document.visibilityState !== 'visible') return false
    const style = getComputedStyle(element)
    if (style.visibility !== 'visible' || style.display === 'none' || Number(style.opacity) === 0) return false
    const r = element.getBoundingClientRect()
    const left = Math.max(0, r.left), right = Math.min(innerWidth, r.right)
    const top = Math.max(0, r.top), bottom = Math.min(innerHeight, r.bottom)
    if (right <= left || bottom <= top) return false
    const hit = document.elementFromPoint((left + right) / 2, (top + bottom) / 2)
    return hit === element || element.contains(hit)
  }
  const check = () => {
    if (start === null || state.firstViewportVisibleMs !== null) return
    const option = document.querySelector(optionSelector)
    if (state.optionDomMs === null && option && option !== previousOption) {
      state.optionDomMs = elapsed()
    }
    const graph = document.querySelector(graphSelector)
    if (state.confirmationMs !== null && state.graphReadyDomMs === null && graph && graph !== previousGraph) {
      state.graphReadyDomMs = elapsed()
    }
    const candidate = document.querySelector(selector)
    if (!candidate || candidate === previousCandidate) return
    if (state.candidateDomMs === null) state.candidateDomMs = elapsed()
    if (pendingFrame) return
    pendingFrame = true
    requestAnimationFrame(() => requestAnimationFrame(() => {
      pendingFrame = false
      const current = document.querySelector(selector)
      if (current !== previousCandidate && start !== null &&
          state.firstViewportVisibleMs === null && visibleAtViewport(current)) {
        state.firstViewportVisibleMs = elapsed()
        const { optionDomMs, confirmationMs, graphReadyDomMs, graphClickMs, firstViewportVisibleMs } = state
        if ([optionDomMs, confirmationMs, graphReadyDomMs, graphClickMs].every(Number.isFinite) &&
            optionDomMs <= confirmationMs && confirmationMs <= graphReadyDomMs &&
            graphReadyDomMs <= graphClickMs && graphClickMs <= firstViewportVisibleMs) {
          state.excludedInteractionMs = (confirmationMs - optionDomMs) + (graphClickMs - graphReadyDomMs)
          state.estimatedMachineVisibleMs = firstViewportVisibleMs - state.excludedInteractionMs
        }
      }
    }))
  }
  document.addEventListener('change', event => {
    const el = event.target
    if (!(el instanceof HTMLInputElement)) return
    if (el.matches('[data-testid="ingredient-scanner-file-input"]') && el.files?.length) {
      previousCandidate = document.querySelector(selector)
      previousOption = document.querySelector(optionSelector)
      previousGraph = document.querySelector(graphSelector)
      start = performance.now()
      Object.assign(state, {
        submitted: true, confirmationMs: null, graphClickMs: null, optionDomMs: null,
        candidateDomMs: null, firstViewportVisibleMs: null, automatedScroll: false,
        graphReadyDomMs: null, excludedInteractionMs: null, estimatedMachineVisibleMs: null,
      })
      check()
    } else if (start !== null && el.checked &&
        el.matches('input[aria-label^="Use "][aria-label$=" in recipe search"]')) {
      state.confirmationMs = elapsed()
      check()
    }
  }, true)
  window.addEventListener('scroll', check, true)
  window.addEventListener('resize', check)
  document.addEventListener('visibilitychange', check)
  document.addEventListener('click', event => {
    if (start !== null && event.target instanceof Element &&
        event.target.closest('button[aria-label^="Find graph options for "]')) {
      state.graphClickMs = elapsed()
    }
  }, true)
  new MutationObserver(check).observe(document, { childList: true, subtree: true, attributes: true })
  window.__memberM02ViewportTiming = state
}

async function readViewportTiming(page) {
  return page.evaluate(() => window.__memberM02ViewportTiming
    ? { ...window.__memberM02ViewportTiming } : null)
}

async function awaitViewportCandidate(page, candidate) {
  const inViewport = await candidate.evaluate(el => {
    const r = el.getBoundingClientRect()
    return r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth
  })
  if (!inViewport) {
    await page.evaluate(() => { window.__memberM02ViewportTiming.automatedScroll = true })
    await candidate.scrollIntoViewIfNeeded()
  }
  await page.waitForFunction(() => typeof window.__memberM02ViewportTiming?.firstViewportVisibleMs === 'number',
    null, { timeout: 5000 })
  return readViewportTiming(page)
}

module.exports = { installViewportProbe, readViewportTiming, awaitViewportCandidate }
