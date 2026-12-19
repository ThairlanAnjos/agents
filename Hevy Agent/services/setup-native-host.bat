@echo off
REM 🏋️ SETUP NATIVE HOST
REM Registra o Hevy Native Host no Windows Registry (requer admin)
REM Auto-eleva se necessário

setlocal enabledelayedexpansion

REM Verificar se é admin
net session >nul 2>&1
if %errorlevel% neq 0 (
    REM Não é admin - pedir elevação via VBS
    echo 🔐 Solicitando privilégios de administrador...
    
    set "VBS_FILE=%temp%\elevate_hevy_%random%.vbs"
    (
        echo Set UAC = CreateObject^("Shell.Application"^)
        echo UAC.ShellExecute "cmd.exe", "/c cd /d %cd% && call setup-native-host.bat", "", "runas", 1
    ) > "!VBS_FILE!"
    
    cscript.exe "!VBS_FILE!" //nologo
    del "!VBS_FILE!" 2>nul
    exit /b 0
)

REM Mudar pra pasta raiz (pai de services/)
cd /d "%~dp0.."

REM Caminho do Python (na raiz, não em services)
set PYTHON_EXE=%cd%\.venv\Scripts\python.exe

REM Validar se Python existe
if not exist "%PYTHON_EXE%" (
    echo ❌ Erro: Python não encontrado em %PYTHON_EXE%
    echo.
    echo 💡 Dica: Verifique se .venv foi criado
    echo           Execute: python -m venv .venv
    pause
    exit /b 1
)

REM Voltar pra services/ pra criar os arquivos aqui
cd /d "%~dp0"

REM Criar manifest JSON do Native Host
set "JSON_PATH=%cd:\=\\%"
(
    echo {
    echo   "name": "com.hevy_agent.launcher",
    echo   "description": "Hevy Agent Launcher - Native Host para Chrome",
    echo   "path": "!JSON_PATH!\\hevy_native_host_wrapper.bat",
    echo   "type": "stdio",
    echo   "allowed_origins": [
    echo     "chrome-extension://*/"
    echo   ]
    echo }
) > "%cd%\com.hevy_agent.launcher.json"

REM Registrar no Windows Registry (HKEY_CURRENT_USER)
echo 📝 Registrando Native Host no Registry...

reg add "HKEY_CURRENT_USER\Software\Google\Chrome\NativeMessagingHosts\com.hevy_agent.launcher" /ve /d "%cd%\com.hevy_agent.launcher.json" /f

if %errorlevel% equ 0 (
    echo ✅ Native Host registrado com sucesso!
    echo 📁 Manifest: %cd%\com.hevy_agent.launcher.json
) else (
    echo ❌ Erro ao registrar Native Host
    pause
    exit /b 1
)

REM Criar wrapper batch para o Native Host
(
    echo @echo off
    echo cd /d "%cd%"
    echo call ..\.venv\Scripts\activate.bat
    echo python hevy_native_host.py
) > "%cd%\hevy_native_host_wrapper.bat"

echo ✅ Setup completo!
echo.
echo 📋 Próximos passos:
echo 1. Instale a extensão Chrome (chrome://extensions)
echo 2. Execute: start-hevy-service.bat (uma vez)
echo 3. Clique na extensão Hevy Agent
echo.
pause
