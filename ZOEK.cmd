@echo off
setlocal
cd /d "%~dp0"
if not exist "data\rvvb.sqlite" goto missing
if not exist ".rvvb\Scripts\python.exe" goto missing
".rvvb\Scripts\python.exe" -u kennisbank.py
if errorlevel 1 pause
exit /b
:missing
echo Plaats ZOEK.cmd en kennisbank.py naast de oorspronkelijke START.cmd.
pause
