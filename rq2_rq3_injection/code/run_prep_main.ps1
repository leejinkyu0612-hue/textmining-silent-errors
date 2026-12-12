foreach($n in 'PIP_PREFIX','PIP_TARGET','VIRTUAL_ENV','PYTHONHOME','PYTHONPATH'){ Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
$env:PYTHONIOENCODING='utf-8'
$I = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath "$I\code"
& python prep_data.py --n 5000 --embed *>> "$I\results\prep_n5000.log"
"PREP DONE $(Get-Date -Format s)" | Out-File -Append -Encoding utf8 "$I\results\prep_n5000.log"