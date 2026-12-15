<#
Sets up the Blender render worker on this Windows PC: checks the prerequisites, registers a Task
Scheduler entry that starts the worker (hidden) at every logon, and starts it now.
Run it from anywhere:  powershell -ExecutionPolicy Bypass -File worker\install.ps1
Remove it with:        Unregister-ScheduledTask -TaskName "shorts-factory Blender worker" -Confirm:$false
#>
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$TaskName = "shorts-factory Blender worker"
Set-Location $Repo

$Python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $Python -or $Python -like "*WindowsApps*") {
    throw "Python 3.12+ is missing (or only the Microsoft Store alias is there): winget install Python.Python.3.13, then open a new terminal."
}
$PythonW = Join-Path (Split-Path $Python) "pythonw.exe"

& $Python -m worker check
if ($LASTEXITCODE -ne 0) {
    throw "Fix the FAIL lines above (winget install Git.Git / Gyan.FFmpeg / BlenderFoundation.Blender, then a new terminal), and run this again."
}

$Action = New-ScheduledTaskAction -Execute $PythonW -Argument "-m worker run" -WorkingDirectory $Repo
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force `
    -Description "Renders blender-format Shorts from the blender-jobs branch (shorts-factory worker/)." | Out-Null
Start-ScheduledTask -TaskName $TaskName

Write-Host "Installed and started '$TaskName'. Log: $Repo\cache\worker\worker.log"
