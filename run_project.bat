
@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    echo Create it using: python -m venv .venv
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m Database.init_db

if errorlevel 1 (
    echo Database initialization failed.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010

pause
