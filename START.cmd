@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "RVVB_PYPDF=1"
set "PYTHONUTF8=1"
set "EXE=.rvvb\Scripts\python.exe"
echo RvVb - lokaal archief
echo 1. Proef met drie resultaatpagina's in de map proef
echo 2. Volledige scan en download in de map data
echo 3. Hervat downloads na een volledige scan
choice /c 123 /n /m "Kies 1, 2 of 3: "
set "MODE=%errorlevel%"
if "%MODE%"=="1" set "OPTIONS=--pages 1 --out proef"
if "%MODE%"=="2" set "OPTIONS=--out data"
if "%MODE%"=="3" set "OPTIONS=--resume --out data"
if not defined OPTIONS goto fail
if "%MODE%"=="3" if not exist "data\rvvb.sqlite" goto missing
if exist "%EXE%" goto packages
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -m venv .rvvb || goto fail
  goto packages
)
python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if errorlevel 1 goto python
python -m venv .rvvb || goto fail
:packages
"%EXE%" -c "import pypdf,cryptography" >nul 2>&1
if errorlevel 1 (
  "%EXE%" -m pip install "pypdf[crypto]==6.21.4" || goto fail
)
"%EXE%" -u scraper.py %OPTIONS%
if errorlevel 1 goto fail
echo Klaar. Controleer de aantallen en arresten.csv.
goto end
:python
echo Installeer Python 3.10 of hoger via https://www.python.org/downloads/windows/
echo Kies Add Python to PATH en start START.cmd opnieuw.
goto end
:missing
echo Start eerst optie 2.
goto end
:fail
echo Niet volledig afgerond. Controleer de melding hierboven en de kolom fout in arresten.csv.
:end
popd
pause
