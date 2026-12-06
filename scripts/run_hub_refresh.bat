@echo off
rem Nightly hub refresh: screen -> Stock Picker scan -> paper step -> valuation watchlist. Research only: no orders.
rem Each step records its result for the Invest overview (hub_nightly_status.py).
cd /d "C:\Users\karlo\OneDrive\Documents\GitHub\themarketbriefdaily5" || exit /b 1
if not exist logs mkdir logs
set LOG=logs\hub-refresh-%date:~-4%%date:~3,2%%date:~0,2%.log
echo ==== %date% %time% ==== >> %LOG%
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_screen_refresh.py >> %LOG% 2>&1
set RC=%errorlevel%
echo screen exit %RC% >> %LOG%
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_nightly_status.py "screen" %RC% >> %LOG% 2>&1
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\trends_ai.py --paper >> %LOG% 2>&1
set RC=%errorlevel%
echo picker exit %RC% >> %LOG%
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_nightly_status.py "picker" %RC% >> %LOG% 2>&1
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_paper_step.py >> %LOG% 2>&1
set RC=%errorlevel%
echo paper step exit %RC% >> %LOG%
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_nightly_status.py "paper step" %RC% >> %LOG% 2>&1
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_valuation.py --watch >> %LOG% 2>&1
set RC=%errorlevel%
echo valuation exit %RC% >> %LOG%
"C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe" scripts\hub_nightly_status.py "valuation" %RC% >> %LOG% 2>&1
