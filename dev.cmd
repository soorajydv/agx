@echo off
REM Start Qdrant (port 6333), the AGX API (port 8080) and frontend (port 3000)
REM in separate windows. Close a window or press Ctrl+C in it to stop that server.
setlocal
set "ROOT=%~dp0"

if not exist "%ROOT%server\.venv\Scripts\python.exe" (
  echo Backend environment not found: server\.venv
  echo Create it first - see README "Manual Setup".
  exit /b 1
)
if not exist "%ROOT%client\node_modules" (
  echo Frontend packages not found. Run: cd client ^&^& npm install
  exit /b 1
)

if exist "%ROOT%tools\qdrant\qdrant.exe" (
  start "AGX Qdrant :6333" /d "%ROOT%tools\qdrant" cmd /k "set QDRANT__STORAGE__STORAGE_PATH=./storage&& set QDRANT__STORAGE__SNAPSHOTS_PATH=./snapshots&& set QDRANT__TELEMETRY_DISABLED=true&& .\qdrant.exe"
  REM give Qdrant a moment so the API connects to it on startup
  ping -n 4 127.0.0.1 >nul
) else (
  echo Qdrant not found in tools\qdrant - "similar vehicles" search will be off.
)

REM Ollama (local LLM fallback). The Ollama tray app usually starts it at login;
REM only start a server here if nothing is listening on 11434 yet.
set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
netstat -ano | findstr /r /c:":11434 .*LISTENING" >nul
if errorlevel 1 (
  if exist "%OLLAMA_EXE%" (
    start "AGX Ollama :11434" cmd /k "set OLLAMA_CONTEXT_LENGTH=8192&& "%OLLAMA_EXE%" serve"
  ) else (
    echo Ollama not installed - local LLM fallback will be off. Install: winget install Ollama.Ollama
  )
)

start "AGX API :8080" /d "%ROOT%server" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload"

start "AGX Web :3000" /d "%ROOT%client" cmd /k "set NEXT_PUBLIC_API_URL=http://localhost:8080/api/v1&& set NEXT_PUBLIC_WS_URL=ws://localhost:8080&& npx next dev -p 3000"

echo Starting AGX...
echo   Website: http://localhost:3000
echo   API:     http://localhost:8080/docs
echo   Qdrant:  http://localhost:6333
