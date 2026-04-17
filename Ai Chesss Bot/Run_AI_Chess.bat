@echo off
setlocal

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    set "PY_EXE=C:\Users\Vidha\AppData\Local\Programs\Python\Python314\python.exe"
)

if not exist "%PY_EXE%" (
    echo Python was not found.
    echo Install Python or create .venv first.
    pause
    exit /b 1
)

"%PY_EXE%" -m pip install -r requirements.txt >nul 2>nul
"%PY_EXE%" main.py

if errorlevel 1 (
    echo.
    echo App exited with an error.
    pause
)

endlocal
