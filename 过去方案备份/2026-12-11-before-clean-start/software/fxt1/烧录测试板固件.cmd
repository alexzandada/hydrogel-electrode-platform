@echo off
setlocal
pushd "%~dp0" || exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File tools\fixture_firmware.ps1 -Action Flash %*
set "PNN_EXIT=%ERRORLEVEL%"
popd
pause
exit /b %PNN_EXIT%
