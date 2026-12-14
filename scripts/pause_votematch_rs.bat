@echo off
rem Pause the paper-like VoteMatch queue (D61): the run in progress finishes and is kept, then the queue stops.
cd /d "%~dp0.."
type nul > results\STOP
echo Pause requested. The current run finishes first (up to about 30 min), then the queue stops.
echo Nothing finished is lost. Double-click resume_votematch_rs.bat to continue.
pause
