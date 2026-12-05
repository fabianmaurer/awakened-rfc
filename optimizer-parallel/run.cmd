@echo off
cd /d "%~dp0..\.."
python -m tools.pob_calibrate --suite "%~dp0suite.json" --out "%~dp0results-parallel" --jobs 2 --workers 4 %*
