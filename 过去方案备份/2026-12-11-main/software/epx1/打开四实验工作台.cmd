@echo off
setlocal
pushd "%~dp0" || (
  echo Cannot open the experiment project folder.
  pause
  exit /b 1
)
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. See the project development setup guide.
  popd
  pause
  exit /b 1
)
".venv\Scripts\python.exe" host\experiment_server.py %*
set "PNN_EXIT=%ERRORLEVEL%"
popd
if not "%PNN_EXIT%"=="0" pause
exit /b %PNN_EXIT%
