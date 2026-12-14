@echo off
chcp 65001 >nul
echo ================================================================
echo    El Brasero Criollo - Configuración de Firewall Red Local
echo ================================================================
echo.
echo Abriendo puerto 8000 TCP y habilitando permisos de red LAN...
echo.

:: 1. Eliminar reglas previas si existieran
netsh advfirewall firewall delete rule name="ElBraseroServer" >nul 2>&1
netsh advfirewall firewall delete rule name="ElBraseroApp" >nul 2>&1

:: 2. Regla para el puerto TCP 8000 en todos los perfiles (Dominio, Privada, Pública)
netsh advfirewall firewall add rule name="ElBraseroServer" dir=in action=allow protocol=TCP localport=8000 profile=any

:: 3. Regla para el ejecutable si está en esta misma carpeta
if exist "%~dp0ElBraseroCriollo.exe" (
    netsh advfirewall firewall add rule name="ElBraseroApp" dir=in action=allow program="%~dp0ElBraseroCriollo.exe" enable=yes profile=any
)

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ================================================================
    echo [OK] ¡Firewall configurado con éxito!
    echo Puerto 8000 TCP abierto para todas las redes (Privada y Pública).
    echo Las demás computadoras ya pueden conectarse a este Servidor.
    echo ================================================================
) else (
    echo.
    echo [ADVERTENCIA] Por favor ejecuta este archivo haciendo CLIC DERECHO
    echo y seleccionando "Ejecutar como administrador" para otorgar permisos.
)

echo.
pause
