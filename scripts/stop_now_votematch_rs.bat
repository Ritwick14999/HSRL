@echo off
rem Stop the paper-like VoteMatch queue (D61) IMMEDIATELY, e.g. before shutting the laptop down.
rem Finished runs are kept. The run in progress is lost and is redone from its start by resume_votematch_rs.bat.
rem For a stop that loses nothing, use pause_votematch_rs.bat instead (it waits for the current run to finish).
cd /d "%~dp0.."
if not exist results\.queue.lock (echo Nothing is running. & pause & exit /b)
for /f "tokens=1,2" %%a in (results\.queue.lock) do (set QPID=%%a& set QWHAT=%%b)
echo The running job is: %QWHAT% (process %QPID%)
if /i "%QWHAT%"=="posthoc_check" (echo This is not the VoteMatch queue, so nothing was stopped. & pause & exit /b)
if /i "%QWHAT%"=="robustness_check" (echo This is the robustness test, not the VoteMatch queue, so nothing was stopped. & pause & exit /b)
taskkill /PID %QPID% /T /F
del results\.queue.lock
if exist results\STOP del results\STOP
echo Stopped. Double-click resume_votematch_rs.bat to continue later; the interrupted run starts again from its beginning.
pause
