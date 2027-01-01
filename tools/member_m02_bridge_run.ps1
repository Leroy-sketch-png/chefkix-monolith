param(
    [Parameter(Mandatory=$true)][string]$FeClone,
    [Parameter(Mandatory=$true)][string]$AiKeyFile,
    [Parameter(Mandatory=$true)][string]$OutputFile,
    [string]$BackendRoot,
    [string]$ScreenshotDirectory,
    [ValidateSet('None','Peanuts','ProfileUnavailable')][string]$AllergenScenario = 'None'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cache = (Resolve-Path (Join-Path $root '.maven-user-home/repository')).Path
if ($BackendRoot) { $backend = (Resolve-Path $BackendRoot).Path } else { $backend = $root }
$fe = (Resolve-Path $FeClone).Path
$null = Get-Item -LiteralPath (Join-Path $fe '.next/standalone/server.js')
$null = Get-Item -LiteralPath (Join-Path $fe 'node_modules/playwright/package.json')
$keyLine = Get-Content -LiteralPath $AiKeyFile | Where-Object { $_ -match '^AI_SERVICE_API_KEY=' } | Select-Object -First 1
if (-not $keyLine) { throw 'AI service key configuration is missing' }
$aiKey = ($keyLine -split '=', 2)[1].Trim().Trim('"').Trim("'")

function ConvertTo-MemberBase64Url([byte[]]$bytes) {
    [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
}
$utf8 = [Text.Encoding]::UTF8
$random = [Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $signature = New-Object byte[] 32
    $random.GetBytes($signature)
} finally { $random.Dispose() }
$header = ConvertTo-MemberBase64Url $utf8.GetBytes('{"alg":"none","typ":"JWT"}')
$expiry = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + 7200
$payload = ConvertTo-MemberBase64Url $utf8.GetBytes('{"sub":"member-fixture","exp":' + $expiry + '}')
$token = $header + '.' + $payload + '.' + (ConvertTo-MemberBase64Url $signature)
$suffix = [guid]::NewGuid().ToString('N')
$mongoName = 'chefkix-member-bridge-mongo-' + $suffix
$bridgeName = 'chefkix-member-bridge-api-' + $suffix
$logBase = Join-Path $env:TEMP ('chefkix-member-bridge-' + $suffix)
$bridgeProcess = $null
$feProcess = $null
$mongoStarted = $false
try {
    docker run -d --rm --pull never --name $mongoName --tmpfs /data/db -p '127.0.0.1:28129:28129' mongo:7.0 mongod --bind_ip 127.0.0.1 --port 27129
    if ($LASTEXITCODE -ne 0) { throw 'Disposable Mongo failed to start' }
    $mongoStarted = $true
    # Mongo listens on 27129 and the test bridge listens on 28129.
    $dockerArgs = @('run','--rm','--pull','never','--name',$bridgeName,'--network',("container:" + $mongoName),
        '--mount',("type=bind,source=" + $backend + ",target=/workspace"),
        '--mount',("type=bind,source=" + $cache + ",target=/usr/share/maven/ref/repository"),
        '-w','/workspace','maven:3.9.9-eclipse-temurin-21','mvn','-o','-s','/workspace/.maven-user-home/settings-docker.xml',
        '-pl','culinary','-am','-Dtest=MemberPhotoLocalBridgeTest','-Dsurefire.failIfNoSpecifiedTests=false',
        '-DmemberPhotoBridge=true','-DmemberPhotoTestMongoPort=27129',("-DmemberPhotoTestToken=" + $token),
        ("-DmemberPhotoAllergenScenario=" + $AllergenScenario),'test')
    $bridgeStart = @{FilePath=(Get-Command docker).Source; ArgumentList=$dockerArgs; WindowStyle='Hidden'; PassThru=$true
        RedirectStandardOutput=($logBase + '-maven.log'); RedirectStandardError=($logBase + '-maven.err')}
    $bridgeProcess = Start-Process @bridgeStart
    $ready = $false
    for ($i=0; $i -lt 150; $i++) {
        if ($bridgeProcess.HasExited) { throw ("Bridge exited. See " + $logBase + '-maven.log') }
        try {
            $response = Invoke-RestMethod -Uri 'http://127.0.0.1:28129/health' -TimeoutSec 2
            if ($response.ready) { $ready = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw ("Bridge did not become ready. See " + $logBase + '-maven.log') }

    $env:HOSTNAME = '127.0.0.1'
    $env:PORT = '3201'
    $env:BACKEND_URL = 'http://127.0.0.1:28129'
    $env:CHEFKIX_LOCAL_PREVIEW = '1'
    $env:INGREDIENT_DETECTION_BACKEND_URL = 'http://127.0.0.1:8000/api/v1/ingredient-detection'
    $env:AI_SERVICE_API_KEY = $aiKey
    $env:NEXT_PUBLIC_INGREDIENT_DETECTION_MOCK = 'false'
    $env:M02_BRIDGE_TOKEN = $token
    $env:M02_PLAYWRIGHT_MODULE = Join-Path $fe 'node_modules/playwright'
    $env:M02_BRIDGE_OUTPUT = [IO.Path]::GetFullPath($OutputFile)
    $env:M02_BRIDGE_ALLERGEN_SCENARIO = $AllergenScenario
    $env:CHROME_PATH = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
    if ($ScreenshotDirectory) {
        $null = New-Item -ItemType Directory -Path $ScreenshotDirectory -Force
        $env:M02_BRIDGE_SCREENSHOTS = [IO.Path]::GetFullPath($ScreenshotDirectory)
    }
    $feStart = @{FilePath=(Get-Command node).Source; ArgumentList=@('.next/standalone/server.js')
        WorkingDirectory=$fe; WindowStyle='Hidden'; PassThru=$true
        RedirectStandardOutput=($logBase + '-next.log'); RedirectStandardError=($logBase + '-next.err')}
    $feProcess = Start-Process @feStart
    $ready = $false
    for ($i=0; $i -lt 90; $i++) {
        if ($feProcess.HasExited) { throw ("Next exited. See " + $logBase + '-next.err') }
        try {
            $null = Invoke-WebRequest -Uri 'http://127.0.0.1:3201/scan' -TimeoutSec 3
            $ready = $true
            break
        } catch { }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw ("Next did not become ready. See " + $logBase + '-next.err') }
    node (Join-Path $PSScriptRoot 'member_m02_bridge_browser.cjs')
    if ($LASTEXITCODE -ne 0) { throw 'Browser diagnostic failed' }
} finally {
    if ($feProcess -and -not $feProcess.HasExited) { Stop-Process -Id $feProcess.Id }
    if ($bridgeProcess) { docker stop $bridgeName 2>$null | Out-Null }
    if ($mongoStarted) { docker stop $mongoName 2>$null | Out-Null }
    if ($bridgeProcess -and -not $bridgeProcess.HasExited) { $bridgeProcess.WaitForExit(10000) | Out-Null }
}
