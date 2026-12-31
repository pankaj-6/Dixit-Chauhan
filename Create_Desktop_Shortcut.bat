@echo off
REM ============================================================================
REM 1-Click Desktop Shortcut Creator for Teams Stealth Assistant (FINAL)
REM ============================================================================
setlocal
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "VBS_PATH=%APP_DIR%\Launch_Silent.vbs"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$desktop = [Environment]::GetFolderPath('Desktop'); " ^
  "$lnk = Join-Path $desktop 'Teams Stealth Assistant.lnk'; " ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$sc = $ws.CreateShortcut($lnk); " ^
  "$sc.TargetPath = 'wscript.exe'; " ^
  "$sc.Arguments = '\"%VBS_PATH%\"'; " ^
  "$sc.WorkingDirectory = '%APP_DIR%'; " ^
  "$sc.Description = 'Teams Stealth Assistant (Final - Hidden from Screen Share & Taskbar)'; " ^
  "$sc.IconLocation = 'shell32.dll,22'; " ^
  "$sc.Save(); " ^
  "Write-Host 'SUCCESS: Desktop shortcut updated to FINAL at ->' $lnk"

echo.
echo Desktop par "Teams Stealth Assistant" (FINAL) shortcut update ho gaya hai!
echo.
pause
