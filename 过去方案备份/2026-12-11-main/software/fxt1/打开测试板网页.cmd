@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. See README.md to set up Python.
  popd
  pause
  exit /b 1
)
".venv\Scripts\python.exe" host\fixture_test.py %*
set "PNN_EXIT=%ERRORLEVEL%"
popd
if not "%PNN_EXIT%"=="0" pause
exit /b %PNN_EXIT%
