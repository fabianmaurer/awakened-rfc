@echo off
setlocal
set "TESTING_DIR=%~dp0"
set "OUTPUT=%TESTING_DIR%runs\regional-successions-800bc"
call "%TESTING_DIR%run-test.cmd" --mode diagnostics --start 1 --runs 2 --jobs 2 --turns 395 --seed 41 --record-interval 10 --checkpoint-interval 75 --startup-timeout 420 --stall-timeout 420 --output-dir "%OUTPUT%"
if errorlevel 1 exit /b %ERRORLEVEL%
if exist "%TESTING_DIR%..\.venv-art\Scripts\python.exe" (
    "%TESTING_DIR%..\.venv-art\Scripts\python.exe" "%TESTING_DIR%analyze_observer.py" "%OUTPUT%"
) else (
    py -3 "%TESTING_DIR%analyze_observer.py" "%OUTPUT%"
)
exit /b %ERRORLEVEL%
