$ErrorActionPreference = 'Stop'
$base = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
$rows = foreach ($name in @('chicken', 'rice')) {
    $response = Invoke-RestMethod -Uri "$base/api/v1/knowledge/ingredients/$name" -TimeoutSec 30
    $item = $response.data
    [pscustomobject]@{
        query = $name
        name = $item.name
        canonicalName = $item.canonicalName
        category = $item.category
        commonUnits = @($item.commonUnits)
        allergenFlags = @($item.allergenFlags)
        isCommon = $item.isCommon
        substitutions = @($item.substitutions | Select-Object alternative, context, ratio, culinaryUses, techniqueEvidence)
    }
}
[pscustomobject]@{
    recordedUtc = [DateTime]::UtcNow.ToString('o')
    scope = 'Public ingredient records only. This response does not attest the deployed Git revision.'
    records = @($rows)
} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'public-identities-20261226.json') -Encoding utf8
