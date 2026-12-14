@echo off
rem Start or resume the FixMatch+ queue (D57) in the background. Finished runs are skipped.
cd /d "%~dp0.."
if exist results\STOP del results\STOP
powershell -NoProfile -Command "Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList '-I','scripts/run_queue.py','--only','fixmatch_plus' -WorkingDirectory '%CD%' -WindowStyle Hidden -RedirectStandardOutput 'results\logs\queue_fixmatch_plus_stdout.log' -RedirectStandardError 'results\logs\queue_fixmatch_plus_stderr.log'"
echo Started in the background. It continues from the first unfinished run.
echo If a queue was already running, the new one exits by itself (see results\logs\queue_fixmatch_plus_stderr.log).
pause
