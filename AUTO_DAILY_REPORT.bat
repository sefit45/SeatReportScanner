@echo off

cd /d "C:\Users\sefit\SeatReportScanner\tests"

call ..\venv\Scripts\activate.bat

python run_all_seat_scans.py

python snapshot_intelligence.py

python send_email_report.py