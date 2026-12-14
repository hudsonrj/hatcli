# hatcli - instalador para Windows (PowerShell 5.1+)
# Uso: irm https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.ps1 | iex
#
# Variáveis opcionais: HATCLI_REPO, HATCLI_REF (branch/tag), HATCLI_INSTALL_DIR,
# HATCLI_BIN_DIR, HATCLI_PYTHON

# tudo dentro de um bloco: com "| iex", nada vaza para a sessão do usuário
& {
    $ErrorActionPreference = "Continue"

    $Repo = if ($env:HATCLI_REPO) { $env:HATCLI_REPO } else { "https://github.com/hudsonrj/hatcli.git" }
    $Ref = $env:HATCLI_REF
    $Dir = if ($env:HATCLI_INSTALL_DIR) { $env:HATCLI_INSTALL_DIR } else { Join-Path $env:USERPROFILE ".local\share\hatcli" }
    $Bin = if ($env:HATCLI_BIN_DIR) { $env:HATCLI_BIN_DIR } else { Join-Path $env:USERPROFILE ".local\bin" }
    $Src = Join-Path $Dir "hatcli"
    $Venv = Join-Path $Dir ".venv"
    $Log = Join-Path $Dir "install.log"

    function Fail($Message) {
        Write-Host "hatcli: $Message (log: $Log)" -ForegroundColor Red
        throw "instalacao do hatcli interrompida"
    }

    # roda um programa externo mandando toda a saída para o log; devolve $true se deu certo
    function Run($Exe, [string[]]$Arguments) {
        & $Exe @Arguments *>> $Log
        return ($LASTEXITCODE -eq 0)
    }

    # "python" pode ser o atalho da Microsoft Store, que existe mas não funciona:
    # por isso cada candidato é testado de verdade
    function Find-Python {
        $check = "import sys, venv; sys.exit(sys.version_info < (3, 9))"
        $candidates = @()
        if ($env:HATCLI_PYTHON) { $candidates += , @($env:HATCLI_PYTHON) }
        $candidates += , @("py", "-3")
        $candidates += , @("python")
        $candidates += , @("python3")
        foreach ($c in $candidates) {
            $exe = $c[0]
            $pre = @($c | Select-Object -Skip 1)
            if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
            & $exe @pre -c $check *> $null
            if ($LASTEXITCODE -eq 0) { return , $c }
        }
        return $null
    }

    New-Item -ItemType Directory -Path $Dir, $Bin -Force | Out-Null
    Set-Content -Path $Log -Value ""

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail "instale o git (winget install Git.Git)" }
    $Py = Find-Python
    if (-not $Py) { Fail "e preciso Python 3.9 ou mais novo (winget install Python.Python.3.12)" }
    $PyExe = $Py[0]
    $PyPre = @($Py | Select-Object -Skip 1)

    if (Test-Path (Join-Path $Src ".git")) {
        if ($Ref) {
            $ok = (Run git @("-C", $Src, "fetch", "--quiet", "--depth", "1", "origin", $Ref)) -and
                  (Run git @("-C", $Src, "checkout", "--quiet", "-B", $Ref, "FETCH_HEAD"))
        } else {
            $ok = Run git @("-C", $Src, "pull", "--quiet", "--ff-only")
        }
        if (-not $ok) { Fail "nao consegui atualizar o codigo" }
    } else {
        $cloneArgs = @("clone", "--quiet", "--depth", "1")
        if ($Ref) { $cloneArgs += @("--branch", $Ref) }
        if (-not (Run git ($cloneArgs + @($Repo, $Src)))) { Fail "nao consegui baixar o codigo" }
    }

    $VenvPy = Join-Path $Venv "Scripts\python.exe"
    $venvOk = $false
    if (Test-Path $VenvPy) {
        & $VenvPy -m pip --version *> $null
        $venvOk = ($LASTEXITCODE -eq 0)
    }
    if (-not $venvOk) {
        if (Test-Path $Venv) { Remove-Item -Recurse -Force $Venv }
        Run $PyExe ($PyPre + @("-m", "venv", $Venv)) | Out-Null
        if (-not (Test-Path $VenvPy)) { Fail "nao consegui criar o ambiente Python" }
    }

    if (-not (Run $VenvPy @("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-e", $Src))) {
        Fail "a instalacao das dependencias falhou"
    }

    $Exe = Join-Path $Venv "Scripts\hatcli.exe"
    Set-Content -Path (Join-Path $Bin "hatcli.cmd") -Value "@echo off`r`n`"$Exe`" %*" -Encoding ASCII

    # coloca a pasta no PATH do usuário (permanente) e na sessão atual
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @($userPath -split ";" | Where-Object { $_ })
    if ($parts -notcontains $Bin) {
        [Environment]::SetEnvironmentVariable("Path", (($parts + $Bin) -join ";"), "User")
    }
    if (($env:Path -split ";") -notcontains $Bin) { $env:Path = "$env:Path;$Bin" }
    Write-Host "hatcli instalado. Rode: hatcli"
}
