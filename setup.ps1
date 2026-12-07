# setup.ps1 — Instalador guiado de Pizarra Zoom para Windows.
# Crea el entorno virtual, instala dependencias, escribe el .env y (opcional)
# instala el arranque automático. Pensado para no-desarrolladores.
#
# Uso: clic derecho > "Ejecutar con PowerShell", o desde una terminal:  .\setup.ps1

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

# ---------------- Python 3.12 ----------------
Write-Host "Buscando Python 3.12..." -ForegroundColor Cyan
$pythonCmd = $null
foreach ($candidate in @("py -3.12", "python")) {
    try {
        $parts = $candidate.Split(" ")
        & $parts[0] $parts[1..($parts.Length-1)] --version | Out-Null
        $pythonCmd = $candidate
        break
    } catch {}
}
if (-not $pythonCmd) {
    Write-Host "No se encontró Python. Instálalo desde https://www.python.org/downloads/ (marca 'Add to PATH') y vuelve a correr este script." -ForegroundColor Red
    exit 1
}
Write-Host "Usando: $pythonCmd" -ForegroundColor Green

$parts = $pythonCmd.Split(" ")
& $parts[0] $parts[1..($parts.Length-1)] -m venv venv

Write-Host "Instalando dependencias (un par de minutos)..." -ForegroundColor Cyan
& ".\venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\venv\Scripts\python.exe" -m pip install -r requirements.txt

# ---------------- .env ----------------
$envFile = Join-Path $here ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $here ".env.example") $envFile
    Write-Host ".env creado desde la plantilla (ahí se cambian atajos, colores y zoom)." -ForegroundColor Green
} else {
    Write-Host ".env ya existe, se deja como está." -ForegroundColor Yellow
}

# ---------------- ZoomIt ----------------
if (Get-Process ZoomIt, ZoomIt64 -ErrorAction SilentlyContinue) {
    Write-Host ""
    Write-Host "Ojo: ZoomIt está abierto y usa los mismos atajos (Alt+1, Alt+2, Alt+5)." -ForegroundColor Yellow
    Write-Host "Ciérralo desde su ícono en la bandeja antes de abrir Pizarra Zoom," -ForegroundColor Yellow
    Write-Host "o cambia los atajos en .env si quieres usar las dos." -ForegroundColor Yellow
}

# ---------------- Arranque automático (opcional) ----------------
$autostart = Read-Host "¿Arrancar Pizarra Zoom al iniciar sesión en Windows? [s/N]"
if ($autostart -match "^[sSyY]$") {
    & ".\venv\Scripts\python.exe" install_startup.py
}

Write-Host ""
Write-Host "Listo. Para abrir Pizarra Zoom (sin ventana de consola):" -ForegroundColor Green
Write-Host "  .\venv\Scripts\pythonw.exe pizarra_zoom.py"
Write-Host ""
Write-Host "Para ver mensajes de diagnóstico:" -ForegroundColor Yellow
Write-Host "  .\venv\Scripts\python.exe pizarra_zoom.py"
