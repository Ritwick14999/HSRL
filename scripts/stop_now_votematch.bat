@echo off
rem Stop the VoteMatch queue (D59) IMMEDIATELY, e.g. before shutting the laptop down.
rem Finished runs are kept. The run in progress is lost and is redone from its start by resume_votematch.bat.
rem For a stop that loses nothing, use pause_votematch.bat instead (it waits for the current run to finish).
cd /d "%~dp0.."
if not exist results\.queue.lock (echo No queue is running. & pause & exit /b)
for /f "tokens=1,2" %%a in (results\.queue.lock) do (set QPID=%%a& set QWHAT=%%b)
echo The running job is: %QWHAT% (process %QPID%)
if /i "%QWHAT%"=="posthoc_check" (echo This is the post-hoc analysis, not the VoteMatch queue, so nothing was stopped. & pause & exit /b)
taskkill /PID %QPID% /T /F
del results\.queue.lock
if exist results\STOP del results\STOP
echo Stopped. Double-click resume_votematch.bat to continue later; the interrupted run starts again from its beginning.
pause
