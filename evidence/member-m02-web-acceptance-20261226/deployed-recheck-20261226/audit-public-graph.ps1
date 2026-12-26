$ErrorActionPreference = 'Stop'
$base = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
$paths = @('/api/v1/knowledge/ingredients?q=chicken', '/api/v1/knowledge/ingredients?q=rice',
    '/api/v1/knowledge/ingredients/chicken/substitutions', '/api/v1/knowledge/ingredients/rice/substitutions',
    '/api/v1/knowledge/graph?root=chicken&depth=1&limit=50', '/api/v1/knowledge/graph?root=rice&depth=1&limit=50')
$checks = @()
foreach ($path in $paths) {
    try {
        $response = Invoke-WebRequest -Uri ($base + $path) -TimeoutSec 30 -SkipHttpErrorCheck
        $row = @{ path = $path; http = [int]$response.StatusCode }
        if ($response.StatusCode -eq 200) {
            $body = $response.Content | ConvertFrom-Json -Depth 50
            $data = $body.data
            $row.success = $body.success
            if ($data -is [Array]) {
                $row.count = $data.Count
                $row.names = @($data | ForEach-Object { $_.name } | Where-Object { $_ } | Select-Object -First 25)
            } elseif ($null -ne $data) {
                $row.fields = @($data.PSObject.Properties.Name)
                foreach ($field in @('nodes', 'edges', 'candidates', 'substitutions')) {
                    if ($data.PSObject.Properties.Name -contains $field) { $row[($field + 'Count')] = @($data.$field).Count }
                }
            }
        }
    } catch { $row = @{ path = $path; error = $_.Exception.GetType().Name } }
    $checks += $row
}
$report = @{ recordedUtc = [DateTime]::UtcNow.ToString('o');
    scope = 'Unauthenticated read-only graph requests. No image inference or UI acceptance.'; checks = $checks }
$report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'public-graph-check-20261226.json') -Encoding utf8
$checks | ForEach-Object { Write-Output "$($_.path) HTTP $($_.http)" }
