$ErrorActionPreference = 'Stop'
$name = 'SignChecker-LocalCollector'
$task = Get-ScheduledTask -TaskName $name
if ($task.Actions.WorkingDirectory -ne (Join-Path $env:LOCALAPPDATA 'SignChecker\worker')) { throw 'Unexpected task path' }
Stop-ScheduledTask -TaskName $name
Unregister-ScheduledTask -TaskName $name -Confirm:$false
