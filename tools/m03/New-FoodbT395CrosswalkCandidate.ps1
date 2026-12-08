param(
    [string]$FooDbArchive = "C:\Users\Windows\Downloads\member-local-data-kit-20261208\foodb\source\foodb_2020_04_07_json.zip",
    [string]$T395Bundle = "C:\Users\Windows\Downloads\member-t395-graph-evidence-addon-20261208\graph_eval_v4_clean",
    [string]$OutputPath = "C:\Users\Windows\Downloads\chefkix-monolith\evidence\local-only\foodb-t395-crosswalk-candidate-20261208.json"
)

$ErrorActionPreference = 'Stop'
$expectedArchiveSha = '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c'
$expectedFoodJsonSha = 'c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e'
$expectedT395ManifestSha = 'ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1'
$archiveSha = (Get-FileHash -LiteralPath $FooDbArchive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($archiveSha -ne $expectedArchiveSha) { throw "FooDB archive pin mismatch: $archiveSha" }

Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::OpenRead($FooDbArchive)
try {
    $entry = @($zip.Entries | Where-Object { $_.FullName -match '(^|/)Food\.json$' })
    if ($entry.Count -ne 1) { throw "Expected one Food.json entry; found $($entry.Count)" }
    $foodStream = $entry[0].Open()
    try {
        $memory = New-Object System.IO.MemoryStream
        $foodStream.CopyTo($memory)
        $foodBytes = $memory.ToArray()
        $memory.Dispose()
    } finally { $foodStream.Dispose() }
} finally { $zip.Dispose() }

$sha = [System.Security.Cryptography.SHA256]::Create()
try { $foodJsonSha = [System.BitConverter]::ToString($sha.ComputeHash($foodBytes)).Replace('-', '').ToLowerInvariant() }
finally { $sha.Dispose() }
if ($foodJsonSha -ne $expectedFoodJsonSha) { throw "FooDB Food.json pin mismatch: $foodJsonSha" }

$manifestPath = Join-Path $T395Bundle 'manifest.json'
$manifestBytes = [System.IO.File]::ReadAllBytes($manifestPath)
$sha = [System.Security.Cryptography.SHA256]::Create()
try { $t395ManifestSha = [System.BitConverter]::ToString($sha.ComputeHash($manifestBytes)).Replace('-', '').ToLowerInvariant() }
finally { $sha.Dispose() }
if ($t395ManifestSha -ne $expectedT395ManifestSha) { throw "T395 manifest pin mismatch: $t395ManifestSha" }
$manifest = [System.Text.Encoding]::UTF8.GetString($manifestBytes) | ConvertFrom-Json

foreach ($name in @('nodes.jsonl', 'edges.jsonl', 'edge_evidence.jsonl', 'row_errors.jsonl')) {
    $actual = (Get-FileHash -LiteralPath (Join-Path $T395Bundle $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    $expected = $manifest.outputs_sha256.$name
    if ($actual -ne $expected) { throw "T395 $name pin mismatch: $actual" }
}

function Normalize-ExactLabel([string]$Value) {
    if ($null -eq $Value) { return '' }
    $normalized = $Value.Normalize([System.Text.NormalizationForm]::FormKC).ToLowerInvariant()
    $normalized = $normalized.Replace('_', ' ')
    return (($normalized -replace '\s+', ' ').Trim())
}

$foodRows = New-Object 'System.Collections.Generic.List[object]'
$reader = New-Object System.IO.StreamReader((New-Object System.IO.MemoryStream(,$foodBytes)), [System.Text.Encoding]::UTF8, $true)
try {
    while (($line = $reader.ReadLine()) -ne $null) {
        if ([string]::IsNullOrWhiteSpace($line)) { continue }
        $foodRows.Add(($line | ConvertFrom-Json))
    }
} finally { $reader.Dispose() }

$targetRows = @()
foreach ($line in [System.IO.File]::ReadLines((Join-Path $T395Bundle 'nodes.jsonl'))) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    $targetRows += ($line | ConvertFrom-Json)
}

$foodByName = @{}
foreach ($food in $foodRows) {
    $key = Normalize-ExactLabel ([string]$food.name)
    if (-not $foodByName.ContainsKey($key)) { $foodByName[$key] = New-Object 'System.Collections.Generic.List[object]' }
    $foodByName[$key].Add($food)
}
$targetByName = @{}
foreach ($target in $targetRows) {
    $key = Normalize-ExactLabel ([string]$target.display_name)
    if (-not $targetByName.ContainsKey($key)) { $targetByName[$key] = New-Object 'System.Collections.Generic.List[object]' }
    $targetByName[$key].Add($target)
}

$rows = New-Object 'System.Collections.Generic.List[object]'
$exactCount = 0
$unmatchedCount = 0
$ambiguousCount = 0
foreach ($food in $foodRows) {
    $key = Normalize-ExactLabel ([string]$food.name)
    $sourceMatches = $foodByName[$key]
    $targetMatches = $null
    $targetCount = 0
    if ($targetByName.ContainsKey($key)) {
        $targetMatches = $targetByName[$key]
        $targetCount = $targetMatches.Count
    }
    $status = 'UNMATCHED'
    $candidate = $null
    $candidateIds = @()
    if ($sourceMatches.Count -gt 1 -or $targetCount -gt 1) {
        $status = 'AMBIGUOUS'
        $candidateIds = if ($targetMatches) { @($targetMatches | ForEach-Object { [string]$_.canonical_id } | Sort-Object -Unique) } else { @() }
        $ambiguousCount++
    } elseif ($targetCount -eq 1) {
        $status = 'EXACT_LABEL_CANDIDATE'
        $candidate = $targetMatches[0]
        $candidateIds = @([string]$candidate.canonical_id)
        $exactCount++
    } else {
        $unmatchedCount++
    }
    $rows.Add([ordered]@{
        foodDbFoodId = [string]$food.id
        foodDbPublicId = [string]$food.public_id
        foodDbName = [string]$food.name
        matchStatus = $status
        candidateT395CanonicalIds = @($candidateIds)
        candidateT395DisplayName = if ($candidate) { [string]$candidate.display_name } else { $null }
        reviewStatus = 'PENDING_LEAD_REVIEW'
        matchMethod = 'NFKC_INVARIANT_LOWER_UNDERSCORE_TO_SPACE_WHITESPACE_COLLAPSE_EXACT_LABEL_V1'
    })
}

if ($foodRows.Count -ne 992 -or $targetRows.Count -ne 6633) {
    throw "Unexpected pinned snapshot counts: FooDB=$($foodRows.Count), T395=$($targetRows.Count)"
}

$result = [ordered]@{
    schema = 'chefkix.foodb-t395-crosswalk-candidate.v1'
    generatedAt = '2026-12-08'
    status = 'CANDIDATE_ONLY_PENDING_LEAD_REVIEW'
    source = [ordered]@{
        release = 'FooDB 1.0 JSON 2020-04-07'
        collection = 'Food.json'
        archiveSha256 = $archiveSha
        collectionSha256 = $foodJsonSha
        recordCount = $foodRows.Count
    }
    target = [ordered]@{
        bundle = 'graph_eval_v4_clean'
        manifestSha256 = $t395ManifestSha
        nodeCount = $targetRows.Count
    }
    method = 'Unique exact normalized label match only; this generates review candidates and does not authorize an identity join.'
    normalization = 'Unicode NFKC; invariant lowercase; underscore to space; collapse whitespace; no aliases, token matching, stemming, or fuzzy matching.'
    counts = [ordered]@{
        sourceRows = $foodRows.Count
        exactLabelCandidates = $exactCount
        unmatched = $unmatchedCount
        ambiguous = $ambiguousCount
    }
    entries = $rows.ToArray()
}

$parent = Split-Path -Parent $OutputPath
New-Item -ItemType Directory -Force -Path $parent | Out-Null
$json = ConvertTo-Json -InputObject $result -Depth 12
[System.IO.File]::WriteAllText($OutputPath, $json, (New-Object System.Text.UTF8Encoding($false)))
$candidateSha = (Get-FileHash -LiteralPath $OutputPath -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Output ([ordered]@{
    outputPath = $OutputPath
    crosswalkSha256 = $candidateSha
    sourceRows = $foodRows.Count
    t395Nodes = $targetRows.Count
    exactLabelCandidates = $exactCount
    unmatched = $unmatchedCount
    ambiguous = $ambiguousCount
    leadListedFoodIds = @('667','973','941','977','334','718','505','125','450','666','716','54','53','643','670')
} | ConvertTo-Json -Depth 4)
