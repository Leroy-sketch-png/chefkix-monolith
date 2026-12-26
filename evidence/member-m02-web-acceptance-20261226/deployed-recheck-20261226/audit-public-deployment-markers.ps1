$ErrorActionPreference = 'Stop'
$base = [Uri]'https://desktop-buiavs5.tail3c6ec8.ts.net/'
$response = Invoke-WebRequest -Uri ([Uri]::new($base, 'scan')) -TimeoutSec 30
$markers = @('scanYoloDetection', 'scanVisionGuardDetection', 'YOLO suggested:',
    'm02.scan_to_visible', 'm02.graph_open_wait', 'grain_evidence', 'local_vision_guard')
function Get-TextHash([string]$Value) {
    $bytes = [Text.Encoding]::UTF8.GetBytes($Value)
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}
function Get-Markers([string]$Value) {
    @($markers | Where-Object { $Value.Contains($_) })
}
$assets = @()
$matches = [regex]::Matches($response.Content, '(?:src|href)="([^"]+\.js(?:\?[^" ]*)?)"')
$seen = @{}
foreach ($match in $matches) {
    $uri = [Uri]::new($base, [Net.WebUtility]::HtmlDecode($match.Groups[1].Value))
    if ($uri.Scheme -ne $base.Scheme -or $uri.Authority -ne $base.Authority -or
        !$uri.AbsolutePath.StartsWith('/_next/static/') -or $seen.ContainsKey($uri.AbsoluteUri)) { continue }
    $seen[$uri.AbsoluteUri] = $true
    if ($seen.Count -gt 60) { throw 'Unexpected number of public assets' }
    try {
        $asset = Invoke-WebRequest -Uri $uri -TimeoutSec 25
        $assets += @{ path = $uri.AbsolutePath; http = [int]$asset.StatusCode
            textSha256 = Get-TextHash $asset.Content; markers = @(Get-Markers $asset.Content) }
    } catch {
        $assets += @{ path = $uri.AbsolutePath; error = $_.Exception.GetType().Name }
    }
}
$report = @{ recordedUtc = [DateTime]::UtcNow.ToString('o');
    scope = 'Public HTML and same-origin script markers only. No authenticated flow or Git revision attested.'
    scan = @{ http = [int]$response.StatusCode; textSha256 = Get-TextHash $response.Content
        markers = @(Get-Markers $response.Content) }; assets = $assets }
$out = Join-Path $PSScriptRoot 'public-deployment-markers-20261226.json'
$report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $out -Encoding utf8
Write-Output "HTTP $($response.StatusCode); $($assets.Count) public assets checked"
Write-Output "HTML markers: $((Get-Markers $response.Content) -join ', ')"
foreach ($asset in $assets) {
    if ($asset.markers.Count -gt 0) { Write-Output "$($asset.path) : $($asset.markers -join ', ')" }
}
