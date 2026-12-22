@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -V >nul 2>&1 && goto local
)
py -3 -V >nul 2>&1 && goto launcher
python -V >nul 2>&1 && goto python
echo Install Python 3.12 with Tcl/Tk from https://www.python.org/downloads/
echo Or open HyperShock.html in your browser for the offline edition.
goto failed
:local
".venv\Scripts\python.exe" start.py
goto done
:launcher
py -3 start.py
goto done
:python
python start.py
:done
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
