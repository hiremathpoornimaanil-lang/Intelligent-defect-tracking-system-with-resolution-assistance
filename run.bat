@echo off
echo ======================================================================
echo           BugFlow - Intelligent Software Defect Tracker System
echo ======================================================================
echo.
echo [1/2] Seeding SQLite database with demo data...
python seed_data.py
echo.
echo [2/2] Starting BugFlow Flask Application Server on http://127.0.0.1:5000...
python app.py
pause
