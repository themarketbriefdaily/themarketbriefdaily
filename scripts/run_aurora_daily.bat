@echo off
rem Daily AURORA report (replaces the paused Codex automation). Paper only: no orders, no email, no publishing.
cd /d "C:\Users\karlo\Documents\Codex\2026-10-14\i-wa\outputs\aurora" || exit /b 1
if not exist logs mkdir logs
set LOG=logs\daily-%date:~-4%%date:~3,2%%date:~0,2%.log
echo ==== %date% %time% ==== >> %LOG%
.venv\Scripts\python.exe -m aurora data-readiness >> %LOG% 2>&1
.venv\Scripts\python.exe -m aurora daily >> %LOG% 2>&1
if errorlevel 1 ( echo daily FAILED >> %LOG% & exit /b 1 )
.venv\Scripts\python.exe -m aurora site-export >> %LOG% 2>&1
echo done >> %LOG%
