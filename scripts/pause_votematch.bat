@echo off
rem Pause the VoteMatch queue (D59): the run in progress finishes and is kept, then the queue stops.
cd /d "%~dp0.."
type nul > results\STOP
echo Pause requested. The current run finishes first (up to about 25 min), then the queue stops.
echo Nothing finished is lost. Double-click resume_votematch.bat to continue.
pause
