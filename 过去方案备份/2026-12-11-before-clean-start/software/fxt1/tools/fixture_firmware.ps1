param(
  [ValidateSet('Build', 'Flash')][string]$Action = 'Build',
  [ValidatePattern('^COM[0-9]+$')][string]$Port,
  [ValidateSet('Current', 'Bench')][string]$Image = 'Current',
  [string]$ArduinoCli = 'arduino-cli',
  [string]$ConfigFile,
  [string]$OutDirectory
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$boardId = 'Seeeduino:samd:seeed_XIAO_m0_plus'
$fqbn = "${boardId}:usbstack=arduino,debug=off,sercom4=include,txrxled=off"
$cliOptions = @()
if ($ConfigFile) { $cliOptions = @('--config-file', (Resolve-Path -LiteralPath $ConfigFile).Path) }

if ($Action -eq 'Build') {
  if ($Port -or $Image -ne 'Current') { throw 'Build accepts the current source and no serial port.' }
  if (-not $OutDirectory) { $OutDirectory = Join-Path $root 'outputs/firmware_build' }
  $output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutDirectory)
  $work = Join-Path ([IO.Path]::GetTempPath()) ('pnn-fxt1-' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $work,$output -Force | Out-Null
  Copy-Item -LiteralPath (Join-Path $root 'firmware/pnn_fixture') -Destination $work -Recurse
  $sketch = Join-Path $work 'pnn_fixture'
  $build = Join-Path $work 'build'
  & $ArduinoCli @cliOptions compile --fqbn $fqbn --build-path $build --build-property 'compiler.cpp.extra_flags=-DPNN_FIXTURE_TEST=1' $sketch
  if ($LASTEXITCODE -ne 0) { throw "FXT1 compilation failed ($LASTEXITCODE)." }
  $binary = Join-Path $output 'pnn_fixture.ino.bin'
  Copy-Item -LiteralPath (Join-Path $build 'pnn_fixture.ino.bin') -Destination $binary -Force
  Get-FileHash -LiteralPath $binary -Algorithm SHA256
  return
}

if ($OutDirectory) { throw 'OutDirectory is only used for Build.' }
$prebuilt = Join-Path $root 'firmware/prebuilt'
$name = if ($Image -eq 'Bench') { 'pnn_fixture-bench-20261120.ino.bin' } else { 'pnn_fixture.ino.bin' }
$binary = Join-Path $prebuilt $name
$manifest = Join-Path $prebuilt 'SHA256SUMS.txt'
$pattern = '^([0-9a-fA-F]{64})\s+' + [regex]::Escape($name) + '$'
$lines = @(Get-Content -LiteralPath $manifest | Where-Object { $_ -match $pattern })
if ($lines.Count -ne 1) { throw "Cannot find the checksum for $name." }
$expected = ($lines[0] -split '\s+',2)[0]
if ((Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash -ne $expected) {
  throw "SHA-256 mismatch for $name. Verify the downloaded firmware."
}

$portsJson = & $ArduinoCli @cliOptions board list --json
if ($LASTEXITCODE -ne 0) { throw 'Cannot enumerate serial boards.' }
$ports = @(($portsJson | ConvertFrom-Json).detected_ports | Where-Object {
  $boardIds = @($_.matching_boards | ForEach-Object { $_.fqbn })
  $usb = $_.port.properties
  $knownUsb = $usb.vid -eq '0x2886' -and $usb.pid -in @('0x803F','0x003F')
  $_.port.protocol -eq 'serial' -and ($boardIds -contains $boardId -or $knownUsb)
})
if ($Port) { $ports = @($ports | Where-Object { $_.port.address -eq $Port }) }
if ($ports.Count -ne 1) { throw "Expected exactly one XIAO SAMD21 Plus. Use -Port COMn to select the correct device." }
$selectedPort = $ports[0].port.address
Write-Host "Uploading verified FXT1 image $name to $selectedPort"
& $ArduinoCli @cliOptions upload --port $selectedPort --fqbn $fqbn --input-file $binary --verify --discovery-timeout 20s
if ($LASTEXITCODE -ne 0) { throw "FXT1 flash or verify failed ($LASTEXITCODE)." }
Write-Host 'FXT1 uploaded and verified.'
