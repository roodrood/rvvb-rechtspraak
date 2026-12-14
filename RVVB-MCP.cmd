@echo off
setlocal
cd /d "%~dp0"
if not exist ".rvvb\Scripts\python.exe" (
  echo Installeer eerst de projectomgeving via START.cmd.
  exit /b 1
)
if not exist "data\kennisbank.sqlite" (
  echo Maak eerst de zoekindex aan via ZOEK.cmd.
  exit /b 1
)
".rvvb\Scripts\python.exe" "%~dp0rvvb_mcp.py"
