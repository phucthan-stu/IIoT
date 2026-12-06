$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-DockerChecked {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw 'Docker command failed; stop and inspect the error above.' }
}
if (-not (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'IIoT_AAS_Demo\mqtt.json'))) {
    throw 'Run mqtt_credentials.py first.'
}
$broker = 'motorc_mqtt-broker-1'
$raw = & docker inspect $broker
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect broker.' }
$info = ($raw | ConvertFrom-Json)[0]
$config = Join-Path $PSScriptRoot 'mosquitto.local.conf'
$mount = @($info.Mounts | Where-Object { $_.Destination -eq '/mosquitto/config/mosquitto.conf' })
if ($mount.Count -ne 1 -or $mount[0].Type -ne 'bind' -or
    [IO.Path]::GetFullPath($mount[0].Source) -ne [IO.Path]::GetFullPath($config)) {
    throw 'Unexpected broker config mount; no changes made.'
}
Invoke-DockerChecked exec $broker test -s /mosquitto/data/motorc-security/passwords
Invoke-DockerChecked cp (Join-Path $PSScriptRoot 'motorc.proposed.acl') "${broker}:/mosquitto/data/motorc-security/acl"
Invoke-DockerChecked exec -u 0 $broker chown mosquitto:mosquitto /mosquitto/data/motorc-security /mosquitto/data/motorc-security/passwords /mosquitto/data/motorc-security/acl
Invoke-DockerChecked exec -u 0 $broker chmod 700 /mosquitto/data/motorc-security
Invoke-DockerChecked exec -u 0 $broker chmod 600 /mosquitto/data/motorc-security/passwords /mosquitto/data/motorc-security/acl
Invoke-DockerChecked exec -u mosquitto $broker test -r /mosquitto/data/motorc-security/passwords
Invoke-DockerChecked exec -u mosquitto $broker test -r /mosquitto/data/motorc-security/acl
$backup = $config + '.before-security-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
Copy-Item -LiteralPath $config -Destination $backup -ErrorAction Stop
try {
    # Write in place to preserve the existing Docker bind mount.
    [IO.File]::WriteAllText($config, [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'mosquitto.secure.proposed.conf')), [Text.UTF8Encoding]::new($false))
    Invoke-DockerChecked restart $broker
    Start-Sleep -Seconds 2
    $running = & docker inspect $broker --format '{{.State.Running}}'
    if ($LASTEXITCODE -ne 0 -or $running.Trim() -ne 'true') { throw 'Broker did not stay running.' }
    Write-Host 'Broker running with auth/ACL configuration. Restart task 16 and verify fresh telemetry.'
    Write-Host "Rollback config: $backup"
} catch {
    [IO.File]::WriteAllText($config, [IO.File]::ReadAllText($backup), [Text.UTF8Encoding]::new($false))
    & docker restart $broker
    throw 'Security activation failed. Previous config restored; check Docker output and broker status.'
}
