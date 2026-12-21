@echo off
rem Analyse stocks for the Valuation tab. Usage: run_valuation.bat NVDA AAPL (no symbols: everything the paper books hold).
cd /d "C:\Users\karlo\OneDrive\Documents\GitHub\themarketbriefdaily5" || exit /b 1
if "%~1"=="" ("C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_valuation.py --watch) else ("C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_valuation.py %*)
echo.
pause
