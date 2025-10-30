@echo off
echo ============================================================
echo    LAN Communication Server
echo ============================================================
echo Starting server...
echo.

REM Activate virtual environment
call venv\Scripts\activate

REM Display local IP address
echo Your IP addresses:
ipconfig | findstr /i "IPv4"
echo.

REM Run the server
python scripts/start_server.py

echo.
echo Server stopped.
pause
