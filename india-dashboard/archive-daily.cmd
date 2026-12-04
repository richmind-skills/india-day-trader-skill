@echo off
rem Daily archive of trader-in after the close (Task Scheduler: \india-trader\archive-daily, Mon-Fri 16:00).
rem Local disk until Google Drive is connected; then archive.py migrate and set TRADER_ARCHIVE.
cd /d "%~dp0.."
if not exist trader-in\logs mkdir trader-in\logs
for /f %%d in ('powershell -NoProfile -Command "(Get-Date).ToString('yyyy-MM-dd')"') do set DAY=%%d
python india-dashboard\archive.py run >> "trader-in\logs\archive-%DAY%.log" 2>&1
if errorlevel 1 (
  start "" powershell -NoProfile -WindowStyle Hidden -Command "(New-Object -ComObject WScript.Shell).Popup('Daily archive FAILED. See trader-in\logs\archive-%DAY%.log', 0, 'India day-trader', 48)"
  exit /b 1
)
