@echo off
cd /d "%~dp0"
call hs.cmd --gui
if errorlevel 1 pause
