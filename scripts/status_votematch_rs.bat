@echo off
rem Show the progress of the paper-like VoteMatch queue (D61).
cd /d "%~dp0.."
if exist results\logs\queue_votematch_rs.log (powershell -NoProfile -Command "Get-Content results\logs\queue_votematch_rs.log -Tail 10") else (echo Not started yet.)
if exist results\.queue.lock (echo. & echo Status: a job is running: & type results\.queue.lock) else (echo. & echo Status: nothing is running.)
pause
