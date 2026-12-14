# Script de ejecucion para PowerShell en Entorno Virtual
$Host.UI.RawUI.WindowTitle = "Sistema de Gestion - El Brasero Criollo"
Write-Host "========================================================" -ForegroundColor Yellow
Write-Host "Iniciando Sistema de Gestion de Restaurantes y Pollerias" -ForegroundColor Green
Write-Host "Entorno Virtual: .venv (Python 3.13)" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Yellow

$VenvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-Not (Test-Path $VenvPython)) {
    Write-Host "[INFO] No se encontro el entorno virtual en .venv. Creando..." -ForegroundColor Yellow
    python -m venv .venv
    & .\.venv\Scripts\pip.exe install -r requirements.txt
}

Write-Host "[INFO] Ejecutando aplicacion desde el entorno virtual..." -ForegroundColor Green
& $VenvPython main.py
