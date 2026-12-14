
@echo off
setlocal
cd /d "%~dp0"

if not defined CARTOON_STUDIO_PORT set "CARTOON_STUDIO_PORT=8765"

if not exist ".venv\Scripts\python.exe" (
    rem Any interpreter the project supports works: pyproject.toml allows 3.11-3.13
    rem and the README asks for 3.11 or newer, so pinning one minor version turned a
    rem valid installation into a launch failure.
    py -3.12 -m venv .venv 2>nul
    if errorlevel 1 py -3.11 -m venv .venv 2>nul
    if errorlevel 1 py -3 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv 2>nul
    if errorlevel 1 (
        echo Python 3.11 or newer is required. Install Python 3.11 or later from python.org and try again.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

python -m pip install --require-hashes -r requirements.lock
if errorlevel 1 (
    echo Locked dependency installation failed. Check your internet connection and try again.
    pause
    exit /b 1
)

if not "%CARTOON_STUDIO_NO_BROWSER%"=="1" (
    start "" /min cmd /c "timeout /t 3 /nobreak ^>nul ^& start http://127.0.0.1:%CARTOON_STUDIO_PORT%"
)

python -m uvicorn app.main:app --host 127.0.0.1 --port %CARTOON_STUDIO_PORT%
pause
