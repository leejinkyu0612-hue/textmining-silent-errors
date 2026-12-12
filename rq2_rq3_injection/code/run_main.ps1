# Main run launcher (detached-safe, resumable). Usage (from any PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File run_main.ps1 [-Workers 12] [-Threads 1]
param([int]$Workers = 12, [int]$Threads = 1)
foreach($n in 'PIP_PREFIX','PIP_TARGET','VIRTUAL_ENV','PYTHONHOME','PYTHONPATH'){ Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
$env:PYTHONIOENCODING = 'utf-8'
$I = Split-Path -Parent $PSScriptRoot
$py = 'python'   # Python 3.11 environment with requirements_lock.txt installed
$log = "$I\results\main_runlog.txt"
Set-Location -LiteralPath "$I\code"
"START $(Get-Date -Format s) workers=$Workers threads=$Threads" | Out-File -Append -Encoding utf8 $log
& $py prep_data.py --n 5000 --embed *>> $log
& $py make_mutants.py *>> $log
& $py lint.py *>> $log
& $py run_grid.py --stage main --workers $Workers --threads $Threads *>> $log
& $py analyze.py --stage main *>> $log
"END $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 $log
