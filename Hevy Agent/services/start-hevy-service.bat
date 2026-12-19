@echo off
REM 🏋️ HEVY SERVICE LAUNCHER (Invisível)
REM Inicia o serviço orquestrador em background, sem mostrar janela

REM Ir pra pasta raiz (pai de services/)
cd /d "%~dp0.."

REM Ativar venv e iniciar serviço sem mostrar janela
start "" /B cmd /c "call .venv\Scripts\activate.bat && python services\hevy_service.py"

REM Sempre com sucesso
exit /b 0
