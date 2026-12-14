@echo off
rem Start or resume the paper-like VoteMatch queue (D61) in the background. Finished runs are skipped.
cd /d "%~dp0.."
if exist results\STOP del results\STOP
powershell -NoProfile -Command "Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList '-I','scripts/run_queue.py','--only','votematch_rs' -WorkingDirectory '%CD%' -WindowStyle Hidden -RedirectStandardOutput 'results\logs\queue_votematch_rs_stdout.log' -RedirectStandardError 'results\logs\queue_votematch_rs_stderr.log'"
echo Started in the background (5 runs, about 2 to 2.5 hours). It continues from the first unfinished run.
echo If another queue was already running, the new one exits by itself (see results\logs\queue_votematch_rs_stderr.log).
pause
