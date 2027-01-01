@echo off
rem Double-click this file: the first time it installs paper2ai, after that it opens it.
set "OURS=%USERPROFILE%\.paper2ai"
if defined PAPER2AI_HOME set "OURS=%PAPER2AI_HOME%"
if exist "%OURS%\program\env\Scripts\paper2ai.exe" (
    start "" /D "%USERPROFILE%" "%OURS%\program\env\Scripts\pythonw.exe" -m paper2ai app
    exit /b
)
if exist "%~dp0install.ps1" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.ps1 | iex"
)
if errorlevel 1 echo That did not work. Please tell us: https://github.com/Mseymur/paper2ai/issues
pause
