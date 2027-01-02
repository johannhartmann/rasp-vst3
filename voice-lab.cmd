@echo off
setlocal
cd /d "%~dp0"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
set "PYTHON=python"
if exist ".venv-research\Scripts\python.exe" set "PYTHON=.venv-research\Scripts\python.exe"
if /i "%~1"=="--build" goto build
if /i "%~1"=="--sweep" goto sweep
if "%~1"=="" (
    "%PYTHON%" tests\voice_lab.py --open
    if errorlevel 1 pause
    exit /b
)
"%PYTHON%" tests\voice_lab.py %*
exit /b %errorlevel%

:sweep
"%PYTHON%" tests\voice_sweep.py --step 5 --stress
exit /b %errorlevel%

:build
if exist "build\dev.cmd" (
    call build\dev.cmd cmake --build build\win --config Release --target whisky-and-cigars-vst3 --parallel 4
) else (
    cmake --build build\win --config Release --target whisky-and-cigars-vst3 --parallel 4
)
if errorlevel 1 exit /b 1
echo Build complete. Click Render again in Voice Lab.
