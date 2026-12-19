@echo off
REM Hevy Agent Native Host Wrapper
REM Chamado pelo Chrome/Edge via Native Messaging

cd /d "%~dp0.."
call .venv\Scripts\activate.bat
python services\hevy_native_host.py
