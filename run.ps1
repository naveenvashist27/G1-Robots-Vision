param([Parameter(Mandatory)][string]$Name, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
Push-Location "$PSScriptRoot\experiments\$Name"
$script = if (Test-Path demo.py) { "demo.py" } else { "vision.py" }
& "C:\g1-venvs\$Name\Scripts\python.exe" $script @Rest
Pop-Location
