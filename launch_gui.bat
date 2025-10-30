@echo off
echo ============================================================
echo    LAN Communication Client (GUI)
echo ============================================================
echo Starting application...
echo.

REM Activate virtual environment
call venv\Scripts\activate

REM Run the GUI client
python scripts/start_client_gui.py

REM Pause to see any error messages
echo.
echo Press any key to close this window...
pause >nul
