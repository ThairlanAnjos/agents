@echo off
title Hevy Agent - Servidor Unificado (Porta 3005)
cd /d "%~dp0"

echo ============================================================
echo           [+] HEVY AGENT - SERVIDOR UNIFICADO
echo ============================================================
echo.

set PORT=3005

:: 1. Limpeza de processos antigos nas portas 7432 e 3005
echo [*] Liberando portas 7432 e 3005...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":7432" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":3005" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1

:: 2. Inicia o Backend Python em segundo plano
echo [*] Iniciando Backend (Python na porta 7432)...
start /B "" .venv\Scripts\python.exe -m uvicorn services.api:app --port 7432 --host 0.0.0.0 > logs\api_output.log 2>&1

:: 3. Abre o navegador direto na tela de login do Hevy
echo [*] Abrindo pagina de login do Hevy no navegador...
start "" "https://hevy.com/login?postLoginPath=%%2F"

:: 4. Inicia o Frontend na MESMA JANELA
echo [OK] Iniciando Frontend do Dashboard na porta 3005...
echo [INFO] Acesso local: http://localhost:3005
echo [INFO] Pressione Ctrl+C para encerrar.
echo.
cd dashboard
call npm run dev -- -p 3005

pause
