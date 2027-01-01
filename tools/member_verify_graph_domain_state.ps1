param(
    [Parameter(Mandatory = $true)][string]$Output
)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Output) { throw 'Output already exists' }
if (-not $env:M02_TEST_USER -or -not $env:M02_TEST_PASSWORD) {
    throw 'Local test credentials are required in environment variables'
}

# Read only the two knowledge collections. No documents leave mongosh.
$mongoScript = @'
(async () => {
  const crypto = require("crypto");
  const database = db.getSiblingDB("chefkix");
  const result = {};
  for (const name of ["kg_ingredients", "kg_techniques"]) {
    const reply = await database.runCommand({find: name, filter: {}, sort: {_id: 1}, batchSize: 10000});
    if (reply.ok !== 1 || reply.cursor.id.toString() !== "0") throw new Error("snapshot_incomplete");
    const rows = reply.cursor.firstBatch;
    if (!rows.length) throw new Error("empty_knowledge_collection");
    const hash = crypto.createHash("sha256").update(EJSON.stringify(rows, {relaxed: false})).digest("hex");
    result[name] = {count: rows.length, sha256: hash};
  }
  print(JSON.stringify(result));
})()
'@
$encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($mongoScript))
$evaluation = "eval(Buffer.from('$encoded','base64').toString())"
$configuration = (docker inspect chefkix-mongo | ConvertFrom-Json)[0].Config.Env
$user = ($configuration | Where-Object { $_.StartsWith('MONGO_INITDB_ROOT_USERNAME=') }) -replace '^MONGO_INITDB_ROOT_USERNAME=', ''
$password = ($configuration | Where-Object { $_.StartsWith('MONGO_INITDB_ROOT_PASSWORD=') }) -replace '^MONGO_INITDB_ROOT_PASSWORD=', ''
if (-not $user -or -not $password) { throw 'Local Mongo authentication unavailable' }

function Read-KnowledgeState {
    $result = docker exec chefkix-mongo mongosh --quiet --username $user --password $password --authenticationDatabase admin --eval $evaluation
    if ($LASTEXITCODE -ne 0) { throw 'Knowledge snapshot failed' }
    return ($result | ConvertFrom-Json)
}

$before = Read-KnowledgeState
$containerBefore = (docker inspect chefkix-monolith | ConvertFrom-Json)[0]
$flagNames = @('GRAPH_EVIDENCE_ENABLED', 'CHEFKIX_KNOWLEDGE_PRODUCT_FOODB_ENABLED')
$flags = [ordered]@{}
foreach ($name in $flagNames) {
    $entry = $containerBefore.Config.Env | Where-Object { $_.StartsWith("$name=") } | Select-Object -First 1
    $value = if ($entry) { $entry.Substring($name.Length + 1) } else { 'unset' }
    if ($value -notin @('true', 'false', 'unset')) { $value = 'configured_other' }
    $flags[$name] = $value
}
$temporary = [IO.Path]::GetTempFileName()
Remove-Item -LiteralPath $temporary
try {
    python tools/member_verify_authenticated_graph_reads.py --output $temporary | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Authenticated route comparison failed' }
    $reads = Get-Content -LiteralPath $temporary -Raw | ConvertFrom-Json
    $after = Read-KnowledgeState
    $containerAfter = (docker inspect chefkix-monolith | ConvertFrom-Json)[0]
    $sameContainer = $containerBefore.Id -eq $containerAfter.Id -and $containerBefore.Image -eq $containerAfter.Image
    $unchanged = ($before | ConvertTo-Json -Compress) -eq ($after | ConvertTo-Json -Compress)
    $receipt = [ordered]@{
        observedAtUtc = [DateTime]::UtcNow.ToString('o')
        scope = 'Local Mongo knowledge collections around authenticated GET sequence'
        before = $before
        after = $after
        domainCollectionsUnchanged = $unchanged
        sameContainerAndImage = $sameContainer
        imageId = $containerBefore.Image
        configuredFlags = $flags
        routeComparison = $reads
        limitations = @(
            'One running configuration. Selected container environment flags are recorded; no flag toggling was tested.',
            'Only kg_ingredients and kg_techniques are hashed. Other collections and telemetry are outside scope.',
            'The running image is not tied to a source revision.'
        )
    }
    $receipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Output -Encoding utf8
    Write-Output "Knowledge collections unchanged: $unchanged"
    if (-not $unchanged -or -not $sameContainer) { exit 1 }
} finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
}
