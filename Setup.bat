@echo off
title Media Gen setup
cd /d "%~dp0"
where py >nul 2>nul && (py -3 tools\setup_server.py %* & goto end)
python -c "import sys" >nul 2>nul && (python tools\setup_server.py %* & goto end)
echo Python is not installed. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
:end
pause
