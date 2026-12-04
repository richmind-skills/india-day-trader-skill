@echo off
REM Windows Task Scheduler setup for /india-autopilot (REQ-PILOT-11)
REM Schedules start at 08:15 IST Mon-Fri and enables restart-on-failure.
set REPO_ROOT=%~dp0..
set TASK_NAME=IndiaTraderAutopilot

schtasks /Create /TN "%TASK_NAME%" /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 08:15 /TR "cmd /c cd /d \"%REPO_ROOT%\" && python india-autopilot\autopilot.py resume" /F
schtasks /Query /TN "%TASK_NAME%" /V /FO LIST
