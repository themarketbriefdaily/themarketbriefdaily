@echo off
rem Saves captions for the newest videos of each tracked creator (the 5 newest unsaved each run; edit --max-saved to catch up faster), then scores everyone.
rem If YouTube blocks this PC's IP, every creator pauses for 6 hours (no repeated hammering).
rem It paces itself because YouTube blocks fast requests, so a full run takes an hour or more.
rem Safe to stop and run again: it carries on where it stopped. Run it a few times until "pending" is 0.
cd /d "%~dp0.."
set PY=C:\Users\karlo\AppData\Local\Programs\Python\Python312\python.exe
for %%C in (mr-fired-up-wealth learn-to-invest joseph-carlson jerry-romine-stocks daniel-pronk chip-stock-investor ticker-symbol-you damien-talks-money meet-kevin andrei-jikh graham-stephan the-compounding-investor) do (
  echo === %%C ===
  "%PY%" scripts\archive_felix_transcripts.py --creator %%C --limit 10 --max-saved 5
)
echo === scoring ===
"%PY%" scripts\hub_copy_research.py --no-ai
if /i not "%~1"=="auto" pause
