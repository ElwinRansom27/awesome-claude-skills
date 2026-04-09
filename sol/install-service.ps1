# Sol — Install as Windows Scheduled Task
# Runs Sol on login, restarts on failure
# Run this in PowerShell as Administrator

$ErrorActionPreference = "Stop"

$taskName = "Sol - Mirror Soul"
$solBat = Join-Path $PSScriptRoot "start-sol.bat"

if (-not (Test-Path $solBat)) {
    Write-Host "start-sol.bat not found at $solBat" -ForegroundColor Red
    exit 1
}

# Remove existing task if present
$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Removing existing '$taskName' task..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

# Create the task
$action = New-ScheduledTaskAction -Execute $solBat -WorkingDirectory $PSScriptRoot

$trigger = New-ScheduledTaskTrigger -AtLogOn

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit (New-TimeSpan -Days 365)

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Sol mirror soul — always-on web service" `
    -RunLevel Highest

Write-Host ""
Write-Host "Scheduled task '$taskName' installed." -ForegroundColor Green
Write-Host "Sol will start automatically on login and restart on failure." -ForegroundColor Green
Write-Host ""
Write-Host "To manage:" -ForegroundColor Cyan
Write-Host "  Start now:    Start-ScheduledTask -TaskName '$taskName'"
Write-Host "  Stop:         Stop-ScheduledTask -TaskName '$taskName'"
Write-Host "  Remove:       Unregister-ScheduledTask -TaskName '$taskName'"
Write-Host "  View in GUI:  taskschd.msc"
Write-Host ""
