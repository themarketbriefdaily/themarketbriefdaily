@echo off
rem Fill and mark the paper books now (paper only). Double-click to run.
cd /d "C:\Users\karlo\OneDrive\Documents\GitHub\themarketbriefdaily5" || exit /b 1
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_paper_step.py
echo.
pause
