@echo off
REM Sol — Startup Launcher for Windows
REM Drop this in your Startup folder: shell:startup
REM Or run install-service.ps1 to auto-start via Task Scheduler

echo Starting Sol...

REM Start Ollama if not already running
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I "ollama.exe" >NUL
if %ERRORLEVEL% NEQ 0 (
    echo Starting Ollama...
    start /B ollama serve
    timeout /t 5 /nobreak >NUL
)

REM Start Sol web service
echo Starting Sol on http://0.0.0.0:7860
sol serve
