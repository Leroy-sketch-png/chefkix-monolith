// Observe release-sensitive UI behavior in a real, unmocked browser session.
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import path from 'node:path'

const require = createRequire(import.meta.url)
const { chromium, request } = require('@playwright/test')
const [manifestPath, outputPath] = process.argv.slice(2)
const base = process.env.M02_LIVE_URL
const username = process.env.M02_TEST_USER
const password = process.env.M02_TEST_PASSWORD
if (!manifestPath || !outputPath || !base || !username || !password) throw new Error('Missing authorized test configuration')
const origin = new URL(base)
if (origin.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(origin.hostname)) throw new Error('HTTPS required')
const manifest = JSON.parse((await readFile(manifestPath, 'utf8')).replace(/^\uFEFF/, ''))
const imageManifest = process.env.M02_IMAGE_ASSET_MANIFEST
	? JSON.parse(await readFile(process.env.M02_IMAGE_ASSET_MANIFEST, 'utf8')) : null
const markers = ['scanYoloBoxEvidence', 'scanNoYoloBoxEvidence', 'scanSubstitutionSourceUnavailable',
	'A matching YOLO box is available', 'No matching YOLO box was provided', 'm02.scan_to_visible']
const matchingMarkers = text => markers.filter(marker => text.includes(marker))
const receipt = { recordedUtc: new Date().toISOString(), origin: origin.origin,
	scope: 'Unmocked UI and loaded public assets. Marker absence does not establish a Git revision.', cases: [] }
let api, browser
try {
	api = await request.newContext({ baseURL: origin.origin })
	const login = await api.post('/api/v1/auth/login', { data: { emailOrUsername: username, password } })
	const token = (await login.json()).data?.accessToken
	if (!login.ok() || !token) throw new Error('Test login failed')
	const me = await api.get('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } })
	const profile = (await me.json()).data
	const user = profile?.user ?? profile
	if (!me.ok() || !user?.userId) throw new Error('Test profile unavailable')
	const storageState = await api.storageState()
	browser = await chromium.launch(process.env.M02_BROWSER_EXECUTABLE ? { executablePath: process.env.M02_BROWSER_EXECUTABLE } : {})
	const selected = (process.env.M02_PROBE_CASES ?? 'LEMON-01,CHICKEN-01,RICE-01').split(',')
	for (const item of manifest.cases.filter(c => selected.includes(c.id))) {
		const row = { id: item.id, assets: [] }
		receipt.cases.push(row)
		const image = path.resolve(path.dirname(manifestPath), item.file)
		row.imageSha256 = createHash('sha256').update(await readFile(image)).digest('hex')
		if (row.imageSha256 !== item.sha256.toLowerCase()) throw new Error('Image hash mismatch')
		const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, storageState, serviceWorkers: 'block' })
		try {
			await context.addCookies([{ name: 'NEXT_LOCALE', value: 'en', url: origin.origin }])
			await context.addInitScript(({ token, user }) => {
				localStorage.setItem('auth-storage', JSON.stringify({ state: { isAuthenticated: true, accessToken: token,
					user, isLoading: false, isHydrated: true }, version: 0 }))
				localStorage.setItem('accessToken', token)
			}, { token, user })
			const page = await context.newPage()
			const assetReads = []
			page.on('response', response => {
				const u = new URL(response.url())
				if (u.origin !== origin.origin || !u.pathname.startsWith('/_next/static/') || !u.pathname.endsWith('.js')) return
				assetReads.push(response.body().then(bytes => ({ path: decodeURIComponent(u.pathname),
					sha256: createHash('sha256').update(bytes).digest('hex'),
					markers: matchingMarkers(bytes.toString('utf8')) })).catch(() => null))
			})
			const pageResponse = await page.goto(origin.origin + '/scan', { waitUntil: 'domcontentloaded', timeout: 90000 })
			row.htmlMarkers = matchingMarkers((await pageResponse.body()).toString('utf8'))
			await page.getByRole('checkbox', { name: 'Scan one ingredient' }).check({ timeout: 30000 })
			const detecting = page.waitForResponse(r => new URL(r.url()).pathname === '/api/ingredient-detection', { timeout: 90000 })
			detecting.catch(() => {})
			await page.getByTestId('ingredient-scanner-file-input').setInputFiles(image)
			const detection = await detecting
			const body = await detection.json()
			row.detectionHttp = detection.status()
			row.responseMethods = (body.data?.detections ?? []).map(d => ({ name: d.name, method: d.method ?? null,
				matchingBox: d.detectorEvidence?.method === 'yolo' && d.detectorEvidence?.name?.toLowerCase() === d.name?.toLowerCase() }))
			const confirming = page.getByRole('button', { name: new RegExp(`^Confirm ${item.label} and show substitutes$`, 'i') })
			await confirming.waitFor({ state: 'visible', timeout: 15000 })
			row.matchingBoxLabelVisible = await page.getByText(/A matching YOLO box is available/i).first().isVisible()
			row.noBoxLabelVisible = await page.getByText(/No matching YOLO box was provided/i).first().isVisible()
			const querying = page.waitForResponse(r => new URL(r.url()).pathname === '/api/photo-intelligence/photo-substitutions', { timeout: 60000 })
			querying.catch(() => {})
			await confirming.click()
			const graph = await querying
			const result = (await graph.json()).data ?? {}
			row.graphStatus = result.status
			row.candidates = (result.candidates ?? []).map(c => ({ name: c.alternative, resolved: c.targetResolved,
				sourceCount: (c.contextSources ?? []).length }))
			const root = page.getByTestId('scan-graph-results')
			await root.waitFor({ state: 'visible', timeout: 20000 })
			await page.waitForFunction(() => Boolean(document.querySelector('[data-testid="scan-graph-results"] > div')), null, { timeout: 20000 })
			row.displayedCards = await root.locator('ul > li').count()
			row.statusTexts = await root.getByRole('status').allTextContents()
			const assets = await Promise.all(assetReads)
			row.assetReadCount = assets.filter(Boolean).length
			row.assetReadFailures = assets.filter(a => !a).length
			row.assets = assets.filter(a => a?.markers.length)
			if (imageManifest) {
				const present = assets.filter(Boolean)
				const matches = present.filter(a => imageManifest.files[a.path] === a.sha256)
				const mismatches = present.filter(a => imageManifest.files[a.path] && imageManifest.files[a.path] !== a.sha256)
				row.imageComparison = { image: imageManifest.image, matching: matches.length,
					mismatched: mismatches.map(a => a.path), absentFromImage: present.filter(a => !imageManifest.files[a.path]).map(a => a.path),
					matchingMarkerAssets: matches.filter(a => a.markers.length).map(({ path, sha256, markers }) => ({ path, sha256, markers })) }
			}
		} finally { await context.close() }
	}
} finally {
	await browser?.close()
	await api?.dispose()
	await writeFile(outputPath, JSON.stringify(receipt, null, 2) + '\n')
}
console.log(JSON.stringify(receipt.cases.map(({ id, matchingBoxLabelVisible, noBoxLabelVisible, displayedCards, assets }) =>
	({ id, matchingBoxLabelVisible, noBoxLabelVisible, displayedCards, assetMarkers: [...new Set(assets.flatMap(a => a.markers))] }))))
