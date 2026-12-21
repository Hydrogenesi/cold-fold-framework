@echo off
REM Cold Fold console - live operator console. Double-click to open.
setlocal
cd /d "%~dp0"

set "CONDA_ROOT=C:\python_installs"
set "CONDA_ENV=tf"
set "PY="

where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py"
    goto have_python
)
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY=python"
    goto have_python
)
if not exist "%CONDA_ROOT%\Scripts\activate.bat" goto nopython
set "PATH=%CONDA_ROOT%;%CONDA_ROOT%\Scripts;%CONDA_ROOT%\Library\bin;%PATH%"
call "%CONDA_ROOT%\Scripts\activate.bat" %CONDA_ENV%
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY=python"
    goto have_python
)
goto nopython

:have_python
%PY% coldfold_console.py
if errorlevel 1 goto failed
goto end

:nopython
echo ERROR: no Python interpreter found.
echo Edit CONDA_ROOT / CONDA_ENV at the top of this file, or install Python 3.9+
echo from https://www.python.org/downloads/ with "Add python.exe to PATH" ticked.
echo.
pause
goto end

:failed
echo.
echo The console exited with an error. If it mentions tkinter, this Python was
echo built without Tk support - a conda "python" or the python.org installer
echo both include it.
echo.
pause

:end
