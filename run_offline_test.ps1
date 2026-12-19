# Offline proof for any experiment. Run it yourself in the terminal; the laptop must be offline while it runs.
# usage: .\run_offline_test.ps1                          -> combined vision node, 25 s (default)
#        .\run_offline_test.ps1 <tool> [demo.py args...] -> e.g. .\run_offline_test.ps1 ultralytics yolo11n.pt 40 480 all
# Steps: run it, turn OFF Wi-Fi / Ethernet / hotspot when told, stand in front of the camera, reconnect afterwards.
param([string]$Tool = "combined", [Parameter(ValueFromRemainingArguments)][string[]]$ToolArgs)
function Test-Net { try { Invoke-WebRequest -Uri "https://www.google.com" -UseBasicParsing -TimeoutSec 4 | Out-Null; $true } catch { $false } }
$root = $PSScriptRoot
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = "$root\benchmarks\offline_${Tool}_$stamp.txt"
if ($Tool -eq "combined" -and -not $ToolArgs) { $out = "$root\benchmarks\offline_run.jsonl"; $ToolArgs = @("--seconds", "25", "--show", "--out", $out) }

$oi = [array]::IndexOf($ToolArgs, "--out")     # custom --out path: summarise that JSON file afterwards
if (-not $out -and $oi -ge 0 -and $oi + 1 -lt $ToolArgs.Count) {
    $out = $ToolArgs[$oi + 1]
    if (-not [System.IO.Path]::IsPathRooted($out)) { $out = [System.IO.Path]::GetFullPath((Join-Path "$root\experiments\$Tool" $out)) }
}
"Tool: $Tool   Args: $ToolArgs"
"Internet right now: $(if (Test-Net) {'ONLINE'} else {'OFFLINE'})"
Write-Host "Turn OFF Wi-Fi (and Ethernet/hotspot/VPN) now. You have 30 seconds..." -ForegroundColor Yellow
30..1 | ForEach-Object { Write-Host -NoNewline "$_ "; Start-Sleep 1 }; ""
if (Test-Net) { Write-Host "STILL ONLINE - test not valid. Disconnect everything and run again." -ForegroundColor Red; exit 1 }
Write-Host "Confirmed OFFLINE. Running $Tool. Press q in the video window to stop early." -ForegroundColor Green
if ($out -and (Test-Path $out)) { Remove-Item $out }

$start = Get-Date
Push-Location "$root\experiments\$Tool"
$script = if (Test-Path demo.py) { "demo.py" } else { "vision.py" }
& "C:\g1-venvs\$Tool\Scripts\python.exe" $script @ToolArgs | Tee-Object -FilePath $log
Pop-Location
$secs = [math]::Round(((Get-Date) - $start).TotalSeconds)

"-----"
"Ran for $secs s.  Online at the end: $(Test-Net)   (must be False for a valid test)"
"Console output saved to: $log"
if ($out -and (Test-Path $out)) {
    $rows = Get-Content $out | ForEach-Object { $_ | ConvertFrom-Json }
    "Frames: $($rows.Count)"
    "Events: " + (($rows | Where-Object { $_.events.Count } | ForEach-Object { "f$($_.frame):" + ($_.events -join ',') }) -join "  ")
    "Faces seen in $(@($rows | Where-Object { $_.faces.Count }).Count) frames."
    $pc = $rows | Group-Object { $_.persons.Count } | Sort-Object { [int]$_.Name } | ForEach-Object { "$($_.Name) person(s): $($_.Count) frames" }
    "Persons per frame: " + ($pc -join " | ")
    "Track IDs (frames): " + (($rows | ForEach-Object { $_.persons } | Group-Object id | ForEach-Object { "id$($_.Name)=$($_.Count)" }) -join " ")
    "Gestures (hand-frames): " + (($rows | ForEach-Object { $_.gestures } | Group-Object name | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join " ")
    "Objects (frames): " + (($rows | ForEach-Object { $_.objects } | Group-Object label | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join " ")
}
Write-Host "Reconnect Wi-Fi now. Results are saved in benchmarks/." -ForegroundColor Yellow
