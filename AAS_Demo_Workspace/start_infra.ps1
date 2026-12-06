$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' 2>$null
$ErrorActionPreference = 'Stop'
if ($LASTEXITCODE -ne 0) {
    $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (-not (Test-Path -LiteralPath $desktop)) { throw 'Docker Desktop not found.' }
    Start-Process -FilePath $desktop -WindowStyle Hidden
    $deadline = (Get-Date).AddMinutes(3)
    do {
        Start-Sleep -Seconds 2
        $ErrorActionPreference = 'Continue'
        docker info --format '{{.ServerVersion}}' 2>$null
        $ErrorActionPreference = 'Stop'
        $ready = $LASTEXITCODE -eq 0
    } until ($ready -or (Get-Date) -ge $deadline)
    if (-not $ready) { throw 'Docker Engine not ready. Check Docker Desktop, then rerun task.' }
}
& 'C:\Users\Admin\IIoT_AAS_Demo\.venv312\Scripts\python.exe' -B "$PSScriptRoot\demo.py" basyx
if ($LASTEXITCODE -ne 0) { throw 'BaSyx startup failed.' }
docker start motorc_mqtt-broker-1
if ($LASTEXITCODE -ne 0) { throw 'MQTT startup failed.' }
Write-Host 'Infrastructure ready.'
