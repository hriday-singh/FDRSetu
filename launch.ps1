# Starts the API and the web app, each in its own window. Close a window to stop that part.
# The API also runs background jobs and the simulated bank, so nothing else needs starting.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

foreach ($envFile in 'services\api\.env', 'services\simbank\.env') {
    if (-not (Test-Path (Join-Path $root $envFile))) { throw "$envFile missing. Run .\setup.ps1 first." }
}

$parts = @(
    @{ Title = 'FDR Setu API'; Dir = 'services\api'; Cmd = 'uv run uvicorn app.main:app --port 8000' }
    @{ Title = 'FDR Setu Web'; Dir = 'apps\web';     Cmd = 'npm run dev' }
)

foreach ($p in $parts) {
    $script = "`$Host.UI.RawUI.WindowTitle = '$($p.Title)'; $($p.Cmd)"
    # EncodedCommand sidesteps quoting trouble with spaces in the repo path.
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
    Start-Process powershell -WorkingDirectory (Join-Path $root $p.Dir) `
        -ArgumentList '-NoExit', '-EncodedCommand', $encoded
    Write-Host "Started $($p.Title)"
}

Write-Host "`nOpen the app: http://localhost:5173"
Write-Host "API docs:     http://localhost:8000/docs"
