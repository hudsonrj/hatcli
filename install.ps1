# =============================================================================
# hatcli - instalador para Windows (PowerShell)
# Uso: iwr -useb https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.ps1 | iex
# =============================================================================
$ErrorActionPreference = "Stop"

$HatCliRepo = "https://github.com/hudsonrj/hatcli.git"
$InstallDir = Join-Path $env:USERPROFILE ".local\share\hatcli"
$VenvDir = Join-Path $InstallDir ".venv"
$BinTarget = Join-Path $env:USERPROFILE ".local\bin"

Write-Host "┌─────────────────────────────────────────────────────────────┐" -ForegroundColor Cyan
Write-Host "│                    Instalando hatcli                        │" -ForegroundColor Cyan
Write-Host "└─────────────────────────────────────────────────────────────┘" -ForegroundColor Cyan

# Detecta Python
$PythonExe = Get-Command python3 -ErrorAction SilentlyContinue
if (-not $PythonExe) { $PythonExe = Get-Command python -ErrorAction SilentlyContinue }
if (-not $PythonExe) {
    Write-Host "ERRO: Python 3 não encontrado. Instale o Python primeiro." -ForegroundColor Red
    exit 1
}
$Python = $PythonExe.Source
Write-Host "Usando: $Python"

# Cria diretórios
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
New-Item -ItemType Directory -Path $BinTarget -Force | Out-Null

$HatCliDir = Join-Path $InstallDir "hatcli"

# Clona ou atualiza
if (Test-Path $HatCliDir) {
    Write-Host "Atualizando instalação existente..."
    Push-Location $HatCliDir
    git pull origin main
    Pop-Location
} else {
    Write-Host "Clonando repositório..."
    git clone $HatCliRepo $HatCliDir
}

# Cria ambiente virtual
if (-not (Test-Path $VenvDir)) {
    Write-Host "Criando ambiente virtual..."
    & $Python -m venv $VenvDir
}

$PipExe = Join-Path $VenvDir "Scripts\pip.exe"
$PythonVenv = Join-Path $VenvDir "Scripts\python.exe"

# Instala pip se necessário
if (-not (Test-Path $PipExe)) {
    Write-Host "Instalando pip..."
    $GetPip = Join-Path $env:TEMP "get-pip.py"
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $GetPip
    & $PythonVenv $GetPip
    Remove-Item $GetPip
}

# Instala dependências e pacote
Write-Host "Instalando dependências..."
& $PipExe install --quiet --upgrade pip
& $PipExe install --quiet -e $HatCliDir

# Cria shim no PATH
$HatCliExe = Join-Path $VenvDir "Scripts\hatcli.exe"
$ShimPath = Join-Path $BinTarget "hatcli.cmd"

$shimContent = @"@echo off
call """ + $HatCliExe + """ %*
"@
Set-Content -Path $ShimPath -Value $shimContent

Write-Host ""
Write-Host "┌─────────────────────────────────────────────────────────────┐" -ForegroundColor Green
Write-Host "│                  Instalação concluída!                      │" -ForegroundColor Green
Write-Host "└─────────────────────────────────────────────────────────────┘" -ForegroundColor Green
Write-Host ""
Write-Host "O comando 'hatcli' está disponível em: $BinTarget\hatcli.cmd"
Write-Host ""
Write-Host "Certifique-se de que $BinTarget está no seu PATH:"
Write-Host "  [Environment]::SetEnvironmentVariable(""Path"", [Environment]::GetEnvironmentVariable(""Path"", ""User"") + "";$BinTarget"", ""User"")"
Write-Host ""
Write-Host "Configure sua chave de API:"
Write-Host "  Copy-Item $HatCliDir/.env.example $HatCliDir/.env"
Write-Host "  edite o arquivo .env com sua HATCLI_API_KEY"
Write-Host ""
Write-Host "Para usar:"
Write-Host "  hatcli                    # abre a interface visual (TUI)"
Write-Host "  hatcli ask ""sua pergunta""  # modo linha de comando"
