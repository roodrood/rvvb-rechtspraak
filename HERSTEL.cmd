@echo off
setlocal
cd /d "%~dp0"
if not exist "data\rvvb.sqlite" goto missing
if not exist ".rvvb\Scripts\python.exe" goto missing
".rvvb\Scripts\python.exe" -m pip install pypdfium2 rapidocr-onnxruntime Pillow || goto end
".rvvb\Scripts\python.exe" -u herstel.py
goto end
:missing
echo Kopieer HERSTEL.cmd en herstel.py naar de oorspronkelijke map naast START.cmd.
:end
pause
