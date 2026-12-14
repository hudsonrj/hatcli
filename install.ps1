# hatcli - instalador para Windows (PowerShell)
# Uso: iwr -useb https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.ps1 | iex
$ErrorActionPreference = "Continue"

$Repo = "https://github.com/hudsonrj/hatcli.git"
$Dir = Join-Path $env:USERPROFILE ".local\share\hatcli"
$Src = Join-Path $Dir "hatcli"
$Venv = Join-Path $Dir ".venv"
$Bin = Join-Path $env:USERPROFILE ".local\bin"
$Log = Join-Path $Dir "install.log"

function Fail($Message) {
    Write-Host "falhou" -ForegroundColor Red
    Write-Host "hatcli: $Message" -ForegroundColor Red
    if (Test-Path $Log) { Get-Content $Log -Tail 8; Write-Host "Log completo: $Log" }
    throw "instalacao interrompida"
}

New-Item -ItemType Directory -Path $Dir, $Bin -Force | Out-Null
Set-Content -Path $Log -Value ""
Write-Host "Instalando hatcli... " -NoNewline

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail "instale o git" }
$Py = Get-Command python -ErrorAction SilentlyContinue
if (-not $Py) { $Py = Get-Command python3 -ErrorAction SilentlyContinue }
if (-not $Py) { Fail "instale o Python 3.9 ou mais novo" }

if (Test-Path (Join-Path $Src ".git")) { git -C $Src pull --quiet --ff-only *>> $Log }
else { git clone --quiet --depth 1 $Repo $Src *>> $Log }
if ($LASTEXITCODE -ne 0) { Fail "nao consegui baixar o codigo" }

$VenvPy = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $VenvPy)) { & $Py.Source -m venv $Venv *>> $Log }
if (-not (Test-Path $VenvPy)) { Fail "nao consegui criar o ambiente Python" }

& $VenvPy -m pip install --quiet --disable-pip-version-check -e $Src *>> $Log
if ($LASTEXITCODE -ne 0) { Fail "a instalacao das dependencias falhou" }

$Exe = Join-Path $Venv "Scripts\hatcli.exe"
Set-Content -Path (Join-Path $Bin "hatcli.cmd") -Value "@echo off`r`n`"$Exe`" %*"

Write-Host "pronto" -ForegroundColor Green
if (($env:Path -split ";") -contains $Bin) { Write-Host "Rode: hatcli" }
else { Write-Host "Adicione ao PATH: $Bin" }
