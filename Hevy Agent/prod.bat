@echo off
title Hevy Agent - Servidor Unificado (Porta 3105 - Producao)
cd /d "%~dp0"

echo ============================================================
echo      [+] HEVY AGENT - SERVIDOR UNIFICADO (PRODUCAO)
echo ============================================================
echo.

set PORT=3105

:: 1. Limpeza de processos antigos nas portas 7432 e 3105
echo [*] Liberando portas 7432 e 3105...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":7432" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":3105" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1

:: 2. Inicia o Backend Python em segundo plano
echo [*] Iniciando Backend (Python na porta 7432)...
start /B "" .venv\Scripts\python.exe -m uvicorn services.api:app --port 7432 --host 0.0.0.0 > logs\api_output.log 2>&1

:: 3. Verifica ou compila o build de producao
cd dashboard
if not exist ".next\BUILD_ID" (
    echo [*] Build de producao nao encontrado. Compilando o frontend...
    call npm run build
    if %errorlevel% neq 0 (
        echo.
        echo [ERRO] Falha ao compilar o frontend. Verifique os erros acima.
        echo.
        pause
        exit /b %errorlevel%
    )
)

:: 4. Abre o navegador direto na tela de login do Hevy
echo [*] Abrindo pagina de login do Hevy no navegador...
start "" "https://hevy.com/login?postLoginPath=%%2F"

:: 5. Inicia o Frontend no modo Producao
echo [OK] Iniciando Frontend Compilado na porta 3105...
echo [INFO] Acesso local: http://localhost:3105
echo [INFO] Pressione Ctrl+C para encerrar.
echo.
call npm run start -- -p 3105

pause
