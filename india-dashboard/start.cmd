@echo off
rem India day-trader dashboard: local, read-only, http://127.0.0.1:8765
rem Double-click, or run from the repo root. Ctrl+C to stop.
cd /d "%~dp0.."
python india-dashboard\serve.py --open %*
