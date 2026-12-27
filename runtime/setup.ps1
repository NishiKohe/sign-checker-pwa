$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'SignChecker'
$app = Join-Path $base 'worker'
$state = Join-Path $base 'state'
$task = 'SignChecker-LocalCollector'
$src = Split-Path $PSScriptRoot -Parent
if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) { throw 'Task already installed. Remove it with runtime/remove.ps1 before upgrading.' }
New-Item -ItemType Directory -Force -Path $app,$state,"$app\data" | Out-Null
Copy-Item "$src\collector*.py","$src\requirements.txt","$PSScriptRoot\worker.py","$PSScriptRoot\test_worker.py","$PSScriptRoot\xstream.py","$PSScriptRoot\test_xstream.py" -Destination $app -Force
Copy-Item "$src\config" -Destination $app -Recurse -Force
Copy-Item "$src\data\items.json" "$app\seed.json" -Force
if (Get-Command py.exe -ErrorAction SilentlyContinue) { & py.exe -3.12 -m venv "$base\venv" }
else { & python.exe -m venv "$base\venv" }
if ($LASTEXITCODE) { throw 'Python 3.12 required' }
$python = "$base\venv\Scripts\python.exe"
& $python -m pip install -r "$app\requirements.txt"
if ($LASTEXITCODE) { throw 'Dependency install failed' }
& $python -m unittest discover -s "$app"
if ($LASTEXITCODE) { throw 'Self-test failed' }
Push-Location $app
try {
    & $python -c 'import collector_v26'
    if ($LASTEXITCODE) { throw 'Collector import failed' }
} finally { Pop-Location }
$action = New-ScheduledTaskAction -Execute "$base\venv\Scripts\pythonw.exe" -WorkingDirectory $app -Argument 'worker.py'
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Settings $settings -User $user -RunLevel Limited | Out-Null
Start-ScheduledTask -TaskName $task
Write-Output "Started $task. State: $state"
