@echo off
rem Show the progress of the FixMatch+ queue (D57).
cd /d "%~dp0.."
powershell -NoProfile -Command "Get-Content results\logs\queue_fixmatch_plus.log -Tail 10"
if exist results\.queue.lock (echo. & echo Status: a queue is running.) else (echo. & echo Status: no queue is running.)
pause
