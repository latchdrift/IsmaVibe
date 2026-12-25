@echo off
REM IsmaVibe - start on Windows. Open the "From the tablet" address on your tablet. For Pear: open Pear Desktop first (Plugins - API Server on).
cd /d "%~dp0.."
if not exist config.json copy config.example.json config.json >nul
REM newer version on GitHub? update the program files (your settings are kept)
python -I scripts\update.py
python -m pip install -q -r requirements.txt
python -m vibedeck %*
pause
