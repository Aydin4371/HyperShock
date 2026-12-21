@echo off
setlocal
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0hypershock.py" %*
) else (
    py -3 "%~dp0hypershock.py" %*
)
exit /b %errorlevel%
