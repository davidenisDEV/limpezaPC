@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist "dist\PC-Cleanup.exe" if not "%~1"=="build" (
 start "" "dist\PC-Cleanup.exe"
 exit /b 0
)
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -c "import sys,tkinter; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 (
 py -3.12 -m venv .venv || goto error
 goto install
)
python -c "import sys,tkinter; assert sys.version_info >= (3,11)" >nul 2>&1 || goto missing
python -m venv .venv || goto error
:install
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import psutil; assert psutil.__version__=='7.2.2'" >nul 2>&1
if errorlevel 1 "%PY%" -m pip install -r requirements.txt || goto error
if "%~1"=="build" exit /b 0
"%PY%" main.py || goto error
exit /b 0
:missing
echo Instale Python 3.12 de python.org com Tcl/Tk e o launcher. Depois reabra este arquivo.
goto end
:error
echo Falha ao iniciar. Confira a mensagem acima e a conexao na primeira instalacao.
:end
pause
exit /b 1
