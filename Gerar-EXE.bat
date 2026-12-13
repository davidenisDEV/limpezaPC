@echo off
setlocal
cd /d "%~dp0" || exit /b 1
call Abrir.bat build || exit /b 1
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install pyinstaller==6.16.0 || goto error
"%PY%" -m unittest -v || goto error
"%PY%" -m PyInstaller --clean --noconfirm --onefile --windowed --name PC-Cleanup --icon icone.ico --add-data "icone.ico;." main.py || goto error
echo Gerado em dist\PC-Cleanup.exe
exit /b 0
:error
if not defined CI pause
exit /b 1
