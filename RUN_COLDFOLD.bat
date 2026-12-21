@echo off
REM ===========================================================================
REM Cold Fold governance simulation - standalone runner.
REM Double-click this file. It runs the engine, renders the trace figure, then
REM re-checks conformance against Plate V.
REM ===========================================================================
setlocal
cd /d "%~dp0"

REM --- Optional conda settings ------------------------------------------------
REM Only used if no interpreter is already on PATH. Edit these two lines if
REM your conda root or environment name differs.
set "CONDA_ROOT=C:\python_installs"
set "CONDA_ENV=tf"

set "PY="

REM 1) py launcher on PATH
where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py"
    goto have_python
)

REM 2) python on PATH
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY=python"
    goto have_python
)

REM 3) conda root install: put it on PATH, then activate the environment.
REM    `call` is required - without it activate.bat ends this script and the
REM    steps below never run.
if not exist "%CONDA_ROOT%\Scripts\activate.bat" goto nopython
echo Activating conda environment "%CONDA_ENV%" from %CONDA_ROOT% ...
set "PATH=%CONDA_ROOT%;%CONDA_ROOT%\Scripts;%CONDA_ROOT%\Library\bin;%PATH%"
call "%CONDA_ROOT%\Scripts\activate.bat" %CONDA_ENV%
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY=python"
    goto have_python
)
goto nopython

:have_python
echo ============================================
echo   Cold Fold  -  governance runtime
echo ============================================
%PY% -c "import sys; print('interpreter:', sys.version.split()[0], sys.executable)"
echo.

echo [1/3] running engine ...
%PY% coldfold_engine.py
if errorlevel 1 goto failed
echo.

echo [2/3] rendering figure ...
%PY% make_coldfold_fig.py
if errorlevel 1 goto nofig
echo.

echo [3/3] auditing against Plate V ...
%PY% coldfold_audit.py
if errorlevel 1 goto noaudit
echo.

echo Launching console (close its window to finish) ...
%PY% coldfold_console.py
echo.

echo Done. Outputs in this folder:
echo    coldfold_trace.csv        full 140-tick telemetry
echo    coldfold_decrees.csv      Plate 71 final decrees
echo    coldfold_conformance.csv  Plate V audit verdicts
echo    coldfold_trace.png        five-panel runtime trace
echo    coldfold_trace.pdf        vector version of the figure
goto end

:nopython
echo ERROR: no Python interpreter found.
echo.
echo Tried: "py" on PATH, "python" on PATH, and conda at
echo    %CONDA_ROOT%\Scripts\activate.bat
echo.
echo Fix one of these:
echo  - edit CONDA_ROOT / CONDA_ENV at the top of this file to match your setup
echo  - or install Python 3.9+ from https://www.python.org/downloads/ and tick
echo    "Add python.exe to PATH" during setup
goto end

:nofig
echo.
echo The engine ran and coldfold_trace.csv was written, but the figure step
echo failed. Most likely matplotlib is missing from this environment:
echo     %PY% -m pip install matplotlib
goto end

:noaudit
echo.
echo Engine and figure succeeded, but the Plate V audit did not complete.
echo See the message above - this indicates an engine/audit mismatch.
goto end

:failed
echo.
echo ERROR: the engine did not complete. See the message above.

:end
echo.
pause
