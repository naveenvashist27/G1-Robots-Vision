param([Parameter(Mandatory)][string]$Name, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
Push-Location "$PSScriptRoot\experiments\$Name"
& "C:\g1-venvs\$Name\Scripts\python.exe" demo.py @Rest
Pop-Location
