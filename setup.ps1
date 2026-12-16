# Creates an ISOLATED venv per experiment OUTSIDE OneDrive (C:\g1-venvs\<name>), so packages never mix.
# Usage:  .\setup.ps1 opencv      then      .\run.ps1 opencv
param([Parameter(Mandatory)][string]$Name)
$root = $PSScriptRoot; $venv = "C:\g1-venvs\$Name"
if (-not (Test-Path "$root\experiments\$Name\requirements.txt")) { Write-Error "No requirements.txt for $Name (Pi/ESP-only, see its README)"; exit 1 }
python -m venv $venv
& "$venv\Scripts\python.exe" -m pip install -q --upgrade pip
& "$venv\Scripts\python.exe" -m pip install -r "$root\experiments\$Name\requirements.txt"
& "$venv\Scripts\python.exe" -m pip freeze > "$root\experiments\$Name\installed.txt"
