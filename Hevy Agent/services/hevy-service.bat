@echo off
REM 🏋️ HEVY SERVICE LAUNCHER
REM Inicia o serviço orquestrador que gerencia Dashboard + Scripts

REM Ir pra pasta raiz (pai de services/)
cd /d "%~dp0.."

REM Ativar venv
call .venv\Scripts\activate.bat

REM Iniciar serviço
python services\hevy_service.py

REM Manter janela aberta em caso de erro
pause

REM Manter janela aberta em caso de erro
pause
