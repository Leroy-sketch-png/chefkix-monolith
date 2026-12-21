param()

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$mongo = (Get-Command mongod -ErrorAction Stop).Source
$maven = (Get-Command mvn -ErrorAction Stop).Source
$port = 37230
$data = Join-Path ([IO.Path]::GetTempPath()) ('chefkix-cook-replay-' + [guid]::NewGuid().ToString('N'))

if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
    throw "Loopback port $port is already in use. No process was changed."
}

New-Item -ItemType Directory -Path $data | Out-Null
$process = $null
Push-Location $root
try {
    $process = Start-Process -FilePath $mongo -ArgumentList @(
        '--bind_ip', '127.0.0.1', '--port', "$port",
        '--dbpath', ('"{0}"' -f $data), '--logpath', ('"{0}"' -f (Join-Path $data 'mongod.log'))
    ) -WindowStyle Hidden -PassThru
    $deadline = (Get-Date).AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 300
        $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    } until (($listener -and $listener.OwningProcess -eq $process.Id) -or $process.HasExited -or (Get-Date) -gt $deadline)
    if (!$listener -or $listener.OwningProcess -ne $process.Id) {
        throw "MongoDB did not start on the expected loopback port. See $data"
    }
    & $maven -o -q -pl application -am '-Dtest=CookingReplayMongoIntegrationTest,LoopbackMvcBridgeTest' `
        '-Dsurefire.failIfNoSpecifiedTests=false' "-DcookReplayMongoPort=$port" test
    if ($LASTEXITCODE -ne 0) { throw "Verification failed with Maven exit code $LASTEXITCODE" }
    Write-Host 'Cooking replay verification passed.'
} finally {
    if ($process -and !$process.HasExited) {
        Stop-Process -Id $process.Id
        $process.WaitForExit()
    }
    Pop-Location
    Write-Host "Local MongoDB files retained at $data"
}
