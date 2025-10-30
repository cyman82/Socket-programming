@echo off
echo Starting LAN Communication System...

REM Start server in new window
start "LAN Server" cmd /k "call venv\Scripts\activate && python scripts/start_server.py"

REM Wait 2 seconds for server to start
timeout /t 2 /nobreak >nul

REM Start GUI client in new window
start "LAN Client" cmd /k "call venv\Scripts\activate && python scripts/start_client_gui.py"

echo Both server and client started in separate windows!
echo You can close this window.
pause
