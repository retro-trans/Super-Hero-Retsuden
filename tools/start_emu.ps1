# Headless Flycast (no window, silent) for a build.   powershell -File tools\start_emu.ps1 SESSION_DIR BUILD_DIR [MEMORY_CARD.bin] [NAME_N.state]
# Run it as a background task; drive it with tools/play.py. The emulator gets normal priority: background tasks start
# below normal and the game then stands still whenever the PC is busy.
param([string]$Session, [string]$Build, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Card)
$cue = (Get-ChildItem -LiteralPath $Build | Where-Object Extension -in ".gdi",".cue" | Select-Object -First 1).FullName
$skill = Join-Path $HOME '.claude\skills\flycast-ai\scripts'
$me = $PID
# play.py wants <root>/build and <root>/tools/headless.lua: a small folder of our own gives it tools/emu.lua instead
$root = Join-Path $PSScriptRoot '..\work\emulator\root'
if (-not (Test-Path "$root\tools")) { New-Item -ItemType Directory -Force "$root\tools" | Out-Null }
if (-not (Test-Path "$root\build")) { New-Item -ItemType Junction -Path "$root\build" -Target $(if ($env:FLYCAST_DIR) { "$env:FLYCAST_DIR\build" } else { 'E:\Projects\flycast\build' }) | Out-Null }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'emu.lua') "$root\tools\headless.lua" -Force
Start-Job -ArgumentList $me -ScriptBlock { param($root) for ($i = 0; $i -lt 60; $i++) { Start-Sleep 1
  $all = Get-CimInstance Win32_Process; $ids = @($root); do { $n = $ids.Count; $ids += @($all | Where-Object { $ids -contains $_.ParentProcessId -and $ids -notcontains $_.ProcessId } | ForEach-Object ProcessId) } while ($ids.Count -gt $n)
  $f = $all | Where-Object { $_.Name -eq 'flycast.exe' -and $ids -contains $_.ProcessId }                    # only the one started here
  if ($f) { (Get-Process -Id $f.ProcessId).PriorityClass = 'Normal'; break } } } | Out-Null
py -3.11 -B -u (Join-Path $PSScriptRoot 'emu_run.py') $Session "$skill\play.py" --root $root $cue @(foreach ($c in $Card) { "--seed"; $c })
