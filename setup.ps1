# One-time local setup: dependencies, .env files, migrations, synthetic seed data.
# Safe to re-run: existing .env files are kept, migrations and seed are idempotent.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$api = Join-Path $root 'services\api'
$simbank = Join-Path $root 'services\simbank'
$web = Join-Path $root 'apps\web'

function Invoke-In([string]$Dir, [string]$Exe, [string[]]$Arguments) {
    Push-Location $Dir
    try {
        & $Exe @Arguments
        if ($LASTEXITCODE -ne 0) { throw "'$Exe $Arguments' failed in $Dir (exit $LASTEXITCODE)" }
    } finally { Pop-Location }
}

function New-Secret([int]$Bytes) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
    [Convert]::ToBase64String($buf)
}

# Copies .env.example to .env once, filling the given keys.
function New-EnvFile([string]$Dir, [hashtable]$Values) {
    $target = Join-Path $Dir '.env'
    if (Test-Path $target) { Write-Host "Keeping existing $target"; return }
    $lines = Get-Content (Join-Path $Dir '.env.example') | ForEach-Object {
        $key = ($_ -split '=', 2)[0]
        if ($Values.ContainsKey($key)) { "$key=$($Values[$key])" } else { $_ }
    }
    [IO.File]::WriteAllLines($target, [string[]]$lines)  # UTF-8 without BOM
    Write-Host "Created $target"
}

foreach ($tool in 'uv', 'npm') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "$tool not found on PATH. Install uv (https://docs.astral.sh/uv/) and Node.js 20+ first."
    }
}

Write-Host "`n== Python dependencies ==" -ForegroundColor Cyan
Invoke-In $root 'uv' @('sync', '--all-packages', '--all-groups')

Write-Host "`n== Web dependencies ==" -ForegroundColor Cyan
Invoke-In $web 'npm' @('install')

Write-Host "`n== Environment files ==" -ForegroundColor Cyan
New-EnvFile $api @{
    VAULT_KEY              = New-Secret 32
    JWT_SECRET             = New-Secret 48
    AICTE_SIGNING_KEY_FILE = './keys/aicte.pem'  # created on first use; keys/ is gitignored
}
New-EnvFile $simbank @{}

Write-Host "`n== Database migrations ==" -ForegroundColor Cyan
Invoke-In $api 'uv' @('run', 'alembic', 'upgrade', 'head')
Invoke-In $simbank 'uv' @('run', 'alembic', 'upgrade', 'head')

Write-Host "`n== Seed data ==" -ForegroundColor Cyan
# Seed registers keys with the simulated bank, which the API hosts. Start the API briefly if it is not up.
$simbankUrl = 'http://localhost:8000/simbank/public-key'
$started = $null
try { Invoke-RestMethod $simbankUrl -TimeoutSec 2 | Out-Null } catch {
    $started = Start-Process uv -ArgumentList 'run', 'uvicorn', 'app.main:app', '--port', '8000' `
        -WorkingDirectory $api -WindowStyle Hidden -PassThru
    $up = $false
    for ($i = 0; $i -lt 60 -and -not $up; $i++) {
        Start-Sleep -Seconds 1
        try { Invoke-RestMethod $simbankUrl -TimeoutSec 2 | Out-Null; $up = $true } catch {}
    }
    if (-not $up) { taskkill /PID $started.Id /T /F | Out-Null; throw 'The API did not start, so the seed could not run.' }
}
try {
    Invoke-In $api 'uv' @('run', 'python', '-m', 'app.seed')
} finally {
    if ($started) { taskkill /PID $started.Id /T /F | Out-Null }
}

Write-Host "`nSetup done. Note the seed password above, then run .\launch.ps1" -ForegroundColor Green
