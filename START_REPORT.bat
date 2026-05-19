@echo off
title Seat Report Scanner

cd /d "%~dp0tests"

call ..\venv\Scripts\activate.bat

python run_all_seat_scans.py

start seat_report_unified.html

pause