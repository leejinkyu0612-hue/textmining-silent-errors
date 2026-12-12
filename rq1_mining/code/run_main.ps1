# RQ1 main collection launcher (detached). Steps are resumable; re-running skips finished search pages / downloaded notebooks.
# Usage (PowerShell):  & "<mine>\code\run_main.ps1"
# This is the launch actually used on 2026-12-12: search was started alone at 10:35 KST, and the download -> detect -> sample chain at 11:06 KST.
foreach ($v in 'PIP_PREFIX', 'PIP_TARGET', 'VIRTUAL_ENV', 'PYTHONHOME', 'PYTHONPATH') { Remove-Item "Env:$v" -ErrorAction SilentlyContinue }
$env:PYTHONIOENCODING = 'utf-8'
$m = Split-Path -Parent $PSScriptRoot
$py = 'python'
$search = "`"$py`" -u code\collect.py search --mode full --max-hits-per-family 3000 >> data\main_search.log 2>&1"
$chain = "`"$py`" -u code\collect.py download --tag main --per-family 572 --workers 8 --exclude-tag pilot >> data\main_download.log 2>&1 && " +
         "`"$py`" -u code\detect.py --tag main >> data\main_detect.log 2>&1 && " +
         "`"$py`" -u code\analyze.py sample --tag main >> data\main_detect.log 2>&1 && echo MAIN_COLLECTION_DONE >> data\main_detect.log"
$cmd = "cmd.exe /c set PYTHONIOENCODING=utf-8&& set PYTHONPATH=&& set PYTHONHOME=&& $search && $chain"
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; CurrentDirectory = $m }
"launched pid $($r.ProcessId) (return $($r.ReturnValue)); logs: $m\data\main_*.log"
