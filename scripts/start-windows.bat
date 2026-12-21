@echo off
REM VibeDeck - start on Windows. Open the "From the tablet" address on your tablet.
cd /d "%~dp0.."
if not exist config.json copy config.example.json config.json >nul
REM newer version on GitHub? update the program files (your settings are kept)
python -I scripts\update.py
python -m pip install -q -r requirements.txt
python -m vibedeck %*
pause
