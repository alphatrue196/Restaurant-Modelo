@echo off
title Sistema de Gestion - El Brasero Criollo
echo ========================================================
echo Iniciando Sistema de Gestion de Restaurantes y Pollerias
echo Entorno Virtual: .venv (Python 3.13)
echo ========================================================
cd /d "%~dp0"

IF NOT EXIST ".venv\Scripts\python.exe" (
    echo [ERROR] No se encontro el entorno virtual en .venv.
    echo Creando entorno virtual e instalando dependencias...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    pip install -r requirements.txt
) ELSE (
    call .venv\Scripts\activate.bat
)

echo Ejecutando aplicacion...
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Hubo un error al ejecutar la aplicacion. Codigo: %ERRORLEVEL%
    pause
)
