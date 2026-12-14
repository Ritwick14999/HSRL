@echo off
rem Pause the FixMatch+ queue (D57): the run in progress finishes and is kept, then the queue stops.
cd /d "%~dp0.."
type nul > results\STOP
echo Pause requested. The current run finishes first (up to about 12 min, 22 min for a long run), then the queue stops.
echo Nothing finished is lost. Double-click resume_fixmatch_plus.bat to continue.
pause
