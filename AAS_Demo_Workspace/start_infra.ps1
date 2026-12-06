$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$localDocker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop'
$systemDocker = Join-Path $env:ProgramFiles 'Docker\Docker'
foreach ($base in @($localDocker, $systemDocker)) {
    $bin = Join-Path $base 'resources\bin'
    if (Test-Path -LiteralPath (Join-Path $bin 'docker.exe')) { $env:Path = "$bin;$env:Path"; break }
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI not found. Install Docker Desktop.' }
$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' 2>$null
$dockerReady = $LASTEXITCODE -eq 0
$ErrorActionPreference = 'Stop'
if (-not $dockerReady) {
    $desktop = @($localDocker, $systemDocker) | ForEach-Object { Join-Path $_ 'Docker Desktop.exe' } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $desktop) { throw 'Open Docker Desktop and rerun this task.' }
    Start-Process -FilePath $desktop -WindowStyle Hidden
    $deadline = (Get-Date).AddMinutes(3)
    do {
        Start-Sleep -Seconds 2
        $ErrorActionPreference = 'Continue'
        docker info --format '{{.ServerVersion}}' 2>$null
        $dockerReady = $LASTEXITCODE -eq 0
        $ErrorActionPreference = 'Stop'
    } until ($dockerReady -or (Get-Date) -ge $deadline)
    if (-not $dockerReady) { throw 'Docker Engine not ready. Check Docker Desktop.' }
}
$python = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
$projectFile = Join-Path $PSScriptRoot 'project.json'
if (Test-Path -LiteralPath $projectFile) {
    $config = Get-Content -LiteralPath $projectFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($config.python) {
        $python = if ([IO.Path]::IsPathRooted($config.python)) { $config.python } else { Join-Path $PSScriptRoot $config.python }
    }
}
if (-not (Test-Path -LiteralPath $python)) { throw 'Missing IIoT/.venv. Follow README.md setup first.' }
& $python -B "$PSScriptRoot\demo.py" basyx
if ($LASTEXITCODE -ne 0) { throw 'Simulation BaSyx/model startup failed.' }
Write-Host 'Simulation infrastructure ready. MQTT and Serial were not started.'
