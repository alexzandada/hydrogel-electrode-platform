param([string]$Python, [string]$Cpp = 'g++')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $Python) { $Python = Join-Path $root '.venv/Scripts/python.exe' }

& $Python -m unittest discover -s (Join-Path $root 'tests') -p test_fixture.py -v
if ($LASTEXITCODE -ne 0) { throw 'FXT1 Python tests failed.' }

$native = Join-Path ([IO.Path]::GetTempPath()) ('pnn-fxt1-test-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $native -Force | Out-Null
foreach ($file in @('protocol.h','runtime_types.h','segment.h','voltage_trim.h')) {
  Copy-Item -LiteralPath (Join-Path $root "firmware/pnn_fixture/$file") -Destination $native
}
Copy-Item -LiteralPath (Join-Path $root 'tests/fixture_voltage.cpp') -Destination $native
$program = Join-Path $native 'fixture_voltage.exe'
& $Cpp -std=c++14 -DPNN_FIXTURE_TEST=1 -Wall -Wextra -Werror -O2 (Join-Path $native 'fixture_voltage.cpp') -I $native -o $program
if ($LASTEXITCODE -ne 0) { throw 'FXT1 native compilation failed.' }
& $program
if ($LASTEXITCODE -ne 0) { throw 'FXT1 native tests failed.' }
