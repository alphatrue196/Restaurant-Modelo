@echo off
title Compilador de Ejecutable - El Brasero Criollo
echo ========================================================
echo Compilando El Brasero Criollo a Ejecutable (.exe)
echo ========================================================
cd /d "%~dp0"

IF NOT EXIST ".venv\Scripts\python.exe" (
    echo [ERROR] No se encontro el entorno virtual en .venv.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat

echo 1. Verificando dependencias...
pip install pyinstaller pillow --quiet

echo 2. Empaquetando aplicacion con Flet Desktop y PyInstaller...
flet pack main.py -n "ElBraseroCriollo" -i "assets/icon.ico" --product-name "El Brasero Criollo - Sistema de Gestion" --file-description "Sistema de Gestion de Restaurantes y Pollerias" --product-version "2.0.0.0" --file-version "2.0.0.0" --hidden-import "openpyxl" --hidden-import "reportlab" --hidden-import "PIL" --hidden-import "fastapi" --hidden-import "uvicorn" --hidden-import "uvicorn.loops.asyncio" --hidden-import "uvicorn.protocols.http.h11_impl" --hidden-import "uvicorn.protocols.websockets.websockets_impl" --hidden-import "uvicorn.lifespan.on" --hidden-import "h11" --hidden-import "websockets" --hidden-import "httpx" --hidden-import "starlette" --hidden-import "pydantic" -y

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================================
    echo Compilacion exitosa.
    echo El ejecutable se encuentra en: dist\ElBraseroCriollo.exe
    echo ========================================================
    if exist "restaurant.db" (
        copy /y "restaurant.db" "dist\restaurant.db" >nul
        echo Base de datos restaurant.db sincronizada en la carpeta dist.
    )
    if exist "config.json" (
        copy /y "config.json" "dist\config.json" >nul
        echo Archivo config.json sincronizado en la carpeta dist.
    )
    if exist "abrir_firewall_servidor.bat" (
        copy /y "abrir_firewall_servidor.bat" "dist\abrir_firewall_servidor.bat" >nul
        echo Script abrir_firewall_servidor.bat sincronizado en la carpeta dist.
    )
) ELSE (
    echo.
    echo [ERROR] Ocurrio un error durante la compilacion.
)
pause
